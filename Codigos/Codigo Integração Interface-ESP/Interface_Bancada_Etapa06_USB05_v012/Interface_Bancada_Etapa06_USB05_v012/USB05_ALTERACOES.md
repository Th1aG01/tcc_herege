# USB 05 v0.1 — Consolidação e exportação Excel

**Data:** 17/11/2026. **Base:** USB 04 v0.1, aprovada com ressalvas no Checkpoint 11. **Firmware:** V0.17.1 R1, inalterado. **Status:** implementado e validado em software; validação física da USB 05 pendente.

## Auditoria anterior à implementação

- `catalogo_usb.py` oferece `Recuperacao.dados()` e as exportações `exportar_csv` e `exportar_json`, com proteção contra recuperações incompletas e retenção de amostras de CRC inválido.
- `memoria_usb.py` já integra a recuperação completa por blocos e as ações locais CSV/JSON, antes executadas diretamente na thread Tk.
- `main.py` cuida da aquisição USB e de gráfico ao vivo; `grafico.py`, `dados_memoria.py` e `memoria.py` cuidam do histórico *demonstrativo*, não da recuperação LittleFS.
- Não havia exportador XLSX nem dependência para Excel nos requisitos da USB 04.

## Modificações localizadas

1. **Novo `exportacao_excel.py`:** workbook openpyxl com três planilhas; metadados completos disponíveis, avisos de calibração não validada, amostras na ordem original, detecção explícita de índice duplicado/lacuna/desordem, preservação de slots inválidos/diagnósticos, gráfico XY editável com `tempo_ms` no eixo X e campo original `empuxo_kgf` no eixo Y, rotulado como leitura não calibrada. Textos iniciados com `=` são gravados como texto, não fórmula. Arquivo XLSX salvo via arquivo temporário no mesmo diretório, com substituição atômica após sucesso.
2. **`memoria_usb.py`:** terceiro botão **Salvar Excel** e execução exclusiva do exportador XLSX em thread local. Acesso a Tk só na thread principal, por fila + `after`. Desabilita ações de memória durante a exportação, sem enviar comandos USB.
3. **Novo `requirements-usb05.txt`:** `openpyxl` e `pyserial`.
4. **Novos `test_usb05.py` e `test_gui_usb05.py`:** casos de integridade, 297 slots sintéticos, CRC reportado inválido, arquivo vazio/incompleto, comparação CSV/JSON/XLSX, fórmula maliciosa em texto, arquivo de saída preservado em erro, GUI responsiva, cancelamento e falha de exportação.
5. **Documentação:** `LEIA_ME.md`, `VERSAO.txt`, este registro, resultado de testes e manifesto SHA-256.

## Limites e semântica

- Os valores da coluna `empuxo_kgf` são os **valores numéricos originais informados pelo firmware**. O nome do campo é legado do protocolo; **não indica calibração física comprovada**. Nenhuma conversão, arredondamento deliberado, interpolação ou alteração no ESP32 é realizada. O Excel pode limitar a precisão de números maiores que 15 dígitos, limitação própria do formato.
- A recuperação completa permanece obrigatória para iniciar qualquer exportação. Uma inconsistência de índice em um objeto local adulterado é identificada no XLSX sem ocultar as linhas, mas um erro de recuperação real é rejeitado pela validação da USB 04 antes da exportação.
- As funções CSV/JSON existentes não foram modificadas. A exportação XLSX ocorre fora da thread GUI; CSV/JSON mantêm o comportamento original da USB 04.
- No exemplo sintético, a origem e o nome do ensaio sinalizam explicitamente que **nenhuma medição física ocorreu**.
- O acesso aos bytes originais do histórico `778D1746CF2931CC-1.csv` não estava disponível no contêiner desta etapa, embora sua existência e SHA-256 sejam mencionados no Checkpoint 11. Não houve reconstrução de medições a partir de estatísticas. A comparação com esse CSV real e a execução física do XLSX permanecem pendentes.

## Fora do escopo e arquivos preservados

Firmware ESP32, protocolo USB, LittleFS, `catalogo_usb.py`, `comunicacao_usb.py`, `main.py`, aquisição, tara, calibração, ignição, motor, LoRa, Flash externa e históricos do ESP32: **não modificados**. Nenhum comando de exclusão ou formatação foi acrescentado.


## Correção localizada USB 05 v0.1.1 (17/11/2026)

A partir de dois arquivos reais enviados pelo operador, CSV e XLSX do ensaio `778D1746CF2931CC-1`, foi identificada a posição incorreta do eixo horizontal do gráfico (`axPos=l` em ambos os eixos), ausência de cache numérico no gráfico e uma apresentação de metadados pouco legível. A correção modifica apenas `exportacao_excel.py`, o texto da versão em `main.py` e documentação/testes.

O novo arquivo apresenta um resumo em linguagem operacional, diagnóstico separado e rastreabilidade técnica no fim da primeira aba. A tabela apresenta cabeçalhos legíveis e mantém cada valor e seu índice sem modificação. O gráfico de dispersão conecta os pontos pelo tempo real em ms, com eixo horizontal embaixo, vertical à esquerda, cruzamento nos mínimos, linha sem marcadores e caches numéricos explicitamente preenchidos. Slots inválidos permanecem na tabela e são omitidos do gráfico sem interpolação.

O ensaio físico histórico contém 297 registros; a comparação automática CSV versus XLSX original e corrigido resultou em **0 divergências** em índice/validade/tempo/leitura. Esses valores não são calibrados fisicamente. O arquivo XLSX corrigido foi gerado a partir dos dois arquivos locais enviados, **sem nova leitura física do ESP32**.

Regressão da v0.1.1: 66 testes de lógica/USB (55 anteriores + 8 USB05 + 3 novos de gráfico), 15 testes da GUI em Xvfb, `compileall` sem erros. Firmware, protocolo, recuperação e exportação CSV/JSON inalterados.
