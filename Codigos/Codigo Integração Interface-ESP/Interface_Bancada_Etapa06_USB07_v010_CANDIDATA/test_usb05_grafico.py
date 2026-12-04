"""USB 05.1: regressões da apresentação e da geometria gráfica (dados SINTÉTICOS)."""
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile
from xml.etree import ElementTree as ET
from openpyxl import load_workbook

from exportacao_excel import exportar_xlsx, AVISO_CALIBRACAO
from test_usb05 import recuperacao_teste

C={"c":"http://schemas.openxmlformats.org/drawingml/2006/chart"}


class TestesCorrecaoGrafico(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup)
        self.pasta=Path(t.name)

    def test_eixos_grafico_excel_ajustados_e_caches_numericos(self):
        saida=self.pasta/'grafico.xlsx'; exportar_xlsx(recuperacao_teste(297),saida)
        book=load_workbook(saida)
        grafico=book['Gráfico temporal']._charts[0]
        self.assertEqual(grafico.x_axis.axPos,'b')
        self.assertEqual(grafico.y_axis.axPos,'l')
        self.assertEqual(grafico.x_axis.crosses,'min')
        self.assertEqual(grafico.y_axis.crosses,'min')
        self.assertEqual(grafico.scatterStyle,'line')
        self.assertEqual(grafico.series[0].xVal.numRef.numCache.ptCount,297)
        self.assertEqual(grafico.series[0].yVal.numRef.numCache.ptCount,297)
        self.assertEqual([int(float(x.v)) for x in grafico.series[0].xVal.numRef.numCache.pt][:3],[0,100,200])
        with ZipFile(saida) as z:
            root=ET.fromstring(z.read('xl/charts/chart1.xml'))
            axes=root.findall('.//c:valAx',C)
            self.assertEqual([a.find('c:axPos',C).get('val') for a in axes],['b','l'])

    def test_resumo_legivel_e_metadados_originais(self):
        saida=self.pasta/'resumo.xlsx'; exportar_xlsx(recuperacao_teste(5),saida)
        book=load_workbook(saida)
        info=book['Informações do ensaio']
        self.assertEqual(info['A7'].value,'01  |  VISÃO GERAL')
        self.assertEqual(info['A8'].value,'Identificador do ensaio')
        self.assertIn(AVISO_CALIBRACAO,info['A4'].value)
        self.assertLessEqual(info.column_dimensions['A'].width,37)
        self.assertEqual(book['Amostras']['C4'].value,'Tempo ESP32 (ms)')
        self.assertEqual(book['Amostras']['D4'].value,'Leitura não calibrada*')

    def test_invalidas_preservadas_e_cache_sem_pontos_sinteticos(self):
        saida=self.pasta/'invalidas.xlsx'; exportar_xlsx(recuperacao_teste(8,invalidos=(2,5)),saida)
        book=load_workbook(saida)
        self.assertEqual(book['Amostras']['A6'].value,2)
        self.assertFalse(book['Amostras']['B6'].value)
        self.assertIsNone(book['Amostras']['C6'].value)
        self.assertIsNone(book['Amostras']['D6'].value)
        serie=book['Gráfico temporal']._charts[0].series[0]
        self.assertEqual(serie.xVal.numRef.numCache.ptCount,8)
        self.assertNotIn(1,[point.idx for point in serie.xVal.numRef.numCache.pt])
        self.assertNotIn(4,[point.idx for point in serie.xVal.numRef.numCache.pt])

if __name__=='__main__': unittest.main()
