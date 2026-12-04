# CHECKPOINT 16 — CAL 01B | EXP2 validada em software, aguardando compilação ESP32

**Projeto:** TCC — Bancada de Medição de Empuxo BRAVO/UNIVAP  
**Data:** 17/11/2026  
**Modalidade:** Coordenação e arquitetura  
**Base:** Checkpoint 15 (EXP1 com validação C++ pendente)  
**Firmware oficial preservado:** ESP32 **V0.17.1 R1**  
**Nova versão candidata:** **V0.17.2-CAL01B-EXP2**  
**Decisão:** APROVAÇÃO DE SOFTWARE COM RESSALVAS; **NÃO AUTORIZADO UPLOAD OU CALIBRAÇÃO FÍSICA**

## 1. Escopo implementado

Extensão diagnóstica por USB JSON v2 para coleta bruta assinada do HX711, fora de ensaio, sem alterações deliberadas em LittleFS, formato 3, LoRa BT/1, GPIO ou coeficiente/tara. Inclui `COLETAR_HX711_BRUTO` e `CANCELAR_COLETA_HX711`, buffer volátil limitado, cancelamento, temporização, tratamento de erros, identidade de sessão/ID e restrições de concorrência. O Python CAL 01 continua em simulação e **não está integrado a esta extensão**.

## 2. Correção EXP1 → EXP2

A execução C++ da EXP1 evidenciou falha real: o validador lexical de nomes USB rejeitava dígitos (`HX711`). Na EXP2, o parser passa a admitir `A–Z`, `0–9` e `_` (limite de 24 caracteres); nomes desconhecidos e nomes em minúsculas continuam rejeitados. A versão de identificação mudou para `0.17.2-CAL01B-EXP2`. Ajustes nos testes corrigiram expectativas demonstravelmente incorretas (inclusive quantidade de `flush()` verificada contra R1), sem modificar as rotinas operacionais correspondentes.

Comparação direta de conteúdo dos arquivos ZIP fornecidos nesta coordenação:

- **EXP1 → EXP2:** 10 arquivos comuns modificados, 7 acrescentados, **0 removidos**.
- Entre os arquivos operacionais, **somente `Bancada_Empuxo_V0_17.ino` mudou**; `Armazenamento.h`, `ComandosArmazenamento.h` e `TransferenciaLoRa.h` permaneceram idênticos na comparação EXP1↔EXP2.
- Os outros arquivos modificados são documentação, testes, versão e manifesto. Não foi realizada modularização/refatoração estrutural.

## 3. Evidências e verificações

| Verificação | Resultado | Origem/limitação |
|---|---|---|
| ZIP EXP2 | Íntegro; 179 arquivos | `ZipFile.testzip()` executado nesta coordenação |
| SHA-256 ZIP EXP2 | `9341677626224c856f2a1bf9136075590ea48bb2ad3520463216495d24779f4b` | Recalculado diretamente do upload nesta coordenação |
| Manifesto `SHA256_ARQUIVOS_CAL01B.txt` | **178/178 correspondências** | Recalculado no ZIP nesta coordenação; manifesto não inclui a si próprio |
| Resultados C++ EXP2 | **174/174 aprovados**: 141 regressão + 33 HX711 | Log e JSON fornecidos pelo chat técnico e cruzados nesta coordenação; **não reexecutados aqui** |
| Integridade do relatório/JSON | 174 IDs de cenário distintos, 174 códigos de saída zero e log com 174 casos aprovados | Conferidos nesta coordenação |
| Testes estáticos EXP2 | **15/15 aprovados** | Log fornecido, não reexecutado nesta coordenação |
| Compilação C++17 com ArduinoJson 7.4.3 | Exit 0 documentado | Compilação nativa com mocks e ASan/UBSan; **não é compilação ESP32** |
| `STATUS` em coleta | **1.369 bytes** | ArduinoJson real no cenário documentado, limite útil 1.535 B |
| Terminal HX711 com 32 pares | **712 bytes** | ArduinoJson real no cenário documentado, limite útil 1.535 B |
| Compilação Arduino IDE da EXP2 | **PENDENTE** | Captura anterior registra EXP1, não EXP2 |
| Upload/validação física | **NÃO REALIZADOS** | Sem autorização |
| Calibração metrológica | **NÃO REALIZADA** | Célula de 20 kg sob suspeita de defeito |

O arquivo `SHA256SUMS.txt` é histórico do R1; **usar exclusivamente `SHA256_ARQUIVOS_CAL01B.txt` como manifesto da EXP2**.

## 4. Decisão de coordenação

**IMPLEMENTADO:** sim, para software experimental.  
**VALIDADO EM SOFTWARE:** sim, nos 174 cenários nativos documentados e nas verificações estáticas; esta coordenação conferiu o log e o código alterado, não reexecutou C++ por dependência ArduinoJson ausente no ambiente.  
**COMPILADO PARA ESP32 (EXP2):** não comprovado.  
**VALIDADO FISICAMENTE:** não.  
**FIRMWARE OFICIAL:** continua V0.17.1 R1.

Aprovar EXP2 como **candidata consolidada para verificação de compilação-alvo**, mas **não autorizar gravação da placa**, implantação em produção, novos ensaios nem integração da fonte Python real nesta decisão.

## 5. Próxima verificação autorizada — somente compilar

1. Extrair `Bancada_Empuxo_V0_17_2_CAL01B_EXP2_2026-11-17.zip` em pasta própria, sem sobrescrever R1 ou EXP1.
2. Abrir `Bancada_Empuxo_V0_17/Bancada_Empuxo_V0_17.ino` na Arduino IDE 2 e confirmar a linha `VERSAO_FIRMWARE = "0.17.2-CAL01B-EXP2"`.
3. Selecionar **DOIT ESP32 DEVKIT V1**, a mesma versão de core, bibliotecas e esquema de partições usados na R1. ArduinoJson utilizado na simulação: 7.4.3.
4. Utilizar **Verificar (✓)**, **não Carregar (→)**. Aguardar resultado final, registrar log completo, memória de programa/RAM, versão do core e configuração de partições.
5. Enviar evidências ao chat técnico e à coordenação para decidir, separadamente, sobre eventual gravação controlada com backup e preservação do LittleFS.

## 6. Segurança e continuidade

- Motor e ignição fisicamente desconectados.
- Não usar célula de 20 kg suspeita para validação metrológica.
- Não utilizar opções de `erase flash`, `erase-all`, formatação LittleFS ou alteração de partições.
- Antes de eventual upload futuro, exigir backup dos ensaios históricos e roteiro de rollback para R1, verificando hashes e riscos de partição.
- **CAL 01C (Python real), REF 01/REF 02 (modularização) e documentação TG2 final** não iniciadas por este checkpoint.

**Próxima decisão:** avaliar a compilação ESP32 da EXP2 e definir autorização específica de teste físico não destrutivo. Sem novos comandos/novas funcionalidades até esta avaliação.
