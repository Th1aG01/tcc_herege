# RELATÓRIO TÉCNICO — CAL 01B EXP2 | Inventário lógico e preservação do LittleFS

**Projeto:** TCC — Bancada de Medição de Empuxo BRAVO/UNIVAP  
**Identificação:** TCC-FW-CAL01B-INVENTARIO-R1-02  
**Versão do relatório:** 1.0  
**Data das verificações:** 17/11/2026, horário de Brasília (18/11/2026 UTC)  
**Firmware oficial instalado:** V0.17.1 R1 (`firmware: "0.17.1"`)  
**Firmware em avaliação, não instalado:** V0.17.2-CAL01B-EXP2  
**Autorização:** continuidade exclusivamente por consultas e leituras não destrutivas, conforme autorização formal da Coordenação e Checkpoint 17.  
**Situação proposta:** etapa de inventário lógico encerrada nos limites descritos; envio para apreciação da Coordenação. **Nenhum upload autorizado.**

## 1. Objetivo e escopo

Concluir o inventário paginado dos ensaios armazenados no LittleFS do firmware oficial R1; consultar os metadados e a condição lógica dos arquivos; investigar o registro incompleto `FAA032865CC95E9F-1`; percorrer, pelo protocolo USB JSON v2, todas as amostras recuperáveis dos registros de formato 3; registrar riscos e limitações sem alterar o dispositivo.

Não fizeram parte do escopo: gravação da EXP2, gravação/rollback da R1, exclusão, reparo, renomeação, formatação, mudança de partições, ensaio com motor, tara, calibração física ou ignição. A restrição de manter motor/ignição fisicamente desconectados foi expressamente exibida nas ferramentas e confirmada pelo operador; não foi medida independentemente neste ambiente.

## 2. Evidências e método

**Evidências fornecidas pelo operador:** respostas JSON dos comandos `IDENTIFICAR`, `STATUS`, `ESPACO`, páginas 1–4 de `LISTAR_ENSAIOS`, `CONSULTAR_ENSAIO` do registro incompleto, leitura manual de suas amostras 1–4; capturas dos resumos de execução do verificador Python nos modos `incompleto` e `todos`; capturas anteriores do backup bruto e de seu comparador offline.

**Ferramentas:** firmware oficial V0.17.1 R1, USB/Serial JSON v2 a 115200 baud, esptool 5.3.1 na etapa anterior; `verificar_littlefs_r1.py` (verificador lógico V1) nesta etapa. O código do verificador foi inspecionado neste chat. Sua lista fechada de comandos contém exclusivamente `IDENTIFICAR`, `STATUS`, `ESPACO`, `LISTAR_ENSAIOS`, `CONSULTAR_ENSAIO` e `LER_AMOSTRAS`; o modo `todos` exige estado ocioso, reconsulta o catálogo completo, verifica metadados, validadores de blocos e compara estado/espaço antes e depois.

**Limite das evidências:** as capturas mostram os resumos finais, mas o JSON privado contendo os hashes por ensaio não foi enviado ao chat. As validações por bloco dependem dos campos de integridade retornados pelo firmware R1; não constituem uma recomputação independente do CRC sobre os bytes brutos dos arquivos nem comprovação da capacidade de restauração.

## 3. Preservação prévia: partições e backup

A leitura física anterior identificou ESP32-D0WD-V3 com Flash de 4 MB. A tabela de partições lida em `0x8000` apresentou MD5 válido e `RESULTADO_LAYOUT=COINCIDENTE` com o `default.csv` da EXP2. A partição `spiffs` utilizada pelo LittleFS fica em `0x290000`, tamanho `0x160000` (**1.441.792 bytes**). A denominação `spiffs` é o rótulo da partição, não prova uso do sistema de arquivos SPIFFS.

Foram documentados: dump integral de **4.194.304 bytes** e segunda leitura independente da região LittleFS de **1.441.792 bytes**, com `RESULTADO_BACKUP=COINCIDENTE_BYTE_A_BYTE`. SHA-256 do dump integral: `82137b811dbbe33aa733aff0ad84fb9f5176841c588340e9263b0a6e82a0826c`. SHA-256 da região LittleFS: `5f6b4260eb41b05ea3416014bbd0a228810de4dbd2607617da5fc874924c10d9`. Esses valores e o resultado derivam das saídas documentadas pelo operador na etapa anterior. Os arquivos `.bin` permanecem privados e **não foram recebidos nem restaurados neste chat**.

Após as leituras, `IDENTIFICAR` confirmou `firmware: "0.17.1"`, e `STATUS` confirmou estado `OCIOSO` e armazenamento `LittleFS_interno` pronto. `ESPACO` retornou: total 1.441.792 B, utilizado 413.696 B, livre 1.028.096 B, reserva 8.192 B e disponível estimado 1.019.904 B. O verificador exige que o total e o utilizado permaneçam compatíveis com esses valores.

## 4. Inventário completo — revisão 1

A quarta página de `LISTAR_ENSAIOS`, executada com ID 6, cursor `FAA032865CC95E9F-1` e `revisao:1`, retornou `mais:false`. Isso encerrou inequivocamente a paginação da revisão 1 e identificou o registro legado adicional. A ferramenta de auditoria posteriormente refez o inventário por leitura e exigiu a contagem e soma de bytes originais.

| Nº | ID do registro | Nome | Formato | Condição | Amostras disponíveis | Bytes | Resultado da verificação |
|---:|---|---|---:|---|---:|---:|---|
| 1 | `164EF9213FE44829-1` | VALIDACAO_FECHAMENTO_R1 | 3 | concluído | 122 | 8.256 | Metadados, fechamento e blocos aprovados na auditoria |
| 2 | `2ED5B103B2B14804-1` | (sem nome) | 3 | concluído | 29 | 2.304 | Metadados, fechamento e blocos aprovados na auditoria |
| 3 | `307EBCE0E5C7CE3F-1` | REPETIBILIDADE_01 | 3 | concluído | 117 | 7.936 | Metadados, fechamento e blocos aprovados na auditoria |
| 4 | `307EBCE0E5C7CE3F-2` | REPETIBILIDADE_02 | 3 | concluído | 21 | 1.792 | Metadados, fechamento e blocos aprovados na auditoria |
| 5 | `307EBCE0E5C7CE3F-3` | REPETIBILIDADE_03 | 3 | concluído | 75 | 5.248 | Metadados, fechamento e blocos aprovados na auditoria |
| 6 | `5E283A11B62EEB58-1` | (sem nome) | 3 | concluído | 162 | 10.816 | Metadados, fechamento e blocos aprovados na auditoria |
| 7 | `778D1746CF2931CC-1` | (sem nome) | 3 | concluído | 297 | 19.456 | Metadados, fechamento e blocos aprovados na auditoria |
| 8 | `94C4592094DFE137-1` | CAL_PRELIMINAR_1570G_01 | 3 | concluído | 610 | 39.488 | Metadados, fechamento e blocos aprovados na auditoria |
| 9 | `94C4592094DFE137-2` | CAL_PRELIMINAR_1570G_01 | 3 | concluído | 331 | 21.632 | Metadados, fechamento e blocos aprovados na auditoria |
| 10 | `94C4592094DFE137-3` | CAL_PRELIMINAR_1570G_01 | 3 | concluído | 1.320 | 84.928 | Metadados, fechamento e blocos aprovados na auditoria |
| 11 | `A673A584CE41C5A7-1` | (sem nome) | 3 | concluído | 278 | 18.240 | Metadados, fechamento e blocos aprovados na auditoria |
| 12 | `FAA032865CC95E9F-1` | DIAGNOSTICO_CAL_260G | 3 | **incompleto** | 90 | 6.152 | Histórico de fechamento ausente; **90/90 amostras recuperáveis aprovadas** |
| 13 | `LEGADO_ENSAIO_BIN` | (sem nome) | 0 | **legado** | 0 pelo protocolo | 11.592 | **Não verificável quanto às amostras por este protocolo** |
| **Total** | | | | **11 concluídos; 1 incompleto; 1 legado** | **3.452** | **237.840** | |

Nota: o total de 3.452 abrange as amostras disponíveis dos 12 arquivos de formato 3. O campo `amostras_disponiveis:0` do arquivo legado não permite concluir que o arquivo esteja vazio. A soma de 237.840 B corresponde aos tamanhos dos arquivos catalogados, não ao campo `usado_bytes` do LittleFS (413.696 B), que inclui ocupação e sobrecargas não individualizadas nesta auditoria.

## 5. Resultado do verificador lógico V1

**Modo `incompleto`**, realizado primeiro (captura de execução):

```text
RESULTADO_AUDITORIA=APROVADA_NA_EXTENSAO_EXECUTADA
RESULTADO_MODO=incompleto
RESULTADO_REGISTROS_CATALOGO=13
RESULTADO_AMOSTRAS_VERIFICADAS=90
```

**Modo `todos`**, realizado depois (captura final do operador):

```text
RESULTADO_AUDITORIA=APROVADA_NA_EXTENSAO_EXECUTADA
RESULTADO_MODO=todos
RESULTADO_REGISTROS_CATALOGO=13
RESULTADO_AMOSTRAS_VERIFICADAS=3452
```

Conforme implementação inspecionada, o sucesso no modo `todos` implica que o verificador exigiu: firmware R1 e formato de gravação 3; estado inicial e final `OCIOSO`; LittleFS pronto; revisão estável e catálogo paginado sem duplicatas; IDs, tamanhos, condições e contagens coerentes entre listagem e consulta detalhada; para os 11 arquivos `concluído`, rodapé/fechamento confirmado e contagem final correspondente; para o arquivo `incompleto`, diagnóstico e ausência de fechamento previstos; por bloco, `erros:0`, `valida:true`, índices e identificadores coerentes, quantidade e fim corretos, timestamps monotônicos e valores finitos; armazenamento com espaço utilizado e tamanho total inalterados ao fim da auditoria.

As respostas do firmware são a fonte da validação de blocos. **O programa não recalcula diretamente o CRC a partir do dump binário**. O SHA-256 `hash_amostras_usb` gerado localmente resume os valores devolvidos pela USB, **não é hash do arquivo LittleFS original**. O JSON privado produzido pela execução não foi compartilhado e não deve ser publicado.

## 6. Registro histórico incompleto `FAA032865CC95E9F-1`

A consulta detalhada fornecida pelo operador confirmou: `condicao:incompleto`, `diagnostico:SEM_FECHAMENTO_VALIDO`, `fechamento_confirmado:false`, `leitura_suportada:true`, 90 amostras disponíveis, 6.152 bytes, duração observada de 8.376 ms e coeficiente provisório 1 (não constitui calibração de kgf).

O arquivo `ALTERACOES_V017_R1.md` da linha-base registra explicitamente o **mesmo ID `FAA032865CC95E9F-1`**, 90 amostras, 6.152 bytes, `FLASH_FECHAMENTO` e `SEM_FECHAMENTO_VALIDO` na fase V0.17, anterior à correção R1. Portanto, a correspondência **do identificador e da condição histórica** está documentada; isso não equivale a provar igualdade byte a byte entre o arquivo de 2026-11-16 e o dump atual.

A leitura manual das amostras 1–4 retornou quatro amostras válidas e `erros:0`. O modo `incompleto` do verificador leu e aprovou **90/90 amostras recuperáveis**, incluindo os quatro índices iniciais. **O arquivo permanece incompleto: não há rodapé/fechamento válido, e os valores não são medidas metrologicamente calibradas.** Não foi realizado reparo ou exclusão.

## 7. Registro legado `LEGADO_ENSAIO_BIN`

O registro adicional foi localizado na última página com formato 0, condição `legado`, tamanho 11.592 B e `amostras_disponiveis:0`. O verificador V1 aceita esse registro apenas para conferência de metadados e o classifica como `NAO_VERIFICAVEL` para leitura de amostras. **Não é correto classificá-lo como íntegro, inválido ou vazio com base apenas nessas consultas.** Nenhuma tentativa de conversão, edição ou recuperação por formatos não suportados foi realizada.

## 8. Ocorrências, integridade e segurança

- **Ocorrência conhecida:** primeira tentativa de backup da etapa anterior falhou por modo de boot (`0x13`), antes da leitura integral; uma tentativa subsequente obteve o backup completo e a segunda leitura consistente. Não há falha nova reportada nas capturas dos verificadores lógicos.
- **Falhas de amostras:** o verificador reportou aprovação na extensão executada. Pelo fluxo do código, qualquer `erros > 0`, `valida != true`, contagem incorreta, alteração de catálogo, interrupção de sessão ou estado não ocioso causaria abortamento. Essa conclusão é condicionada à confiança no próprio firmware e no código do verificador, e não substitui revisão do JSON privado detalhado.
- **Escritas:** os procedimentos da etapa lógica foram projetados e inspecionados para transmitir somente comandos de consulta. As capturas apresentadas não registram gravação, apagamento, formatação, calibração ou ensaio. A ausência de comandos de escrita **não é prova instrumental universal da ausência de escritas internas incidentais**.
- **Estado antes/depois:** o verificador exige `OCIOSO`, volume LittleFS pronto e mesma ocupação/revisão do catálogo no início/fim. A saída de sucesso fornece evidência indireta de que essas comparações passaram, sem disponibilizar os JSON individuais de `STATUS`/`ESPACO` no chat.
- **Backups:** os arquivos binários e os resumos JSON detalhados devem permanecer privados, fora do Git/repositórios públicos; preservar hashes, cópia redundante e controle de acesso. Não publicar NVS ou dump completo.

## 9. Limitações restantes

1. **Restauração física ainda não validada.** Backup bruto consistente não garante recuperação bem-sucedida após falha de upload.
2. **Arquivo legado não verificável por USB JSON v2 atual**, embora seu metadado esteja acessível.
3. **Arquivo histórico incompleto permanece sem fechamento válido.** A recuperabilidade das 90 amostras não torna o ensaio concluído.
4. **Não houve recálculo independente de CRC sobre os binários LittleFS.** O firmware R1 forneceu os sinais `valida`/`erros` usados na auditoria.
5. **Nenhum teste da EXP2 em hardware real foi autorizado ou realizado.** A EXP2 possui evidências anteriores de compilação e testes em software, não de operação física.
6. **Metrologia não validada.** A célula de 20 kg está sob suspeita de defeito; coeficiente provisório 1 não produz valores rastreáveis em kgf.
7. **Risco de futura gravação:** um fluxo comum da IDE pode incluir regravação da tabela de partições; compatibilidade de mapa por si só não demonstra que o LittleFS será preservado durante um upload. O procedimento de gravação deverá ser delimitado e autorizado separadamente.

## 10. Classificação e parecer

| Item | Classificação |
|---|---|
| EXP2: implementação e testes C++ anteriormente documentados | **VALIDADO EM SOFTWARE** (conforme Checkpoint 16; não reexecutado nesta etapa) |
| EXP2: compilação-alvo ESP32 | **COMPILAÇÃO DOCUMENTADA**, sem gravação |
| Partições R1 versus referência EXP2 | **VALIDADO POR LEITURA FÍSICA E COMPARAÇÃO OFFLINE** |
| Backup integral/segunda leitura da região LittleFS | **CONSISTENTE BYTE A BYTE**, restauração não testada |
| Inventário da revisão 1 do catálogo | **CONCLUÍDO: 13 registros** |
| 11 registros concluídos, formato 3 | **METADADOS/FECHAMENTO E BLOCOS VALIDADOS VIA FIRMWARE** |
| Registro incompleto, formato 3 | **INCOMPLETO HISTÓRICO: 90/90 AMOSTRAS RECUPERÁVEIS VALIDADAS VIA FIRMWARE; SEM RODAPÉ** |
| Registro legado, formato 0 | **IDENTIFICADO; INTEGRIDADE DAS AMOSTRAS NÃO VERIFICÁVEL PELO PROTOCOLO ATUAL** |
| EXP2 instalada/testada fisicamente | **NÃO** |
| Upload/rollback físico/restauração | **NÃO REALIZADOS / NÃO AUTORIZADOS** |

**Parecer técnico:** a autorização de **inventário lógico por leitura** foi cumprida na extensão verificável do protocolo atual. Foi encerrada a paginação, identificados 13 registros e conferidas 3.452/3.452 amostras acessíveis dos 12 registros de formato 3, sem erro reportado pelo verificador. O registro incompleto é historicamente identificado e teve suas 90 amostras recuperáveis aprovadas, mas permanece sem fechamento. O registro legado não foi nem pode ser considerado integralmente validado por esse protocolo.

**Recomendação à Coordenação:** aceitar o encerramento desta etapa de leitura, manter preservados R1 e backups privados e avaliar **se** autoriza uma futura etapa **distinta** de gravação experimental controlada da EXP2, com procedimento específico que preserve a partição LittleFS, backup redundante e roteiro de retorno à R1. **Este relatório não autoriza upload, rollback ou ensaio.** A decisão é exclusiva da Coordenação e Arquitetura.

## 11. Arquivos de evidência de referência

- `PACOTE_ENCAMINHAMENTO_CAL01B_EXP2_INVENTARIO_LOGICO_SOMENTE_LEITURA_2026-11-17.zip`: autorização formal, prompt, Checkpoints 16/17 e relatório anterior.
- `RELATORIO_TECNICO_CAL01B_EXP2_LEITURA_R1_CHECKPOINT_2026-11-17.md`: leituras da tabela, backup físico e inventário parcial.
- `ALTERACOES_V017_R1.md`: identidade da falha histórica de fechamento do arquivo `FAA032865CC95E9F-1`.
- `CAL01B_VERIFICADOR_LOGICO_SOMENTE_LEITURA_V1.zip`: implementação do verificador, documentação e testes simulados.
- Capturas apresentadas do modo `incompleto` (90/90) e do modo `todos` (3.452/3.452), além das respostas JSON de consulta.
- Evidência privada local anunciada pela ferramenta: `EVIDENCIAS_PRIVADAS_R1/CAL01B_R1_INVENTARIO_TODOS_20261117_225320.json`, **não anexada a este relatório**. Mantê-la privada, pois contém identificadores e hashes dos ensaios.

**Encerramento técnico:** sem modificação de firmware e sem operações de escrita solicitadas na Flash. Encaminhar o documento à Coordenação para parecer formal.
