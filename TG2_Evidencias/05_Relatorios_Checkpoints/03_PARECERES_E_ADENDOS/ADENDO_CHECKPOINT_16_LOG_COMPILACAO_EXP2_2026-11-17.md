# ADENDO AO CHECKPOINT 16 — CAL 01B EXP2 | Log completo da compilação

**Projeto:** TCC Bancada de Empuxo BRAVO/UNIVAP  
**Data da evidência:** 17/11/2026 (horário local do operador)  
**Firmware:** `V0.17.2-CAL01B-EXP2` (experimental)  
**Origem auditada:** `resultado(2).txt` — SHA-256 `4e650b94064ba66ec1c4bf526ef506c5f107f42e08576685945dce6dcb82e72b`  
**Firmware oficial preservado:** `V0.17.1 R1`

## Resultado da conferência

**Compilação-alvo da EXP2 CONFIRMADA no log**, sem erros relatados. O processo gerou imagem de programa ESP32, tabela de partições e resumo final de consumo. Não há comando de upload/gravação no dispositivo nesse log.

| Item | Resultado |
|---|---|
| FQBN | `esp32:esp32:esp32doit-devkit-v1` |
| Core ESP32 | Espressif `3.3.12` |
| ArduinoJson | `7.4.3` |
| HX711 Arduino Library | `0.7.5` |
| LoRa | `0.8.0` |
| SPI / LittleFS / FS | `3.3.12` |
| Ferramentas de imagem | `esptool 5.3.1`; `gen_esp32part` do core 3.3.12 |
| Flash declarada no build | 4 MB, modo DIO, frequência 80 MHz |
| Programa | 397.176 B (30% de 1.310.720 B) |
| Variáveis globais | 63.252 B (19% de 327.680 B) |

O log mostra a cópia de `tools/partitions/default.csv` e a geração do arquivo `partitions.bin`. Como os comandos de cópia das variantes e do sketch são condicionais, não basta apenas este log para demonstrar a tabela final byte a byte nem sua equivalência à gravação original da R1. A tabela efetiva deve ser conferida e comparada com o ambiente da R1 antes de qualquer upload.

**Alerta de preservação:** a rotina de compilação gerou também `Bancada_Empuxo_V0_17.ino.merged.bin`, preenchido até **4 MB** (`--pad-to-size 4MB`) para eventual gravação em endereço 0. Não usar esse arquivo combinado para atualizar a placa com ensaios preservados: uma gravação integral de 4 MB pode sobrescrever a região de dados LittleFS. Não executar `erase-all`, formatar ou alterar a tabela de partições.

## Evidências anteriores mantidas

- Checkpoint 16: **174/174 testes C++ nativos** documentados (141 regressivos e 33 CAL 01B) e 15/15 estáticos; esses testes não foram reexecutados neste adendo.
- A CAL 01B ainda **não foi validada fisicamente**, nem integrada a leituras reais na interface Python.
- A versão V0.17.1 R1 continua referência oficial para rollback.

## Decisão da coordenação

**Compilação-alvo EXP2 aprovada documentalmente**, com versões de core e bibliotecas agora identificadas. **Gravação no ESP32 não autorizada neste adendo.** Pendem conferência do layout da partição comparado à R1 e estratégia verificável de backup dos ensaios persistentes, antes de decidir sobre implantação experimental.

**Próximos artefatos recomendados:** a cópia do `default.csv` efetivo do core 3.3.12 (e eventuais `partitions.csv` de variante ou sketch, se existirem), registro da configuração com que a R1 foi gravada, e cópia de segurança dos ensaios. Não conectar ignição nem utilizar a célula suspeita para calibração.
