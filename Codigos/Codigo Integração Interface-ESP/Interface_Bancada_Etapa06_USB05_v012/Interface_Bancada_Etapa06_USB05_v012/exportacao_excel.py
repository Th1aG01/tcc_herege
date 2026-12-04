"""USB 05: exportação local de recuperação LittleFS para Excel editável.

Não depende de GUI, porta serial ou firmware. Dados de origem são somente leitura.
O nome legado 'empuxo_kgf' é preservado como nome do campo, mas o relatório
não afirma que as leituras estejam calibradas fisicamente.
"""
from __future__ import annotations

import json
import math
import os
import tempfile
from collections import Counter
from pathlib import Path

from openpyxl import Workbook
from openpyxl.chart import Reference, ScatterChart, Series
from openpyxl.chart.data_source import NumData, NumVal
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter


CAMPOS_AMOSTRA = ("indice", "valida", "tempo_ms", "empuxo_kgf", "codigo", "origem", "descricao")
AVISO_CALIBRACAO = (
    "LEITURA NÃO CALIBRADA — calibração metrológica não validada. "
    "Os valores do campo original empuxo_kgf NÃO comprovam força em kgf."
)


class ErroExportacaoExcel(ValueError):
    """Metadados ou dados não exportáveis sem perda silenciosa de informação."""


def _valor_excel(valor):
    """Não arredondar números e não interpretar textos recebidos como fórmulas."""
    if valor is None or isinstance(valor, (str, bool, int)):
        resultado = valor
    elif isinstance(valor, float):
        if not math.isfinite(valor):
            raise ErroExportacaoExcel("Amostra/metadado contém número não finito")
        resultado = valor
    elif isinstance(valor, (dict, list, tuple)):
        resultado = json.dumps(valor, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    else:
        resultado = str(valor)
    if isinstance(resultado, str) and len(resultado) > 32767:
        raise ErroExportacaoExcel("Texto excede o limite de 32767 caracteres de uma célula Excel")
    return resultado


def _escrever(ws, linha, coluna, valor):
    celula = ws.cell(linha, coluna, _valor_excel(valor))
    if isinstance(celula.value, str) and celula.value.startswith("="):
        # Textos do ESP32/operador não podem criar fórmulas Excel.
        celula.data_type = "s"
    return celula


def _diagnosticar_indices(registros, total_esperado):
    indices = [item.get("indice") for item in registros]
    if any(type(indice) is not int or indice < 1 for indice in indices):
        raise ErroExportacaoExcel("Índice ausente, não inteiro ou não positivo")
    contagens = Counter(indices)
    duplicados = sorted(i for i, n in contagens.items() if n > 1)
    lacunas = sorted(set(range(1, total_esperado + 1)) - set(indices))
    fora_de_ordem = indices != sorted(indices)
    return duplicados, lacunas, fora_de_ordem


def _cabecalho(ws, intervalo, titulo):
    ws.merge_cells(intervalo)
    primeira = ws[intervalo.split(":")[0]]
    primeira.value = titulo
    primeira.font = Font(name="Aptos Display", size=16, bold=True, color="FFFFFF")
    primeira.fill = PatternFill("solid", fgColor="15304C")
    primeira.alignment = Alignment(vertical="center")
    ws.row_dimensions[primeira.row].height = 32


def _colunas(ws, larguras):
    for coluna, largura in enumerate(larguras, 1):
        ws.column_dimensions[get_column_letter(coluna)].width = largura


def _preencher_informacoes(info, dados, meta, total, invalidos, duplicados, lacunas, fora_de_ordem):
    """Resumo legível na primeira tela; campos originais completos logo abaixo."""
    _cabecalho(info, "A1:C1", "BANCADA DE EMPUXO | Registro de ensaio")
    info.merge_cells("A2:C2")
    info["A2"] = "BRAVO / UNIVAP   •   Arquivo histórico recuperado   •   USB 05 v0.1.1"
    info["A2"].font = Font(size=10, color="425368", italic=True)
    info.merge_cells("A4:C5")
    alerta = info["A4"]
    alerta.value = AVISO_CALIBRACAO
    alerta.font = Font(bold=True, color="9C1B20", size=11)
    alerta.fill = PatternFill("solid", fgColor="FFE4E3")
    alerta.alignment = Alignment(wrap_text=True, vertical="center")
    info.row_dimensions[4].height = 28
    info.row_dimensions[5].height = 25

    def secao(linha, titulo):
        info.merge_cells(start_row=linha, start_column=1, end_row=linha, end_column=3)
        c = info.cell(linha, 1, titulo)
        c.fill = PatternFill("solid", fgColor="15304C")
        c.font = Font(bold=True, color="FFFFFF", size=11)
        c.alignment = Alignment(vertical="center")
        info.row_dimensions[linha].height = 27

    def linhas(inicio, itens):
        for row, (rotulo, valor, descricao) in enumerate(itens, inicio):
            _escrever(info, row, 1, rotulo)
            _escrever(info, row, 2, valor if valor is not None and valor != "" else "não informado")
            _escrever(info, row, 3, descricao)
            info.cell(row, 1).font = Font(bold=True, color="22384E")
            info.cell(row, 2).font = Font(color="172E47")
            info.cell(row, 3).font = Font(color="596A7A", size=10)
            info.cell(row, 3).alignment = Alignment(wrap_text=True, vertical="center")
            info.row_dimensions[row].height = 27
            if row % 2:
                for col in (1, 2, 3):
                    info.cell(row, col).fill = PatternFill("solid", fgColor="F3F7FA")
        return inicio + len(itens)

    secao(7, "01  |  VISÃO GERAL")
    status_indice = "DIVERGÊNCIA — conferir índices" if (duplicados or lacunas or fora_de_ordem) else "Sequência contínua"
    visao = [
        ("Identificador do ensaio", meta.get("ensaio_id"), "Registro selecionado na memória do ESP32"),
        ("Nome declarado", meta.get("nome"), "Pode não ter sido informado no ensaio"),
        ("Data registrada", meta.get("data"), "Conforme metadados disponíveis"),
        ("Situação do arquivo", meta.get("condicao"), "Não confundir com a integridade metrológica"),
        ("Amostras recuperadas", dados["slots_recuperados"], f"Total declarado: {total}"),
        ("Duração registrada (ms)", meta.get("duracao_ms"), "Informada pelo firmware no fechamento"),
        ("Tempo observado (ms)", meta.get("duracao_observada_ms"), "Informado no registro; pode diferir da duração de fechamento"),
        ("Coeficiente (contagens/kgf)", meta.get("coeficiente"), "Provisório; sem calibração física validada"),
        ("Encerramento confirmado", meta.get("fechamento_confirmado"), "Informação reportada pelo firmware"),
        ("Integridade da sequência", status_indice, "Comparação de índices do arquivo recuperado"),
    ]
    proxima = linhas(8, visao)
    secao(proxima + 1, "02  |  INTEGRIDADE E DIAGNÓSTICO")
    diagnostico = [
        ("Registros inválidos", invalidos, "Permanecem na tabela; nenhum valor é preenchido artificialmente"),
        ("Índices duplicados", ", ".join(map(str, duplicados)) or "nenhum", "Ocorrências identificadas nesta exportação"),
        ("Índices ausentes", ", ".join(map(str, lacunas)) or "nenhum", "Lacunas identificadas nesta exportação"),
        ("Fora de ordem", fora_de_ordem, "As linhas são preservadas na ordem recebida"),
        ("Condição de encerramento", meta.get("motivo"), "Motivo informado pelo firmware, se houver"),
        ("Verificação das amostras", dados.get("integridade_amostras"), "CRC reportado pelo firmware, sem dump binário independente"),
        ("Calibração física", "NÃO VALIDADA", "Não usar as leituras como empuxo físico confiável"),
    ]
    proxima = linhas(proxima + 2, diagnostico)
    secao(proxima + 1, "03  |  DADOS TÉCNICOS ORIGINAIS (RASTREABILIDADE)")
    campos = [
        ("slots_recuperados", dados["slots_recuperados"], "Quantidade efetivamente exportada"),
        ("amostras_disponiveis", total, "Total informado pelo ESP32"),
        ("slots_invalidos", invalidos, "Contagem de slots inválidos reportados"),
        ("coeficiente_contagens_kgf", meta.get("coeficiente"), "Campo do protocolo original"),
        ("condicao", meta.get("condicao"), "Campo de estado original"),
        ("fechamento_confirmado", meta.get("fechamento_confirmado"), "Campo de fechamento original"),
        ("indices_duplicados", ", ".join(map(str, duplicados)) or "nenhum", "Diagnóstico calculado localmente"),
        ("indices_ausentes", ", ".join(map(str, lacunas)) or "nenhum", "Diagnóstico calculado localmente"),
        ("indices_fora_de_ordem", fora_de_ordem, "Diagnóstico calculado localmente"),
        ("integridade_geral", "INCONSISTENTE" if (duplicados or lacunas or fora_de_ordem) else "sequência de índices íntegra", "Sem validação binária independente"),
    ]
    campos.extend((f"metadados.{chave}", valor, "Campo recebido do ESP32") for chave, valor in meta.items())
    campos.extend((f"recuperacao.{chave}", valor, "Campo do processo de recuperação") for chave, valor in dados.items()
                  if chave not in {"metadados", "amostras"})
    linhas(proxima + 2, campos)
    info.freeze_panes = "A8"
    _colunas(info, [34, 37, 47])
    info.sheet_view.showGridLines = False


def _preencher_amostras(amostras, registros, campos, campos_extras):
    _cabecalho(amostras, f"A1:{get_column_letter(len(campos))}1", "Amostras registradas · Exportação USB 05")
    amostras.merge_cells(start_row=2, start_column=1, end_row=2, end_column=len(campos))
    aviso_amostras = amostras.cell(2, 1, AVISO_CALIBRACAO)
    aviso_amostras.fill = PatternFill("solid", fgColor="FFE4E3")
    aviso_amostras.font = Font(color="9C1B20", bold=True)
    aviso_amostras.alignment = Alignment(wrap_text=True)
    amostras.row_dimensions[2].height = 36
    titulos = ("Índice", "Válida?", "Tempo ESP32 (ms)", "Leitura não calibrada*", "Código", "Origem", "Diagnóstico")
    for j, campo in enumerate(campos, 1):
        h = _escrever(amostras, 4, j, titulos[j - 1] if j <= len(titulos) else campo)
        h.fill = PatternFill("solid", fgColor="24527A")
        h.font = Font(bold=True, color="FFFFFF")
    for n, item in enumerate(registros, start=5):
        for j, campo in enumerate(campos, 1):
            c = _escrever(amostras, n, j, item.get(campo))
            if item.get("valida") is False:
                c.fill = PatternFill("solid", fgColor="FFF0DF")
            elif n % 2 == 0:
                c.fill = PatternFill("solid", fgColor="F0F5FA")
    if registros:
        amostras.auto_filter.ref = f"A4:{get_column_letter(len(campos))}{4 + len(registros)}"
    amostras.freeze_panes = "C5"
    amostras.row_dimensions[4].height = 30
    _colunas(amostras, [11, 12, 20, 27, 19, 21, 43] + [25] * len(campos_extras))
    amostras.column_dimensions["D"].bestFit = False
    amostras.sheet_view.showGridLines = False
    amostras.sheet_properties.pageSetUpPr.fitToPage = True
    amostras.print_title_rows = "1:4"



def _preencher_grafico(grafico, amostras, registros):
    _cabecalho(grafico, "A1:L1", "CURVA TEMPORAL | Ensaio recuperado")
    grafico.merge_cells("A3:L4")
    aviso = grafico["A3"]
    aviso.value = AVISO_CALIBRACAO
    aviso.font = Font(bold=True, color="9C1B20")
    aviso.fill = PatternFill("solid", fgColor="FFE4E3")
    aviso.alignment = Alignment(wrap_text=True, vertical="center")
    grafico.row_dimensions[3].height = 23
    grafico.row_dimensions[4].height = 23
    grafico.merge_cells("A6:L6")
    grafico["A6"] = "Eixo X: tempo original em ms   |   Eixo Y: valor registrado, sem calibração física"
    grafico["A6"].font = Font(italic=True, color="425368")
    grafico.merge_cells("A7:L7")
    grafico["A7"] = "Pontos inválidos permanecem na aba Amostras e não são interpolados na curva."
    grafico["A7"].font = Font(italic=True, color="425368")
    _colunas(grafico, [13] * 12)
    grafico.sheet_view.showGridLines = False

    pontos = [(i, item["tempo_ms"], item["empuxo_kgf"])
              for i, item in enumerate(registros)
              if item.get("valida") is True and type(item.get("tempo_ms")) is int
              and type(item.get("empuxo_kgf")) in (int, float)]
    if not pontos:
        grafico["A9"] = "Sem dados válidos para o gráfico. Verifique a tabela Amostras."
        return

    chart = ScatterChart()
    chart.title = "Leitura não calibrada × Tempo"
    chart.x_axis.title = "Tempo original ESP32 (ms)"
    chart.y_axis.title = "Valor registrado (não calibrado)"
    chart.scatterStyle = "line"
    chart.display_blanks = "gap"
    chart.width = 24
    chart.height = 13
    chart.legend = None
    # Correção USB05.1: ambos os eixos tinham axPos='l'; em Excel o eixo X
    # deve ficar embaixo, e ambos devem cruzar no mínimo (dados podem ser negativos).
    chart.x_axis.axPos = "b"
    chart.y_axis.axPos = "l"
    chart.x_axis.crosses = "min"
    chart.y_axis.crosses = "min"
    chart.x_axis.numFmt = "0"
    chart.y_axis.numFmt = "#,##0"
    chart.x_axis.scaling.min = 0
    xvals = Reference(amostras, min_col=3, min_row=5, max_row=4 + len(registros))
    yvals = Reference(amostras, min_col=4, min_row=5, max_row=4 + len(registros))
    serie = Series(yvals, xvals, title="Leitura registrada")
    serie.marker.symbol = "none"
    serie.graphicalProperties.line.solidFill = "24527A"
    serie.graphicalProperties.line.width = 19050
    # Caches numéricos são importantes para visualizadores que não recalculam
    # referências de gráfico ao abrir o XLSX. Índices dos pontos seguem as linhas.
    serie.xVal.numRef.numCache = NumData(formatCode="0", ptCount=len(registros),
                                        pt=[NumVal(idx=i, v=str(t)) for i, t, _ in pontos])
    serie.yVal.numRef.numCache = NumData(formatCode="General", ptCount=len(registros),
                                        pt=[NumVal(idx=i, v=str(y)) for i, _, y in pontos])
    chart.series.append(serie)
    grafico.add_chart(chart, "A9")


def exportar_xlsx(recuperacao, caminho):
    """Exporta somente uma recuperação concluída; não altera os registros nem o ESP32.

    A escrita ocorre primeiro em arquivo temporário no mesmo diretório; somente
    depois de salva com sucesso substitui o destino escolhido pelo usuário.
    A interface chama esta função em uma thread própria.
    """
    dados = recuperacao.dados()  # É a mesma fonte autoritativa das exportações CSV/JSON.
    meta = dados.get("metadados")
    registros = dados.get("amostras")
    if not isinstance(meta, dict) or not isinstance(registros, list):
        raise ErroExportacaoExcel("Estrutura de recuperação inválida")
    if any(not isinstance(item, dict) for item in registros):
        raise ErroExportacaoExcel("Amostra sem estrutura de registro")
    total = meta.get("amostras_disponiveis", len(registros))
    if type(total) is not int or total < 0 or total > 1000000:
        raise ErroExportacaoExcel("Quantidade declarada inválida")
    if len(registros) != dados.get("slots_recuperados") or len(registros) != total:
        raise ErroExportacaoExcel("Recuperação parcial ou total divergente; exportação bloqueada")

    duplicados, lacunas, fora_de_ordem = _diagnosticar_indices(registros, total)
    invalidos = sum(item.get("valida") is False for item in registros)
    if invalidos != dados.get("slots_invalidos"):
        raise ErroExportacaoExcel("Contagem de registros inválidos diverge da recuperação")
    campos_extras = list(dict.fromkeys(k for item in registros for k in item if k not in CAMPOS_AMOSTRA))
    campos = list(CAMPOS_AMOSTRA) + campos_extras

    book = Workbook()
    info = book.active
    info.title = "Informações do ensaio"
    amostras = book.create_sheet("Amostras")
    grafico = book.create_sheet("Gráfico temporal")

    _preencher_informacoes(info, dados, meta, total, invalidos, duplicados, lacunas, fora_de_ordem)
    _preencher_amostras(amostras, registros, campos, campos_extras)
    _preencher_grafico(grafico, amostras, registros)

    destino = Path(caminho)
    if destino.suffix.lower() != ".xlsx":
        raise ErroExportacaoExcel("O destino deve ter extensão .xlsx")
    temporario = None
    try:
        with tempfile.NamedTemporaryFile(prefix=".usb05_", suffix=".xlsx", dir=destino.parent,
                                         delete=False) as arq:
            temporario = Path(arq.name)
        book.save(temporario)
        os.replace(temporario, destino)
    finally:
        if temporario is not None:
            temporario.unlink(missing_ok=True)
    return destino
