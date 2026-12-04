"""Regressões sem ESP físico: python -m unittest -v test_usb01.py"""

import json
import threading
import time
import unittest
from queue import Empty

from comunicacao_usb import ComunicacaoUSB, FalhaUSB, decodificar_linha

SESSAO_A = "0123456789ABCDEF"
SESSAO_B = "ABCDEF0123456789"


class PortaSimulada:
    """Emula framing USB com comportamento configurável, sem hardware real."""

    def __init__(self, *, session=SESSAO_A, maior_id=12, inicial=True,
                 parcial=False, sem_identificar=False, sem_status=False,
                 erro_status=False, desconectar_apos_status=False):
        self.session = session
        self.maior_id = maior_id
        self.inicial = inicial
        self.parcial = parcial
        self.sem_identificar = sem_identificar
        self.sem_status = sem_status
        self.erro_status = erro_status
        self.desconectar_apos_status = desconectar_apos_status
        self.tx = []
        self.rx = bytearray()
        self._lock = threading.Lock()
        self.fechada = False
        self.status_n = 0
        if self.inicial:
            self.injetar(b"rst:0x1, boot:0x13\r\n")

    @property
    def in_waiting(self):
        with self._lock:
            if self.fechada:
                raise OSError("Porta removida")
            return len(self.rx)

    def injetar(self, conteudo):
        with self._lock:
            self.rx.extend(conteudo)

    def _emitir(self, registro):
        self.injetar((json.dumps(registro, separators=(",", ":")) + "\r\n").encode())

    def write(self, dados):
        if self.fechada:
            raise OSError("Porta removida")
        pedido = json.loads(dados)
        self.tx.append(pedido)
        if pedido["comando"] == "IDENTIFICAR" and not self.sem_identificar:
            self._emitir({
                "protocolo": 2, "tipo": "resposta", "sessao": self.session,
                "id": 0, "comando": "IDENTIFICAR", "ok": True,
                "fase": "concluido", "dispositivo": "ESP32-FAKE0000001",
                "firmware": "0.17.1", "maior_id": self.maior_id,
                "formato_amostra": 2,
            })
        elif pedido["comando"] == "STATUS" and not self.sem_status:
            self.status_n += 1
            if self.erro_status or pedido.get("sessao") != self.session:
                self._emitir({
                    "protocolo": 2, "tipo": "erro", "sessao": self.session,
                    "id": pedido["id"], "comando": "STATUS", "ok": False,
                    "codigo": "SESSAO_INVALIDA", "descricao": "Sessão inválida",
                })
                self.erro_status = False
            else:
                self.maior_id = max(self.maior_id, pedido["id"])
                self._emitir({
                    "protocolo": 2, "tipo": "resposta", "sessao": self.session,
                    "id": pedido["id"], "comando": "STATUS", "ok": True,
                    "fase": "concluido", "estado": "OCIOSO", "usb": {"maior_id": self.maior_id},
                    "sensor": {"respondendo": True}, "tara": {"pronta": False},
                    "calibracao": {"pronta_para_uso": False},
                })
        return len(dados)

    def read(self, tamanho):
        if self.fechada:
            raise OSError("Porta removida")
        with self._lock:
            n = min(len(self.rx), tamanho)
            if self.parcial:
                n = min(n, 7)
            resultado = bytes(self.rx[:n])
            del self.rx[:n]
        if not resultado:
            time.sleep(0.008)
        return resultado

    def close(self):
        self.fechada = True


class ServicoTest(unittest.TestCase):
    def esperar(self, svc, tipo, timeout=2):
        limite = time.monotonic() + timeout
        while time.monotonic() < limite:
            try:
                evento = svc.eventos.get(timeout=0.05)
            except Empty:
                continue
            if evento["tipo"] == tipo:
                return evento
        self.fail(f"Evento {tipo!r} não recebido")

    def test_framing_json_e_validacao(self):
        linha = b'{"protocolo":2,"tipo":"resposta","id":0}'
        self.assertEqual(decodificar_linha(linha)["id"], 0)
        for invalido in (
            b'{"protocolo":2,"tipo":"resposta","id":1,"id":2}',
            b'{"protocolo":2,"tipo":"resposta","n":NaN}',
            b'{"protocolo":1,"tipo":"resposta"}',
            b'{"protocolo":2,"tipo":"outro"}',
            b'\xff\xfe',
            b'[1,2,3]',
        ):
            with self.subTest(invalido=invalido), self.assertRaises(FalhaUSB):
                decodificar_linha(invalido)

    def test_identificar_e_status_id_crescente_e_fragmentado(self):
        falsa = PortaSimulada(parcial=True, maior_id=190)
        svc = ComunicacaoUSB(serial_factory=lambda **kw: falsa)
        try:
            svc.conectar("COM8")
            evt = self.esperar(svc, "status")
            self.assertEqual(evt["status"]["estado"], "OCIOSO")
            self.assertEqual(evt["identidade"]["sessao"], SESSAO_A)
            self.assertEqual(falsa.tx[0], {"protocolo": 2, "tipo": "comando", "id": 0, "comando": "IDENTIFICAR"})
            self.assertEqual(falsa.tx[1]["id"], 191)
            self.assertEqual(falsa.tx[1]["sessao"], SESSAO_A)
            svc.consultar_status()
            self.esperar(svc, "status")
            self.assertEqual(falsa.tx[2]["id"], 192)
            self.assertEqual({p["comando"] for p in falsa.tx}, {"IDENTIFICAR", "STATUS"})
        finally:
            svc.encerrar()
            self.assertTrue(svc.aguardar_termino())
            self.assertTrue(falsa.fechada)

    def test_reconectar_mesma_sessao_consulta_maior_id(self):
        portas = [PortaSimulada(maior_id=40), PortaSimulada(maior_id=400)]
        iterator = iter(portas)
        svc = ComunicacaoUSB(serial_factory=lambda **kw: next(iterator))
        try:
            svc.conectar("COM4")
            self.esperar(svc, "status")
            svc.conectar("COM4")
            self.esperar(svc, "status")
            self.assertTrue(portas[0].fechada)
            self.assertEqual(portas[0].tx[1]["id"], 41)
            self.assertEqual(portas[1].tx[1]["id"], 401)
        finally:
            svc.encerrar()
            svc.aguardar_termino()

    def test_reboot_sessao_nova_identifica_antes_de_status(self):
        falsa = PortaSimulada(maior_id=99)
        svc = ComunicacaoUSB(serial_factory=lambda **kw: falsa)
        try:
            svc.conectar("COM2")
            self.esperar(svc, "status")
            falsa.session = SESSAO_B
            falsa.maior_id = 0
            svc.consultar_status()
            aviso = self.esperar(svc, "aviso")
            self.assertIn("sessão inválida/divergente", aviso["mensagem"])
            status = self.esperar(svc, "status")
            self.assertEqual(status["identidade"]["sessao"], SESSAO_B)
            self.assertEqual(falsa.tx[-1]["sessao"], SESSAO_B)
            self.assertEqual(falsa.tx[-1]["id"], 1)
        finally:
            svc.encerrar()
            svc.aguardar_termino()

    def test_nao_abriu_porta_restabelece_estado(self):
        def falha(**kwargs):
            raise OSError("Acesso negado a COM4")
        svc = ComunicacaoUSB(serial_factory=falha)
        try:
            svc.conectar("COM4")
            self.assertIn("Acesso negado", self.esperar(svc, "falha")["mensagem"])
            evt = self.esperar(svc, "desconectado")
            self.assertTrue(evt["falha"])
        finally:
            svc.encerrar()
            svc.aguardar_termino()

    def test_reconhecimento_de_desconexao_fisica(self):
        falsa = PortaSimulada()
        svc = ComunicacaoUSB(serial_factory=lambda **kw: falsa)
        try:
            svc.conectar("COM7")
            self.esperar(svc, "status")
            falsa.fechada = True
            evt = self.esperar(svc, "falha")
            self.assertIn("removida", evt["mensagem"])
            self.assertTrue(self.esperar(svc, "desconectado")["falha"])
        finally:
            svc.encerrar()
            svc.aguardar_termino()

    def test_timeout_identificacao(self):
        import comunicacao_usb as modulo
        antigo = modulo.TIMEOUT_IDENTIFICACAO
        antigo_intervalo = modulo.INTERVALO_IDENTIFICACAO
        modulo.TIMEOUT_IDENTIFICACAO = 0.23
        modulo.INTERVALO_IDENTIFICACAO = 0.09
        falsa = PortaSimulada(sem_identificar=True)
        svc = ComunicacaoUSB(serial_factory=lambda **kw: falsa)
        try:
            svc.conectar("COM5")
            evt = self.esperar(svc, "falha")
            self.assertIn("IDENTIFICAR", evt["mensagem"])
            self.assertGreaterEqual(len(falsa.tx), 2)
            self.esperar(svc, "desconectado")
        finally:
            svc.encerrar()
            svc.aguardar_termino()
            modulo.TIMEOUT_IDENTIFICACAO = antigo
            modulo.INTERVALO_IDENTIFICACAO = antigo_intervalo

    def test_timeout_status_reenvio_mesmo_envelope(self):
        import comunicacao_usb as modulo
        antigo = modulo.TIMEOUT_STATUS
        modulo.TIMEOUT_STATUS = 0.11
        falsa = PortaSimulada(sem_status=True)
        svc = ComunicacaoUSB(serial_factory=lambda **kw: falsa)
        try:
            svc.conectar("COM9")
            evt = self.esperar(svc, "falha")
            self.assertIn("STATUS", evt["mensagem"])
            pedidos = [item for item in falsa.tx if item["comando"] == "STATUS"]
            self.assertEqual(len(pedidos), modulo.TENTATIVAS_STATUS)
            self.assertEqual(pedidos, [pedidos[0]] * len(pedidos))
        finally:
            svc.encerrar()
            svc.aguardar_termino()
            modulo.TIMEOUT_STATUS = antigo

    def test_amostra_ao_vivo_sem_sessao_nao_reidentifica(self):
        falsa = PortaSimulada()
        svc = ComunicacaoUSB(serial_factory=lambda **kw: falsa)
        try:
            svc.conectar("COM11")
            self.esperar(svc, "status")
            falsa._emitir({"protocolo": 2, "tipo": "amostra", "ensaio_id": "E-1",
                          "indice": 1, "tempo_ms": 0, "empuxo_kgf": 0})
            svc.consultar_status()
            self.esperar(svc, "status")
            self.assertEqual([x["comando"] for x in falsa.tx].count("IDENTIFICAR"), 1)
        finally:
            svc.encerrar()
            svc.aguardar_termino()

    def test_linha_malformada_entre_respostas_preserva_conexao(self):
        falsa = PortaSimulada()
        svc = ComunicacaoUSB(serial_factory=lambda **kw: falsa)
        try:
            svc.conectar("COM12")
            self.esperar(svc, "status")
            falsa.injetar(b'{"protocolo":2,"tipo":"resposta",oops}\n')
            aviso = self.esperar(svc, "aviso")
            self.assertIn("JSON", aviso["mensagem"])
            svc.consultar_status()
            self.esperar(svc, "status")
            self.assertFalse(falsa.fechada)
        finally:
            svc.encerrar()
            svc.aguardar_termino()

    def test_erro_sessao_invalida_rediscovery(self):
        falsa = PortaSimulada(erro_status=True)
        svc = ComunicacaoUSB(serial_factory=lambda **kw: falsa)
        try:
            svc.conectar("COM3")
            erro = self.esperar(svc, "erro_esp")
            self.assertEqual(erro["codigo"], "SESSAO_INVALIDA")
            self.esperar(svc, "status")
            self.assertEqual([x["comando"] for x in falsa.tx].count("IDENTIFICAR"), 2)
            self.assertTrue(all(x["comando"] in ("STATUS", "IDENTIFICAR") for x in falsa.tx))
        finally:
            svc.encerrar()
            svc.aguardar_termino()


if __name__ == "__main__":
    unittest.main()
