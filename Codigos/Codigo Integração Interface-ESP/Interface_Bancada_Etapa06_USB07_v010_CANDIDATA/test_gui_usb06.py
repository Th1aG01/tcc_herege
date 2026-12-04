"""USB 06: regressões de identidade da seleção e rótulos demonstrativos.

Cenários reproduzidos com eventos assíncronos simulados; não executam medições.
"""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import main
from test_usb04 import detalhe
from test_usb05 import recuperacao_teste


class TestesGuiUSB06(unittest.TestCase):
    def setUp(self):
        temporario = tempfile.TemporaryDirectory()
        self.addCleanup(temporario.cleanup)
        self.pasta = Path(temporario.name)
        self.app = main.BancadaApp(caminho_perfis=self.pasta / "perfis.json",
                                   caminho_log=self.pasta / "erros.jsonl")
        self.addCleanup(lambda: self.app._encerrar() if self.app.winfo_exists() else None)
        self.aba = self.app.aba_memoria_real
        self.aba.itens = {
            "SINTETICO-USB05": detalhe("SINTETICO-USB05", 2),
            "B-DIFERENTE": detalhe("B-DIFERENTE", 2),
        }
        self.aba._filtrar_catalogo()
        self.app.abrir_memoria()
        self.aba.tabela.selection_set("SINTETICO-USB05")
        self.app.update()

    def alterar_selecao(self):
        self.aba.busy = True
        self.aba._atualizar_botoes()
        self.aba.tabela.selection_set("B-DIFERENTE")
        self.app.update()
        self.assertEqual(self.aba._selecionado(), "B-DIFERENTE")

    def test_recuperacao_anterior_nao_e_exportada_para_outra_selecao(self):
        self.alterar_selecao()
        self.aba.receber_evento({"tipo": "recuperacao_concluida", "recuperacao": recuperacao_teste(2)})
        self.assertIsNone(self.aba.recuperacao)
        self.assertFalse(self.aba.busy)
        self.assertIn("Seleção alterada", self.aba.estado.get())
        for botao in (self.aba.botao_csv, self.aba.botao_json, self.aba.botao_xlsx):
            self.assertIn("disabled", botao.state())
        with patch("memoria_usb.filedialog.asksaveasfilename") as dialogo:
            self.aba.salvar("xlsx")
            dialogo.assert_not_called()

    def test_filtro_aplicado_durante_recuperacao_descarta_retorno_obsoleto(self):
        self.aba.busy = True
        self.aba.busca_texto.set("B-DIFERENTE")
        self.app.update()
        self.assertIsNone(self.aba._selecionado())
        self.aba.receber_evento({"tipo": "recuperacao_concluida", "recuperacao": recuperacao_teste(2)})
        self.assertIsNone(self.aba.recuperacao)
        self.assertIn("disabled", self.aba.botao_csv.state())
        self.assertIn("Seleção alterada", self.aba.estado.get())

    def test_metadados_antigos_nao_aparecem_ao_selecionar_outro_arquivo(self):
        self.alterar_selecao()
        self.aba.receber_evento({"tipo": "catalogo_detalhes", "detalhe": detalhe("SINTETICO-USB05", 2)})
        self.assertIsNone(self.aba.detalhe)
        self.aba.detalhes_finalizados()
        self.assertFalse(self.aba.busy)
        self.assertIn("Seleção alterada", self.aba.estado.get())
        self.assertNotIn("SINTETICO-USB05", self.aba.metadados.get())

    def test_mesmo_ensaio_aceita_recuperacao_completa(self):
        self.aba.busy = True
        self.aba.receber_evento({"tipo": "recuperacao_concluida", "recuperacao": recuperacao_teste(2)})
        self.assertIsNotNone(self.aba.recuperacao)
        self.assertEqual(self.aba.recuperacao.id, self.aba._selecionado())
        self.assertEqual(len(self.aba.amostras.get_children()), 2)
        self.assertNotIn("disabled", self.aba.botao_xlsx.state())

    def test_acoes_simuladas_explicitas_e_ignicao_inativa(self):
        self.assertIn("demonstração", self.app.botao_salvar.cget("text"))
        self.assertIn("demonstração", self.app.botao_lora.cget("text"))
        self.assertIn("indisponível", self.app.botao_motor.cget("text"))
        self.assertIn("disabled", self.app.botao_motor.state())


if __name__ == "__main__":
    unittest.main()
