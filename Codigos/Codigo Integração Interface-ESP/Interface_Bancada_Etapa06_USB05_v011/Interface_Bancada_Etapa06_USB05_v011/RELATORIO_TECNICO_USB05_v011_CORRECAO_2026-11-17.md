# RELATÓRIO TÉCNICO — USB 05 v0.1.1: CORREÇÃO DO EXCEL

**Projeto:** Bancada de Empuxo BRAVO/UNIVAP  
**Data:** 17/11/2026  
**Linha de base:** interface USB 05 v0.1 (USB 04 v0.1 validada no Checkpoint 11)  
**Firmware:** ESP32 V0.17.1 R1 — **não alterado**  
**Status:** implementado e validado em software; avaliação visual final no Excel Windows pendente.

## 1. Problema relatado e diagnóstico

O operador forneceu `ensaio_778D1746CF2931CC-1(1).csv` e `ensaio_778D1746CF2931CC-1.xlsx`, de um ensaio histórico, relatando excesso de informação e gráfico com apresentação incorreta. A auditoria do arquivo XLSX identificou os dois eixos do gráfico XY configurados com `axPos=l` (à esquerda). Também faltavam valores numéricos armazenados em cache para o gráfico, exigindo que o leitor recalculasse as referências ao abrir. A primeira aba reunia muitos nomes de campos técnicos sem hierarquia e possuía colunas excessivamente largas.

A leitura das duas fontes mostrou **297/297 registros correspondentes**, sem diferenças de índice, validade, tempo em ms ou leitura. Dados originais: índices 1–297, tempos 0–27.964 ms. Coeficiente 1 contagem/kgf, apenas provisório; os números são **leituras não calibradas**, não empuxo em kgf validado. O gráfico deve representar toda a amplitude do registro sem filtrá-la ou modificá-la.

## 2. Solução implementada

- `exportacao_excel.py`: três planilhas mantidas. A primeira agora separa (01) visão geral legível, (02) integridade/diagnóstico e (03) campos técnicos originais, sem descartar metadados.
- A aba `Amostras` ganhou títulos autoexplicativos, larguras mais adequadas e congelamento das colunas de identificação. Os campos numéricos, índices e registros inválidos permanecem sem alterações.
- A aba `Gráfico temporal` mantém **gráfico XY nativo, editável**, com X = `tempo_ms` e Y = `empuxo_kgf` original, rotulado como **Leitura não calibrada × Tempo**. Corrigidos `x_axis.axPos=b`, `y_axis.axPos=l` e cruzamentos no mínimo; estilo linha sem marcadores, mantendo lacunas de amostras inválidas. Inclusão de cache numérico referenciado ao dado original para facilitar a renderização no Excel e outros leitores.
- `main.py`: correção localizada do título da janela para **Etapa 06 / USB 05 v0.1.1**.
- `test_usb05_grafico.py`: três testes novos de eixos/caches, resumo e preservação de inválidos; documentação e manifesto de versão atualizados.

**Sem alterações:** firmware, protocolo USB JSON v2, dados LittleFS, coleta, tara, calibração, CSV/JSON, recuperação, worker de exportação e desabilitação de motor/ignição. Nenhuma exclusão ou formatação implementada.

## 3. Testes executados

| Verificação | Resultado |
|---|---|
| Suítes USB 01–05 e gráficos (66 testes) | **66/66 aprovados** |
| Testes GUI via Xvfb (15 testes) | **15/15 aprovados** |
| Compilação sintática `compileall` | **Sem erros** |
| CSV real × XLSX USB 05 v0.1 recebido | 297 registros, **0 divergências** em índice, validade, tempo e leitura |
| CSV real × XLSX USB 05 v0.1.1 corrigido | 297 registros, **0 divergências** nos mesmos campos |
| Inspeção do XML do gráfico corrigido | X embaixo, Y à esquerda, cruzamento no mínimo, caches X/Y 297 pontos |
| Checagem de integridade ZIP e manifesto | Realizada na embalagem; SHA-256 documentados no manifesto |

O novo XLSX entregue foi **reproduzido dos arquivos CSV/XLSX reais fornecidos pelo operador**, preservando metadados da exportação anterior. Não foi recuperado novamente do ESP32, e nenhuma medição foi feita nesta revisão. Os testes GUI no contêiner não substituem a abertura em Excel Windows.

## 4. Limitações e próximo aceite

- Falta o operador abrir o `.xlsx` corrigido em **Microsoft Excel Windows**, verificar a curva e confirmar se a apresentação ficou adequada.
- Falta executar um novo **Salvar Excel** pela USB 05 v0.1.1 no Windows após recuperar o ensaio histórico e comparar com o CSV.
- Metrologia segue pendente por indisponibilidade da célula de 20 kg, ainda sem diagnóstico de fios/sensor. Não usar resultados como força validada.
- O CRC independente a partir de dump binário LittleFS não foi realizado; a integridade por bloco é a reportada pelo firmware.

**Recomendação:** submeter esta correção USB 05 v0.1.1 à coordenação após aceitação visual do operador. Não iniciar USB 06 automaticamente.
