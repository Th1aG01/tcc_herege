# CHECKPOINT 15 — CAL 01B | Firmware experimental pendente de validação C++

**Projeto:** TCC — Bancada de Medição de Empuxo BRAVO/UNIVAP  
**Data de referência:** 17/11/2026  
**Situação:** **RECEBIDO E AUDITADO ESTATICAMENTE; NÃO APROVADO PARA GRAVAÇÃO OU INTEGRAÇÃO REAL**  
**Base:** Checkpoint 14 — CAL 01 Python simulada, aprovada em software  
**Firmware oficial preservado:** ESP32 V0.17.1 R1  
**Candidato:** ESP32 V0.17.2-CAL01B-EXP1 (diagnóstico HX711 via USB)

## 1. Decisão de coordenação

Aceitar a documentação e o código EXP1 como **candidato experimental**, sem atribuir validação funcional à extensão. Não autorizar upload no ESP32, substituição do firmware oficial, operação física de calibração ou integração Python com fonte real até a compilação e os testes exigidos serem concluídos.

A CAL 01 v0.1.0 em Python permanece aprovada **apenas em simulação**; seus perfis sintéticos não devem ser aplicados ao ESP32.

## 2. Artefatos e integridade

- Firmware oficial R1 — SHA-256 reportado e conferido na sessão de auditoria de origem: `0c077d4e5c61982fb58cc73fb96214bb412a03a6369b5f125acaa7f404a4b3af`.
- Firmware EXP1 — SHA-256 recalculado nesta coordenação: `d21fde8fc8c76874496bb4f59b088caa807779f22df95d0f28b019a035f1aacd`.
- ZIP EXP1: 172 arquivos, nenhuma entrada corrompida. Seu manifesto **`SHA256_ARQUIVOS_CAL01B.txt` passou em 171/171 arquivos**, recalculados nesta revisão.
- ZIP de evidências: 9 entradas, sem corrupção; manifesto de evidências 8/8 correspondências.
- Conforme a auditoria anexada, R1 → EXP1: **8 arquivos modificados, 7 adicionados, 0 removidos**. Os arquivos críticos `Armazenamento.h`, `ComandosArmazenamento.h` e `TransferenciaLoRa.h` foram preservados conforme comparação documentada da sessão com o ZIP R1.
- **`SHA256SUMS.txt` é um manifesto histórico da R1** e não deve ser utilizado para verificar a EXP1.

## 3. Resultados e limitações — sem misturar evidências

| Verificação | Evidência e situação |
|---|---|
| 15 testes estáticos CAL01B | **15/15 aprovados conforme `static.log` recebido**, com ZIP R1 disponível no ambiente de origem |
| Reprodução estática nesta coordenação | **8 aprovados; 7 indisponíveis** porque o ZIP R1 exato não está montado neste ambiente; os sete encerraram por `FileNotFoundError`, não por falha funcional |
| Integridade do ZIP/manif. EXP1 | **Aprovada nesta coordenação: 171/171** |
| Integridade do pacote de evidências | **Aprovada nesta coordenação: 8/8** |
| Compilação `g++`/C++17 EXP1 | **Não concluída:** `ArduinoJson.h` ausente; log de falha incluído no pacote |
| 141 testes legados + 33 novos | **0/174 executados em C++** nesta rodada; 174 cenários estão definidos, mas não foram rodados |
| ArduinoJson JSON real, pior caso de STATUS e lote 32 | **Não medidos**; 914 bytes é apenas uma estimativa de serialização Python |
| Compilação para ESP32 | **Não executada:** toolchain/core não disponível no ambiente de origem nem nesta coordenação |
| Upload e validação física | **Não realizados nem autorizados** |
| Integração da fonte HX711 real à GUI | **Não realizada** |
| Firmware e Python alterados nesta revisão de coordenação | **Nenhum** |

## 4. Critérios obrigatórios para liberação de gravação futura

1. Disponibilizar a **biblioteca oficial ArduinoJson 7.4.2** com `ArduinoJson.h` e dependências para compilação, sem substituir por mock.
2. Compilar a EXP1 e executar **141 cenários regressivos + 33 CAL01B**, verificando logs e erros dos sanitizadores ASan/UBSan. Não confundir os `resultados.json` históricos no ZIP com resultados novos.
3. Verificar na execução C++ o tamanho efetivo de `STATUS`, o terminal com 32 leituras extremas, a fila TX, o cache/replay e a preservação da tara e das operações.
4. Realizar **Verificar/Compilar** na Arduino IDE 2 no Windows com modelo de placa, core, bibliotecas e partições da R1, sem conectar ou gravar a placa. Guardar log, tamanho de programa/RAM e versões.
5. Submeter os resultados à coordenação. Se surgir erro compilatório ou de comportamento, corrigir em **EXP2** separado, com diff, testes, manifesto e relatório; jamais reescrever a R1.

## 5. Próxima ação recomendada

**Sem abrir nova etapa:** continuar o chat técnico CAL 01B. Em um PC com Arduino IDE 2, localizar a biblioteca ArduinoJson **7.4.2** em `Documentos/Arduino/libraries/ArduinoJson` ou obtê-la via Gerenciador de Bibliotecas, e **compactar/anexar a pasta da biblioteca** ao chat técnico. Isso permitirá repetir o runner C++ no ambiente de análise, se o ZIP estiver completo. Em paralelo, realizar apenas o botão **Verificar** na Arduino IDE com o firmware EXP1 e encaminhar o log de compilação.

Se a dependência não puder ser disponibilizada, manter bloqueio e registrar a pendência; a aprovação estática não autoriza firmware experimental em placa.

## 6. Segurança e continuidade

- **Firmware oficial:** V0.17.1 R1; preservar ZIP, hash, commit/tag Git e possibilidade de rollback.
- **LittleFS:** jamais formatar, apagar todos os registros, trocar partições ou assumir que o upload preservará dados automaticamente.
- **HX711:** não usar a célula de 20 kg sob suspeita de defeito para validação metrológica.
- **Motor/ignição:** fisicamente desconectados; sem teste de motor.
- **CAL 01C e REF 01/REF 02:** não iniciadas por este checkpoint. Só liberar integração real após validação da EXP1/EXP2 e nova decisão da coordenação.

**Classificação final:** *IMPLEMENTADO EM FONTE*; *VALIDADO ESTATICAMENTE CONFORME EVIDÊNCIAS*; **NÃO VALIDADO FUNCIONALMENTE EM C++**, **NÃO COMPILADO PARA ESP32**, **NÃO VALIDADO FISICAMENTE**.
