"""Teste de integração de widgets Tk + worker + ESP32 simulado.

Requer display gráfico; Linux: xvfb-run -a python -m unittest -v test_gui_usb02.py
"""
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

import main
from comunicacao_usb import ComunicacaoUSB
from test_usb02 import PortaCalibracao


class TesteGuiUSB02(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.falsa = PortaCalibracao(tara_terminal="concluido")
        self.worker = ComunicacaoUSB(serial_factory=lambda **kw: self.falsa)
        self.addCleanup(lambda: (self.worker.encerrar(), self.worker.aguardar_termino()))
        patches = [patch.object(main, "ComunicacaoUSB", return_value=self.worker),
                   patch.object(main, "listar_portas", return_value=[("COM88", "USB mock")]),
                   patch.object(main.messagebox, "askyesno", return_value=True)]
        for pat in patches:
            pat.start()
            self.addCleanup(pat.stop)
        self.app = main.BancadaApp(caminho_perfis=Path(self.temp.name)/"perfis.json",
                                   caminho_log=Path(self.temp.name)/"erros.jsonl")
        self.addCleanup(lambda: self.app._encerrar() if self.app.winfo_exists() else None)

    def aguardar(self, condicao, timeout=3.0):
        limite = time.monotonic() + timeout
        while time.monotonic() < limite:
            self.app.update()
            if condicao():
                return
            time.sleep(0.01)
        self.fail(f"GUI não atingiu condição; {self.app.feedback.get()}")

    def conectar(self):
        self.app._conectar_usb()
        self.aguardar(lambda: self.app.usb_pronto)

    def test_fluxo_configurar_tarar_consultar_sem_adquirir(self):
        perfil = self.app.banco_perfis.salvar({"nome":"célula laboratório", "coeficiente":"1122,5", "unidade":"kgf"})
        self.app.carregar_perfil(perfil)
        self.assertIn("não enviado", self.app.perfil_texto.get())
        self.assertIn("disabled", self.app.botao_tara.state())
        self.conectar()
        self.assertNotIn("disabled", self.app.botao_aplicar_coeficiente.state())
        self.app._aplicar_calibracao_usb()
        self.aguardar(lambda: self.falsa.configurada and self.app.usb_operacao_pendente is None)
        self.assertFalse(self.app.usb_status_real["tara"]["pronta"])
        self.assertNotIn("disabled", self.app.botao_tara.state())
        self.app._executar_tara_usb()
        self.aguardar(lambda: self.app.usb_status_real["tara"]["pronta"] and self.app.usb_operacao_pendente is None)
        self.assertIn("Pronta operacionalmente: sim", self.app.usb_calibracao_texto.get())
        self.app._consultar_calibracao_usb()
        self.aguardar(lambda: self.app.usb_operacao_pendente is None)
        self.app.tema.set("claro")
        self.app.aplicar_tema()
        self.assertFalse(self.app.em_teste)
        comandos = [pedido["comando"] for pedido in self.falsa.tx]
        self.assertIn("CONFIGURAR_CALIBRACAO", comandos)
        self.assertIn("CONSULTAR_CALIBRACAO", comandos)
        self.assertIn("TARA", comandos)
        self.assertNotIn("INICIAR", comandos)

    def test_perda_da_com_durante_tara_recolhe_estado(self):
        self.falsa.tara_terminal = None
        self.falsa.configurada = True
        self.conectar()
        self.app._executar_tara_usb()
        self.aguardar(lambda: self.falsa.tara_rodando)
        self.falsa.fechada = True
        self.aguardar(lambda: not self.app.usb_pronto and self.app.usb_operacao_pendente is None)
        self.assertIn("disabled", self.app.botao_tara.state())
        self.assertIn("desconectado", self.app.usb_calibracao_texto.get())

    def test_botoes_bloqueados_durante_estado_real_de_ensaio(self):
        self.conectar()
        self.falsa.configurada = True
        self.app._consultar_status_usb()
        self.aguardar(lambda: self.app.usb_status_real["calibracao"]["configurada"])
        # USB 03 removeu o início demonstrativo: verificar bloqueio pelo estado
        # confirmado sem enviar qualquer comando de aquisição nesse teste USB 02.
        self.app.em_teste = True
        self.app.usb_aquisicao_estado = "ativo"
        self.app._atualizar_controles_calibracao_usb()
        self.assertIn("disabled", self.app.botao_tara.state())
        self.app.em_teste = False
        self.app.usb_aquisicao_estado = "parado"
        self.app._atualizar_controles_calibracao_usb()
        self.assertNotIn("disabled", self.app.botao_tara.state())


if __name__ == "__main__":
    unittest.main()
