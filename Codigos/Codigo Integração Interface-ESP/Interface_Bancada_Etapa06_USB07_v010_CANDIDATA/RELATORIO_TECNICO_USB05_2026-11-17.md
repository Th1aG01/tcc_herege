# RELATÓRIO TÉCNICO — USB 05 v0.1

**TCC:** Bancada de Medição de Empuxo BRAVO/UNIVAP  
**Data:** 17/11/2026  
**Objetivo:** Consolidação da exportação de ensaios recuperados do ESP32 e adição de Excel editável.  
**Linha de base:** Checkpoint 11 — USB 04 v0.1 aprovada com ressalvas.  
**Firmware de referência:** ESP32 V0.17.1 R1; LittleFS interno; USB JSON v2; formato de ensaio 3 — **não modificado**.  
**Interface de entrega:** Etapa 06 / USB 05 v0.1.  
**Classificação:** IMPLEMENTADO / VALIDADO EM SOFTWARE; **VALIDAÇÃO FÍSICA USB 05 PENDENTE**.

## 1. Base e auditoria inicial

O arquivo de origem da interface foi `Interface_Bancada_Etapa06_USB04_v01(2).zip`, hash SHA-256 `13174697ee8bc91f86b55a9c186bbdeca3c97e3e072861aa9f42066ce41f8cf9`, coincidente com o Checkpoint 11.

Auditoria do conteúdo real antes de editar:

- `catalogo_usb.py`: `Recuperacao` mantém slots por índice, inclusive inválidos, e `dados()` é a fonte comum das exportações. As funções `exportar_csv`/`exportar_json` estavam implementadas.
- `memoria_usb.py`: a aba real já permite consulta do catálogo, recuperação completa e exportações CSV/JSON. Essas exportações anteriores são síncronas.
- `main.py`: aquisição, STATUS, tara/calibração e gráfico USB ao vivo; não necessita alterações.
- `grafico.py`/`memoria.py`/`dados_memoria.py`: visualização de histórico **demonstrativo** separado da memória real.
- Nenhum exportador XLSX ou dependência Excel foi localizado no pacote USB 04.

**Conclusão:** a mudança necessária é localizada na interface Python, sem necessidade de reescrever fluxos ou tocar firmware.

## 2. Arquivos alterados e adicionados

### Alterados em relação à USB 04

- `memoria_usb.py`: botão **Salvar Excel**, execução do XLSX em thread de trabalho, comunicação com Tk via fila e `after`, controles desabilitados enquanto exporta; área de botões responsiva. CSV/JSON preservados.
- `LEIA_ME.md`: seção inicial USB 05, instalação, execução, distinção entre leitura não calibrada e medição física.
- `VERSAO.txt`: identificação USB 05 v0.1.

### Adicionados

- `exportacao_excel.py`: criação XLSX editável com `openpyxl` a partir de `Recuperacao.dados()`.
- `requirements-usb05.txt`: `pyserial>=3.5,<4` e `openpyxl>=3.1,<4`.
- `test_usb05.py`: oito testes de software do exportador.
- `test_gui_usb05.py`: três testes de interface Tk e exportação em thread.
- `USB05_ALTERACOES.md`, `USB05_VALIDACAO.md`, `USB05_TESTES_EXECUTADOS.txt`, `SHA256_ARQUIVOS_USB05.txt`: rastreabilidade, roteiro, evidências de software e hashes.
- `USB05_EXEMPLO_SINTETICO_297.xlsx`: arquivo Excel ilustrativo com **dados fabricados exclusivamente para software**, não medição física. O nome/identificação/observações da planilha registram esse fato.

**Preservados sem modificação:** `catalogo_usb.py`, `comunicacao_usb.py`, `aquisicao_usb.py`, `main.py`, gráficos e perfis existentes, testes USB 01–04 e todos os demais recursos de aquisição e armazenamento. Nenhum arquivo do firmware foi alterado ou incluído como versão modificada.

## 3. Resultado funcional do XLSX

Três planilhas:

1. **Informações do ensaio**: identificação, nome, data quando existente, duração, condição, motivo, confirmação de fechamento, coeficiente, quantidade de registros, validade, estado da integridade reportado pelo firmware, observações e metadados adicionais. Detecta e relata índice duplicado, lacuna ou desordem na estrutura local sem descartar linhas. Informações ausentes são marcadas como **não informado**.
2. **Amostras**: preserva a ordem original, índice, `valida`, `tempo_ms`, `empuxo_kgf` (nome original do campo, sempre acompanhado de aviso **LEITURA NÃO CALIBRADA**), `codigo`, `origem`, `descricao` e quaisquer campos adicionais; sem inventar tempos ou leituras para amostras inválidas.
3. **Gráfico temporal**: gráfico Excel de dispersão XY **editável**, com X = `tempo_ms` e Y = campo numérico original, rotulado **Leitura não calibrada × Tempo**. Em ausência de amostras válidas, informa indisponibilidade do gráfico.

Exportação estritamente local. Uma recuperação integral é pré-condição; XLSX é escrito em arquivo temporário e movido para o destino apenas após salvamento bem-sucedido. Não houve comandos novos de exclusão, formatação, motor, LoRa ou escrita LittleFS.

## 4. Testes automatizados executados

**Ambiente:** Python 3.13.5, Linux, Xvfb, `openpyxl 3.1.5`; **sem ESP32 físico conectado**.

| Comando/conjunto | Resultado |
|---|---:|
| `python -m unittest -q test_usb01.py test_usb02.py test_usb03.py test_usb04.py test_usb05.py` | **63/63 OK** |
| `xvfb-run -a python -m unittest -q test_gui_usb02.py test_gui_usb03.py test_gui_usb04.py test_gui_usb05.py` | **15/15 OK** |
| `python -m compileall -q .` | **sem erros** |
| **Total** | **78/78 OK** |

Testes novos: geração de 297 registros sintéticos; comparação linha a linha CSV/JSON/XLSX (fixture sintética menor), indices contínuos, tempos preservados, gráfico nativo com referências às colunas, metadados, registros inválidos reportados, lacunas/duplicatas, arquivo vazio, condição `incompleto`, bloqueio de recuperação parcial, textos iniciados em `=` tratados como texto, preservação de arquivo anterior em falha e interface sem bloqueio observável durante gravação. A interface foi verificada com serial simulada ou desconectada, sem acesso ao ESP32. 

O exemplo de 297 linhas é **SINTÉTICO**: índices 1–297, `tempo_ms` de 0 a 29.600 em passos de 100, valores fictícios progressivos. **Não corresponde** ao ensaio histórico real com 0–27.964 ms.

## 5. Histórico real e limites

O Checkpoint 11 documenta o CSV do ensaio físico `778D1746CF2931CC-1` com 297 registros, tempo 0–27.964 ms, sem lacunas e com `coeficiente=1`. Seu hash original informado é `57447a9c0771b913187cdadc27ba2e012c02bed78d80f979aea0fcbd5c301222`. Porém, **não foi possível obter os bytes do CSV original neste ambiente**. Assim, não foi feita comparação material entre o XLSX e esse CSV real, nem foi gerado um Excel com valores físicos autênticos. Essa comprovação fica pendente, sem criar resultados fictícios.

Também pendentes: execução da nova exportação na máquina Windows com ESP32 real, verificação visual no Microsoft Excel, desconexão/reconexão física durante leitura, recalcular CRC a partir de dump binário, validação da célula de carga, calibração metrológica e ensaio físico adicional. A célula de 20 kg está com suspeita de falha nos fios ou sensor e não foi utilizada. Qualquer sinal de `calibracao.valida` do firmware significa apenas aceitação operacional do coeficiente, não validação metrológica.

## 6. Instruções para o operador

No Windows, extraia o ZIP completo; na pasta da interface execute:

```bat
py -3 -m pip install -r requirements-usb05.txt
INICIAR.bat
```

Na aba **Memória de testes > ESP32 · LittleFS real**, selecione um ensaio recuperado completamente e clique **Salvar Excel**. Consulte `USB05_VALIDACAO.md` para comparar arquivos de um mesmo ensaio. Não apague registros originais. Mantenha motor e ignição fisicamente desconectados. Para regressões, ver `LEIA_ME.md`.

## 7. Encaminhamento à coordenação

Solicito avaliação da USB 05 v0.1 para formação do **Checkpoint 12**. A entrega pode ser classificada como **implementada e validada em software**, não como Excel comprovado fisicamente nem como sistema metrologicamente calibrado. A etapa seguinte não foi iniciada.
