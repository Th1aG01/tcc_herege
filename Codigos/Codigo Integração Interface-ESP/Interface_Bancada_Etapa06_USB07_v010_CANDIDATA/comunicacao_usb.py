"""USB 01/02/03: transporte JSON v2 do ESP32, sem dependência do Tkinter.

Somente o worker acessa a porta serial. A interface apenas envia intenções e
consome notificações da fila `eventos`; jamais executa I/O serial na thread GUI.
USB 03 acrescenta aquisição ao vivo sem habilitar ignição ou exclusões.
"""

import json
import math
import queue
import re
import threading
from time import monotonic

from envio_lora import radio_livre, retrato_valido
from aquisicao_usb import validar_metadados, dados_ensaio, validar_encerramento
from catalogo_usb import (CatalogoPaginado, Recuperacao, ErroCatalogo,
                          validar_detalhe, validar_id)


BAUD = 115200
MAX_REQUISICAO = 512
MAX_RESPOSTA = 3072  # margem para saída JSON do firmware (até 1535 bytes)
TIMEOUT_IDENTIFICACAO = 9.0
INTERVALO_IDENTIFICACAO = 1.5
TIMEOUT_STATUS = 2.5
TENTATIVAS_STATUS = 3  # mesmo ID e payload nas retransmissões
TIMEOUT_OPERACAO = 2.5
TIMEOUT_TARA_TERMINAL = 6.5  # firmware encerra em até 3000 ms; margem USB/worker
TENTATIVAS_TARA = 2  # mesmo ID não executa a tara novamente
INTERVALO_MONITORAMENTO = 7.0
TIMEOUT_CATALOGO = 20.0  # varredura assíncrona pode aguardar TX livre
TENTATIVAS_CATALOGO = 2
SESSAO_RE = re.compile(r"[0-9a-fA-F]{16}\Z")


class FalhaUSB(Exception):
    """Falha de transporte/protocolo notificável à interface."""


def _sem_constantes_invalidas(valor):
    raise ValueError(f"Constante JSON inválida: {valor}")


def _objeto_unico(pares):
    objeto = {}
    for chave, valor in pares:
        if chave in objeto:
            raise ValueError(f"Chave JSON repetida: {chave}")
        objeto[chave] = valor
    return objeto


def decodificar_linha(linha):
    """Verifica um objeto JSON v2 de um frame de saída do ESP32."""
    try:
        mensagem = json.loads(
            linha.decode("utf-8"), object_pairs_hook=_objeto_unico,
            parse_constant=_sem_constantes_invalidas,
        )
    except (UnicodeDecodeError, ValueError) as erro:
        raise FalhaUSB(f"JSON de resposta inválido: {erro}") from erro
    if not isinstance(mensagem, dict) or mensagem.get("protocolo") != 2:
        raise FalhaUSB("Resposta incompatível com o protocolo JSON v2")
    if mensagem.get("tipo") not in ("resposta", "evento", "erro", "amostra"):
        raise FalhaUSB("Tipo de mensagem USB desconhecido")
    return mensagem


def validar_coeficiente(coeficiente):
    """O protocolo exige número JSON finito, não nulo, em contagens/kgf."""
    if isinstance(coeficiente, bool) or not isinstance(coeficiente, (float, int)):
        raise ValueError("Coeficiente deve ser numérico em contagens/kgf")
    try:
        valor = float(coeficiente)
    except (ValueError, OverflowError) as erro:
        raise ValueError("Coeficiente inválido") from erro
    if not math.isfinite(valor) or valor == 0:
        raise ValueError("Coeficiente precisa ser finito e diferente de zero")
    return valor


def permitir_operacao(status, comando):
    """Bloqueios conservadores; o firmware continua autoridade final."""
    if not isinstance(status, dict) or not isinstance(status.get("estado"), str):
        return "Aguarde um STATUS válido do ESP32"
    if any(not isinstance(status.get(chave), dict) for chave in ("sensor", "calibracao", "tara", "aquisicao")):
        return "STATUS incompleto; confirme sensor, calibração e tara antes de operar"
    if status["estado"] != "OCIOSO" or status.get("aquisicao", {}).get("ativa") or status.get("aquisicao", {}).get("preparando"):
        return "ESP32 não está ocioso; alteração de calibração/tara bloqueada"
    if status.get("tara", {}).get("em_andamento"):
        return "Tara já em andamento no ESP32"
    if comando == "TARA":
        if not status.get("calibracao", {}).get("configurada"):
            return "Configure um coeficiente antes de executar a tara"
        if not status.get("sensor", {}).get("respondendo"):
            return "HX711 não está respondendo; verifique o sensor"
    return None


def permitir_inicio(status):
    """Bloqueia início inseguro localmente; firmware mantém decisão final."""
    motivo = permitir_operacao(status, "INICIAR")
    if motivo:
        return motivo
    calibracao, tara = status["calibracao"], status["tara"]
    # Confirma cada pré-condição do STATUS, sem confiar apenas no resumo agregado.
    if calibracao.get("configurada") is not True:
        return "Configure um coeficiente no ESP32 antes de iniciar"
    if calibracao.get("valida") is not True:
        return "O coeficiente no ESP32 não está validado operacionalmente"
    if tara.get("pronta") is not True:
        return "Execute a TARA e aguarde sua conclusão antes de iniciar"
    if calibracao.get("pronta_para_uso") is not True:
        return "Calibração e tara ainda não estão prontas no ESP32"
    if status.get("sensor", {}).get("respondendo") is not True:
        return "HX711 não responde"
    if status.get("armazenamento", {}).get("pronto") is not True:
        return "LittleFS não está pronto"
    if status.get("radio", {}).get("envio_gravado") is True or status.get("catalogo", {}).get("ocupado") is True:
        return "ESP32 ocupado com transferência ou catálogo"
    return None


def listar_portas():
    """Retorna (nome, descrição) das portas reconhecidas; não abre nenhuma."""
    try:
        from serial.tools import list_ports
    except ImportError as erro:
        raise FalhaUSB("Dependência ausente: instale pyserial (python -m pip install pyserial)") from erro
    return [(porta.device, porta.description) for porta in list_ports.comports()]


class ComunicacaoUSB:
    """Máquina de estados em thread única, acessível por filas thread-safe."""

    def __init__(self, serial_factory=None):
        self.eventos = queue.Queue()
        self._acoes = queue.Queue()
        self._serial_factory = serial_factory
        self._parar = threading.Event()
        self._serial = None
        self._porta = None
        self._fase = "fechado"
        self._transferencia = None
        self._ms_transferencia = None
        self._sessao = None
        self._identidade = None
        self._maior_id = 0
        self._identificacao_iniciada = 0.0
        self._identificacao_enviada = 0.0
        self._pedido = None
        self._ultimo_status = None
        self._ensaio = None  # ID de início, ID persistente e estado; nunca presume interrupção USB
        self._reconciliar = None
        self._catalogo = None  # operação extensa: somente no worker USB
        self._ultima_consulta = 0.0
        self._buffer = bytearray()
        self._descartando = False
        self._ultimo_byte = 0.0
        self._thread = threading.Thread(target=self._executar, name="usb-esp32", daemon=True)
        self._thread.start()

    def conectar(self, porta):
        if not isinstance(porta, str) or not porta.strip():
            raise ValueError("Selecione uma porta serial antes de conectar")
        self._acoes.put(("conectar", porta.strip()))

    def consultar_status(self):
        self._acoes.put(("status", None))

    def configurar_calibracao(self, coeficiente):
        self._acoes.put(("configurar_calibracao", validar_coeficiente(coeficiente)))

    def consultar_calibracao(self):
        self._acoes.put(("consultar_calibracao", None))

    def executar_tara(self):
        self._acoes.put(("tara", None))

    def iniciar_ensaio(self, metadados):
        self._acoes.put(("iniciar_ensaio", validar_metadados(metadados)))

    def finalizar_ensaio(self):
        self._acoes.put(("finalizar_ensaio", None))

    def consultar_espaco(self):
        self._acoes.put(("catalogo_espaco", None))

    def listar_ensaios(self):
        self._acoes.put(("catalogo_listar", None))

    def consultar_ensaio(self, ensaio_id):
        self._acoes.put(("catalogo_detalhes", validar_id(ensaio_id)))

    def recuperar_ensaio(self, ensaio_id):
        self._acoes.put(("catalogo_recuperar", validar_id(ensaio_id)))

    def solicitar_lora(self, comando, sessao, ident):
        if comando not in ("ENVIAR", "CONSULTAR_ENVIO", "CANCELAR"):
            raise ValueError("Comando LoRa inválido")
        self._acoes.put(("lora", (comando, sessao, validar_id(ident))))

    def desconectar(self):
        self._acoes.put(("desconectar", None))

    def encerrar(self):
        """Solicita a saída sem bloquear o Tkinter na espera pela porta serial."""
        self._parar.set()
        self._acoes.put(("sair", None))

    def aguardar_termino(self, timeout=2.0):
        """Apenas para scripts/testes fora da thread Tk."""
        self._thread.join(timeout=timeout)
        return not self._thread.is_alive()

    def _publicar(self, tipo, **dados):
        self.eventos.put({"tipo": tipo, **dados})

    def _abrir(self, porta):
        # Guardar a porta antes da abertura permite restaurar a GUI em erro de COM.
        self._porta = porta
        if self._serial_factory is None:
            try:
                import serial
            except ImportError as erro:
                raise FalhaUSB("Dependência ausente: instale pyserial (python -m pip install pyserial)") from erro
            serial_factory = serial.Serial
        else:
            serial_factory = self._serial_factory
        # Tempo curto de leitura; write_timeout evita congelamentos em USB bloqueado.
        self._serial = serial_factory(
            port=porta, baudrate=BAUD, bytesize=8, parity="N", stopbits=1,
            timeout=0.08, write_timeout=0.6,
        )
        self._porta = porta
        self._fase = "identificando"
        self._buffer.clear()
        self._descartando = False
        self._transferencia = None
        self._ms_transferencia = None
        self._sessao = None
        self._identidade = None
        self._maior_id = 0
        self._pedido = None
        self._ultimo_status = None
        self._ensaio = None
        self._reconciliar = None
        self._catalogo = None
        self._identificacao_iniciada = monotonic()
        self._identificacao_enviada = 0.0
        self._publicar("conectando", porta=porta)
        self._enviar_identificar()

    def _fechar(self, motivo=None):
        serial_atual, self._serial = self._serial, None
        if self._ensaio and self._ensaio.get("estado") not in ("encerrado", "rejeitado"):
            self._publicar("ensaio_incerto", motivo=motivo or "Porta fechada; ensaio pode continuar no ESP32")
        self._ensaio = None
        if self._catalogo is not None:
            self._publicar("catalogo_falha", motivo=motivo or "Operação interrompida; reconecte e reconsulte")
        self._catalogo = None
        porta = self._porta
        self._porta = None
        self._fase = "fechado"
        self._transferencia = None
        self._ms_transferencia = None
        self._sessao = None
        self._identidade = None
        if self._pedido is not None and self._pedido.get("comando") not in (None, "STATUS"):
            self._publicar("operacao_interrompida", comando=self._pedido["comando"],
                           motivo=motivo or "Conexão encerrada antes da confirmação")
        self._pedido = None
        self._ultimo_status = None
        self._reconciliar = None
        self._buffer.clear()
        self._descartando = False
        if serial_atual is not None:
            try:
                serial_atual.close()
            except Exception:
                pass
        if motivo:
            self._publicar("falha", mensagem=motivo, porta=porta)
        if porta is not None:
            self._publicar("desconectado", porta=porta, falha=bool(motivo))

    def _enviar(self, comando):
        dados = (json.dumps(comando, ensure_ascii=False, separators=(",", ":")) + "\n").encode("utf-8")
        if len(dados) - 1 > MAX_REQUISICAO:
            raise FalhaUSB("Comando excedeu limite de recepção do ESP32")
        enviados = self._serial.write(dados)
        if enviados != len(dados):
            raise FalhaUSB("Escrita USB incompleta")

    def _enviar_identificar(self):
        self._enviar({"protocolo": 2, "tipo": "comando", "id": 0, "comando": "IDENTIFICAR"})
        self._identificacao_enviada = monotonic()

    def _enviar_status(self, inicial=False):
        if self._fase not in ("pronto", "status_inicial") or self._pedido is not None:
            return
        if self._maior_id >= 4294967295:
            raise FalhaUSB("Limite de IDs da sessão atingido; reinício controlado necessário")
        self._maior_id += 1
        pedido = {
            "protocolo": 2, "tipo": "comando", "sessao": self._sessao,
            "id": self._maior_id, "comando": "STATUS",
        }
        self._pedido = {"conteudo": pedido, "id": self._maior_id, "tentativas": 1,
                        "expira": monotonic() + TIMEOUT_STATUS, "inicial": inicial,
                        "comando": "STATUS"}
        self._enviar(pedido)
        if inicial:
            self._fase = "status_inicial"
        self._publicar("consultando", inicial=inicial)

    def _enviar_operacao(self, comando, **parametros):
        if self._fase != "pronto" or self._sessao is None or self._pedido is not None or self._reconciliar:
            self._publicar("operacao_bloqueada", comando=comando,
                           motivo="USB ainda não está pronto ou há consulta/operação pendente")
            return
        if comando == "FINALIZAR":
            if not self._ensaio or self._ensaio.get("estado") != "ativo":
                self._publicar("operacao_bloqueada", comando=comando, motivo="Aguarde confirmação de aquisição ativa")
                return
            motivo = None
        elif comando == "INICIAR":
            if self._ensaio and self._ensaio.get("estado") not in ("encerrado", "rejeitado"):
                self._publicar("operacao_bloqueada", comando=comando, motivo="Há ensaio pendente/ativo; consulte STATUS")
                return
            motivo = permitir_inicio(self._ultimo_status)
        elif comando != "CONSULTAR_CALIBRACAO":
            motivo = permitir_operacao(self._ultimo_status, comando)
            if motivo:
                self._publicar("operacao_bloqueada", comando=comando, motivo=motivo)
                return
        if self._maior_id >= 4294967295:
            raise FalhaUSB("Limite de IDs da sessão atingido")
        self._maior_id += 1
        pedido = {"protocolo": 2, "tipo": "comando", "sessao": self._sessao,
                  "id": self._maior_id, "comando": comando, **parametros}
        self._pedido = {"conteudo": pedido, "id": self._maior_id, "comando": comando,
                        "tentativas": 1, "expira": monotonic() + TIMEOUT_OPERACAO,
                        "inicial": False, "aceito": False}
        if comando == "INICIAR":
            self._ensaio = {"id_inicio": self._maior_id, "ensaio_id": None, "estado": "solicitado"}
        self._enviar(pedido)
        self._publicar("operacao_iniciada", comando=comando, id=self._maior_id)

    def _iniciar_catalogo(self, acao, ensaio_id=None):
        if (self._fase != "pronto" or self._pedido is not None or self._catalogo is not None
                or self._reconciliar or self._sessao is None):
            self._publicar("catalogo_falha", motivo="USB ocupado; aguarde a consulta atual")
            return
        # Política conservadora da GUI: não consultar arquivos enquanto há aquisição.
        if (self._ensaio and self._ensaio.get("estado") not in ("encerrado", "rejeitado")):
            self._publicar("catalogo_falha", motivo="Aquisição ativa/incerta no worker; aguarde fechamento e STATUS")
            return
        if (not isinstance(self._ultimo_status, dict) or self._ultimo_status.get("estado") != "OCIOSO"
                or self._ultimo_status.get("aquisicao", {}).get("ativa")
                or self._ultimo_status.get("aquisicao", {}).get("preparando")
                or self._ultimo_status.get("catalogo", {}).get("ocupado")
                or self._ultimo_status.get("armazenamento", {}).get("pronto") is not True):
            self._publicar("catalogo_falha", motivo="ESP32 não está ocioso ou há catálogo ocupado")
            return
        self._catalogo = {"acao": acao, "id": ensaio_id, "reinicios": 0}
        self._publicar("catalogo_iniciado", acao=acao, ensaio_id=ensaio_id)
        if acao == "listar":
            self._catalogo["paginas"] = CatalogoPaginado()
            self._enviar_catalogo_pedido("LISTAR_ENSAIOS", limite=4)
        elif acao == "espaco":
            self._enviar_catalogo_pedido("ESPACO")
        else:
            self._enviar_catalogo_pedido("CONSULTAR_ENSAIO", ensaio_id=ensaio_id)

    def _enviar_catalogo_pedido(self, comando, **parametros):
        self._pedido_dados(comando, "catalogo", TIMEOUT_CATALOGO, parametros)

    def _pedido_dados(self, comando, grupo, prazo, parametros):
        if self._maior_id >= 4294967295:
            raise FalhaUSB("IDs da sessão esgotados")
        self._maior_id += 1
        conteudo = {"protocolo": 2, "tipo": "comando", "sessao": self._sessao,
                    "id": self._maior_id, "comando": comando, **parametros}
        self._pedido = {"conteudo": conteudo, "id": self._maior_id, "comando": comando,
                        "tentativas": 1, "expira": monotonic() + prazo,
                        "inicial": False, grupo: True}
        self._enviar(conteudo)

    def _acao_lora(self, comando, sessao, ident):
        if self._sessao != sessao or self._fase != "pronto":
            return
        motivo = None
        if self._pedido or self._catalogo or self._reconciliar:
            motivo = "USB ocupado. Aguarde o pedido em andamento."
        elif comando == "ENVIAR":
            if (not radio_livre(self._ultimo_status) or (self._transferencia or {}).get("ativa")
                    or (self._ensaio and self._ensaio["estado"] not in ("encerrado", "rejeitado"))):
                motivo = "ESP32 ou rádio indisponível para envio."
        elif comando == "CANCELAR" and not (
                self._transferencia and self._transferencia["id"] == ident and self._transferencia["ativa"]):
            motivo = "A transferência indicada já terminou ou mudou."
        if motivo:
            self._publicar("lora_aviso", sessao=sessao, texto=motivo)
            return
        campo = "ensaio_id" if comando == "ENVIAR" else "transferencia_id"
        self._pedido_dados(comando, "lora", TIMEOUT_OPERACAO, {campo: ident})

    def _receber_transferencia(self, msg, pedido=None):
        t = msg.get("transferencia")
        if not retrato_valido(t, self._sessao):
            return False
        anterior = self._transferencia
        if pedido is None:
            codigo, fase = msg.get("codigo"), msg.get("fase")
            if t["ativa"]:
                if (codigo, fase) not in (("TRANSFERENCIA_INICIADA", "iniciado"),
                        ("TRANSFERENCIA_PROGRESSO", "andamento"), ("ENVIO_LOCAL_CONCLUIDO", "andamento")):
                    return False
            else:
                esperada = {"ENVIO_CONFIRMADO": "concluido", "ENVIO_CANCELADO": "cancelado"}.get(t["estado"], "falhou")
                if codigo != t["estado"] or fase != esperada:
                    return False
            if type(msg.get("id")) is not int or msg["id"] != t["solicitacao_id"]:
                return False
            if not anterior or anterior["id"] != t["id"]:
                # O evento pode preceder a resposta de aceitação.
                pedido = self._pedido
                if not pedido or pedido["comando"] != "ENVIAR":
                    return False
        if pedido:
            campos = pedido["conteudo"]
            if campos["comando"] == "ENVIAR":
                if t["ensaio_id"] != campos["ensaio_id"] or t["solicitacao_id"] != campos["id"]:
                    return False
            elif t["id"] != campos.get("transferencia_id"):
                return False
        instante = msg.get("ms")
        if anterior and anterior["id"] == t["id"]:
            # millis() é uint32 e pode virar durante uma transferência.
            if (type(instante) is int and self._ms_transferencia is not None
                    and (instante-self._ms_transferencia) % (1 << 32) >= (1 << 31)):
                return False
            if (t["ensaio_id"] != anterior["ensaio_id"] or t["solicitacao_id"] != anterior["solicitacao_id"]
                    or not anterior["ativa"] or t["quadros_tx"] < anterior["quadros_tx"]
                    or t["blocos_ack"] < anterior["blocos_ack"]
                    or (anterior["envio_local_concluido"] and not t["envio_local_concluido"])):
                if pedido and t == anterior:
                    self._publicar("lora_retrato", sessao=self._sessao, transferencia=dict(anterior))
                return t == anterior
        self._ms_transferencia = instante if type(instante) is int else None
        self._transferencia = dict(t)
        self._publicar("lora_retrato", sessao=self._sessao, transferencia=dict(t))
        return True

    def _reconciliar_lora(self, status):
        radio = status.get("radio")
        if not isinstance(radio, dict) or self._pedido or self._catalogo or self._reconciliar:
            return
        ident = radio.get("transferencia_id")
        anterior = self._transferencia
        if ident and (not anterior or anterior["id"] != ident or anterior["ativa"]):
            self._acao_lora("CONSULTAR_ENVIO", self._sessao, validar_id(ident))

    def _fim_pedido_lora(self, aviso=None):
        consulta = self._pedido["comando"] == "CONSULTAR_ENVIO"
        self._pedido = None
        self._ultimo_status = None
        if aviso:
            self._publicar("lora_aviso", sessao=self._sessao, texto=aviso)
        # Uma consulta malformada não deve criar um ciclo contínuo STATUS/consulta.
        self._ultima_consulta = monotonic() if consulta else 0

    def _falha_catalogo(self, motivo):
        if self._catalogo is None:
            return
        self._catalogo = None
        self._pedido = None
        self._ultima_consulta = 0
        self._publicar("catalogo_falha", motivo=str(motivo))

    def _resposta_catalogo(self, msg):
        pedido = self._pedido
        comando = pedido["comando"]
        if msg.get("ok") is not True:
            self._falha_catalogo(f"{comando} rejeitado pelo ESP32")
            return
        if comando == "LISTAR_ENSAIOS":
            if msg.get("fase") != "aceito":
                self._falha_catalogo("LISTAR_ENSAIOS sem aceitação")
            else:
                pedido["expira"] = monotonic() + TIMEOUT_CATALOGO
            return
        if msg.get("fase") != "concluido":
            self._falha_catalogo(f"{comando} sem conclusão")
            return
        self._pedido = None
        try:
            if comando == "ESPACO":
                campos = ("total_bytes", "usado_bytes", "livre_bytes", "reserva_bytes")
                if (any(type(msg.get(k)) is not int or msg[k] < 0 for k in campos)
                        or msg.get("backend") != "LittleFS_interno"
                        or msg["usado_bytes"] > msg["total_bytes"]
                        or msg["livre_bytes"] != msg["total_bytes"] - msg["usado_bytes"]):
                    raise ErroCatalogo("Resposta ESPACO inválida")
                self._publicar("catalogo_espaco", espaco=msg)
                self._catalogo = None
            elif comando == "CONSULTAR_ENSAIO":
                detalhe = validar_detalhe(msg.get("ensaio"), self._catalogo["id"])
                self._publicar("catalogo_detalhes", detalhe=detalhe)
                if self._catalogo["acao"] == "recuperar":
                    recuperacao = Recuperacao(detalhe)
                    self._catalogo["recuperacao"] = recuperacao
                    self._enviar_catalogo_pedido("LER_AMOSTRAS", ensaio_id=recuperacao.id,
                                                  inicio=1, limite=4)
                else:
                    self._catalogo = None
                    self._publicar("catalogo_detalhes_fim")
            elif comando == "LER_AMOSTRAS":
                r = self._catalogo["recuperacao"]
                fim = r.incorporar(msg, limite=4)
                self._publicar("recuperacao_progresso", ensaio_id=r.id, recebidas=len(r.registros),
                               total=r.total, invalidas=r.invalidos)
                if fim:
                    self._publicar("recuperacao_concluida", recuperacao=r)
                    self._catalogo = None
                else:
                    self._enviar_catalogo_pedido("LER_AMOSTRAS", ensaio_id=r.id,
                                                  inicio=r.proximo, limite=4)
        except (ErroCatalogo, KeyError, TypeError, ValueError) as erro:
            self._falha_catalogo(erro)

    def _evento_catalogo(self, msg):
        if (self._catalogo is None or self._pedido is None
                or self._pedido["comando"] != "LISTAR_ENSAIOS"
                or type(msg.get("id")) is not int or msg["id"] != self._pedido["id"]):
            return False
        if msg.get("codigo") == "CATALOGO_ALTERADO" and msg.get("fase") == "falhou":
            self._reiniciar_paginacao_catalogo()
            return True
        if msg.get("codigo") != "LISTA_ENSAIOS" or msg.get("fase") != "concluido":
            self._falha_catalogo(f"Falha na listagem: {msg.get('codigo', '?')}: {msg.get('descricao', '')}")
            return True
        self._pedido = None
        try:
            paginas = self._catalogo["paginas"]
            mais = paginas.incorporar(msg)
            self._publicar("catalogo_progresso", quantidade=len(paginas.itens), paginas=paginas.paginas)
            if mais:
                self._enviar_catalogo_pedido("LISTAR_ENSAIOS", limite=4,
                                              apos=paginas.proximo, revisao=paginas.revisao)
            else:
                self._publicar("catalogo_lista", itens=list(paginas.itens), revisao=paginas.revisao)
                self._catalogo = None
        except (ErroCatalogo, KeyError, TypeError) as erro:
            if "CATALOGO_ALTERADO" in str(erro):
                self._reiniciar_paginacao_catalogo()
            else:
                self._falha_catalogo(erro)
        return True

    def _reiniciar_paginacao_catalogo(self):
        if self._catalogo is None or self._catalogo.get("reinicios", 0) >= 1:
            self._falha_catalogo("CATALOGO_ALTERADO: atualização instável; repita a consulta")
            return
        self._catalogo["reinicios"] += 1
        self._catalogo["paginas"] = CatalogoPaginado()
        self._pedido = None
        self._publicar("catalogo_progresso", quantidade=0, paginas=0)
        self._enviar_catalogo_pedido("LISTAR_ENSAIOS", limite=4)

    def _finalizar_operacao(self, resultado, descricao=""):
        """Operação só fica reconciliada quando um novo STATUS retornar."""
        pedido = self._pedido
        comando = pedido["comando"]
        self._pedido = None
        self._ultimo_status = None  # invalida retrato antes de nova consulta
        self._reconciliar = {"comando": comando, "resultado": resultado, "descricao": descricao}
        self._publicar("operacao_resultado", comando=comando, resultado=resultado,
                       descricao=descricao)
        self._enviar_status()

    def _reiniciar_identificacao(self, motivo):
        """Descarta pedidos em voo e relembra a sessão após reinício do ESP."""
        self._publicar("aviso", mensagem=motivo)
        self._fase = "identificando"
        if self._pedido is not None and self._pedido.get("comando") != "STATUS":
            self._publicar("operacao_interrompida", comando=self._pedido["comando"], motivo=motivo)
        self._pedido = None
        self._reconciliar = None
        if self._catalogo is not None:
            self._publicar("catalogo_falha", motivo="Sessão mudou; resultado parcial descartado")
            self._catalogo = None
        self._ultimo_status = None
        self._transferencia = None
        self._ms_transferencia = None
        self._sessao = None
        self._identidade = None
        if self._ensaio and self._ensaio.get("estado") != "encerrado":
            self._publicar("ensaio_incerto", motivo=motivo)
        self._ensaio = None
        self._buffer.clear()
        self._identificacao_iniciada = monotonic()
        self._enviar_identificar()
        self._publicar("conectando", porta=self._porta)

    def _tratar_linha(self, linha):
        # Logs de boot ROM/driver não são envelopes JSON da aplicação.
        if not linha.strip() or not linha.lstrip().startswith(b"{"):
            return
        try:
            msg = decodificar_linha(linha)
        except FalhaUSB as erro:
            self._publicar("aviso", mensagem=str(erro))
            return
        tipo = msg["tipo"]
        if self._fase == "identificando":
            if (tipo != "resposta" or msg.get("comando") != "IDENTIFICAR"
                    or type(msg.get("id")) is not int or msg["id"] != 0):
                return
            sessao, maior = msg.get("sessao"), msg.get("maior_id")
            if (msg.get("ok") is not True or not isinstance(sessao, str)
                    or not SESSAO_RE.fullmatch(sessao)
                    or type(maior) is not int or not 0 <= maior <= 4294967295
                    or not isinstance(msg.get("dispositivo"), str)):
                raise FalhaUSB("Resposta IDENTIFICAR incompleta ou inválida")
            self._sessao = sessao
            self._maior_id = maior
            self._identidade = msg
            self._publicar("identificado", identidade=msg, porta=self._porta)
            self._fase = "pronto"
            self._enviar_status(inicial=True)
            return

        if self._fase not in ("status_inicial", "pronto"):
            return
        # Amostra espontânea não possui sessão; associar estritamente ao ensaio confirmado.
        if tipo == "amostra":
            if (self._ensaio and self._ensaio.get("estado") == "ativo"
                    and msg.get("ensaio_id") == self._ensaio.get("ensaio_id")):
                self._publicar("amostra_usb", mensagem=msg)
            return
        # Uma resposta atrasada da transferência antiga não invalida o catálogo do novo boot.
        if msg.get("sessao") != self._sessao and ("transferencia" in msg or
                msg.get("comando") in ("ENVIAR", "CONSULTAR_ENVIO", "CANCELAR")):
            pedido = self._pedido or {}
            if not (tipo == "erro" and msg.get("codigo") == "SESSAO_INVALIDA"
                    and pedido.get("lora") and msg.get("id") == pedido["id"]
                    and msg.get("comando") == pedido["comando"]):
                return
        if tipo == "erro":
            codigo = str(msg.get("codigo", "ERRO_DESCONHECIDO"))
            descricao = str(msg.get("descricao", "Sem descrição"))
            if (self._pedido and self._pedido.get("lora") and msg.get("sessao") == self._sessao
                    and type(msg.get("id")) is int and msg["id"] == self._pedido["id"]
                    and msg.get("comando") == self._pedido["comando"] and codigo != "SESSAO_INVALIDA"):
                self._fim_pedido_lora(f"{codigo}: {descricao}")
                return
            self._publicar("erro_esp", codigo=codigo, descricao=descricao, mensagem=msg)
            if codigo == "SESSAO_INVALIDA" or (msg.get("sessao") not in (None, self._sessao)):
                self._reiniciar_identificacao("ESP32 informou sessão inválida/divergente; identificando novamente")
            elif self._pedido is not None and not self._pedido.get("lora") and msg.get("id") == self._pedido["id"]:
                if self._pedido.get("catalogo"):
                    if codigo == "CATALOGO_ALTERADO" and self._catalogo and self._catalogo["acao"] == "listar":
                        self._reiniciar_paginacao_catalogo()
                    else:
                        self._falha_catalogo(f"{codigo}: {descricao}")
                    return
                if self._pedido["inicial"]:
                    raise FalhaUSB(f"STATUS inicial rejeitado: {codigo}: {descricao}")
                if self._pedido["comando"] == "TARA" and codigo in ("HX711_TARA_TIMEOUT",):
                    # Firmware emite erro e depois evento terminal TARA_FALHOU.
                    return
                if self._pedido["comando"] == "STATUS":
                    self._pedido = None
                else:
                    if self._pedido["comando"] == "INICIAR":
                        self._ensaio = None
                    self._finalizar_operacao("rejeitado", f"{codigo}: {descricao}")
            return
        if msg.get("sessao") != self._sessao:
            self._reiniciar_identificacao("Sessão USB divergente; verificando reinício do ESP32")
            return
        if tipo == "evento":
            if "transferencia" in msg:
                self._receber_transferencia(msg)
                return
            if self._evento_catalogo(msg):
                return
            self._publicar("evento_esp", mensagem=msg)
            if self._ensaio and type(msg.get("id")) is int and msg["id"] == self._ensaio["id_inicio"]:
                resumo = msg.get("ensaio")
                if (msg.get("codigo") == "AQUISICAO_INICIADA" and msg.get("fase") == "iniciado"
                        and isinstance(resumo, dict) and isinstance(resumo.get("id"), str)
                        and resumo.get("solicitacao_id") == self._ensaio["id_inicio"]):
                    self._ensaio.update(ensaio_id=resumo["id"], estado="ativo")
                    self._publicar("ensaio_iniciado", ensaio=resumo, origem="evento")
                elif (msg.get("codigo") == "ENSAIO_ENCERRADO"
                        and msg.get("fase") in ("concluido", "falhou")
                        and isinstance(resumo, dict) and resumo.get("solicitacao_id") == self._ensaio["id_inicio"]
                        and (not self._ensaio.get("ensaio_id") or resumo.get("id") == self._ensaio["ensaio_id"])):
                    self._ensaio.update(ensaio_id=resumo.get("id"), estado="encerrado")
                    sucesso, detalhe = validar_encerramento(resumo)
                    self._publicar("ensaio_encerrado", ensaio=resumo, sucesso=sucesso,
                                   detalhe=detalhe, origem="evento")
                    self._ultima_consulta = 0  # conferir fechamento por STATUS

            if (self._pedido is not None and self._pedido["comando"] == "TARA"
                    and type(msg.get("id")) is int and msg["id"] == self._pedido["id"]
                    and msg.get("codigo") in ("TARA_CONCLUIDA", "TARA_FALHOU")
                    and msg.get("fase") in ("concluido", "falhou")):
                sucesso = msg["codigo"] == "TARA_CONCLUIDA" and msg["fase"] == "concluido"
                self._finalizar_operacao("concluido" if sucesso else "falhou", msg.get("descricao", ""))
            return
        if tipo != "resposta" or self._pedido is None:
            return
        if type(msg.get("id")) is not int or msg["id"] != self._pedido["id"]:
            return  # resposta atrasada/duplicada
        pedido = self._pedido
        comando = pedido["comando"]
        if msg.get("comando") != comando:
            return
        if pedido.get("lora"):
            fase = "aceito" if comando == "ENVIAR" else "concluido"
            if msg.get("ok") is not True or msg.get("fase") != fase:
                self._fim_pedido_lora("Resposta LoRa inconsistente. Consultando STATUS.")
            elif comando == "CANCELAR":
                self._fim_pedido_lora()
                if self._transferencia:
                    self._publicar("lora_retrato", sessao=self._sessao, transferencia=dict(self._transferencia))
            elif self._receber_transferencia(msg, pedido):
                self._pedido = None
            else:
                self._fim_pedido_lora("Identidade ou estado LoRa divergente. Consultando STATUS.")
            return
        if pedido.get("catalogo"):
            self._resposta_catalogo(msg)
            return
        if comando == "STATUS":
            if msg.get("ok") is not True or msg.get("fase") != "concluido":
                raise FalhaUSB("STATUS não foi concluído com sucesso")
            if not isinstance(msg.get("estado"), str) or not isinstance(msg.get("usb"), dict):
                raise FalhaUSB("STATUS sem campos essenciais esperados")
            self._pedido = None
            self._fase = "pronto"
            self._ultimo_status = msg
            self._ultima_consulta = monotonic()
            self._publicar("status", status=msg, identidade=self._identidade, porta=self._porta)
            self._sincronizar_ensaio(msg)
            if self._reconciliar is not None:
                self._publicar("operacao_reconciliada", **self._reconciliar, status=msg)
                self._reconciliar = None
            self._reconciliar_lora(msg)
            return
        if msg.get("ok") is not True:
            if comando == "INICIAR":
                self._ensaio = None
            self._finalizar_operacao("rejeitado", "Resposta não confirmou o comando")
            return
        fase = msg.get("fase")
        if comando == "INICIAR":
            if fase == "aceito":
                resumo = msg.get("ensaio")
                if not isinstance(resumo, dict) or not isinstance(resumo.get("id"), str) or resumo.get("solicitacao_id") != pedido["id"]:
                    self._pedido = None
                    self._publicar("ensaio_incerto", motivo="INICIAR aceito sem identificação consistente; consultar STATUS")
                else:
                    self._ensaio["ensaio_id"] = resumo["id"]
                    if self._ensaio["estado"] != "ativo":
                        self._ensaio["estado"] = "preparando"
                    self._pedido = None  # mantém ID original no contexto, libera FINALIZAR posterior
                    self._publicar("inicio_aceito", ensaio=resumo)
                self._ultima_consulta = 0
            else:
                self._ensaio = None
                self._finalizar_operacao("falhou", f"Fase inesperada para INICIAR: {fase}")
            return
        if comando == "TARA":
            if fase == "aceito":
                pedido["aceito"] = True
                pedido["expira"] = monotonic() + TIMEOUT_TARA_TERMINAL
                self._publicar("tara_aceita", id=pedido["id"])
            else:
                self._finalizar_operacao("falhou", f"Resposta inesperada para TARA: {fase}")
            return
        if fase != "concluido":
            self._finalizar_operacao("falhou", f"Fase inesperada para {comando}: {fase}")
            return
        if comando == "CONSULTAR_CALIBRACAO":
            if not isinstance(msg.get("calibracao"), dict) or not isinstance(msg.get("tara"), dict):
                self._finalizar_operacao("falhou", "CONSULTAR_CALIBRACAO sem dados de calibração/tara")
                return
            self._publicar("calibracao_consultada", calibracao=msg["calibracao"], tara=msg["tara"])
        self._finalizar_operacao("concluido")

    def _sincronizar_ensaio(self, status):
        retrato = dados_ensaio(status)
        if retrato is None:
            return
        estado, resumo = retrato
        if self._ensaio and self._ensaio.get("ensaio_id") not in (None, resumo["id"]):
            if self._ensaio["estado"] in ("ativo", "preparando", "solicitado"):
                self._publicar("ensaio_incerto", motivo="STATUS reportou outro ensaio; recuperação manual necessária")
            self._ensaio = None
        if self._ensaio is None and estado in ("ativo", "preparando"):
            self._ensaio = {"id_inicio": resumo.get("solicitacao_id"), "ensaio_id": resumo["id"], "estado": "desconhecido"}
        if self._ensaio is None:
            return
        if self._ensaio.get("id_inicio") != resumo.get("solicitacao_id"):
            return
        anterior = self._ensaio["estado"]
        if estado == "ativo" and anterior != "ativo":
            self._ensaio["estado"] = "ativo"
            self._publicar("ensaio_iniciado", ensaio=resumo, origem="STATUS")
        elif estado == "preparando" and anterior != "preparando":
            self._ensaio["estado"] = "preparando"
            self._publicar("ensaio_preparando", ensaio=resumo)
        elif estado == "encerrado" and anterior != "encerrado":
            self._ensaio["estado"] = "encerrado"
            sucesso, detalhe = validar_encerramento(resumo)
            self._publicar("ensaio_encerrado", ensaio=resumo, sucesso=sucesso, detalhe=detalhe, origem="STATUS")

    def _receber(self, bloco):
        agora = monotonic()
        for byte in bloco:
            self._ultimo_byte = agora
            if byte == 10:
                if not self._descartando:
                    self._tratar_linha(bytes(self._buffer).rstrip(b"\r"))
                self._buffer.clear()
                self._descartando = False
            elif not self._descartando:
                if len(self._buffer) >= MAX_RESPOSTA:
                    self._buffer.clear()
                    self._descartando = True
                    self._publicar("aviso", mensagem="Linha USB maior que o limite de resposta, descartada")
                else:
                    self._buffer.append(byte)

    def _verificar_prazos(self):
        agora = monotonic()
        if self._buffer and agora - self._ultimo_byte > 2.0:
            self._buffer.clear()
            self._descartando = False
            self._publicar("aviso", mensagem="Linha JSON incompleta descartada")
        if self._fase == "identificando":
            if agora - self._identificacao_iniciada > TIMEOUT_IDENTIFICACAO:
                raise FalhaUSB("Sem IDENTIFICAR válido (timeout). Verifique COM, cabo e reinicialização")
            if agora - self._identificacao_enviada >= INTERVALO_IDENTIFICACAO:
                self._enviar_identificar()  # ID 0 é especial e repetível
        elif self._pedido is not None and agora >= self._pedido["expira"]:
            pedido = self._pedido
            comando = pedido["comando"]
            tentativas = (TENTATIVAS_CATALOGO if pedido.get("catalogo") else
                         TENTATIVAS_TARA if comando == "TARA" else TENTATIVAS_STATUS)
            if pedido["tentativas"] >= tentativas:
                if pedido.get("lora"):
                    self._fim_pedido_lora(f"Timeout de {comando}. Verificando a última transferência.")
                    return
                if pedido.get("catalogo"):
                    self._falha_catalogo(f"Timeout de {comando}; resultado parcial descartado")
                    return
                if comando == "STATUS":
                    raise FalhaUSB("Sem resposta ao STATUS (timeout após retransmissões idênticas)")
                if comando == "INICIAR":
                    self._publicar("ensaio_incerto", motivo="Timeout de INICIAR; aguardando STATUS, sem presumir falha")
                self._finalizar_operacao("timeout", f"Sem confirmação de {comando}; estado incerto, consultando STATUS")
            else:
                # Retransmissão idêntica, preservando idempotência do firmware.
                self._enviar(pedido["conteudo"])
                pedido["tentativas"] += 1
                pedido["expira"] = monotonic() + (TIMEOUT_CATALOGO if pedido.get("catalogo") else
                    TIMEOUT_TARA_TERMINAL if comando == "TARA" else TIMEOUT_STATUS if comando == "STATUS" else TIMEOUT_OPERACAO)
        elif (self._fase == "pronto" and self._pedido is None
              and agora - self._ultima_consulta >= INTERVALO_MONITORAMENTO):
            self._enviar_status()

    def _executar(self):
        while not self._parar.is_set():
            try:
                try:
                    acao, argumento = self._acoes.get_nowait()
                except queue.Empty:
                    acao, argumento = None, None
                if acao == "sair":
                    break
                if acao == "desconectar":
                    self._fechar()
                elif acao == "conectar":
                    self._fechar()
                    self._abrir(argumento)
                elif acao == "lora":
                    self._acao_lora(*argumento)
                elif acao == "status" and self._fase == "pronto":
                    self._enviar_status()
                elif acao == "configurar_calibracao":
                    self._enviar_operacao("CONFIGURAR_CALIBRACAO", coeficiente=argumento)
                elif acao == "consultar_calibracao":
                    self._enviar_operacao("CONSULTAR_CALIBRACAO")
                elif acao == "tara":
                    self._enviar_operacao("TARA")
                elif acao == "iniciar_ensaio":
                    self._enviar_operacao("INICIAR", **argumento)
                elif acao == "finalizar_ensaio":
                    self._enviar_operacao("FINALIZAR")
                elif acao in ("catalogo_espaco", "catalogo_listar", "catalogo_detalhes", "catalogo_recuperar"):
                    self._iniciar_catalogo(acao.removeprefix("catalogo_"), argumento)
                if self._serial is not None:
                    # Uma leitura curta, mesmo em USB com fluxo fragmentado.
                    tamanho = min(256, max(1, int(self._serial.in_waiting)))
                    dados = self._serial.read(tamanho)
                    if dados:
                        self._receber(dados)
                    self._verificar_prazos()
                else:
                    self._parar.wait(0.04)
            except Exception as erro:
                self._fechar(str(erro))
        self._fechar()
