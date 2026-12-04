"""USB 06: comparação de exportações a partir do XLSX HISTÓRICO fornecido.

O arquivo contém um ensaio histórico (297 slots), NÃO uma calibração física.
Não é um teste ponta a ponta de recuperação via ESP32 e não substitui o CSV original.
"""
import csv
import json
import tempfile
import unittest
from pathlib import Path

from openpyxl import load_workbook
from catalogo_usb import exportar_csv, exportar_json
from exportacao_excel import exportar_xlsx

ARQUIVO = Path(__file__).with_name("ensaio_778D1746CF2931CC-1_USB05_v011_CORRIGIDO.xlsx")


class RecuperacaoHistoricaDerivada:
    def __init__(self, registros):
        self.id = "778D1746CF2931CC-1"
        self.registros = registros

    def dados(self):
        return {"origem": "XLSX histórico já exportado (USB 05 v0.1.1)",
                "metadados": {"ensaio_id": self.id, "nome": "Histórico derivado de XLSX",
                               "condicao": "concluido", "formato": 3,
                               "amostras_disponiveis": len(self.registros), "coeficiente": 1},
                "validacao_metrologica": "nao_verificada_pela_interface",
                "integridade_amostras": "dados_derivados_de_xlsx_historico",
                "slots_recuperados": len(self.registros),
                "slots_invalidos": sum(not r["valida"] for r in self.registros),
                "amostras": [dict(r) for r in self.registros]}


class TesteHistoricoUSB06(unittest.TestCase):
    def test_historico_297_preservado_em_csv_json_xlsx(self):
        original = load_workbook(ARQUIVO, read_only=True, data_only=True)["Amostras"]
        registros = []
        for row in original.iter_rows(min_row=5, values_only=True):
            if row[0] is None:
                continue
            item = {"indice": row[0], "valida": row[1]}
            if row[1] is True:
                item.update(tempo_ms=row[2], empuxo_kgf=row[3])
            else:
                item.update(codigo=row[4] or "", origem=row[5] or "", descricao=row[6] or "")
            registros.append(item)
        self.assertEqual(len(registros), 297)
        self.assertEqual([r["indice"] for r in registros], list(range(1, 298)))
        self.assertEqual((registros[0]["tempo_ms"], registros[-1]["tempo_ms"]), (0, 27964))
        historico = RecuperacaoHistoricaDerivada(registros)
        with tempfile.TemporaryDirectory() as tmp:
            saidas = [Path(tmp) / f"exportado.{ext}" for ext in ("csv", "json", "xlsx")]
            exportar_csv(historico, saidas[0]); exportar_json(historico, saidas[1])
            exportar_xlsx(historico, saidas[2])
            with saidas[0].open(encoding="utf-8-sig", newline="") as arq:
                linhas_csv = list(csv.DictReader(arq, delimiter=";"))
            linhas_json = json.loads(saidas[1].read_text(encoding="utf-8"))["amostras"]
            livro = load_workbook(saidas[2], read_only=False, data_only=True)
            linhas_xlsx = list(livro["Amostras"].iter_rows(min_row=5, values_only=True))
            self.assertEqual(livro.sheetnames, ["Informações do ensaio", "Amostras", "Gráfico temporal"])
            self.assertEqual((len(linhas_csv), len(linhas_json), len(linhas_xlsx)), (297, 297, 297))
            for i, (original, csvlinha, jsonlinha, xlsxlinha) in enumerate(zip(
                    registros, linhas_csv, linhas_json, linhas_xlsx), 1):
                self.assertEqual(original, jsonlinha)
                self.assertEqual((int(csvlinha["indice"]), csvlinha["valida"]),
                                 (original["indice"], str(original["valida"]).lower()))
                self.assertEqual(xlsxlinha[0:4],
                                 (i, original["valida"], original.get("tempo_ms"), original.get("empuxo_kgf")))
                self.assertEqual(csvlinha["tempo_ms"], str(original.get("tempo_ms", "")))
                self.assertEqual(csvlinha["empuxo_kgf"], str(original.get("empuxo_kgf", "")))
            grafico = livro["Gráfico temporal"]._charts[0]
            serie = grafico.series[0]
            self.assertEqual(grafico.x_axis.axPos, "b")
            self.assertEqual(grafico.y_axis.axPos, "l")
            self.assertEqual(len(serie.xVal.numRef.numCache.pt), 297)
            self.assertEqual(len(serie.yVal.numRef.numCache.pt), 297)


if __name__ == "__main__":
    unittest.main()
