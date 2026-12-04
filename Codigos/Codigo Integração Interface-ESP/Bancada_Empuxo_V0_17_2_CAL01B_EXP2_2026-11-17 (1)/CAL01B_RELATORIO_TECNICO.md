> **HISTÓRICO EXP1 — SUPERADO NA EXP2:** este relatório descreve a entrega original EXP1 sem compilação nativa. Para os resultados novos e verificados da EXP2, consulte `CAL01B_EXP2_RELATORIO_VALIDACAO_2026-11-17.md`.

# Relatório técnico — CAL 01B | Firmware experimental de leitura bruta HX711

**Projeto:** TCC Bancada de Empuxo — BRAVO/UNIVAP  
**Data:** 17/11/2026  
**Status:** código-fonte experimental IMPLEMENTADO, **NÃO VALIDADO EM EXECUÇÃO C++/ESP32**  
**Versão EXP:** `V0.17.2-CAL01B-EXP1`  
**Linha-base oficial:** `V0.17.1 R1` — congelada e preservada  
**Protocolo:** USB/Serial JSON v2 / LoRa BT/1 / LittleFS formato 3

## 1. Autorização e escopo

Implementar, sem gravar na placa nem alterar o firmware oficial, **somente** os comandos `COLETAR_HX711_BRUTO` e `CANCELAR_COLETA_HX711` para capturar até 32 contagens ADC assinadas com tempo relativo, sem ensaio e sem armazenamento persistente. Não foram feitas alterações na GUI Python nem iniciadas funções de motor/ignição.

**Base R1 conferida por SHA-256:** `0c077d4e5c61982fb58cc73fb96214bb412a03a6369b5f125acaa7f404a4b3af`.

## 2. Arquitetura implementada

1. Estado volátil `DiagnosticoHX711` de 32 `int32_t` e 32 `uint32_t`, com ID, início, contadores, campo ativo e indicador de terminal pendente (aprox. 256 bytes para os dados, além do estado).
2. `COLETAR_HX711_BRUTO`: quantidade **5–32**, padrão **12**, validação numérica e de identidade, sensor recente e condições seguras. Resposta compacta `fase:"aceito"` com estado `COLETANDO_HX711`, sem confundir aceite e término.
3. No ponto existente do `loop()`, quando o HX711 indica `is_ready()`, **uma única conversão** é consumida: `celula.read()` no modo diagnóstico, `celula.get_value()` no modo original. Não foram criados laços bloqueantes, novas tarefas ou leitores concorrentes.
4. Contagens verificadas no intervalo **[-8388608, +8388607]**, sem compensar tara nem alterar coeficiente; duração máxima local **8000 ms**. O watchdog existente de falta de HX711 em **2000 ms** permanece ativo, inclusive sua invalidação de tara quando ocorre falha física.
5. Evento terminal autocontido e limitado, com arrays `leituras_brutas`/`tempos_ms`, código `COLETA_HX711_CONCLUIDA` e fase concluída; cancelamento/falha não entregam série parcial válida.
6. `CANCELAR_COLETA_HX711`: exige `coleta_id` original, responde ao ID próprio e emite terminal cancelado pelo ID original. Não modifica `CANCELAR` do rádio.
7. Nova coleta bloqueada enquanto houver terminal sem espaço para entrada na fila USB; terminal fica no cache de oito operações e pode ser reenviado com o **mesmo ID/parâmetros**, sem nova coleta. `quantidade` e `coleta_id` foram inseridos na normalização para evitar colisões semânticas.
8. `STATUS` expõe informações compactas apenas durante o diagnóstico; `IDENTIFICAR` expõe a capacidade 32; `AJUDA` inclui dois novos comandos. Protocolos, GPIO, armazenamento e LoRa existentes não foram modificados.

## 3. Arquivos modificados

| Arquivo | Natureza |
|---|---|
| `Bancada_Empuxo_V0_17/Bancada_Empuxo_V0_17.ino` | Apenas extensão USB/HX711, versão e guardas; nenhuma refatoração estrutural |
| `validacao_nativa/test_firmware.cpp` | Ajuste do teste de versão + 33 cenários de coleta sintética |
| `validacao_nativa/run_tests.py` | Adição de 33 casos ao executor histórico de 141 |
| `PROTOCOLO_USB.md` | Apêndice com contrato, erros, operação e reconciliação |
| `VERSAO.txt`, `LEIA_ME.md`, `COMANDOS_E_TESTES.md`, `VALIDACAO.md` | Identificação experimental, instruções e limitações |

**Arquivos de código preservados byte a byte:** `Armazenamento.h`, `ComandosArmazenamento.h`, `TransferenciaLoRa.h`. Sem alteração em `PROTOCOLO_LORA.md` ou `FORMATO_E_RECUPERACAO.md`.

**Adicionados:** `validacao_nativa/test_cal01b_static.py`, este relatório, `CAL01B_VALIDACAO_E_EXECUCAO.md`, `CAL01B_ROLLBACK_R1.md`, registro de testes, diff e novo manifesto SHA-256.

## 4. Testes efetivamente executados nesta rodada

| Verificação | Resultado REAL |
|---|---|
| SHA-256 do ZIP R1 | Conforme o hash congelado |
| Suíte estática Python (`test_cal01b_static.py`) | **15/15 aprovados** |
| Simulação independente do tamanho do evento de 32 pares com Python `json.dumps` | **914 bytes** no exemplo extremo (NÃO ArduinoJson embarcado) |
| `python -m py_compile validacao_nativa/run_tests.py` | OK |
| Compilação nativa C++ com g++ + ASan/UBSan | **BLOQUEADA**: `ArduinoJson.h: No such file or directory` |
| Execução dos 141 testes nativos históricos com EXP1 | **NÃO EXECUTADA**: compilação bloqueada |
| Execução dos 33 testes nativos novos com EXP1 | **NÃO EXECUTADA**: compilação bloqueada |
| Compilação ESP32 Arduino Core/ESP-IDF | **NÃO EXECUTADA**: toolchain indisponível |
| Gravação/ensaio físico/integração Python | **NÃO REALIZADA** por restrição expressa |

Os testes estáticos verificam hashes, escopo da alteração, igualdade dos módulos críticos, pinagem, pontos de leitura e guardas escritos; **não executam** o firmware nem podem provar ausência de condições de corrida, overflow, temporização física ou regressões funcionais.

Os resultados históricos `*.jsonl`, `resultados.json` e `VALIDACAO.md` oriundos do R1 **não** demonstram execução da versão EXP1. São preservados apenas para rastreabilidade histórica.

## 5. Riscos e limitações conhecidos

- **P1 — Testes C++ não executados:** o código precisa de ArduinoJson 7.4.2 para validação de sintaxe/API, testes nativos e medição real de mensagens. Não autorizar flash/integração Python antes de 174 testes e compilação-alvo.
- **P1 — Tamanho real de `STATUS` e terminal:** medição de 914 bytes refere-se a um exemplo codificado por Python, não a execução da biblioteca embarcada. Necessário testar casos extremos na versão compilada.
- **P1 — Backpressure/reconexão:** o cache de oito operações e a fila serial são finitos. Retenção de terminal e replay foram implementados no código, mas ainda não validados em execução. Uma reinicialização elimina os dados RAM e muda a sessão.
- **P2 — Tempo e estabilidade:** 8000 ms e 2000 ms são limites lógicos; a cadência física, ruído, saturação e estabilidade não foram medidos. Nenhum resultado de calibração é automaticamente válido.
- **P2 — Fault-path HX711:** a falha física continua podendo invalidar a tara, conforme comportamento legado. A coleta normal ou cancelada não altera tara/coefficient.
- **P2 — Risco de perda histórica em upload:** qualquer gravação futura exige confirmação do método que não apague LittleFS, mesmo que o firmware em si não faça escrita durante diagnóstico.
- **P2 — Integração Python posterior:** não implementada e não autorizada nesta rodada; perfis sintéticos CAL 01 continuam bloqueados para uso operacional.

## 6. Classificação de conclusão e recomendação

- **IMPLEMENTADO (código-fonte):** dois comandos, estado temporário, leitura cooperativa, resposta/evento, erros, ID/cache, rejeições, cancelamento e documentação.
- **VALIDADO ESTATICAMENTE:** 15/15 verificações, integridade da base, comparações dos módulos imutáveis e estimativa independente JSON.
- **VALIDADO EM EXECUÇÃO NATIVA:** **NÃO**, pendente ArduinoJson 7.4.2.
- **VALIDADO EM TOOLCHAIN ESP32:** **NÃO**.
- **VALIDADO FISICAMENTE:** **NÃO**.
- **PENDENTE:** compilar, corrigir eventuais erros, executar 174 cenários nativos, compilação ESP32 e revisão de segurança antes de solicitar autorização de upload; só depois integração Python real.

**Recomendação para a coordenação:** receber este ZIP como **candidato experimental de implementação**, com ressalva impeditiva de validação funcional. **Não aprovar gravação no ESP32 nem integração Python com base somente nesta entrega.** Preservar V0.17.1 R1 como firmware oficial para rollback.
