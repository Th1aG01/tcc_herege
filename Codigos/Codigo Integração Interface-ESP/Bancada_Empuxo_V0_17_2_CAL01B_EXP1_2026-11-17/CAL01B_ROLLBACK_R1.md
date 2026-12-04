# CAL 01B — preservar e restaurar firmware oficial R1

**Firmware oficial e de rollback:** `Bancada_Empuxo_V0_17_R1_Correcao_Fechamento_LittleFS(6).zip`.

**SHA-256 conferido:** `0c077d4e5c61982fb58cc73fb96214bb412a03a6369b5f125acaa7f404a4b3af`.

1. Guardar o ZIP R1 em pasta separada do ZIP experimental. Verificar sua integridade antes de qualquer operação; no Windows: `Get-FileHash -Algorithm SHA256 "arquivo.zip"` (PowerShell) ou `certutil -hashfile "arquivo.zip" SHA256`.
2. Recomenda-se fixar o commit Git oficial correspondente e, se apropriado, criar tag de referência `esp32-v0.17.1-r1` sem sobrescrever tags existentes. Criar branch experimental separado para EXP1.
3. **Não efetuar upload nesta etapa.** O dispositivo atual deve continuar executando R1.
4. Se futuramente a coordenação aprovar um teste EXP1 na placa e for necessário restaurar: interromper operações e garantir motor/ignição desconectados; abrir o projeto R1 a partir do ZIP íntegro; selecionar o modelo ESP32/porta/configuração de partições e bibliotecas previamente validados da R1; compilar e regravar o firmware R1 seguindo o procedimento operacional usual.
5. **Não selecionar opções de erase-all, apagar/formatar LittleFS ou alterar esquema de partições.** Um rollback de aplicativo não é garantia de preservação de dados se a ferramenta regravar partições; fazer backup e conferir configurações antes.
6. Após restauração autorizada, verificar `IDENTIFICAR.firmware=="0.17.1"`, `STATUS`, integridade do catálogo e ensaios já existentes. O R1 não responde aos comandos experimentais. Documentar a sessão e os resultados.

Nenhum procedimento de gravação, restauração ou ensaio físico foi executado nesta entrega.
