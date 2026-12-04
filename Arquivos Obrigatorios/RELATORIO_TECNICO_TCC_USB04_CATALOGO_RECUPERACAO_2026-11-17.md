# RELATÓRIO TÉCNICO — INTEGRAÇÃO USB 04

**Projeto:** TCC — Bancada de Medição de Empuxo BRAVO / UNIVAP  
**Data de consolidação:** 17/11/2026  
**Etapa:** USB 04 v0.1 — Catálogo LittleFS e recuperação não destrutiva  
**Linha de base da interface:** USB 03 v0.1.1 (Checkpoint 10)  
**Firmware:** ESP32 V0.17.1 R1 (LittleFS interno, arquivos formato 3, USB JSON v2) — **inalterado**  
**Parecer:** **APROVAÇÃO FUNCIONAL RECOMENDADA COM RESSALVAS**, sujeita ao registro no checkpoint de coordenação.

## 1. Objetivo e escopo

Implementar a consulta de espaço, o catálogo de ensaios, a visualização de metadados e a recuperação integral em blocos dos registros gravados autonomamente no ESP32. Integrar essa recuperação à interface Python sem bloquear o Tkinter e permitir exportações locais CSV/JSON. Preservar todos os arquivos do ESP32, as etapas USB 01–03 e a trava operacional da USB 03 v0.1.1.

Não pertencem a esta etapa exclusão, formatação, migração de partição, recalibração, ignição, controle de motor, recepção LoRa, Excel ou análise metrológica.

## 2. Referências e integridade

| Artefato | Referência/resultado |
|---|---|
| Firmware de referência | `Bancada_Empuxo_V0_17_R1_Correcao_Fechamento_LittleFS(3).zip` — SHA-256 `0c077d4e5c61982fb58cc73fb96214bb412a03a6369b5f125acaa7f404a4b3af` |
| Interface base | `Interface_Bancada_Etapa06_USB03_v011(2).zip` — SHA-256 `65e72596210b7c1a925a84d8cfe85a30e6bc1b3e7207c253dd23be84eae76034` |
| Interface entregue | `Interface_Bancada_Etapa06_USB04_v01.zip` — SHA-256 `13174697ee8bc91f86b55a9c186bbdeca3c97e3e072861aa9f42066ce41f8cf9` |
| Integridade do pacote | `unzip -t`: sem erros; manifesto USB 04: **51/51 entradas válidas** (52 arquivos no ZIP, incluindo o próprio manifesto) |
| Registro físico analisado | `ensaio_778D1746CF2931CC-1.csv` — SHA-256 `57447a9c0771b913187cdadc27ba2e012c02bed78d80f979aea0fcbd5c301222` |

A comparação binária de arquivos entre USB 03 v0.1.1 e USB 04 v0.1 mostrou **quatro arquivos preexistentes alterados**, **11 arquivos adicionados** e **nenhum removido**. O firmware não integra o ZIP de mudanças Python e não foi modificado.

## 3. Modificações implementadas

| Arquivo | Mudança efetiva |
|---|---|
| `comunicacao_usb.py` | Adicionados comandos `ESPACO`, `LISTAR_ENSAIOS`, `CONSULTAR_ENSAIO`, `LER_AMOSTRAS` no worker serial, com validação de sessão/IDs, timeouts, retransmissão do mesmo pedido, paginação por cursor/revisão, correlação do evento `LISTA_ENSAIOS` e cancelamento seguro de resultados parciais em falha/desconexão. |
| `catalogo_usb.py` (novo) | Valida catálogo, detalhes e blocos (ID, limites, ordem, `bloco_id`, `indice`, `proximo`, `fim`, `valida` e `erros`); mantém slots inválidos explicitamente, sem inventar valores; implementa exportação integral CSV/JSON. |
| `memoria_usb.py` (novo) | Cria subaba real LittleFS para consultar espaço, listar ensaios, abrir detalhes, recuperar amostras, acompanhar progresso e exportar; faz prévia tabular limitada para arquivos grandes sem truncar exportação. |
| `main.py` | Liga fila/eventos USB à nova subaba; mantém a memória demonstrativa em `Exemplos (demonstração)`; torna o comando visual de motor indisponível. |
| `LEIA_ME.md` e `VERSAO.txt` | Atualização de descrição, instruções e identificação da versão. |
| `test_usb04.py` / `test_gui_usb04.py` (novos) | Acrescentados 14 testes de protocolo/modelos e 3 testes Tkinter, além de toda a regressão anterior. |
| Outros arquivos adicionados | `requirements-usb04.txt`, `USB04_ALTERACOES.md`, `USB04_VALIDACAO.md`, `USB04_TESTES_EXECUTADOS.txt`, `USB04_DIFF_CODIGO.patch`, relatório de implementação e manifesto SHA-256. |

**Preservados sem alteração de código:** `aquisicao_usb.py`, `calibracao.py`, `perfis_calibracao.py`, `grafico.py`, `memoria.py`, `dados_memoria.py` e os módulos/testes das etapas anteriores. Não há função USB04 de exclusão ou formatação; arquivos reais não são modificados pelo fluxo de recuperação.

## 4. Arquitetura e critérios de segurança

O Tkinter solicita ações ao **worker USB** por fila; o worker envia comandos JSON v2 e recebe respostas/eventos sem bloquear a GUI. O modelo `catalogo_usb.py` verifica a coerência dos blocos; `memoria_usb.py` apenas exibe e exporta a recuperação completa. A listagem usa páginas de até quatro entradas; a leitura de amostras usa **no máximo quatro slots por requisição**, preservando índices e tempos `tempo_ms` do ESP32.

O fluxo de catálogo é bloqueado quando há aquisição ativa/incerta, falta de sessão ou estado operacional incompatível. A resposta `aceito` não é tratada como página concluída. Catálogo com revisão alterada sofre reinício limitado; falhas não produzem recuperação falsamente completa. Arquivos concluídos, incompletos e legados permanecem distinguíveis; registros não suportados não são apagados.

**Importante:** o software não recalcula CRC a partir do arquivo binário LittleFS. Os estados de `valida`/`erros` representam o retorno do firmware e passam por verificações de consistência lógica no Python. O coeficiente de teste `1 contagem/kgf` **não** constitui calibração metrológica.

## 5. Testes de software — reexecução nesta consolidação

| Verificação executada | Ambiente | Resultado |
|---|---|---|
| `python -m unittest -q test_usb01.py test_usb02.py test_usb03.py test_usb04.py` | Python 3.13.5, Linux, serial simulada | **55/55 OK**: 11 USB01 + 16 USB02 + 14 USB03 + 14 USB04 |
| `xvfb-run -a python -m unittest -q test_gui_usb02.py test_gui_usb03.py test_gui_usb04.py` | Python 3.13.5, Xvfb/Tkinter | **12/12 OK**: 3 USB02 + 6 USB03 + 3 USB04 |
| `python -m compileall -q .` | Código da USB 04 extraído do ZIP | **Sem erros de sintaxe** |
| Conferência de SHA-256 | `SHA256_ARQUIVOS_USB04.txt` | **51/51 correspondências** |
| Integridade ZIP (`unzip -t`) | Pacote entregue | **Sem falhas de compactação/CRC do ZIP** |

**Total: 67/67 testes automatizados aprovados.** Essa bateria inclui catálogo vazio, uma e várias páginas, alteração de revisão, limites e ordem dos índices, recuperação de 0/1/4/5/8/9/297 slots simulados, blocos com tamanho variável, CRC inválido reportado, arquivo incompleto/legado, erro de catálogo, timeout/retransmissão, desconexão/reconexão, bloqueio durante aquisição, exportação e isolamento das ações de motor/exclusão. Os mocks **não substituem** testes físicos na porta COM Windows nem verificam o CRC binário original.

## 6. Testes físicos — evidências do operador (17/11/2026)

### 6.1. Catálogo e espaço LittleFS

A captura `image(20261117-170410).png` mostra a subaba real listando **oito arquivos** na revisão **1**. A consulta apresenta **1.441.792 bytes totais**, **245.760 bytes usados**, **1.196.032 bytes livres** e **8.192 bytes de reserva**. Isso corresponde a aproximadamente **17,05% de ocupação**, com os dados históricos visíveis e sem comando de apagamento na interface real.

### 6.2. Seleção, metadados e recuperação

Na captura `image(20261117-170918).png`, o ensaio `778D1746CF2931CC-1` aparece como `concluido`, formato **3**, **297 slots**, data `2026-11-16`, rodapé presente, coeficiente registrado `1 contagem/kgf` e motivo de fechamento `COMANDO_FINALIZAR`.

Na captura `image(20261117-170946).png`, a interface informa **“Recuperação completa: 297 slots; CRC inválido: 0. Dados originais preservados no ESP32.”** As opções `Salvar CSV` e `Salvar JSON` aparecem habilitadas. A existência do botão JSON **não comprova sua execução física**; essa exportação continua pendente de evidência.

### 6.3. Auditoria independente do CSV exportado

Foi lido o arquivo CSV enviado pelo operador usando `csv.DictReader` com separador `;` e codificação UTF-8 com BOM. O resultado não depende de contadores da GUI:

| Propriedade analisada | Resultado |
|---|---|
| Identificador | `778D1746CF2931CC-1` em todas as linhas |
| Registros de dados | **297** |
| Índices | **1 a 297**, contínuos e na ordem |
| Lacunas / duplicações | **0 / 0** |
| Campo `valida` | **297** linhas `true` |
| Campos `tempo_ms` | **0 a 27.964 ms**, sem regressão temporal |
| Intervalo entre registros | média **94,47 ms**; mínimo **61 ms**, máximo **197 ms** |
| Fechamento | `fechamento_confirmado=True` em 297 linhas |
| Condição/formato | `concluido` / `3` |
| Coeficiente | `1 contagem/kgf` (provisório, não calibrado) |
| Coluna de metrologia | `nao_verificada_pela_interface` |

A dispersão de intervalos descreve **o arquivo recuperado**, não uma garantia de taxa de amostragem do hardware. Os valores de `empuxo_kgf` não são força metrologicamente calibrada, pois o fator utilizado é provisório.

### 6.4. Confronto com a USB 03

Na USB 03, a tela do ensaio de aproximadamente 28 segundos mostrava **297 amostras gravadas pelo ESP32** e **295 recebidas ao vivo pela GUI**. Na USB 04, os **297 índices** foram recuperados. Assim, a diferença de duas amostras ao vivo **não representa perda de dois slots no arquivo persistido**. Sem uma captura completa do fluxo USB ao vivo e comparação por índices, não é possível identificar exatamente quais mensagens ao vivo faltaram nem determinar a causa (início da transmissão, sobrecarga, descarte etc.).

### 6.5. Restrições da evidência física

A existência do CSV e sua consistência são evidência direta da exportação CSV e da recuperação por amostras. A ausência de exclusão automática foi observada na interface e é corroborada pelo código, mas a integridade completa dos bytes originais no ESP32 **não foi comparada** com um dump binário independente. Não há neste ciclo registro físico do tratamento de arquivos legados/incompletos, desconexão no meio de uma recuperação, exportação JSON ou recuperação após reset adicional.

## 7. Pendências e decisão

**Implementado:** consultas de espaço, catálogo, detalhes, leitura completa em blocos, preservação dos dados originais e exportação CSV/JSON local (código).  
**Validado em software:** 67/67 testes, sintaxe e integridade do pacote.  
**Validado fisicamente nos cenários documentados:** consulta a catálogo e espaço, identificação e detalhes do ensaio, recuperação dos 297 slots e exportação CSV.  
**Pendente de verificação física:** exportação JSON, arquivos legados/incompletos, reconexão durante leitura, falhas de CRC produzidas fisicamente, CRC independente do arquivo binário, regularidade temporal metrológica e calibração com cargas-padrão.

**Parecer técnico:** recomendar **APROVAÇÃO FUNCIONAL DA USB 04 COM RESSALVAS** como marco para o Checkpoint 11. O ESP32 V0.17.1 R1 permanece congelado. Manter os ZIPs, CSV exportado, capturas, relatório DOCX e Markdown no Git. Não promover a implementação a homologação integral nem retomar ignição ou Flash externa neste marco.

## 8. Fontes e evidências verificadas

- `CHECKPOINT_TCC_10_USB03_APROVADA_2026-11-17(1).md` e `PROMPT_CHAT_USB04_CATALOGO_RECUPERACAO_2026-11-17(1).md`.
- Firmware ZIP V0.17.1 R1; `PROTOCOLO_USB.md` e `FORMATO_E_RECUPERACAO.md`; ZIP da interface USB 03 v0.1.1 e ZIP da USB 04 v0.1.
- `RELATORIO_IMPLEMENTACAO_USB04_2026-11-17.md`, `USB04_ALTERACOES.md`, `USB04_TESTES_EXECUTADOS.txt`, `USB04_VALIDACAO.md`, testes `test_usb04.py`, `test_gui_usb04.py`.
- Capturas de catálogo, detalhes e recuperação (`image(20261117-170410).png`, `image(20261117-170918).png`, `image(20261117-170946).png`) e arquivo exportado `ensaio_778D1746CF2931CC-1.csv`.

*Nota de rastreabilidade:* os resultados de software foram reexecutados nesta consolidação; os ensaios físicos foram executados e compartilhados pelo operador, não reproduzidos pelo assistente em bancada.
