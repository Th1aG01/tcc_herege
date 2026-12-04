"""USB 04: validação estrita e não destrutiva do catálogo LittleFS (sem GUI/serial).

Mantém cada slot, inclusive CRC inválido, exatamente na ordem e com índice original.
Nenhum valor inválido é reconstruído ou interpolado.
"""
from __future__ import annotations

import csv
import json
import math
import re
from pathlib import Path

_ID = re.compile(r"[A-Za-z0-9_-]{1,31}\Z")
CONDICOES = {"concluido", "incompleto", "legado", "nao_suportado", "indisponivel", "em_andamento"}


class ErroCatalogo(ValueError):
    pass


def _inteiro(valor, minimo=0, maximo=4294967295):
    return type(valor) is int and minimo <= valor <= maximo


def validar_id(ensaio_id):
    if not isinstance(ensaio_id, str) or not _ID.fullmatch(ensaio_id):
        raise ErroCatalogo("Identificador de ensaio inválido")
    return ensaio_id


def validar_resumo(item):
    if not isinstance(item, dict):
        raise ErroCatalogo("Resumo do catálogo inválido")
    ident = validar_id(item.get("ensaio_id"))
    if item.get("condicao") not in CONDICOES:
        raise ErroCatalogo(f"Condição desconhecida em {ident}")
    if not _inteiro(item.get("amostras_disponiveis")) or not _inteiro(item.get("bytes")):
        raise ErroCatalogo("Contagem ou tamanho inválido no catálogo")
    if not _inteiro(item.get("formato")) or not isinstance(item.get("nome"), str):
        raise ErroCatalogo("Versão/nome inválidos no catálogo")
    if type(item.get("em_uso")) is not bool:
        raise ErroCatalogo("Proteção de arquivo ausente")
    return dict(item)


class CatalogoPaginado:
    def __init__(self):
        self.itens = []
        self.revisao = None
        self.proximo = ""
        self.ids = set()
        self.paginas = 0

    def incorporar(self, evento):
        if (not isinstance(evento, dict) or evento.get("codigo") != "LISTA_ENSAIOS"
                or evento.get("fase") != "concluido" or not _inteiro(evento.get("catalogo_revisao"), 1)
                or type(evento.get("mais")) is not bool or not isinstance(evento.get("ensaios"), list)
                or not isinstance(evento.get("apos"), str) or not isinstance(evento.get("proximo"), str)):
            raise ErroCatalogo("Página do catálogo incompleta/inválida")
        rev = evento["catalogo_revisao"]
        if self.revisao is not None and rev != self.revisao:
            raise ErroCatalogo("CATALOGO_ALTERADO: revisão mudou durante paginação")
        if evento["apos"] != self.proximo:
            raise ErroCatalogo("Cursor do catálogo não corresponde à solicitação")
        novos = evento["ensaios"]
        if len(novos) > 4:
            raise ErroCatalogo("Página ultrapassa 4 registros")
        resumos = [validar_resumo(i) for i in novos]
        ids = [r["ensaio_id"] for r in resumos]
        if any(i <= self.proximo for i in ids) or ids != sorted(ids) or len(ids) != len(set(ids)):
            raise ErroCatalogo("IDs fora de ordem ou duplicados")
        if any(i in self.ids for i in ids):
            raise ErroCatalogo("Registro duplicado em páginas diferentes")
        esperado = ids[-1] if ids else self.proximo
        if evento["proximo"] != esperado or (evento["mais"] and not ids):
            raise ErroCatalogo("Cursor/progresso inválido do catálogo")
        if self.paginas >= 5000:
            raise ErroCatalogo("Limite defensivo de páginas excedido")
        self.revisao = rev
        self.ids.update(ids)
        self.itens.extend(resumos)
        self.proximo = esperado
        self.paginas += 1
        return evento["mais"]


def validar_detalhe(item, esperado):
    validar_resumo(item)
    if item["ensaio_id"] != esperado or type(item.get("leitura_suportada")) is not bool:
        raise ErroCatalogo("Detalhes não correspondem ao ensaio ou suporte ausente")
    if type(item.get("fechamento_confirmado")) is not bool:
        raise ErroCatalogo("Estado do fechamento ausente")
    if item.get("integridade_amostras") != "verificada_por_bloco":
        raise ErroCatalogo("Política de integridade desconhecida")
    for chave in ("duracao_ms", "duracao_observada_ms", "amostras_confirmadas_no_fim"):
        if item.get(chave) is not None and not _inteiro(item[chave]):
            raise ErroCatalogo(f"Campo inválido: {chave}")
    return dict(item)


class Recuperacao:
    def __init__(self, detalhe):
        self.detalhe = dict(detalhe)
        self.id = validar_id(detalhe["ensaio_id"])
        self.total = detalhe["amostras_disponiveis"]
        if not detalhe["leitura_suportada"] or detalhe["condicao"] in ("legado", "nao_suportado", "em_andamento", "indisponivel"):
            raise ErroCatalogo("Arquivo preservado, mas leitura USB em blocos não suportada")
        self.proximo = 1
        self.registros = []
        self.invalidos = 0
        self.concluida = False

    def incorporar(self, msg, limite=4):
        if self.concluida:
            raise ErroCatalogo("Recuperação já encerrada")
        inicio = self.proximo
        if (not isinstance(msg, dict) or msg.get("comando") != "LER_AMOSTRAS"
                or msg.get("ok") is not True or msg.get("fase") != "concluido"
                or msg.get("ensaio_id") != self.id or msg.get("bloco_id") != f"{self.id}:{inicio}:{limite}"
                or not _inteiro(msg.get("inicio"), 1) or msg["inicio"] != inicio
                or not _inteiro(msg.get("total_disponivel")) or msg["total_disponivel"] != self.total
                or msg.get("condicao") != self.detalhe["condicao"]):
            raise ErroCatalogo("Identidade, total ou bloco incompatíveis (arquivo pode ter mudado)")
        arr = msg.get("amostras")
        if not isinstance(arr, list) or not _inteiro(msg.get("quantidade"), 0, limite) or len(arr) != msg["quantidade"]:
            raise ErroCatalogo("Quantidade de amostras do bloco inválida")
        quantidade_esperada = min(limite, max(0, self.total - inicio + 1))
        if len(arr) != quantidade_esperada or not _inteiro(msg.get("proximo"), 1) or msg["proximo"] != inicio + len(arr):
            raise ErroCatalogo("Lacuna, quantidade inesperada ou próximo índice inválido")
        fim = msg["proximo"] > self.total
        if type(msg.get("fim")) is not bool or msg["fim"] != fim:
            raise ErroCatalogo("Marcador fim inconsistente")
        erros = 0
        novos = []
        for indice, raw in enumerate(arr, inicio):
            if not isinstance(raw, dict) or raw.get("indice") != indice or type(raw.get("valida")) is not bool:
                raise ErroCatalogo("Índice repetido, ausente ou validade indefinida")
            if raw["valida"]:
                t, f = raw.get("tempo_ms"), raw.get("empuxo_kgf")
                if (not _inteiro(t) or type(f) not in (int, float) or not math.isfinite(f)):
                    raise ErroCatalogo("Registro válido sem tempo/valor finitos")
                novos.append({"indice": indice, "valida": True, "tempo_ms": t, "empuxo_kgf": f})
            else:
                erros += 1
                if "tempo_ms" in raw or "empuxo_kgf" in raw:
                    raise ErroCatalogo("Registro com CRC inválido não pode ter valor inventado")
                if not isinstance(raw.get("codigo"), str) or not isinstance(raw.get("descricao"), str):
                    raise ErroCatalogo("Registro inválido sem diagnóstico")
                novos.append({"indice": indice, "valida": False, "codigo": raw["codigo"],
                              "origem": raw.get("origem", ""), "descricao": raw["descricao"]})
        if not _inteiro(msg.get("erros"), 0, limite) or erros != msg["erros"]:
            raise ErroCatalogo("Contagem de erros por CRC inconsistente")
        self.registros.extend(novos)
        self.invalidos += erros
        self.proximo = msg["proximo"]
        self.concluida = fim
        return fim

    def dados(self):
        if not self.concluida or len(self.registros) != self.total:
            raise ErroCatalogo("Recuperação incompleta; exportação bloqueada")
        return {"origem": "ESP32 LittleFS USB04", "metadados": dict(self.detalhe),
                "validacao_metrologica": "nao_verificada_pela_interface",
                "integridade_amostras": "verificada_por_bloco_no_ESP32",
                "slots_recuperados": len(self.registros), "slots_invalidos": self.invalidos,
                "amostras": list(self.registros)}


def exportar_json(recuperacao, caminho):
    dados = recuperacao.dados()
    Path(caminho).write_text(json.dumps(dados, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def exportar_csv(recuperacao, caminho):
    """CSV com metadados repetidos por amostra e linha de metadados para ensaio vazio.

    Valores/tempos inválidos ficam em branco; nunca são interpolados.
    """
    dados = recuperacao.dados()
    meta = dados["metadados"]
    campos = ["ensaio_id", "nome", "data", "condicao", "formato", "coeficiente_contagens_kgf",
              "tara_interna", "fechamento_confirmado", "amostras_disponiveis",
              "validacao_metrologica", "indice", "valida", "tempo_ms", "empuxo_kgf",
              "codigo", "origem", "descricao"]
    prefixo = [recuperacao.id, meta.get("nome", ""), meta.get("data", ""),
               meta.get("condicao", ""), meta.get("formato", ""), meta.get("coeficiente", ""),
               meta.get("tara_interna", ""), meta.get("fechamento_confirmado", ""),
               meta.get("amostras_disponiveis", ""), dados["validacao_metrologica"]]
    with open(caminho, "w", encoding="utf-8-sig", newline="") as arquivo:
        w = csv.writer(arquivo, delimiter=";")
        w.writerow(campos)
        if not dados["amostras"]:
            w.writerow(prefixo + ["", "", "", "", "", "", ""])
        for item in dados["amostras"]:
            w.writerow(prefixo + [item["indice"], str(item["valida"]).lower(),
                        item.get("tempo_ms", ""), item.get("empuxo_kgf", ""),
                        item.get("codigo", ""), item.get("origem", ""), item.get("descricao", "")])
