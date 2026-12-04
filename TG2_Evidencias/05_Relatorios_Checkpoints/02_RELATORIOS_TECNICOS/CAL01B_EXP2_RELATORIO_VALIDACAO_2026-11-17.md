# RELATÓRIO TÉCNICO — CAL 01B / EXP2

**Projeto:** TCC Bancada de Medição de Empuxo — BRAVO / UNIVAP  
**Data:** 17/11/2026  
**Base de coordenação:** Checkpoint 15 — EXP1 pendente de validação C++  
**Firmware oficial congelado:** V0.17.1 R1  
**Versão anteriormente analisada:** V0.17.2-CAL01B-EXP1  
**Nova versão experimental de correção:** **V0.17.2-CAL01B-EXP2**  
**Protocolo USB:** JSON v2; **LoRa:** BT/1; **armazenamento:** LittleFS formato 3.

## 1. Objetivo e limites da intervenção

Verificar a evidência de compilação Arduino IDE apresentada pelo operador, validar a implementação experimental com a biblioteca ArduinoJson 7.4.3 real, executar os 174 testes C++ existentes, corrigir somente defeitos identificados e preservar a versão oficial. Não houve conexão, upload, ensaio, calibração física, alteração de partições ou integração do Python com fonte HX711 real.

## 2. Arquivos conferidos e linha-base

- R1 original: `Bancada_Empuxo_V0_17_R1_Correcao_Fechamento_LittleFS(7).zip`, SHA-256 **`0c077d4e5c61982fb58cc73fb96214bb412a03a6369b5f125acaa7f404a4b3af`**. Coincide com a linha-base oficial.
- EXP1 original: `Bancada_Empuxo_V0_17_2_CAL01B_EXP1_2026-11-17.zip`, SHA-256 **`d21fde8fc8c76874496bb4f59b088caa807779f22df95d0f28b019a035f1aacd`**. Permanece inalterado.
- Biblioteca anexada: `ArduinoJson.zip`, SHA-256 **`4cba9e85d506265bebab9b1c6dd11e8088c9d1f4e96ba45310ed035372c6769c`**; `library.properties` confirma **ArduinoJson 7.4.3** e seu pacote contém `src/ArduinoJson.h`. Biblioteca extraída para pasta separada, não incorporada ao firmware.
- Firmware R1 e cabeçalhos `Armazenamento.h`, `ComandosArmazenamento.h` e `TransferenciaLoRa.h` não foram modificados. A comparação estática inclui verificação byte a byte destes cabeçalhos e de `PROTOCOLO_LORA.md`.

## 3. Evidência da compilação Windows

A captura disponibilizada pelo operador exibe a Arduino IDE **2.3.10**, placa **DOIT ESP32 DEVKIT V1** e o código identificado como `0.17.2-CAL01B-EXP1`, compilado com ArduinoJson 7.4.3. O painel de saída mostra:

| Recurso | Valor mostrado | Porcentagem mostrada |
|---|---:|---:|
| Programa | 397.188 bytes de 1.310.720 bytes | 30% |
| Variáveis globais | 63.252 bytes de 327.680 bytes | 19% |

Não há erro de compilação visível e o resumo de memória é evidência positiva de que o compilador/linker atingiu a etapa de geração de uso de memória. Entretanto, a captura ainda exibe a indicação de construção no rodapé e **não contém log verboso completo, confirmação final do processo, versão do core ESP32 ou esquema de partições**. Assim, a conclusão objetiva é **verificação ESP32 reportada pelo operador e corroborada pelo resumo apresentado, mas não reproduzida independentemente neste ambiente**. Não houve upload.

Esses números descrevem a **EXP1 mostrada na captura**, não constituem valores medidos para a EXP2. A EXP2 requer nova verificação na IDE antes de qualquer liberação de gravação.

## 4. Falha funcional identificada na EXP1 e correção na EXP2

### 4.1. Comandos HX711 rejeitados pelo validador USB

A primeira execução nativa contra a EXP1 revelou que os novos comandos não eram reconhecidos. A validação lexical anterior aceitava apenas letras `A`–`Z` e `_`, mas os nomes aprovados **`COLETAR_HX711_BRUTO`** e **`CANCELAR_COLETA_HX711`** incluem os algarismos `7`, `1` e `1`. A resposta era `COMANDO_INVALIDO` antes de chegar às rotinas de coleta.

**Correção única no código operacional:** no `Bancada_Empuxo_V0_17.ino`, passou-se a aceitar também os dígitos ASCII `0`–`9` na **validação do nome do comando**. O comprimento máximo de 24 caracteres, as letras maiúsculas e a rejeição de comandos não existentes permanecem ativos. Não foram adicionados comandos além dos dois autorizados nem alterados os campos ou a versão do protocolo JSON v2.

A correção é indispensável para executar os comandos já especificados e não interfere nos demais fluxos. A string da versão passou de `0.17.2-CAL01B-EXP1` para `0.17.2-CAL01B-EXP2` exclusivamente para identificação experimental.

### 4.2. Ajustes localizados no executor nativo

A análise também identificou expectativas/fixtures incorretas no `validacao_nativa/test_firmware.cpp`, ajustadas **sem modificar os módulos operacionais correspondentes**:

1. Duas construções `for` com instruções na mesma linha disparavam `-Wmisleading-indentation` sob `-Werror`. Foram adicionadas chaves explícitas sem mudar a sequência executada.
2. O cenário histórico `aq_finalizacao` esperava dois `flush()`, mas a implementação original **R1** executa três no cenário sintético (um periódico durante a aquisição e dois no encerramento). A mesma falha foi reproduzida com o R1 original sem alterações, compilado com ArduinoJson 7.4.3. Corrigiu-se a expectativa para três; nenhum `flush()` do firmware foi removido ou acrescentado.
3. `hx_parametros` esperava `PARAMETRO_INVALIDO` para todos os tipos inválidos; o envelope estrito já existente rejeita `true` e `null` como `JSON_INVALIDO`. O teste passou a conferir a distribuição correta e a ausência de coleta iniciada.
4. `hx_fila_bloqueada` preenchia a fila com 8.000 caracteres `X` e, no fim, exigia que todas as linhas emitidas fossem JSON válido. O preenchimento foi substituído por mensagens JSON sintéticas bem formadas, ainda mantendo a fila congestionada e verificando a retenção/entrega do evento terminal.
5. Os cenários de tamanho registram agora os bytes realmente serializados com ArduinoJson 7.4.3; o terminal usa 32 amostras negativas extremas, ID máximo e intervalos relativos próximos ao limite de 8 segundos. `hx_sessao` também verifica que comandos inexistentes com algarismos e comandos em minúsculas continuam rejeitados.
6. As asserções de identidade e os testes estáticos foram atualizados para a string de versão EXP2.

**Importante:** os 174 testes aprovados são os testes da **EXP2 com o executor corrigido**. Não se afirma que a EXP1 original passou sem alterações.

## 5. Ambiente e comandos reproduzidos

- Linux; Python **3.13.5**; `g++` **14.2.0**; compilação **C++17**.
- Biblioteca original ArduinoJson **7.4.3** extraída em diretório externo de dependências.
- `-Wall -Wextra -Werror -pedantic -fsanitize=address,undefined -fno-omit-frame-pointer -g -no-pie`.
- ASan/UBSan ativados; `ASAN_OPTIONS=detect_leaks=0:halt_on_error=1`, `UBSAN_OPTIONS=halt_on_error=1`. **LeakSanitizer não foi utilizado**; não existe evidência de ausência universal de vazamentos.

Execução equivalente à registrada nos logs:

```bash
CAL01B_R1_ZIP=/caminho/R1.zip python3 -m unittest -v validacao_nativa.test_cal01b_static

g++ -std=c++17 -Wall -Wextra -Werror -pedantic \
  -fsanitize=address,undefined -fno-omit-frame-pointer -g -no-pie \
  -Ivalidacao_nativa/mocks -I../deps/ArduinoJson/src \
  validacao_nativa/test_firmware.cpp -o validacao_nativa/test_firmware

python3 validacao_nativa/run_tests.py
```

## 6. Resultados efetivamente obtidos

| Verificação | Resultado da EXP2 | Natureza |
|---|---:|---|
| Testes estáticos com ZIP R1 íntegro | **15/15** | Auditoria de código/compatibilidade |
| Compilação C++17 com ArduinoJson 7.4.3 | **Aprovada, exit 0** | Compilação nativa com mocks |
| Testes históricos USB/aquisição/LittleFS/LoRa | **141/141** | Simulação nativa |
| Testes específicos CAL 01B | **33/33** | Simulação nativa HX711 |
| **Suíte C++ completa** | **174/174, exit 0** | ASan/UBSan sem erro relatado |
| Serialização de STATUS durante coleta | **1.369 bytes** | `measureJson`/`serializeJson` em ArduinoJson real, cenário específico |
| Terminal de 32 amostras, ID máximo | **712 bytes** | `measureJson`/`serializeJson` em ArduinoJson real, cenário específico |
| Limite de resposta | **1.535 bytes úteis** | Contrato USB JSON v2 |
| Fila de saída | **8.192 bytes** | Controle de backpressure testado em mock |
| Verificação da EXP1 na Arduino IDE | **Resumo de memória fornecido pelo operador** | Não reproduzida localmente |
| Compilação ESP32 da EXP2 | **Pendente** | Toolchain ESP32 ausente neste ambiente |
| Upload, HX711 físico e calibração | **Não realizados** | Não autorizados |
| Integração Python com fonte HX711 real | **Não realizada** | Fora do escopo |

Os 141 testes históricos, preservados no executor, cobrem fluxos preexistentes USB/Serial, sessões, IDs, temporização, calibração e tara, aquisição e armazenamento simulado, catálogo e LoRa. Os 33 cenários HX711 contemplam coleta de 5/12/32 amostras, valores assinados e extremos, preservação de tara/coeficiente, consumo único da conversão, bloqueios de aquisição/tara/LoRa/catálogo, cancelamento, timeout, erros, sessão, cache e replay, saturação, fila e serialização.

**Escopo de medição dos tamanhos:** os valores de 1.369 e 712 bytes foram medidos nos cenários indicados e estão abaixo do limite de 1.535. Não representam demonstração exaustiva do pior caso de todos os campos de todas as combinações de estados, nem substituem teste de memória/temporização no ESP32 real. O STATUS medido conserva margem de **166 bytes** até o máximo útil. O lote medido conserva margem de **823 bytes**.

Os logs completos estão em `CAL01B_EXP2_TESTES_174.log` e `CAL01B_EXP2_TESTES_ESTATICOS.log`; os 174 resultados e saídas individuais estão em `CAL01B_EXP2_RESULTADOS_174.json`. Não confundir com o arquivo histórico `validacao_nativa/resultados.json` que existia no pacote R1/EXP1.

## 7. Preservação de componentes e dados

- **V0.17.1 R1 oficial:** ZIP e SHA-256 preservados; nenhum arquivo de origem foi alterado.
- **LittleFS formato 3:** nenhuma mudança nas rotinas/cabeçalhos de armazenamento; testes nativos com armazenamento simulado, sem operações reais em flash física. Nenhum ensaio foi criado, formatado ou apagado no ESP32.
- **LoRa BT/1, GPIO, HX711, tara e coeficiente:** arquivos e constantes preservados, exceto a correção lexical única do nome de comando; regressões correspondentes passaram em software.
- **Interface Python CAL 01:** não modificada nem integrada ao modo real.
- **`SHA256SUMS.txt`:** permanece histórico do R1 e não é válido para verificar o conteúdo da EXP2. O manifesto atual é `SHA256_ARQUIVOS_CAL01B.txt` regenerado.

## 8. Riscos e pendências

1. Executar **Verificar** na Arduino IDE com os fontes **EXP2**, ArduinoJson 7.4.3, mesmas versões de core e bibliotecas do R1 e esquema de partições congelado; armazenar saída completa com versão de core e tamanho final. A captura anterior refere-se à EXP1.
2. Confirmar disponibilidade e temporização do HX711 em bancada apenas após liberação da coordenação, com sensor íntegro e circuito de ignição fisicamente desconectado.
3. Confirmar em dispositivo real TX sob congestionamento, perda de conexão, reinicialização e recuperação da sessão. O teste atual usa mocks determinísticos.
4. Validar limites de memória heap/stack, latência do `loop()` e diferenças do `unsigned long` no core ESP32; `STATUS` tem margem limitada no cenário testado.
5. Antes de qualquer gravação autorizada, conferir partições, backup e catálogo de ensaios e capacidade de restaurar a R1. Compilar não demonstra preservação dos dados durante um futuro upload.
6. Manter o bloqueio da integração Python real e da calibração física até aprovação separada. A célula de 20 kg permanece sob suspeita de defeito e não é referência metrológica.

## 9. Classificação e recomendação para a coordenação

- **IMPLEMENTADO:** extensão CAL 01B no firmware EXP2, sem novos comandos além dos dois autorizados.
- **VALIDADO EM SOFTWARE:** compilação nativa com ArduinoJson 7.4.3, **174/174 cenários**, **15/15 testes estáticos**, serializações e invariantes dos mocks; nenhuma falha ASan/UBSan nos cenários executados.
- **EVIDÊNCIA EXTERNA DE COMPILAÇÃO ESP32:** captura do operador para **EXP1** com estatísticas de uso, sem log integral.
- **NÃO VALIDADO FISICAMENTE:** todas as operações em hardware real, precisão, estabilidade, segurança de ignição, integridade física de LittleFS.
- **PENDENTE:** compilação ESP32 da **EXP2**, decisão da coordenação, upload autorizado, testes físicos controlados e integração Python real.

**Parecer:** encaminhar **EXP2 para nova avaliação de software da coordenação**. Os resultados nativos estão aprovados, mas **não autorizam por si só a gravação no ESP32 nem a utilização do sistema para ensaios reais**. O firmware V0.17.1 R1 permanece a referência oficial e o procedimento de restauração está em `CAL01B_ROLLBACK_R1.md`.
