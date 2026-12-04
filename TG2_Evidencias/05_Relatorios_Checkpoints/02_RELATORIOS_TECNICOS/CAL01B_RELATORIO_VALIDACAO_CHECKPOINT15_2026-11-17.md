# TCC BRAVO/UNIVAP — CAL 01B: revalidação de compilação da EXP1

**Data:** 17/11/2026  
**Linha-base:** Checkpoint 14 — CAL 01 v0.1.0 Python (aprovada em software, com ressalvas)  
**Firmware oficial:** ESP32 V0.17.1 R1 — **congelado**  
**Firmware analisado:** V0.17.2-CAL01B-EXP1 — **experimental e não autorizado para gravação**  
**Classificação deste relatório:** validação documental e estática **CONCLUÍDA**; validação C++ funcional e compilação ESP32 **BLOQUEADAS POR AMBIENTE**.  
**Decisão técnica:** manter EXP1 como candidato, sem avançar para upload ou integração Python real.

## 1. Objetivo e limites

Reproduzir a verificação estática da expansão diagnóstica do HX711, tentar compilar/executar os testes C++17 com **ArduinoJson 7.4.2 verdadeiro** e ASan/UBSan e compilar o binário ESP32 sem gravar qualquer dispositivo. Não foram solicitadas nem executadas alterações de escopo, ensaios de motor, operações em LittleFS, calibração física, uso da célula de 20 kg suspeita ou integração Python.

## 2. Linhas-base e integridade conferidas

| Item | Evidência desta execução |
|---|---|
| R1 original, ZIP enviado como `(7).zip` | SHA-256 `0c077d4e5c61982fb58cc73fb96214bb412a03a6369b5f125acaa7f404a4b3af` — **igual ao hash oficial** |
| Outra cópia R1 `(6).zip` disponível na sessão | Mesmo SHA-256, conferido diretamente; mantida intocada |
| EXP1 entregue | SHA-256 `d21fde8fc8c76874496bb4f59b088caa807779f22df95d0f28b019a035f1aacd` — **inalterado** |
| Integridade de compactação | ZIP R1 e ZIP EXP1: nenhum arquivo corrompido (`ZipFile.testzip()`) |
| `SHA256_ARQUIVOS_CAL01B.txt` | **171/171 hashes corretos**; manifesto atual da EXP1 |
| `SHA256SUMS.txt` | **Histórico do R1**, com 155 entradas ainda correspondentes à EXP1 e **8 entradas diferentes**; NÃO usar como manifesto atual |
| Inventário dos ZIPs | R1: 165 arquivos; EXP1: 172; **8 modificados, 7 acrescentados, nenhum removido** |

Os oito arquivos modificados em relação ao R1 são: `Bancada_Empuxo_V0_17/Bancada_Empuxo_V0_17.ino`, `COMANDOS_E_TESTES.md`, `LEIA_ME.md`, `PROTOCOLO_USB.md`, `VALIDACAO.md`, `VERSAO.txt`, `validacao_nativa/run_tests.py` e `validacao_nativa/test_firmware.cpp`.

Os sete arquivos acrescidos pela EXP1 são: `CAL01B_DIFF_CODIGO.patch`, `CAL01B_RELATORIO_TECNICO.md`, `CAL01B_ROLLBACK_R1.md`, `CAL01B_TESTES_EXECUTADOS.txt`, `CAL01B_VALIDACAO_E_EXECUCAO.md`, `SHA256_ARQUIVOS_CAL01B.txt` e `validacao_nativa/test_cal01b_static.py`.

Os cabeçalhos operacionais `Armazenamento.h`, `ComandosArmazenamento.h` e `TransferenciaLoRa.h`, assim como os documentos `PROTOCOLO_LORA.md` e `FORMATO_E_RECUPERACAO.md`, foram comparados com o R1 **byte a byte e preservados**. Essa comparação não equivale à prova funcional do sistema.

## 3. Ambiente, tentativas e resultados REAIS

**Ambiente:** Linux, `g++` 14.2.0, Python 3; ZIPs inspecionados em pasta separada. Não houve uso de ESP32 físico.

| Verificação | Executado? | Resultado real |
|---|---|---|
| Hash SHA-256 e integridade dos ZIPs | Sim | Conforme (ver seção 2) |
| Suíte estática `CAL01B_R1_ZIP=... python -m unittest -v validacao_nativa.test_cal01b_static` | Sim | **15/15 aprovados** (log `static.log`) |
| `python -m py_compile validacao_nativa/run_tests.py` | Sim | Sem erros |
| `python -m compileall -q validacao_nativa` | Sim | Sem erros |
| Inventário do executor C++ | Sim | **174 cenários distintos** referenciados em `test_firmware.cpp`: 141 R1 + 33 `hx_*` |
| Verificação de ASan/UBSan em `g++` com programa C++ independente | Sim | Executável mínimo compilado e executado (NÃO é teste do firmware) |
| Compilação de `test_firmware.cpp` com `g++` e flags ASan/UBSan | **Tentada** | **Falhou ao carregar dependência**: `fatal error: ArduinoJson.h: No such file or directory` |
| Obtenção externa de ArduinoJson 7.4.2 | Tentada | Não disponível neste ambiente; nenhuma biblioteca substituta foi utilizada |
| Execução dos 141 cenários históricos com EXP1 | Não | **BLOQUEADOS**, runner não compilado |
| Execução dos 33 cenários CAL 01B com EXP1 | Não | **BLOQUEADOS**, runner não compilado |
| `measureJson()` real / serialização real de STATUS e evento com 32 pares | Não | **BLOQUEADO**, sem ArduinoJson |
| Arduino IDE/arduino-cli, core/toolchain ESP32 no ambiente | Pesquisado | **Não encontrados** |
| Compilação cruzada ESP32 e medidas reais de flash/RAM | Não | **BLOQUEADA**, sem toolchain ESP32 |
| Gravação no ESP32, ensaio, calibração e teste de HX711 físico | Não | Proibidos nesta etapa e não executados |

**Interpretação obrigatória:** os arquivos históricos `*.jsonl`, `resultados.json` e relatórios legados dentro do ZIP **não** demonstram execução da EXP1. `15/15` significa apenas testes *estáticos*. Não se pode concluir `174/174` nem alegar compilação para ESP32.

### 3.1 Testes estáticos reexecutados

Todos os seguintes testes retornaram `ok` nesta execução:

1. `test_apenas_um_ramo_consume_conversao`
2. `test_cabecalhos_armazenamento_radio_imutaveis`
3. `test_captura_nao_emite_amostra_de_ensaio`
4. `test_comandos_exatamente_os_autorizados`
5. `test_formato_documento_imutavel`
6. `test_limite_json_ilustrativo`
7. `test_pinos_inalterados`
8. `test_protecao_retencao_terminais`
9. `test_protocolo_lora_documento_imutavel`
10. `test_quantidade_limites_tempo`
11. `test_retentativa_e_identidade`
12. `test_sem_persistencia_nas_novas_rotinas`
13. `test_testes_legados_preservados`
14. `test_versao_experimental_e_protocolo`
15. `test_zip_origem_hash_conferido`

O teste ilustrativo em Python calculou **914 bytes** para um JSON de 32 pares com números extremos. **Esse número NÃO foi medido com ArduinoJson no ESP32 e NÃO comprova** o tamanho do objeto real `STATUS`, espaço de fila serial ou consumo de RAM.

## 4. Limitações e riscos prioritários

**Impedimentos de aceite operacional (P1):**

- **Sem compilação C++ real:** ainda não há comprovação de que toda a EXP1 compila com ArduinoJson 7.4.2 e seus tipos/API.
- **Sem 174 regressões executadas:** não há comprovação executável dos casos de 5/12/32 amostras, valores extremos, leitura única, concorrência, cancelamento, timeout, replay, IDs e preservação de calibração.
- **Sem análise real de serialização e filas:** medir `measureJson()` e bytes emitidos para `STATUS` completo e evento HX711 extremo; comprovar limite de **1.536 bytes**, fila de **8.192 bytes**, cache de **8 registros** e retenção/reenvio com `availableForWrite()=0`.
- **Sem compilação ESP32:** requisitos de placa, versões de bibliotecas, core, partições e uso de flash/RAM ainda não foram conferidos pelo compilador-alvo. **Não é seguro autorizar upload antes da compilação.**

**Riscos residuais (P2):**

- Eventos não possuem confirmação de entrega ponta a ponta; o mesmo ID pode permitir replay apenas durante a sessão/cache apropriado. Após reset, o host precisa reidentificar a sessão. Falta ensaio real de congestão/desconexão.
- A leitura normal e a captura parecem compartilhar o consumo no `loop()`, mas a exclusividade ainda precisa de execução instrumentada com a biblioteca real e análise de timing.
- Leituras do HX711 sem conversão válida por 2.000 ms podem acionar o tratamento antigo de falha do sensor e invalidar a tara; isso é comportamento legado, não validação física da captura.
- O R1 e a EXP1 não devem ser confundidos com testes físicos de integridade do LittleFS. A ausência de alteração textual nos cabeçalhos e de escrita nas rotinas novas não prova ausência absoluta de regressão até os testes C++.
- A preservação de ensaios no armazenamento durante **futuro upload** depende do esquema de partições, da opção de apagar flash e de backups; não está garantida apenas por rollback do aplicativo.

## 5. Alterações nesta rodada

**Código e documentação do firmware EXP1: NENHUMA alteração.** A inspeção não justificou uma correção localizada comprovada por regressão executada; sem ArduinoJson 7.4.2 real, não seria possível validar com segurança alterações C++. O ZIP `V0.17.2-CAL01B-EXP1` permanece exatamente como foi entregue à coordenação, e o R1 permanece intacto.

Foram produzidos **somente artefatos independentes de auditoria**: este relatório, logs de testes/compilação, inventário comparativo, instruções para conclusão em ambiente com dependências e manifesto das evidências. Não foi criado um EXP2, não foram feitas alterações em pinagem, LoRa, LittleFS, formato 3, calibração, tara, aquisição ou Python.

## 6. Roteiro reproduzível de conclusão (sem upload)

1. Preparar uma pasta de testes **fora** dos ZIPs oficiais. Extrair EXP1 e guardar o R1 íntegro. Conferir SHA-256.
2. Instalar ArduinoJson **7.4.2 oficial**, em pasta de dependências separada (sem mocks substituindo a biblioteca). Confirmar o caminho real de `ArduinoJson.h`. Fonte: distribuições oficiais do ArduinoJson/Arduino Libraries.
3. Em Linux/WSL com `g++` C++17 e Python 3, executar:

```bash
cd /caminho/EXP1_extraido
export CAL01B_R1_ZIP='/caminho/R1_original.zip'
python3 -m unittest -v validacao_nativa.test_cal01b_static

g++ -std=c++17 -Wall -Wextra -Werror -pedantic \
  -fsanitize=address,undefined -fno-omit-frame-pointer -g -no-pie \
  -Ivalidacao_nativa/mocks -I/caminho/ArduinoJson-7.4.2/src \
  validacao_nativa/test_firmware.cpp -o validacao_nativa/test_firmware

python3 validacao_nativa/run_tests.py
```

4. Confirmar **141 regressões + 33 testes CAL 01B**, todos em EXP1, sem falhas ASan/UBSan. Reexecutar toda a suíte após qualquer correção localizada. Medir JSONs reais extremos e registrar os bytes/tamanho de programa.
5. No Windows, com a **mesma configuração FQBN/core, bibliotecas, opções de partição e definições da R1**, abrir `Bancada_Empuxo_V0_17.ino` na Arduino IDE 2 e usar **Verificar/Compilar**, **nunca Carregar/Upload**. Anotar versões, tamanho de programa e memória reportados e avisos. Se o comando `arduino-cli` estiver configurado, usar `arduino-cli compile --fqbn <FQBN_CONFERIDO_NA_R1> <PASTA_DO_SKETCH>` e as mesmas opções de build/partições da R1. Não presumir partição padrão nem alterar o esquema para facilitar a compilação.
6. Revisar os logs, corrigir somente problemas localizados do experimental, caso apareçam, com nova versão EXP2 claramente identificada, diff, hashes e regressão; submeter à coordenação.

**Nunca usar a célula de 20 kg suspeita; motor e ignição desconectados.** A calibração física e a fonte USB Python real permanecem fora deste ciclo.

## 7. Rollback e conclusão

A restauração futura autorizada deve usar o ZIP R1 com SHA-256 `0c077d4e5c61982fb58cc73fb96214bb412a03a6369b5f125acaa7f404a4b3af`, configuração de placa, partições e bibliotecas original; **não executar `erase-all` nem formatar LittleFS**, e manter backup dos registros históricos. Esta rodada **não executou** qualquer restauração porque não houve gravação.

**Parecer para coordenação / Checkpoint 15:** a EXP1 pode continuar como **candidato de código para avaliação**, pois a integridade e a auditoria estática foram reproduzidas. **NÃO recomendar aprovação funcional, compilação ESP32, upload físico ou integração Python** até comprovar testes C++ e compilação-alvo. Nenhuma calibração física foi realizada. 
