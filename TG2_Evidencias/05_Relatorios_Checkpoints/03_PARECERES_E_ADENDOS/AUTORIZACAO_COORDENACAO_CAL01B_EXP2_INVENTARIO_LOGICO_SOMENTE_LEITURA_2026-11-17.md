# AUTORIZAÇÃO FORMAL DA COORDENAÇÃO — CAL 01B EXP2

**Projeto:** TCC — Bancada de Medição de Empuxo BRAVO/UNIVAP  
**Data da decisão:** 17/11/2026 (horário de Brasília; 18/11/2026 UTC)  
**Tipo:** decisão de escopo operacional, **não é novo checkpoint de validação**  
**Frente executora:** `Firmware ESP32 — Validação CAL 01B EXP2`  
**Autoridade decisória:** chat `Coordenação e Arquitetura do TCC`  
**Referência:** relatório `TCC-FW-CAL01B-LEITURA-R1-01` (v1.0) e Checkpoints 16 e 17.

## Parecer de entrada

Aceitos, nos limites documentados pelo chat técnico, os resultados de leitura da tabela de partições, consistência de backup bruto da Flash e verificação parcial do catálogo no firmware oficial **V0.17.1 R1**. A EXP2 não foi gravada no ESP32. O inventário permanece incompleto porque a terceira página registrou `mais:true`, e existe ao menos um registro histórico marcado `incompleto`.

## Decisão

**AUTORIZADO — APENAS LEITURA NÃO DESTRUTIVA:** concluir a paginação de ensaios e avaliar a integridade lógica dos registros existentes por consultas compatíveis com o protocolo USB/Serial JSON v2. Incluir análise específica do registro `FAA032865CC95E9F-1`, mantendo seus bytes e metadados originais.

**NÃO AUTORIZADO:** upload/instalação da EXP2, escrita na Flash, restauração/rollback físico, formatação, apagamento, correção/renomeação de arquivos, mudança de partições, reconfiguração de calibração, ensaios com motor ou acionamento de ignição.

## Condições de segurança e controle

- Manter instalado o firmware oficial **V0.17.1 R1**; a **V0.17.2-CAL01B-EXP2** permanece candidata.
- Manter ignição fisicamente desconectada e nenhuma aquisição em execução.
- Preservar backups e hashes em local privado, com cópia redundante; não publicar dumps brutos ou NVS.
- O registro `incompleto` requer classificação, mas não pode ser apagado, reparado ou tomado automaticamente como corrupção causada pelas leituras.
- Suspender a etapa e reportar se surgir anomalia nova, qualquer necessidade de escrita ou dúvida sobre integridade dos dados.
- Registrar procedimentos e resultados verificáveis, distinguindo simulação, verificação por software e leitura física.

## Condição para encerramento da autorização

A frente técnica deverá fornecer **relatório de inventário integral e integridade lógica**, com limites explícitos de comprovação e recomendação para a Coordenação. Somente depois da avaliação desse relatório poderá haver decisão **separada e expressa** sobre eventual gravação experimental. Esta autorização **não implica aprovação futura automática**.

**Status formal:** continuidade de leitura AUTORIZADA; gravação EXP2 BLOQUEADA.
