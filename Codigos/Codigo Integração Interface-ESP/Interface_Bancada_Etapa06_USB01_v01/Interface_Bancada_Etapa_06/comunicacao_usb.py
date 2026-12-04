"""USB 01: transporte JSON v2 do ESP32, sem dependência do Tkinter.

Somente o worker acessa a porta serial. A interface apenas envia intenções e
consome notificações da fila `eventos`; jamais executa I/O serial na thread GUI.
Nesta etapa, os únicos comandos emitidos são IDENTIFICAR e STATUS.
"""

import json
import queue
import re
import threading
from time import monotonic


BAUD = 115200
MAX_REQUISICAO = 512
MAX_RESPOSTA = 3072  # margem para saída JSON do firmware (até 1535 bytes)
TIMEOUT_IDENTIFICACAO = 9.0
INTERVALO_IDENTIFICACAO = 1.5
TIMEOUT_STATUS = 2.5
TENTATIVAS_STATUS = 3  # mesmo ID e payload nas retransmissões
INTERVALO_MONITORAMENTO = 7.0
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
        self._sessao = None
        self._identidade = None
        self._maior_id = 0
        self._identificacao_iniciada = 0.0
        self._identificacao_enviada = 0.0
        self._pedido = None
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
        self._sessao = None
        self._identidade = None
        self._maior_id = 0
        self._pedido = None
        self._identificacao_iniciada = monotonic()
        self._identificacao_enviada = 0.0
        self._publicar("conectando", porta=porta)
        self._enviar_identificar()

    def _fechar(self, motivo=None):
        serial_atual, self._serial = self._serial, None
        porta = self._porta
        self._porta = None
        self._fase = "fechado"
        self._sessao = None
        self._identidade = None
        self._pedido = None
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
                        "expira": monotonic() + TIMEOUT_STATUS, "inicial": inicial}
        self._enviar(pedido)
        if inicial:
            self._fase = "status_inicial"
        self._publicar("consultando", inicial=inicial)

    def _reiniciar_identificacao(self, motivo):
        """Descarta pedidos em voo e relembra a sessão após reinício do ESP."""
        self._publicar("aviso", mensagem=motivo)
        self._fase = "identificando"
        self._pedido = None
        self._sessao = None
        self._identidade = None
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
        # Amostras espontâneas do contrato v2 NÃO possuem campo sessao.
        # USB 01 ignora-as, sem induzir identificação falsa por sessão ausente.
        if tipo == "amostra":
            return
        if tipo == "erro":
            codigo = str(msg.get("codigo", "ERRO_DESCONHECIDO"))
            descricao = str(msg.get("descricao", "Sem descrição"))
            # Registrar até erros emergenciais sem sessão (memória insuficiente).
            self._publicar("erro_esp", codigo=codigo, descricao=descricao, mensagem=msg)
            if codigo == "SESSAO_INVALIDA" or msg.get("sessao") != self._sessao:
                self._reiniciar_identificacao("ESP32 informou sessão inválida/divergente; identificando novamente")
            elif self._pedido is not None and msg.get("id") == self._pedido["id"]:
                if self._pedido["inicial"]:
                    raise FalhaUSB(f"STATUS inicial rejeitado: {codigo}: {descricao}")
                self._pedido = None
            return
        if msg.get("sessao") != self._sessao:
            # A identificação especial, sem efeitos, confirma a sessão atual.
            self._reiniciar_identificacao("Sessão USB divergente; verificando reinício do ESP32")
            return
        if tipo == "evento":
            self._publicar("evento_esp", mensagem=msg)
            return
        if tipo != "resposta" or msg.get("comando") != "STATUS" or self._pedido is None:
            return
        if type(msg.get("id")) is not int or msg["id"] != self._pedido["id"]:
            return  # atraso/duplicata de consulta anterior
        if msg.get("ok") is not True or msg.get("fase") != "concluido":
            raise FalhaUSB("STATUS não foi concluído com sucesso")
        if not isinstance(msg.get("estado"), str) or not isinstance(msg.get("usb"), dict):
            raise FalhaUSB("STATUS sem campos essenciais esperados")
        self._pedido = None
        self._fase = "pronto"
        self._ultima_consulta = monotonic()
        self._publicar("status", status=msg, identidade=self._identidade, porta=self._porta)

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
            if self._pedido["tentativas"] >= TENTATIVAS_STATUS:
                raise FalhaUSB("Sem resposta ao STATUS (timeout após retransmissões idênticas)")
            self._enviar(self._pedido["conteudo"])
            self._pedido["tentativas"] += 1
            self._pedido["expira"] = monotonic() + TIMEOUT_STATUS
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
                elif acao == "status" and self._fase == "pronto":
                    self._enviar_status()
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
