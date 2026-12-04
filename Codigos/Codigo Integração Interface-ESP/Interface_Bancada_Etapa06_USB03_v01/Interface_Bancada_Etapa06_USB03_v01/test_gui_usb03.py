"""Teste Tkinter USB 03: apenas mock de porta UART; não acessa ignição."""
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

import main
from comunicacao_usb import ComunicacaoUSB
from test_usb03 import PortaEnsaio


class TestesGuiUSB03(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.falsa = PortaEnsaio()
        self.worker = ComunicacaoUSB(serial_factory=lambda **kw: self.falsa)
        self.addCleanup(lambda: (self.worker.encerrar(), self.worker.aguardar_termino()))
        for target, repl in (("ComunicacaoUSB", lambda: self.worker),
                             ("listar_portas", lambda: [("COM77", "Simulada")])):
            p = patch.object(main, target, repl)
            p.start()
            self.addCleanup(p.stop)
        p = patch.object(main.messagebox, "askyesno", return_value=True)
        p.start()
        self.addCleanup(p.stop)
        self.app = main.BancadaApp(caminho_perfis=Path(temp.name)/"perfis.json",
                                   caminho_log=Path(temp.name)/"erros.jsonl")
        self.addCleanup(lambda: self.app._encerrar() if self.app.winfo_exists() else None)

    def aguardar(self, condicao, timeout=3):
        fim = time.monotonic() + timeout
        while time.monotonic() < fim:
            self.app.update()
            if condicao():
                return
            time.sleep(.01)
        self.fail(f"GUI não atingiu condição: {self.app.feedback.get()}")

    def conectar(self):
        self.app._conectar_usb()
        self.aguardar(lambda: self.app.usb_pronto)

    def test_fluxo_integral_controles_tempo_grafico_e_fechamento(self):
        self.conectar()
        self.assertNotIn("disabled", self.app.botao_iniciar.state())
        self.app.nome_teste.set("Simulado")
        self.app._iniciar_teste()
        self.aguardar(lambda: self.app.usb_aquisicao_estado == "ativo")
        self.assertTrue(self.app.em_teste)
        self.assertIn("disabled", self.app.botao_iniciar.state())
        self.assertNotIn("disabled", self.app.botao_parar.state())
        self.falsa.amostra(2, 250, -0.5)
        self.aguardar(lambda: len(self.app.amostras_usb.registros) == 2)
        self.assertEqual(self.app.tempo_texto.get(), "00:00.2")
        self.app._desenhar_grafico_usb()
        self.assertTrue(self.app.canvas_grafico.find_withtag("dados"))
        self.app.tema.set("claro")
        self.app.aplicar_tema()
        self.app._parar_teste()
        self.aguardar(lambda: self.app.usb_ensaio_resumo is not None)
        self.assertEqual(self.app.usb_aquisicao_estado, "parado")
        self.assertFalse(self.app.em_teste)
        self.assertIn("fechamento confirmado", self.app.status_teste.get())
        self.assertIn("Gravadas no ESP", self.app.feedback.get())
        comandos = [p["comando"] for p in self.falsa.tx]
        self.assertIn("INICIAR", comandos)
        self.assertIn("FINALIZAR", comandos)
        self.assertNotIn("EXCLUIR_TODOS", comandos)
        self.assertNotIn("INICIAR_LORA", comandos)

    def test_aceito_nao_habilita_parar_ate_confirmacao(self):
        self.falsa.auto_inicio = False
        self.conectar()
        self.app._iniciar_teste()
        self.aguardar(lambda: self.app.usb_aquisicao_estado == "preparando")
        self.assertFalse(self.app.em_teste)
        self.assertIn("disabled", self.app.botao_parar.state())
        self.assertIn("disabled", self.app.botao_tara.state())
        self.falsa.confirmar_inicio()
        self.aguardar(lambda: self.app.usb_aquisicao_estado == "ativo")
        self.assertNotIn("disabled", self.app.botao_parar.state())

    def test_desconexao_nao_encerra_ensaio_e_reconcilia(self):
        self.conectar()
        self.app._iniciar_teste()
        self.aguardar(lambda: self.app.usb_aquisicao_estado == "ativo")
        self.app._desconectar_usb()
        self.aguardar(lambda: not self.app.usb_pronto)
        self.assertEqual(self.app.usb_aquisicao_estado, "incerto")
        self.assertIn("disabled", self.app.botao_parar.state())
        self.assertTrue(self.falsa.ensaio_ativo)  # a aquisição segue no mock
        self.falsa.fechada = False
        self.app._conectar_usb()
        self.aguardar(lambda: self.app.usb_pronto and self.app.usb_aquisicao_estado == "ativo")
        self.assertTrue(self.app.em_teste)


if __name__ == "__main__":
    unittest.main()
