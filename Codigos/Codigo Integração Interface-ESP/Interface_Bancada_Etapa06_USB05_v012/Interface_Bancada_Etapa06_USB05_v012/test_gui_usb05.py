"""USB05: GUI responsiva na exportação XLSX; sem hardware real."""
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest.mock import patch

import main
from test_usb05 import recuperacao_teste


class TestesGuiUSB05(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.pasta = Path(t.name)
        self.app = main.BancadaApp(caminho_perfis=self.pasta / "perfis.json",
                                   caminho_log=self.pasta / "erros.jsonl")
        self.addCleanup(lambda: self.app._encerrar() if self.app.winfo_exists() else None)
        self.r = self.app.aba_memoria_real
        self.r.recuperacao = recuperacao_teste(20)
        self.r._atualizar_botoes()

    def aguardar(self, teste, timeout=4):
        fim = time.monotonic() + timeout
        while time.monotonic() < fim:
            self.app.update()
            if teste():
                return
            time.sleep(.01)
        self.fail("A interface não concluiu o fluxo de exportação: " + self.r.estado.get())

    def test_xlsx_em_thread_gui_responde_e_nao_aciona_esp32(self):
        nome = self.pasta / "saida.xlsx"
        from memoria_usb import exportar_xlsx as real
        controle = {"executou_worker": False}
        evento_ui = threading.Event()

        def atrasar(r, destino):
            controle["executou_worker"] = threading.current_thread() is not threading.main_thread()
            time.sleep(.22)
            return real(r, destino)

        self.app.after(35, evento_ui.set)
        with patch("memoria_usb.filedialog.asksaveasfilename", return_value=str(nome)), \
             patch("memoria_usb.exportar_xlsx", side_effect=atrasar):
            self.r.salvar("xlsx")
            self.assertTrue(self.r._exportando)
            self.assertIn("disabled", self.r.botao_xlsx.state())
            self.aguardar(lambda: evento_ui.is_set())
            self.assertTrue(self.r._exportando, "Callback do Tk deve executar antes de terminar o Excel")
            self.aguardar(lambda: not self.r._exportando)
        self.assertTrue(controle["executou_worker"])
        self.assertTrue(nome.exists())
        self.assertIn("LittleFS não modificado", self.r.estado.get())
        self.assertFalse(self.app.comunicacao_usb.porta_aberta if hasattr(self.app.comunicacao_usb,"porta_aberta") else False)

    def test_erro_excel_reportado_na_thread_ui_sem_sobrescrever(self):
        destino = self.pasta / "falha.xlsx"
        destino.write_bytes(b"ANTERIOR")
        with patch("memoria_usb.filedialog.asksaveasfilename", return_value=str(destino)), \
             patch("memoria_usb.exportar_xlsx", side_effect=OSError("Falha sintética")), \
             patch("memoria_usb.messagebox.showerror") as janela:
            self.r.salvar("xlsx")
            self.aguardar(lambda: not self.r._exportando)
            janela.assert_called_once()
            self.assertIn("Falha", self.r.estado.get())
        self.assertEqual(destino.read_bytes(), b"ANTERIOR")

    def test_cancelar_dialogo_nao_exporta_nada(self):
        with patch("memoria_usb.filedialog.asksaveasfilename", return_value=""), \
             patch("memoria_usb.exportar_xlsx") as salvar:
            self.r.salvar("xlsx")
            self.assertFalse(self.r._exportando)
            salvar.assert_not_called()


if __name__ == "__main__":
    unittest.main()
