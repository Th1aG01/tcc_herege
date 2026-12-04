# RELATÓRIO TÉCNICO — CAL 01B EXP2 | LEITURA E BACKUP DO FIRMWARE OFICIAL R1

**Projeto:** TCC — Bancada de Medição de Empuxo BRAVO/UNIVAP  
**Data das evidências:** 17/11/2026 (horário de Brasília; início de 18/11/2026 em UTC)  
**Identificação:** TCC-FW-CAL01B-LEITURA-R1-01  
**Versão do relatório:** 1.0 — avaliação parcial, inventário não encerrado  
**Firmware instalado:** V0.17.1 R1 (identificação USB `0.17.1`)  
**Firmware candidato, NÃO gravado:** V0.17.2-CAL01B-EXP2  
**Autoridade de decisão:** Chat de Coordenação e Arquitetura

## 1. Objetivo e autorização

Documentar a etapa **expressamente autorizada de leitura não destrutiva** para verificar a tabela real de partições, obter backup bruto da Flash e do LittleFS, consultar o firmware R1 e iniciar o inventário dos ensaios existentes. A autorização **não incluiu** upload da EXP2, rollback físico, ensaio, calibração, formatação, apagamento ou qualquer escrita na Flash. O operador confirmou, nos scripts, a condição de ignição fisicamente desconectada; não foi realizada medição independente desse isolamento.

## 2. Resumo executivo

**Resultado técnico:** a tabela de partições lida do ESP32 corresponde ao `default.csv` de referência; o backup integral de 4 MB foi concluído; a leitura independente de 1.441.792 bytes da região LittleFS coincidiu **byte a byte** com a região correspondente do dump integral. Após a leitura, o firmware oficial respondeu normalmente a `IDENTIFICAR`, `STATUS`, `ESPACO` e às três primeiras páginas de `LISTAR_ENSAIOS`.

Foram inventariados **12 registros e 3.452 amostras disponíveis**, dos quais **11 registros constam como concluídos e 1 como incompleto**. O catálogo ainda retorna `mais:true`, portanto **o inventário não está completo**. A verificação lógica de todos os arquivos/CRCs e um teste de restauração também não foram realizados.

**Parecer:** a etapa de backup bruto tem evidência favorável de integridade de leitura, mas **a gravação da EXP2 não deve ser autorizada neste momento**. Recomenda-se submeter à Coordenação a identificação do registro incompleto e a continuidade controlada do inventário somente por leitura, antes de qualquer nova decisão.

## 3. Ambiente e evidências

- Hardware: ESP32-D0WD-V3 (revisão v3.1), memória Flash detectada de 4 MB; porta COM3.
- Ferramenta de leitura: esptool v5.3.1 com comandos `flash-id` e `read-flash`; scripts PowerShell do kit `KIT_LEITURA_SOMENTE_R1_CAL01B_EXP2_v1` e verificador Python offline.
- Interface de consulta: USB/Serial JSON v2, 115200 baud; firmware R1 reporta formato de gravação 3.
- Evidências: log textual da Fase 1, capturas da Fase 2, respostas JSON fornecidas pelo operador (`IDENTIFICAR`, `STATUS`, `ESPACO`, `LISTAR_ENSAIOS` IDs 3, 4 e 5), Checkpoint 16 e relatório da EXP2.
- Contexto da candidata EXP2: 174/174 testes C++ documentados como aprovados; compilação ESP32 documentada para ESP32 core 3.3.12 com 397.176 bytes de programa e 63.252 bytes de variáveis globais. Esses testes **não foram reexecutados nesta etapa de leitura**.

## 4. Verificação física da tabela de partições

A Fase 1 leu **4.096 bytes em `0x8000`**. O analisador retornou `MD5=VALIDO` e `RESULTADO_LAYOUT=COINCIDENTE` em relação ao CSV da EXP2.

| Partição | Offset | Tamanho |
|---|---:|---:|
| `nvs` | `0x009000` | 20 KiB |
| `otadata` | `0x00E000` | 8 KiB |
| `app0` | `0x010000` | 1.280 KiB |
| `app1` | `0x150000` | 1.280 KiB |
| `spiffs` (região utilizada pelo LittleFS) | `0x290000` | 1.408 KiB |
| `coredump` | `0x3F0000` | 64 KiB |

**SHA-256 da tabela lida:** `f3134b747fef242287f33aa0be8a5008958132e0c7611f5bc5bb917c02c9e397`.

A coincidência confirma os *endereços, tipos e tamanhos* esperados. Não comprova, isoladamente, que um futuro upload deixará de regravar a tabela, nem que a restauração física funcionará.

## 5. Backup bruto e comparação independente

Na primeira tentativa da Fase 2, o esptool informou `Wrong boot mode detected (0x13)` e interrompeu antes da leitura integral. O procedimento foi retomado após entrada manual no modo de download (BOOT/EN), sem registro de gravação de setores. O stub do esptool é executado temporariamente em RAM; a documentação do procedimento não inclui comandos de escrita na Flash.

**Resultados finais da Fase 2:**

| Item | Resultado |
|---|---|
| Dump integral da Flash | 4.194.304 bytes lidos de `0x000000` |
| Região LittleFS no dump | 1.441.792 bytes a partir de `0x290000` |
| Segunda leitura independente do LittleFS | 1.441.792 bytes lidos de `0x290000` |
| Validação da tabela no dump | MD5 válido; layout coincidente |
| Comparação das duas leituras do LittleFS | `RESULTADO_BACKUP=COINCIDENTE_BYTE_A_BYTE` |
| Operações de apagamento, formatação ou upload | Não registradas |

**SHA-256 — dump integral:** `82137b811dbbe33aa733aff0ad84fb9f5176841c588340e9263b0a6e82a0826c`  
**SHA-256 — região LittleFS / segunda leitura:** `5f6b4260eb41b05ea3416014bbd0a228810de4dbd2607617da5fc874924c10d9`.

Os dois hashes LittleFS apresentados pelo analisador foram iguais. A leitura consistente **não comprova a integridade lógica de cada arquivo nem a restaurabilidade**. Os binários permaneceram com o operador; não foram anexados ao chat. Recomenda-se guarda privada, fora do Git, com cópia redundante e posterior verificação de hash.

## 6. Verificação do firmware oficial após a leitura

- `IDENTIFICAR` (ID 0): `ok:true`, firmware `0.17.1`, protocolo USB 2, armazenamento formato 3, 115200 baud.
- `STATUS` (ID 1): `estado:OCIOSO`; aquisição inativa; `armazenamento.pronto:true`, tipo `LittleFS_interno`, catálogo revisão 1; rádio sem transmissão; sensor respondendo. Calibração **não configurada/não pronta para uso**, fato que impede inferir validade metrológica.
- `ESPACO` (ID 2): total **1.441.792 bytes**, utilizado **413.696 bytes** (aprox. 28,7%), livre **1.028.096 bytes**, reserva **8.192 bytes**, disponível estimado **1.019.904 bytes**. A diferença entre utilizado e soma dos arquivos catalogados pode incluir metadados, outras entradas e custos do sistema de arquivos; não foi investigada.

As respostas indicam acesso funcional à unidade de armazenamento após o backup, sem provar todas as rotinas operacionais.

## 7. Inventário parcial do catálogo (revisão 1)

As consultas paginadas `LISTAR_ENSAIOS` (IDs 3, 4 e 5) foram aceitas e concluídas, com quatro registros por página, todos com `em_uso:false` e `formato:3`.

| # | ID do ensaio | Nome informado | Amostras disponíveis | Bytes | Condição |
|---:|---|---|---:|---:|---|
| 1 | `164EF9213FE44829-1` | VALIDACAO_FECHAMENTO_R1 | 122 | 8.256 | concluido |
| 2 | `2ED5B103B2B14804-1` | (sem nome) | 29 | 2.304 | concluido |
| 3 | `307EBCE0E5C7CE3F-1` | REPETIBILIDADE_01 | 117 | 7.936 | concluido |
| 4 | `307EBCE0E5C7CE3F-2` | REPETIBILIDADE_02 | 21 | 1.792 | concluido |
| 5 | `307EBCE0E5C7CE3F-3` | REPETIBILIDADE_03 | 75 | 5.248 | concluido |
| 6 | `5E283A11B62EEB58-1` | (sem nome) | 162 | 10.816 | concluido |
| 7 | `778D1746CF2931CC-1` | (sem nome) | 297 | 19.456 | concluido |
| 8 | `94C4592094DFE137-1` | CAL_PRELIMINAR_1570G_01 | 610 | 39.488 | concluido |
| 9 | `94C4592094DFE137-2` | CAL_PRELIMINAR_1570G_01 | 331 | 21.632 | concluido |
| 10 | `94C4592094DFE137-3` | CAL_PRELIMINAR_1570G_01 | 1.320 | 84.928 | concluido |
| 11 | `A673A584CE41C5A7-1` | (sem nome) | 278 | 18.240 | concluido |
| 12 | `FAA032865CC95E9F-1` | DIAGNOSTICO_CAL_260G | 90 | 6.152 | **incompleto** |

**Subtotal das três páginas:** 12 registros; **3.452 amostras**; **226.248 bytes de arquivos catalogados**; **11 concluídos e 1 incompleto**. O último evento informa `mais:true`, `proximo:"FAA032865CC95E9F-1"`; portanto não se trata do total definitivo de ensaios.

### Registro incompleto

O registro `FAA032865CC95E9F-1` está marcado como `incompleto` e expõe 90 amostras. Há documentação histórica de uma falha de fechamento de ensaio com 90 amostras na V0.17, anterior à correção R1; **a correspondência com o registro atual é plausível, mas não foi comprovada por comparação de identificador, arquivo ou CRC**. A condição `incompleto` não demonstra que o procedimento de leitura causou corrupção. Por precaução, o inventário foi interrompido após a terceira página para avaliação da Coordenação, conforme a restrição de parar diante de inconsistência ou risco.

## 8. Riscos e limitações

1. **Inventário incompleto:** há páginas adicionais (`mais:true`). Não concluir que existem apenas 12 arquivos.
2. **Um registro incompleto:** requer classificação como ocorrência histórica ou anomalia nova; não reparar, renomear, apagar ou sobrescrever.
3. **Integridade lógica não testada:** os eventos de catálogo não equivalem à validação do CRC/rodapé de todos os arquivos de ensaio nem à recuperação integral de suas amostras.
4. **Restaurabilidade não testada:** não houve escrita ou restauração física do backup, deliberadamente fora da autorização.
5. **Proteção dos binários:** dump integral pode conter dados privados; manter cópias locais seguras e hashes, sem distribuição pública.
6. **Risco de upload futuro:** mesmo com layout compatível, o processo habitual da IDE pode escrever imagem de partições em `0x8000`; preservação efetiva de dados em eventual atualização exige procedimento específico aprovado.
7. **Calibração e ignição:** célula de 20 kg sob suspeita de defeito; calibração não validada. Não houve ensaio e a ignição deve permanecer fisicamente desabilitada.

## 9. Classificação das validações

| Item | Estado |
|---|---|
| EXP2 implementada e previamente testada em C++ | **VALIDADA EM SOFTWARE**, conforme relatório anterior; não reexecutada nesta etapa |
| EXP2 compilada para ESP32 | **EVIDÊNCIA DE COMPILAÇÃO**, conforme log anterior; não gravada |
| Partições da placa comparadas com CSV EXP2 | **VALIDADO POR LEITURA FÍSICA** |
| Backup bruto integral + segunda leitura LittleFS | **VALIDADO POR LEITURA FÍSICA E COMPARAÇÃO OFFLINE** |
| Firmware oficial R1 acessível após backup | **VALIDADO FISICAMENTE APENAS PARA CONSULTAS REALIZADAS** |
| Inventário completo e CRC de cada ensaio | **PENDENTE** |
| Restauração do backup / execução da EXP2 na placa | **NÃO REALIZADO / NÃO AUTORIZADO** |

## 10. Recomendação e decisão solicitada

**Recomendação técnica:** manter a EXP2 **sem autorização de gravação**, preservar o firmware R1 e os arquivos de backup. Solicitar à Coordenação decisão explícita sobre a **continuidade exclusivamente de leitura** para terminar a paginação do catálogo e verificar, de forma não destrutiva, a integridade lógica dos registros — sobretudo o `FAA032865CC95E9F-1`. Antes de qualquer upload futuro, exigir inventário completo, preservação verificada dos arquivos relevantes, cópia redundante dos backups e procedimento de rollback aprovado.

**Nenhum upload, rollback físico, ensaio, calibração ou alteração de arquivos foi realizado nesta etapa.**

---

**Documentos/evidências de referência:** `CHECKPOINT_TCC_16_CAL01B_EXP2_VALIDADA_SOFTWARE_2026-11-17`, `CAL01B_EXP2_RELATORIO_VALIDACAO_2026-11-17`, log de compilação `resultado(3).txt`, log da Fase 1 `Copia do.txt`, capturas da Fase 2 e mensagens JSON do operador. Os dumps `.bin` e identificadores únicos do ESP32 não devem integrar anexos públicos.
