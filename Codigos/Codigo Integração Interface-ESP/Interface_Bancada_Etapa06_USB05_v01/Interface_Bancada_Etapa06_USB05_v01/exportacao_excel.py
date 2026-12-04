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
    _cabecalho(info, "A1:C1", "TCC BRAVO / UNIVAP · Exportação de ensaio")
    info.merge_cells("A3:C4")
    alerta = info["A3"]
    alerta.value = AVISO_CALIBRACAO
    alerta.font = Font(bold=True, color="9C1B20", size=11)
    alerta.fill = PatternFill("solid", fgColor="FFE4E3")
    alerta.alignment = Alignment(wrap_text=True, vertical="center")
    info.row_dimensions[3].height = 25
    info.row_dimensions[4].height = 25
    info.append([])  # Linha 5 (separador)
    info.append(["Campo", "Valor disponível", "Observação / origem"])
    for cel in info[6]:
        cel.fill = PatternFill("solid", fgColor="24527A")
        cel.font = Font(bold=True, color="FFFFFF")
    resumo = [
        ("identificador", meta.get("ensaio_id"), "Metadados ESP32"),
        ("nome", meta.get("nome"), "Não informado quando vazio"),
        ("data", meta.get("data"), "Quando registrada pelo firmware"),
        ("duracao_ms", meta.get("duracao_ms"), "Tempo declarado pelo ESP32"),
        ("duracao_observada_ms", meta.get("duracao_observada_ms"), "Se disponível"),
        ("slots_recuperados", dados["slots_recuperados"], "Quantidade exportada nesta planilha"),
        ("amostras_disponiveis", total, "Quantidade declarada pelo ESP32"),
        ("slots_invalidos", invalidos, "Registros inválidos reportados pelo ESP32"),
        ("coeficiente_contagens_kgf", meta.get("coeficiente"), "Valor registrado; NÃO é certificação física"),
        ("condicao", meta.get("condicao"), "Situação informada pelo firmware"),
        ("motivo", meta.get("motivo"), "Diagnóstico de encerramento, quando disponível"),
        ("fechamento_confirmado", meta.get("fechamento_confirmado"), "Informação do firmware"),
        ("integridade_amostras", dados.get("integridade_amostras"), "Verificada por bloco pelo firmware; não é CRC binário independente"),
        ("validacao_metrologica", dados.get("validacao_metrologica"), "Não comprovada fisicamente"),
        ("origem_exportacao", dados.get("origem"), "Fonte histórica, não streaming ao vivo"),
        ("observacoes", meta.get("observacoes"), "Quando disponíveis"),
        ("indices_duplicados", ", ".join(map(str, duplicados)) if duplicados else "nenhum", "Identificados nesta exportação"),
        ("indices_ausentes", ", ".join(map(str, lacunas)) if lacunas else "nenhum", "Identificados nesta exportação"),
        ("indices_fora_de_ordem", fora_de_ordem, "Ordem de chegada preservada"),
        ("integridade_geral", "INCONSISTENTE" if (duplicados or lacunas or fora_de_ordem) else "sequência de índices íntegra", "Não substitui verificação dos bytes do LittleFS"),
    ]
    reservados = {"ensaio_id", "nome", "data", "duracao_ms", "duracao_observada_ms", "amostras_disponiveis", "coeficiente", "condicao", "motivo", "fechamento_confirmado", "observacoes"}
    resumo.extend((f"metadados.{k}", v, "Metadado original adicional") for k, v in meta.items() if k not in reservados)
    resumo.extend((f"recuperacao.{k}", v, "Campo original adicional") for k, v in dados.items()
                  if k not in {"metadados", "amostras", "origem", "validacao_metrologica", "integridade_amostras", "slots_recuperados", "slots_invalidos"})
    for lin, (chave, valor, nota) in enumerate(resumo, start=7):
        _escrever(info, lin, 1, chave)
        _escrever(info, lin, 2, valor if valor not in (None, "") else "não informado")
        _escrever(info, lin, 3, nota)
        info.cell(lin, 3).alignment = Alignment(wrap_text=True, vertical="center")
        if lin % 2 == 1:
            for col in range(1, 4):
                info.cell(lin, col).fill = PatternFill("solid", fgColor="F0F5FA")
    info.freeze_panes = "B7"
    _colunas(info, [37, 55, 75])
    info.sheet_view.showGridLines = False



def _preencher_amostras(amostras, registros, campos, campos_extras):
    _cabecalho(amostras, f"A1:{get_column_letter(len(campos))}1", "Amostras registradas · Exportação USB 05")
    amostras.merge_cells(start_row=2, start_column=1, end_row=2, end_column=len(campos))
    aviso_amostras = amostras.cell(2, 1, AVISO_CALIBRACAO)
    aviso_amostras.fill = PatternFill("solid", fgColor="FFE4E3")
    aviso_amostras.font = Font(color="9C1B20", bold=True)
    aviso_amostras.alignment = Alignment(wrap_text=True)
    amostras.row_dimensions[2].height = 36
    for j, campo in enumerate(campos, 1):
        h = _escrever(amostras, 4, j, campo)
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
    amostras.freeze_panes = "A5"
    _colunas(amostras, [13, 13, 22, 25, 20, 22, 55] + [26] * len(campos_extras))
    amostras.sheet_view.showGridLines = False
    amostras.sheet_properties.pageSetUpPr.fitToPage = True
    amostras.print_title_rows = "1:4"



def _preencher_grafico(grafico, amostras, registros):
    _cabecalho(grafico, "A1:L1", "Curva temporal · Registros históricos")
    grafico.merge_cells("A3:L4")
    g_aviso = grafico["A3"]
    g_aviso.value = AVISO_CALIBRACAO
    g_aviso.font = Font(bold=True, color="9C1B20")
    g_aviso.fill = PatternFill("solid", fgColor="FFE4E3")
    g_aviso.alignment = Alignment(wrap_text=True)
    grafico.row_dimensions[3].height = 25
    grafico.row_dimensions[4].height = 25
    grafico["A6"] = "Fonte: planilha Amostras; tempo em ms do registro. Registros inválidos mantidos na tabela com valores vazios."
    grafico["A6"].font = Font(italic=True, color="425368")
    _colunas(grafico, [16] * 12)
    grafico.sheet_view.showGridLines = False
    validas_grafico = sum(1 for item in registros if item.get("valida") is True)
    if validas_grafico:
        chart = ScatterChart()
        chart.title = "Leitura não calibrada × Tempo"
        chart.x_axis.title = "Tempo original ESP32 (ms)"
        chart.y_axis.title = "Leitura não calibrada (valor registrado)"
        chart.scatterStyle = "lineMarker"
        chart.display_blanks = "gap"
        chart.width = 25
        chart.height = 12
        chart.legend = None
        xvals = Reference(amostras, min_col=3, min_row=5, max_row=4 + len(registros))
        yvals = Reference(amostras, min_col=4, min_row=5, max_row=4 + len(registros))
        serie = Series(yvals, xvals, title="Leitura histórica não calibrada")
        chart.series.append(serie)
        grafico.add_chart(chart, "A8")
    else:
        grafico["A8"] = "Gráfico indisponível: nenhuma amostra válida com tempo e leitura."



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
