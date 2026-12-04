"""USB 05: XLSX editável com dados SINTÉTICOS, sem comunicação com hardware."""
import csv
import copy
import json
import tempfile
import unittest
from pathlib import Path

from openpyxl import load_workbook
from openpyxl.chart import ScatterChart

from catalogo_usb import Recuperacao, exportar_csv, exportar_json, ErroCatalogo
from exportacao_excel import ErroExportacaoExcel, exportar_xlsx, AVISO_CALIBRACAO
from test_usb04 import bloco, detalhe


def recuperacao_teste(total=297, invalidos=(), condicao="concluido"):
    """Gera fixture sintética: valores e tempos NÃO são medições físicas."""
    d = detalhe("SINTETICO-USB05", total, condicao=condicao)
    r = Recuperacao(d)
    while not r.concluida:
        b = bloco(r.id, r.proximo, total, corruptos=invalidos)
        b["condicao"] = condicao
        r.incorporar(b)
    return r


def info_campo(book, chave):
    info = book["Informações do ensaio"]
    for row in info.iter_rows(min_row=7, max_col=2, values_only=True):
        if row[0] == chave:
            return row[1]
    raise AssertionError(f"Campo ausente: {chave}")


class TestesExportacaoUSB05(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.pasta = Path(self.tmp.name)

    def test_297_sinteticas_estrutura_tempo_indices_grafico_e_imutabilidade(self):
        r = recuperacao_teste()
        antes = copy.deepcopy(r.dados())
        destino = self.pasta / "ensaio_sintetico.xlsx"
        exportar_xlsx(r, destino)
        book = load_workbook(destino)
        self.assertEqual(book.sheetnames, ["Informações do ensaio", "Amostras", "Gráfico temporal"])
        a = book["Amostras"]
        self.assertEqual(a.max_row, 301)
        valores = list(a.iter_rows(min_row=5, values_only=True))
        self.assertEqual(len(valores), 297)
        self.assertEqual([i[0] for i in valores], list(range(1, 298)))
        self.assertEqual([i[2] for i in valores], list(range(0, 29700, 100)))
        self.assertEqual([i[3] for i in valores], [float(i) for i in range(1, 298)])
        self.assertTrue(all(i[1] is True for i in valores))
        self.assertEqual(info_campo(book, "coeficiente_contagens_kgf"), 1)
        self.assertEqual(info_campo(book, "slots_recuperados"), 297)
        self.assertEqual(info_campo(book, "indices_ausentes"), "nenhum")
        self.assertEqual(info_campo(book, "indices_duplicados"), "nenhum")
        self.assertEqual(info_campo(book, "integridade_geral"), "sequência de índices íntegra")
        self.assertIn(AVISO_CALIBRACAO, book["Gráfico temporal"]["A3"].value)
        self.assertEqual(len(book["Gráfico temporal"]._charts), 1)
        chart = book["Gráfico temporal"]._charts[0]
        self.assertIsInstance(chart, ScatterChart)
        self.assertIn("Amostras", chart.series[0].xVal.numRef.f)
        self.assertIn("$C$5:$C$301", chart.series[0].xVal.numRef.f)
        self.assertIn("$D$5:$D$301", chart.series[0].yVal.numRef.f)
        self.assertEqual(r.dados(), antes)

    def test_crcs_invalidos_nao_omitidos_sem_inventar_valores(self):
        r = recuperacao_teste(12, (2, 6, 12))
        exportar_xlsx(r, self.pasta / "crc.xlsx")
        book = load_workbook(self.pasta / "crc.xlsx")
        a = book["Amostras"]
        self.assertEqual(a.max_row, 16)
        for indice in (2, 6, 12):
            row = indice + 4
            self.assertEqual(a.cell(row, 1).value, indice)
            self.assertIs(a.cell(row, 2).value, False)
            self.assertIsNone(a.cell(row, 3).value)
            self.assertIsNone(a.cell(row, 4).value)
            self.assertEqual(a.cell(row, 5).value, "FLASH_AMOSTRA_INVALIDA")
            self.assertEqual(a.cell(row, 7).value, "CRC inválido")
        self.assertEqual(info_campo(book, "slots_invalidos"), 3)
        self.assertEqual(len(book["Gráfico temporal"]._charts), 1)

    def test_ensaio_vazio_e_incompleto(self):
        zero = recuperacao_teste(0)
        exportar_xlsx(zero, self.pasta / "vazio.xlsx")
        z = load_workbook(self.pasta / "vazio.xlsx")
        self.assertEqual(z["Amostras"].max_row, 4)
        self.assertEqual(info_campo(z, "slots_recuperados"), 0)
        self.assertFalse(z["Gráfico temporal"]._charts)
        incompleto = recuperacao_teste(5, condicao="incompleto")
        exportar_xlsx(incompleto, self.pasta / "incompleto.xlsx")
        i = load_workbook(self.pasta / "incompleto.xlsx")
        self.assertEqual(info_campo(i, "condicao"), "incompleto")
        self.assertIs(info_campo(i, "fechamento_confirmado"), False)

    def test_csv_json_mantidos_e_mesmos_registros(self):
        r = recuperacao_teste(15, (5, 10))
        exportar_csv(r, self.pasta / "original.csv")
        exportar_json(r, self.pasta / "original.json")
        exportar_xlsx(r, self.pasta / "original.xlsx")
        with (self.pasta / "original.csv").open(encoding="utf-8-sig", newline="") as f:
            linhas = list(csv.DictReader(f, delimiter=";"))
        js = json.loads((self.pasta / "original.json").read_text(encoding="utf8"))
        excel = list(load_workbook(self.pasta / "original.xlsx")["Amostras"].iter_rows(min_row=5, values_only=True))
        self.assertEqual(len(excel), len(linhas), len(js["amostras"]))
        for j, (row, original, from_csv) in enumerate(zip(excel, js["amostras"], linhas), 1):
            self.assertEqual(row[0], original["indice"])
            self.assertEqual(row[1], original["valida"])
            self.assertEqual(from_csv["indice"], str(j))
            self.assertEqual(from_csv["valida"], str(row[1]).lower())
            self.assertEqual(row[2], original.get("tempo_ms"))
            self.assertEqual(row[3], original.get("empuxo_kgf"))
            self.assertEqual(from_csv["tempo_ms"], "" if row[2] is None else str(row[2]))
            self.assertEqual(from_csv["empuxo_kgf"], "" if row[3] is None else f"{float(row[3])}")

    def test_indices_duplicados_e_lacunas_reportados_sem_reordenar(self):
        r = recuperacao_teste(5)
        r.registros[1]["indice"] = 1  # Corrupção intencional na fixture; firmware real rejeita.
        exportar_xlsx(r, self.pasta / "anomalia.xlsx")
        book = load_workbook(self.pasta / "anomalia.xlsx")
        self.assertEqual(info_campo(book, "indices_duplicados"), "1")
        self.assertEqual(info_campo(book, "indices_ausentes"), "2")
        self.assertEqual(info_campo(book, "integridade_geral"), "INCONSISTENTE")
        self.assertEqual([i[0] for i in book["Amostras"].iter_rows(min_row=5, values_only=True)], [1, 1, 3, 4, 5])

    def test_recuperacao_parcial_bloqueada_sem_arquivo(self):
        r = Recuperacao(detalhe("E-2", 5))
        r.incorporar(bloco("E-2", 1, 5))
        destino = self.pasta / "nao.xlsx"
        with self.assertRaises(ErroCatalogo):
            exportar_xlsx(r, destino)
        self.assertFalse(destino.exists())

    def test_preservar_campos_extras_e_texto_sem_formula(self):
        r = recuperacao_teste(1)
        r.detalhe["adicional"] = "=HYPERLINK(\"http://example.org\",\"x\")"
        r.registros[0]["extra"] = "=1+2"
        exportar_xlsx(r, self.pasta / "campos.xlsx")
        w = load_workbook(self.pasta / "campos.xlsx")
        a = w["Amostras"]
        self.assertEqual(a.cell(4, 8).value, "extra")
        self.assertEqual(a.cell(5, 8).value, "=1+2")
        self.assertEqual(a.cell(5, 8).data_type, "s")
        self.assertEqual(info_campo(w, "metadados.adicional"), '=HYPERLINK("http://example.org","x")')

    def test_erro_destino_nao_corrompe_arquivo_preexistente(self):
        r = recuperacao_teste(2)
        destino = self.pasta / "existe.xlsx"
        destino.write_bytes(b"ARQUIVO_ANTERIOR")
        with self.assertRaises(ErroExportacaoExcel):
            exportar_xlsx(r, self.pasta / "invalido.txt")
        self.assertEqual(destino.read_bytes(), b"ARQUIVO_ANTERIOR")
        self.assertFalse((self.pasta / "invalido.txt").exists())


if __name__ == "__main__":
    unittest.main()
