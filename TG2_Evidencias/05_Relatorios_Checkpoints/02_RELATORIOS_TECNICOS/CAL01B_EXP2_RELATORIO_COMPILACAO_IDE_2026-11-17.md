# CAL 01B — Relatório complementar da verificação de compilação da EXP2

**Projeto:** TCC — Bancada de Medição de Empuxo BRAVO/UNIVAP  
**Data da evidência:** 17/11/2026  
**Firmware oficial preservado:** V0.17.1 R1  
**Firmware experimental verificado:** V0.17.2-CAL01B-EXP2  
**Escopo:** Somente compilação Arduino IDE; sem gravação em placa

## 1. Evidência recebida

A captura da Arduino IDE 2.3.10 mostra, diretamente no código-fonte aberto, `VERSAO_FIRMWARE = "0.17.2-CAL01B-EXP2"`, com a placa **DOIT ESP32 DEVKIT V1** selecionada. A saída de compilação exibe o resumo de uso de memória e não apresenta erros visíveis.

| Indicador | Resultado exibido |
|---|---:|
| Programa | 397.176 bytes (30% de 1.310.720) |
| Variáveis globais | 63.252 bytes (19% de 327.680) |
| Memória indicada como disponível para variáveis locais | 264.428 bytes |
| Erros de compilação visíveis | Nenhum |

**Conclusão da evidência:** compilação-alvo da EXP2 **confirmada pelo resumo exibido na Arduino IDE**, sem erros visíveis. A captura não mostra log verboso integral nem a mensagem exata de saída do compilador.

## 2. Comparação com captura anterior

| Indicador | EXP1 | EXP2 |
|---|---:|---:|
| Programa | 397.188 bytes | 397.176 bytes |
| Variáveis globais | 63.252 bytes | 63.252 bytes |

A diferença de programa é de -12 bytes na EXP2. O valor de variáveis globais permaneceu idêntico. As capturas, isoladamente, não permitem atribuir a diferença exclusivamente à alteração de código, pois não registram todas as versões e opções de compilação.

## 3. Outras evidências existentes

Conforme o Checkpoint 16 e os relatórios técnicos anteriores, a EXP2 possui **174/174 cenários nativos documentados como aprovados** (141 regressões e 33 testes HX711) com ArduinoJson 7.4.3 e sanitizadores ASan/UBSan. Esses resultados são distintos da compilação para ESP32 aqui confirmada e **não foram novamente executados nesta conferência de imagem**.

## 4. Limitações e pendências

- A imagem identifica a Arduino IDE **2.3.10** e a placa **DOIT ESP32 DEVKIT V1**, mas não identifica a **versão exata do core ESP32**, o **esquema de partições** ou as **versões das bibliotecas realmente resolvidas** na compilação.
- A versão **ArduinoJson 7.4.3** foi informada pelo operador e utilizada na validação nativa anterior; a captura atual não comprova sua seleção na compilação-alvo.
- Não foi disponibilizado log detalhado para análise de advertências.
- **Nenhum upload foi autorizado**. A afirmação do operador e as capturas não indicam upload, mas uma imagem de compilação não audita o histórico de operações da placa.
- Não houve testes de funcionamento no ESP32, medição com HX711, calibração física ou integração Python real nesta etapa.
- A preservação física dos dados LittleFS não foi verificada por leitura da placa nesta etapa e deve ser tratada no planejamento de qualquer gravação futura.

## 5. Parecer para a coordenação

**COMPILAÇÃO PARA ESP32 (EXP2): confirmada por evidência visual de sucesso, com ressalva de rastreabilidade do ambiente.**  
**VALIDAÇÃO NATIVA EM SOFTWARE:** 174/174 testes aprovados conforme Checkpoint 16.  
**VALIDAÇÃO FÍSICA:** não realizada.  
**UPLOAD/GRAVAÇÃO:** não autorizado nem solicitado.

Recomenda-se aceitar a evidência de compilação como cumprimento da verificação de build da EXP2, sem autorizar implantação, ensaio de motor ou calibração física. Para completar o registro, solicitar ao operador as versões do core ESP32, esquema de partições e log verboso. Qualquer decisão sobre gravação deverá exigir autorização independente, cópia de segurança dos ensaios LittleFS e estratégia de rollback para V0.17.1 R1.
