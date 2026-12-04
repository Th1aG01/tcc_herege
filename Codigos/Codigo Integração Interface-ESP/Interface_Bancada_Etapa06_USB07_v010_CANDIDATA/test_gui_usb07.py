"""Ações da janela real com Tk e UART simulada; nenhum dispositivo é aberto."""
import tempfile
import time
import unittest
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch
import main
from comunicacao_usb import ComunicacaoUSB
from test_usb07 import PortaLoRa


class TesteJanelaLoRa(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.porta = PortaLoRa()
        self.worker = ComunicacaoUSB(serial_factory=lambda **kw: self.porta)
        self.addCleanup(lambda: (self.worker.encerrar(), self.worker.aguardar_termino()))
        with patch.object(main, "ComunicacaoUSB", return_value=self.worker), patch.object(
                main, "listar_portas", return_value=[("COM5", "Simulada")]):
            self.app = main.BancadaApp(caminho_perfis=Path(tmp.name)/"perfis.json",
                                       caminho_log=Path(tmp.name)/"log.jsonl")
        self.addCleanup(self.app._encerrar)
        self.r = self.app.aba_memoria_real
        self.app.abrir_memoria()

    def aguardar(self, teste):
        fim = time.monotonic()+4
        while time.monotonic()<fim:
            self.app.update()
            if teste():
                return
            time.sleep(.01)
        self.fail(self.r.texto_lora.get())

    def listar(self):
        self.app._conectar_usb()
        self.aguardar(lambda: self.app.usb_pronto)
        self.r.listar()
        self.aguardar(lambda: bool(self.r.itens))

    def selecionar(self, ident="ENS-01"):
        self.r.tabela.selection_set(ident)
        self.app.update()

    def clicar(self, aceitar=True):
        with patch("memoria_usb.messagebox.askyesno", return_value=aceitar):
            self.r.botao_transmitir.invoke()

    def iniciar(self):
        self.listar()
        self.selecionar()
        self.clicar()
        self.aguardar(lambda: bool(self.r.transferencia))

    def test_selecao_origem_conexao_e_recusa(self):
        self.assertTrue(self.r.botao_transmitir.instate(["disabled"]))
        self.assertIn(str(self.r.pagina_catalogo), str(self.r.botao_transmitir))
        self.assertIn("demonstração", self.app.botao_lora.cget("text"))
        self.listar()
        self.assertTrue(self.r.botao_transmitir.instate(["disabled"]))
        self.selecionar()
        for campo, valor in (("condicao","incompleto"), ("condicao","legado"), ("formato",2), ("em_uso",True)):
            with patch.dict(self.r.itens["ENS-01"], {campo:valor}):
                self.r._atualizar_botoes()
                self.assertTrue(self.r.botao_transmitir.instate(["disabled"]))
        self.r._atualizar_botoes()
        self.assertFalse(self.r.botao_transmitir.instate(["disabled"]))
        self.clicar(False)
        self.assertFalse(self.porta.envios)

    def test_troca_durante_confirmacao(self):
        self.listar()
        self.selecionar()
        with patch("memoria_usb.messagebox.askyesno", side_effect=lambda *a, **kw: (self.selecionar("ENS-02") or True)):
            self.r.transmitir_lora()
        self.assertFalse(self.porta.envios)

    def test_cancelamento_preserva_catalogo_e_outra_selecao(self):
        self.iniciar()
        itens = deepcopy(self.r.itens)
        self.selecionar("ENS-02")
        self.assertTrue(self.r.botao_transmitir.instate(["disabled"]))
        self.r.botao_consultar_lora.invoke()
        self.aguardar(lambda: not self.r.pedido_lora)
        with patch("memoria_usb.messagebox.askyesno", return_value=True):
            self.r.botao_cancelar_lora.invoke()
        self.aguardar(lambda: self.r.transferencia["estado"] == "ENVIO_CANCELADO")
        self.assertEqual(self.r._selecionado(),"ENS-02")
        self.assertIn("ENS-01",self.r.texto_lora.get())
        self.assertEqual(self.r.itens,itens)
        p = next(x for x in self.porta.tx if x["comando"]=="CANCELAR")
        self.assertEqual(p["transferencia_id"], self.r.transferencia["id"])
        self.assertFalse(any(x["comando"].startswith("EXCLUIR") for x in self.porta.tx))

    def test_radio_ocupado(self):
        self.porta.erro_radio = True
        self.listar()
        self.selecionar()
        self.clicar()
        self.aguardar(lambda:"RADIO_OCUPADO" in self.r.texto_lora.get())
        self.assertIsNone(self.r.transferencia)

    def test_ausencia_confirmacao_e_evento_atrasado(self):
        self.iniciar()
        t = self.porta.transferencia
        t.update(estado="AGUARDANDO_CONFIRMACAO_FINAL", envio_local_concluido=True,
                 blocos_ack=t["blocos_total"], amostras_em_blocos_ack=t["amostras_total"],quadros_tx=7)
        self.porta.notificar("ENVIO_LOCAL_CONCLUIDO","andamento")
        self.aguardar(lambda:"Envio local concluído" in self.r.texto_lora.get())
        self.assertFalse(self.r.transferencia["recebimento_confirmado"])
        self.porta.terminar("ENVIO_SEM_CONFIRMACAO","falhou")
        self.aguardar(lambda:self.r.transferencia["estado"]=="ENVIO_SEM_CONFIRMACAO")
        self.r.evento_lora(dict(tipo="lora_aviso",sessao="FFFFFFFFFFFFFFFF",texto="teste antigo"))
        self.assertNotIn("teste antigo",self.r.texto_lora.get())
        self.r.botao_consultar_lora.invoke()
        self.aguardar(lambda:not self.r.pedido_lora)
        self.assertFalse(self.r.transferencia["recebimento_confirmado"])

    def test_timeout_na_gui_reconcilia_sem_novo_envio(self):
        self.porta.omitir = True
        self.listar()
        self.selecionar()
        with patch("comunicacao_usb.TIMEOUT_OPERACAO", .05):
            self.clicar()
            self.aguardar(lambda: self.r.transferencia is not None)
        pedidos = [p for p in self.porta.tx if p["comando"]=="ENVIAR"]
        self.assertEqual(pedidos, [pedidos[0]]*3)
        self.assertTrue(self.r.transferencia["ativa"])
        self.assertFalse(self.r.transferencia["recebimento_confirmado"])
        self.assertTrue(self.r.botao_transmitir.instate(["disabled"]))

    def test_reconectar_mesmo_boot_e_novo_boot(self):
        self.iniciar()
        ident = self.r.transferencia["id"]
        self.app._desconectar_usb()
        self.aguardar(lambda:not self.app.usb_pronto)
        self.assertIsNone(self.r.transferencia)
        self.porta.fechada = False
        self.porta.transferencia.update(estado="ENVIO_SEM_CONFIRMACAO",ativa=False)
        self.app._conectar_usb()
        self.aguardar(lambda:self.r.transferencia is not None)
        self.assertEqual(self.r.transferencia["id"],ident)
        self.assertFalse(self.r.transferencia["ativa"])
        self.app._desconectar_usb()
        self.aguardar(lambda:not self.app.usb_pronto)
        self.porta.fechada = False
        self.porta.session = "AF0123456789ABCD"
        self.porta.transferencia = None
        self.app._conectar_usb()
        self.aguardar(lambda:self.app.usb_pronto)
        self.assertIsNone(self.r.transferencia)
        self.assertEqual(len(self.porta.envios),1)
