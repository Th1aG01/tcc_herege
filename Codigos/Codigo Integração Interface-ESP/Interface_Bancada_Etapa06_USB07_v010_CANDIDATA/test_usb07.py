"""Serial emulada; replay adicional dos eventos de validação nativa publicados na R1."""
import json
import unittest
from copy import deepcopy
from pathlib import Path

from comunicacao_usb import ComunicacaoUSB
from envio_lora import retrato_valido
from test_usb04 import PortaCatalogo

FIXTURE = Path(__file__).parent / "fixtures_usb07" / "envio_r1.jsonl"
TRILHA = [json.loads(linha) for linha in FIXTURE.read_bytes().splitlines()]


class PortaLoRa(PortaCatalogo):
    def __init__(self):
        super().__init__(n=3)
        self.transferencia = None
        self.erro_radio = False
        self.omitir = False
        self.envios = {}

    def _emitir(self, msg):
        if msg.get("comando") == "STATUS" and "radio" in msg:
            t = self.transferencia or {}
            msg["radio"].update(pronto=True, tx=False, envio_gravado=t.get("ativa", False),
                                transferencia_id=t.get("id", ""), estado_transferencia=t.get("estado", "NENHUMA"))
        super()._emitir(msg)

    def write(self, dados):
        p = json.loads(dados)
        cmd = p["comando"]
        if cmd not in ("ENVIAR", "CANCELAR", "CONSULTAR_ENVIO"):
            return super().write(dados)
        self.tx.append(p)
        self.maior_id = max(self.maior_id, p["id"])
        if cmd == "ENVIAR":
            if self.erro_radio:
                self._emitir(self._mensagem("erro", p, codigo="RADIO_OCUPADO", descricao="Rádio ocupado"))
                return len(dados)
            if p["id"] not in self.envios:
                self.transferencia = dict(TRILHA[0]["transferencia"], ensaio_id=p["ensaio_id"],
                        id=f"{self.session}-T{len(self.envios)+1}", solicitacao_id=p["id"])
                self.envios[p["id"]] = dict(self.transferencia)
            if not self.omitir:
                self._emitir(self._mensagem("resposta", p, ok=True, fase="aceito", transferencia=self.envios[p["id"]]))
        elif cmd == "CANCELAR":
            self.terminar("ENVIO_CANCELADO", "cancelado")
            self._emitir(self._mensagem("resposta", p, ok=True, fase="concluido"))
        else:
            self._emitir(self._mensagem("resposta", p, ok=True, fase="concluido", transferencia=self.transferencia))
        return len(dados)

    def terminar(self, codigo, fase):
        self.transferencia.update(estado=codigo, ativa=False, recebimento_confirmado=codigo=="ENVIO_CONFIRMADO")
        self.notificar(codigo, fase)

    def notificar(self, codigo, fase, **campos):
        self._emitir(dict({"protocolo": 2, "tipo":"evento", "sessao":self.session,
                    "id":self.transferencia["solicitacao_id"], "codigo":codigo, "fase":fase,
                    "transferencia":dict(self.transferencia)}, **campos))


class TesteContrato(unittest.TestCase):
    def setUp(self):
        self.worker = ComunicacaoUSB()
        self.worker.encerrar()
        self.assertTrue(self.worker.aguardar_termino())
        m = TRILHA[0]
        self.worker._sessao = m["sessao"]
        self.worker._fase = "pronto"
        self.worker._pedido = dict(id=m["id"], comando="ENVIAR", lora=True,
                        conteudo=dict(comando="ENVIAR", id=m["id"], ensaio_id=m["transferencia"]["ensaio_id"]))

    def linha(self, m):
        self.worker._tratar_linha(json.dumps(m).encode())

    def test_replay_r1_local_e_final(self):
        for m in TRILHA:
            self.linha(m)
            self.assertEqual(self.worker._transferencia, m["transferencia"])
        self.assertTrue(TRILHA[-2]["transferencia"]["envio_local_concluido"])
        self.assertFalse(TRILHA[-2]["transferencia"]["recebimento_confirmado"])
        self.assertTrue(self.worker._transferencia["recebimento_confirmado"])

    def test_identidade_e_terminal_irreversivel(self):
        self.linha(TRILHA[0])
        for m in (dict(TRILHA[-1], id=82), dict(TRILHA[-1], sessao="FFFFFFFFFFFFFFFF"),
                  dict(TRILHA[-1], codigo="ENVIO_LOCAL_CONCLUIDO"),
                  dict(TRILHA[-1], transferencia=dict(TRILHA[-1]["transferencia"], ensaio_id="OUTRO")),
                  dict(TRILHA[-1], transferencia=dict(TRILHA[-1]["transferencia"], id=self.worker._sessao+"-T8"))):
            self.linha(m)
            self.assertTrue(self.worker._transferencia["ativa"])
        self.linha(TRILHA[-1])
        self.linha(TRILHA[1])
        self.assertTrue(self.worker._transferencia["recebimento_confirmado"])

    def test_resposta_atrasada_ou_id_bool(self):
        for ident in [True, 99]:
            self.linha(dict(TRILHA[0], id=ident))
        self.assertIsNone(self.worker._transferencia)

    def test_confirmacao_inconsistente(self):
        for invalido in ({"recebimento_confirmado":False},{"envio_local_concluido":False},
                         {"blocos_ack":1},{"solicitacao_id":True},{"ativa":True}):
            self.assertFalse(retrato_valido(dict(TRILHA[-1]["transferencia"], **invalido), self.worker._sessao))

    def test_timeout_reenvia_mesmo_pedido_depois_reconcilia(self):
        porta = PortaLoRa()
        porta.omitir = True
        w = self.worker
        w._sessao, w._serial, w._pedido = porta.session, porta, None
        w._ultimo_status = dict(estado="OCIOSO", radio=dict(pronto=True, envio_gravado=False, tx=False))
        w._acao_lora("ENVIAR", w._sessao, "ENS-01")
        for _ in range(3):
            w._pedido["expira"] = 0
            w._verificar_prazos()
        self.assertEqual(len(porta.envios), 1)
        self.assertIsNone(w._pedido)
        self.assertEqual(porta.tx, [porta.tx[0]] * 3)
        w._verificar_prazos()
        self.assertEqual(porta.tx[-1]["comando"], "STATUS")

    def test_reconexao_reconsulta_terminal_sem_reenviar(self):
        w = self.worker
        w._serial = PortaLoRa()
        w._pedido = None
        t = TRILHA[-1]["transferencia"]
        w._reconciliar_lora({"radio":{"transferencia_id":t["id"]}})
        pedido = deepcopy(w._serial.tx[-1])
        self.assertEqual(pedido["comando"], "CONSULTAR_ENVIO")
        self.assertEqual(pedido["transferencia_id"], t["id"])
        self.linha(dict(pedido, tipo="resposta", ok=True, fase="concluido", transferencia=t))
        self.assertEqual(w._transferencia, t)

    def test_erro_e_cancelamento_de_boot_anterior_preservam_sessao(self):
        self.linha(TRILHA[0])
        for tipo,comando in (("erro","ENVIAR"),("resposta","CANCELAR")):
            self.linha(dict(protocolo=2,tipo=tipo,comando=comando,sessao="FFFFFFFFFFFFFFFF",
                            id=3,codigo="RADIO_OCUPADO",fase="concluido"))
        self.assertEqual(self.worker._fase,"pronto")
        self.assertEqual(self.worker._transferencia,TRILHA[0]["transferencia"])
