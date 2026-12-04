"""USB 05 v0.1.2: navegação LittleFS em área ampla (porta USB simulada)."""
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

import main
from comunicacao_usb import ComunicacaoUSB
from test_usb04 import PortaCatalogo


class TestesNavegacaoLittleFS(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.porta = PortaCatalogo(12)
        self.worker = ComunicacaoUSB(serial_factory=lambda **kw: self.porta)
        self.addCleanup(lambda: (self.worker.encerrar(), self.worker.aguardar_termino()))
        for nome, substituto in (("ComunicacaoUSB", lambda: self.worker),
                                 ("listar_portas", lambda: [("COM55", "Simulada")])):
            patcher = patch.object(main, nome, substituto)
            patcher.start()
            self.addCleanup(patcher.stop)
        self.app = main.BancadaApp(
            caminho_perfis=Path(tmp.name) / "perfis.json",
            caminho_log=Path(tmp.name) / "logs.jsonl",
        )
        self.addCleanup(lambda: self.app._encerrar() if self.app.winfo_exists() else None)
        self.r = self.app.aba_memoria_real
        self.app.abrir_memoria()

    def aguardar(self, predicado, timeout=4):
        fim = time.monotonic() + timeout
        while time.monotonic() < fim:
            self.app.update()
            if predicado():
                return
            time.sleep(.01)
        self.fail(self.r.estado.get())

    def listar(self):
        self.app._conectar_usb()
        self.aguardar(lambda: self.app.usb_pronto)
        self.r.listar()
        self.aguardar(lambda: len(self.r.itens) == 12 and not self.r.busy)

    def test_catalogo_aproveita_altura_e_permite_busca_local(self):
        self.listar()
        self.app.geometry("1336x870+0+0")
        self.app.update()
        self.assertEqual(self.r.visualizacao.select(), str(self.r.pagina_catalogo))
        self.assertGreaterEqual(self.r.tabela.winfo_height(), 250)
        self.assertEqual(len(self.r.tabela.get_children()), 12)
        comandos_antes = len(self.porta.tx)
        self.r.busca_texto.set("ENS-07")
        self.app.update()
        self.assertEqual(self.r.tabela.get_children(), ("ENS-07",))
        self.assertIn("1 de 12", self.r.total_visivel.get())
        self.r.busca_texto.set("")
        self.app.update()
        self.assertEqual(len(self.r.tabela.get_children()), 12)
        self.assertEqual(len(self.porta.tx), comandos_antes, "Busca não deve enviar comandos USB")

    def test_informacoes_e_amostras_em_visualizacoes_proprias(self):
        self.listar()
        self.r.tabela.selection_set("ENS-01")
        self.app.update()
        self.r.consultar_detalhes()
        self.aguardar(lambda: self.r.detalhe is not None and not self.r.busy)
        self.assertEqual(self.r.visualizacao.select(), str(self.r.pagina_informacoes))
        self.assertIn("ENS-01", self.r.metadados.get())
        self.r.recuperar()
        self.aguardar(lambda: self.r.recuperacao is not None and not self.r.busy)
        self.assertEqual(self.r.visualizacao.select(), str(self.r.pagina_amostras))
        self.assertEqual(len(self.r.amostras.get_children()), 5)
        self.assertIn("5 de 5", self.r.resumo_amostras.get())
        self.assertNotIn("disabled", self.r.botao_xlsx.state())
        self.r.visualizacao.select(self.r.pagina_catalogo)
        self.assertIn("ENS-01", self.r.tabela.get_children())
        self.assertFalse(any(p["comando"].startswith("EXCLUIR") for p in self.porta.tx))

    def test_filtro_ocultando_selecao_nao_exporta_ensaio_anterior(self):
        self.listar()
        self.r.tabela.selection_set("ENS-01")
        self.app.update()
        self.r.recuperar()
        self.aguardar(lambda: self.r.recuperacao is not None and not self.r.busy)
        self.r.busca_texto.set("ENS-02")
        self.app.update()
        self.assertIsNone(self.r._selecionado())
        self.assertIsNone(self.r.recuperacao)
        self.assertIn("disabled", self.r.botao_xlsx.state())
        self.assertEqual(self.r.tabela.get_children(), ("ENS-02",))

    def test_layout_em_janela_menor_e_tema_claro(self):
        self.listar()
        self.app.geometry("960x650+0+0")
        self.app.tema.set("claro")
        self.app.aplicar_tema()
        self.app.update()
        self.assertGreater(self.r.tabela.winfo_height(), 80)
        self.assertLessEqual(self.r.tabela.winfo_width(), self.r.visualizacao.winfo_width())
        self.assertTrue(self.r.botao_xlsx.winfo_ismapped())
        self.assertTrue(self.r.campo_busca.winfo_ismapped())


if __name__ == "__main__":
    unittest.main()
