#!/usr/bin/env python3
"""CAL01B - verificador logico estritamente por consultas USB JSON v2, firmware R1.
NUNCA transmite comandos de escrita. Sem acesso direto a flash. Dados locais privados.
"""
from __future__ import annotations
import argparse
import datetime as dt
import hashlib
import json
import math
import pathlib
import sys
import time

PERMITIDOS = frozenset({
    "IDENTIFICAR", "STATUS", "ESPACO", "LISTAR_ENSAIOS", "CONSULTAR_ENSAIO", "LER_AMOSTRAS"
})
REFERENCIA = {"registros": 13, "amostras": 3452, "bytes": 237840,
              "espaco_total": 1441792, "espaco_usado": 413696,
              "registro_incompleto": "FAA032865CC95E9F-1"}

class FalhaValidacao(RuntimeError):
    pass


def exigir(cond, descricao):
    if not cond:
        raise FalhaValidacao(descricao)


class ClienteUSB:
    def __init__(self, serial_obj):
        self.ser = serial_obj
        self.sessao = None
        self.id = None

    def _enviar(self, pedido):
        comando = pedido.get("comando")
        exigir(comando in PERMITIDOS, "Comando fora da lista de consultas permitidas")
        linha = json.dumps(pedido, ensure_ascii=True, separators=(",", ":")).encode("ascii") + b"\n"
        exigir(len(linha) - 1 <= 512, "Pedido maior que limite do protocolo")
        self.ser.write(linha)
        self.ser.flush()

    def _receber(self, identificador, esperada, timeout=20.0):
        fim = time.monotonic() + timeout
        while time.monotonic() < fim:
            linha = self.ser.readline()
            if not linha:
                continue
            if len(linha) > 2048:
                raise FalhaValidacao("Linha de resposta acima do limite seguro")
            try:
                resp = json.loads(linha.decode("utf-8", errors="strict"))
            except (ValueError, UnicodeError):
                # Boot ROM e logs nao JSON nao pertencem ao protocolo.
                continue
            if not isinstance(resp, dict):
                continue
            if resp.get("codigo") == "USB_PRONTA":
                continue
            if resp.get("id") != identificador:
                raise FalhaValidacao(f"Resposta inesperada: id={resp.get('id')}, aguardado={identificador}")
            if self.sessao is not None:
                exigir(resp.get("sessao") == self.sessao, "Sessao mudou durante leitura; interromper")
            if resp.get("tipo") == "erro" or resp.get("ok") is False or resp.get("fase") in ("falhou", "rejeitado"):
                raise FalhaValidacao(f"Erro do firmware em {esperada}: {resp.get('codigo')} {resp.get('descricao')}")
            if resp.get("tipo") == "evento":
                exigir(esperada == "LISTAR_ENSAIOS", "Evento nao esperado")
                exigir(resp.get("codigo") == "LISTA_ENSAIOS" and resp.get("fase") == "concluido", "Evento de catalogo invalido")
                return resp
            exigir(resp.get("tipo") == "resposta", "Tipo de mensagem inesperado")
            if esperada == "LISTAR_ENSAIOS":
                exigir(resp.get("fase") == "aceito", "Listagem nao foi aceita")
                continue
            exigir(resp.get("ok") is True and resp.get("fase") == "concluido", "Resposta nao concluida")
            exigir(resp.get("comando") == esperada, "Comando da resposta nao corresponde ao pedido")
            return resp
        raise FalhaValidacao(f"Timeout esperando {esperada}, id={identificador}; nao repetir automaticamente")

    def identificar(self):
        self._enviar({"protocolo": 2, "tipo": "comando", "id": 0, "comando": "IDENTIFICAR"})
        dado = self._receber(0, "IDENTIFICAR")
        exigir(dado.get("firmware") == "0.17.1", "Firmware instalado nao e R1 (0.17.1)")
        exigir(dado.get("protocolo") == 2 and dado.get("formato_gravacao") == 3, "Protocolo/arquivo inesperado")
        self.sessao = dado.get("sessao")
        exigir(isinstance(self.sessao, str) and len(self.sessao) == 16, "Sessao ausente ou invalida")
        self.id = dado.get("maior_id", -1)
        exigir(type(self.id) is int and 0 <= self.id < 4294967294, "Maior ID invalido")
        return dado

    def executar(self, comando, **params):
        exigir(self.sessao is not None, "Identifique o firmware antes de consultar")
        self.id += 1
        pedido = {"protocolo": 2, "tipo": "comando", "sessao": self.sessao, "id": self.id,
                  "comando": comando, **params}
        self._enviar(pedido)
        return self._receber(self.id, comando)


def validar_ocioso(status):
    exigir(status.get("estado") == "OCIOSO", "ESP32 nao ocioso")
    exigir(status.get("aquisicao", {}).get("ativa") is False and status.get("aquisicao", {}).get("preparando") is False,
           "Aquisicao ativa ou preparando")
    exigir(status.get("armazenamento", {}).get("pronto") is True, "LittleFS indisponivel")
    exigir(status.get("radio", {}).get("tx") is False, "Transmissao em andamento")
    exigir(status.get("catalogo", {}).get("ocupado") is False, "Catalogo ocupado")


def listar(c):
    registros = []
    ids = set()
    apos = ""
    revisao = None
    for pagina in range(1, 101):
        params = {"limite": 4}
        if apos:
            params.update(apos=apos, revisao=revisao)
        r = c.executar("LISTAR_ENSAIOS", **params)
        exigir(r.get("apos") == apos, "Cursor de pagina divergente")
        rv = r.get("catalogo_revisao")
        exigir(type(rv) is int and rv > 0, "Revisao de catalogo invalida")
        if revisao is None:
            revisao = rv
        exigir(rv == revisao, "Revisao do catalogo mudou")
        itens = r.get("ensaios")
        exigir(isinstance(itens, list) and len(itens) <= 4, "Pagina invalida")
        exigir(not r.get("mais") or bool(itens), "Catalogo nao progride")
        for it in itens:
            eid = it.get("ensaio_id")
            exigir(isinstance(eid, str) and eid > apos, "Ordem/cursor dos registros incoerente")
            exigir(eid not in ids, "Registro duplicado")
            exigir(type(it.get("amostras_disponiveis")) is int and it["amostras_disponiveis"] >= 0,
                   "Contagem de amostras invalida")
            exigir(type(it.get("bytes")) is int and it["bytes"] >= 0, "Tamanho invalido")
            exigir(it.get("em_uso") is False, "Registro em uso; interromper")
            ids.add(eid)
            registros.append(it)
            apos = eid
        exigir(r.get("proximo") == apos, "Cursor proximo nao corresponde a ultima entrada")
        if not r.get("mais"):
            return revisao, registros
    raise FalhaValidacao("Limite preventivo de paginas excedido")


def verificar_registro(c, resumo, ler_blocos=True):
    eid = resumo["ensaio_id"]
    info = c.executar("CONSULTAR_ENSAIO", ensaio_id=eid).get("ensaio")
    exigir(isinstance(info, dict), "CONSULTAR_ENSAIO sem objeto ensaio")
    for campo in ("ensaio_id", "formato", "condicao", "bytes", "amostras_disponiveis"):
        exigir(info.get(campo) == resumo.get(campo), f"{eid}: metadado mudou em {campo}")
    exigir(info.get("em_uso") is False, f"{eid}: arquivo ficou em uso")
    resultado = {"ensaio_id": eid, "nome": info.get("nome", ""), "condicao": info["condicao"],
                 "formato": info["formato"], "bytes": info["bytes"],
                 "amostras_disponiveis": info["amostras_disponiveis"],
                 "diagnostico": info.get("diagnostico"),
                 "fechamento_confirmado": info.get("fechamento_confirmado"),
                 "amostras_confirmadas_no_fim": info.get("amostras_confirmadas_no_fim"),
                 "amostras_verificadas": 0, "erros_amostras": 0,
                 "classificacao": "NAO_VERIFICAVEL", "hash_amostras_usb": None}
    if info["formato"] != 3 or not info.get("leitura_suportada"):
        exigir(info["formato"] == 0 and info["condicao"] == "legado", f"{eid}: arquivo nao suportado inesperado")
        return resultado
    if info["condicao"] == "concluido":
        exigir(info.get("fechamento_confirmado") is True, f"{eid}: conclusao sem rodape valido")
        exigir(info.get("amostras_confirmadas_no_fim") == info["amostras_disponiveis"],
               f"{eid}: total no rodape diferente do catalogo")
    elif info["condicao"] == "incompleto":
        exigir(eid == REFERENCIA["registro_incompleto"], f"Arquivo incompleto inesperado: {eid}")
        exigir(info.get("diagnostico") == "SEM_FECHAMENTO_VALIDO" and
               info.get("fechamento_confirmado") is False, "Diagnostico do incompleto mudou")
        exigir(info.get("amostras_disponiveis") == 90 and info.get("bytes") == 6152,
               "Arquivo incompleto divergiu da evidencia historica")
    else:
        raise FalhaValidacao(f"{eid}: condicao nao prevista")
    if not ler_blocos:
        resultado["classificacao"] = "METADADOS_CONSISTENTES_SEM_BLOCOS"
        return resultado
    total = info["amostras_disponiveis"]
    sha = hashlib.sha256()
    anterior = -1
    for inicio in range(1, total + 1, 4):
        limite = min(4, total - inicio + 1)
        resp = c.executar("LER_AMOSTRAS", ensaio_id=eid, inicio=inicio, limite=limite)
        exigir(resp.get("ensaio_id") == eid and resp.get("inicio") == inicio, "Identidade de bloco divergente")
        exigir(resp.get("bloco_id") == f"{eid}:{inicio}:{limite}", "bloco_id divergente")
        exigir(resp.get("total_disponivel") == total and resp.get("condicao") == info["condicao"],
               "Estado ou contagem mudou durante a verificacao")
        amostras = resp.get("amostras")
        exigir(isinstance(amostras, list) and len(amostras) == limite and resp.get("quantidade") == limite,
               "Numero inesperado de amostras no bloco")
        exigir(resp.get("erros") == 0, f"{eid}: o firmware reportou erro de leitura/CRC no bloco {inicio}")
        exigir(resp.get("proximo") == inicio + limite, "Indice proximo incorreto")
        exigir(resp.get("fim") is (inicio + limite > total), "Sinalizacao fim incoerente")
        for deslocamento, item in enumerate(amostras):
            indice = inicio + deslocamento
            exigir(item.get("indice") == indice and item.get("valida") is True,
                   f"{eid}: amostra invalida no indice {indice}")
            tm, valor = item.get("tempo_ms"), item.get("empuxo_kgf")
            exigir(type(tm) is int and tm >= anterior, f"{eid}: tempo nao monotono em {indice}")
            exigir(type(valor) in (int, float) and math.isfinite(valor),
                   f"{eid}: valor numerico invalido em {indice}")
            anterior = tm
            sha.update(json.dumps([indice, tm, valor], separators=(",", ":"), ensure_ascii=True).encode("ascii"))
            sha.update(b"\n")
            resultado["amostras_verificadas"] += 1
        if inicio == 1 or (inicio - 1) % 200 == 0 or inicio + limite > total:
            print(f"  {eid}: {resultado['amostras_verificadas']}/{total} amostras lidas", flush=True)
    exigir(resultado["amostras_verificadas"] == total, "Contagem verificada incompleta")
    resultado["hash_amostras_usb"] = sha.hexdigest()
    resultado["classificacao"] = ("INCOMPLETO_CONHECIDO_BLOCOS_VALIDOS" if
                                 info["condicao"] == "incompleto" else "CONCLUIDO_BLOCOS_VALIDOS")
    return resultado


def executar_auditoria(c, modo):
    identidade = c.identificar()
    print("Firmware R1 identificado. Sessao valida. Sem operacoes de escrita.", flush=True)
    inicio_status = c.executar("STATUS")
    validar_ocioso(inicio_status)
    inicio_espaco = c.executar("ESPACO")
    exigir(inicio_espaco.get("backend") == "LittleFS_interno", "Backend inesperado")
    exigir(inicio_espaco.get("total_bytes") == REFERENCIA["espaco_total"], "Capacidade LittleFS alterada")
    exigir(inicio_espaco.get("usado_bytes") == REFERENCIA["espaco_usado"], "Uso do LittleFS difere do registro anterior")
    revisao, catalogo = listar(c)
    exigir(revisao == inicio_espaco.get("catalogo_revisao"), "Revisao divergiu de ESPACO")
    exigir(len(catalogo) == REFERENCIA["registros"], "Numero de arquivos difere do inventario")
    exigir(sum(x["amostras_disponiveis"] for x in catalogo) == REFERENCIA["amostras"],
           "Total de amostras difere do inventario")
    exigir(sum(x["bytes"] for x in catalogo) == REFERENCIA["bytes"],
           "Total de bytes difere do inventario")
    incompletos = [x for x in catalogo if x["condicao"] == "incompleto"]
    exigir(len(incompletos) == 1 and incompletos[0]["ensaio_id"] == REFERENCIA["registro_incompleto"],
           "Registro incompleto inesperado")
    resultados = []
    alvos = (incompletos if modo == "incompleto" else catalogo)
    for idx, item in enumerate(alvos, 1):
        print(f"Consultando arquivo {idx}/{len(alvos)}: {item['ensaio_id']}", flush=True)
        resultados.append(verificar_registro(c, item))
    final_status = c.executar("STATUS")
    validar_ocioso(final_status)
    final_espaco = c.executar("ESPACO")
    exigir(final_espaco.get("catalogo_revisao") == revisao, "Revisao do catalogo alterada")
    exigir(final_espaco.get("usado_bytes") == inicio_espaco.get("usado_bytes"),
           "Espaco utilizado mudou durante consultas")
    exigir(final_espaco.get("total_bytes") == inicio_espaco.get("total_bytes"),
           "Capacidade mudou durante consultas")
    return {"data_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
            "modo": modo, "firmware": identidade["firmware"],
            "sessao_hash_curto": hashlib.sha256(c.sessao.encode()).hexdigest()[:12],
            "revisao_catalogo": revisao,
            "inventario": catalogo,
            "totais": {"registros": len(catalogo),
                       "amostras": sum(x["amostras_disponiveis"] for x in catalogo),
                       "bytes": sum(x["bytes"] for x in catalogo)},
            "detalhes_verificados": resultados,
            "estado_final": final_status["estado"],
            "espaco_usado_antes": inicio_espaco["usado_bytes"],
            "espaco_usado_depois": final_espaco["usado_bytes"],
            "observacao": "CRC/identidade verificados pelo firmware por bloco; nao e prova de restauracao nem hash de bytes brutos."}


def main():
    parser = argparse.ArgumentParser(description="Auditoria SOMENTE LEITURA dos ensaios R1 por USB JSON v2")
    parser.add_argument("--porta", default="COM3", help="Porta serial do ESP32 (padrao: COM3)")
    parser.add_argument("--modo", choices=["incompleto", "todos"], default="incompleto")
    parser.add_argument("--saida", default="EVIDENCIAS_PRIVADAS_R1", help="Pasta local privada, fora do Git")
    args = parser.parse_args()
    print("SOMENTE LEITURA | Ignicao e motor DEVEM estar desconectados.")
    print("Nao use com ensaio em andamento nem com GUI/Monitor Serial abertos.")
    if input("Digite CONFIRMO_IGNICAO_DESCONECTADA: ").strip() != "CONFIRMO_IGNICAO_DESCONECTADA":
        print("Cancelado sem acessar o ESP32.")
        return 2
    try:
        import serial  # dependencia: pip install pyserial
    except ImportError:
        print("Modulo pyserial indisponivel. Execute: py -m pip install pyserial")
        return 2
    try:
        # Nao solicitar DTR/RTS ativos; a abertura da porta ainda pode reiniciar o ESP32.
        com = serial.Serial(port=None, baudrate=115200, timeout=0.25, write_timeout=3,
                            rtscts=False, dsrdtr=False)
        com.dtr = False
        com.rts = False
        com.port = args.porta
        com.open()
        try:
            time.sleep(2.0)
            c = ClienteUSB(com)
            resultado = executar_auditoria(c, args.modo)
        finally:
            com.close()
        pasta = pathlib.Path(args.saida)
        pasta.mkdir(parents=True, exist_ok=True)
        caminho = pasta / f"CAL01B_R1_INVENTARIO_{args.modo.upper()}_{dt.datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        with caminho.open("x", encoding="utf-8") as f:
            json.dump(resultado, f, ensure_ascii=False, indent=2)
            f.write("\n")
        print("\nRESULTADO_AUDITORIA=APROVADA_NA_EXTENSAO_EXECUTADA")
        print(f"RESULTADO_MODO={args.modo}")
        print(f"RESULTADO_REGISTROS_CATALOGO={resultado['totais']['registros']}")
        print(f"RESULTADO_AMOSTRAS_VERIFICADAS={sum(r['amostras_verificadas'] for r in resultado['detalhes_verificados'])}")
        print(f"RESULTADO_RESUMO_LOCAL_PRIVADO={caminho}")
        print("IMPORTANTE: arquivo nao confirma integridade fisica da celula nem restaurabilidade.")
        return 0
    except (FalhaValidacao, OSError, ValueError) as e:
        print(f"\nRESULTADO_AUDITORIA=INTERROMPIDA: {e}", file=sys.stderr)
        print("Nao repita automaticamente. Preserve todas as evidencias e consulte o chat tecnico.", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
