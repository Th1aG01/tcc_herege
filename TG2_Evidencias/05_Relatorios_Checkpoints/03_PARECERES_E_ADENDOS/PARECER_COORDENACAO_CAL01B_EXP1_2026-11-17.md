# Parecer de Coordenação — CAL 01B / EXP1

**TCC:** Bancada de Medição de Empuxo — BRAVO / UNIVAP  
**Data:** 17/11/2026  
**Origem:** Checkpoint 14, CAL 01 Python em simulação  
**Firmware oficial preservado:** V0.17.1 R1  
**Firmware em análise:** V0.17.2-CAL01B-EXP1 — experimental  
**Decisão:** **ACEITO COMO CANDIDATO DE IMPLEMENTAÇÃO; NÃO APROVADO PARA GRAVAÇÃO OU INTEGRAÇÃO OPERACIONAL.**

## 1. Escopo apresentado

Foram acrescentados em código-fonte os comandos diagnósticos `COLETAR_HX711_BRUTO` e `CANCELAR_COLETA_HX711`, coleta cooperativa de 5 a 32 amostras, dados temporários em RAM, evento terminal, controles de sessão/ID e guardas de concorrência. O relatório de origem informa preservação da pinagem, LoRa e armazenamento LittleFS. Não há evidência de firmware compilado ou executado.

## 2. Verificações independentes nesta coordenação

- Arquivo recebido: `Bancada_Empuxo_V0_17_2_CAL01B_EXP1_2026-11-17(1).zip`.
- SHA-256 do ZIP recebido: `d21fde8fc8c76874496bb4f59b088caa807779f22df95d0f28b019a035f1aacd`.
- Integridade ZIP: `ZipFile.testzip()` sem erros; **172 entradas**.
- Manifesto **`SHA256_ARQUIVOS_CAL01B.txt`**: **171/171 arquivos verificados**, sem divergências; não lista a si próprio.
- `validacao_nativa/run_tests.py`: contém **174 nomes de cenário distintos**, incluindo 33 casos novos `hx_*`; não significa que tenham sido executados.
- Suíte estática: **8 testes aprovados e 7 encerrados com erro de pré-requisito**, pois o ZIP R1 específico referenciado pela suíte (`/mnt/data/Bancada_Empuxo_V0_17_R1_Correcao_Fechamento_LittleFS(6).zip`) não está disponível nesta sessão. O relatório de desenvolvimento relata 15/15 no seu ambiente original; a coordenação não conseguiu reproduzir integralmente.
- `python -m py_compile validacao_nativa/run_tests.py`: aprovado.
- C++ com ArduinoJson 7.4.2: **não compilado**. Biblioteca indisponível localmente; tentativa de obtenção externa sem sucesso. Não houve execução de 141 regressões ou 33 cenários novos nesta sessão.
- Toolchain ESP32: **não disponível** neste ambiente; compilação-alvo não executada.
- Gravação, medições e calibração físicas: **não realizadas**.

**Rastreabilidade:** `SHA256SUMS.txt`, preservado do R1, é histórico. **Oito arquivos desse manifesto antigo não correspondem à versão EXP1** por terem sido atualizados. Não utilizá-lo como manifesto da entrega atual; documentar/renomear seu caráter histórico. O manifesto oficial atual é `SHA256_ARQUIVOS_CAL01B.txt`.

## 3. Riscos que impedem liberação

1. A implementação C++ não tem compilação comprovada (ArduinoJson/Core ESP32), logo não é possível atestar compatibilidade de APIs e compilação.
2. Nenhum dos 174 cenários de execução nativa foi efetivamente reproduzido na EXP1 nesta coordenação.
3. Limites de tamanho reais de `STATUS` e evento de 32 pares, backpressure/replay, isolamento de HX711, preservação de tara/coeficiente e concorrência precisam ser confirmados em execução.
4. Preservação de LittleFS em upload posterior depende também das configurações de gravação/partições, não apenas do código.

## 4. Condições para nova avaliação

- Disponibilizar o ZIP oficial R1 com hash `0c077d4e5c61982fb58cc73fb96214bb412a03a6369b5f125acaa7f404a4b3af` para os testes estáticos comparativos.
- Providenciar ArduinoJson **7.4.2** em diretório de dependências separado, sem modificar o código da aplicação apenas para suprir o ambiente.
- Compilar C++17 com ASan/UBSan e executar `validacao_nativa/run_tests.py`; registrar resultados novos de **174/174** ou diagnosticar e corrigir individualmente cada falha, sem reescrever o R1.
- Compilar para a placa ESP32 com as bibliotecas e partição da versão oficial; registrar tamanho e eventuais avisos.
- Medir `measureJson()`/tamanhos realmente emitidos, incluindo `STATUS` e a coleta com 32 pares; testar fila/ID/replay/cancelamento e regressões de LittleFS/LoRa.
- Entregar nova versão experimental separada se houver correções, com ZIP, relatório, diff, manifesto SHA-256, logs novos e procedimento de rollback.

**Não autorizar upload nem integração real Python antes da nova avaliação.** Permanecem fora do escopo a célula de 20 kg sob suspeita de defeito, ignição, ensaios de motor e calibração metrológica.

**Próxima etapa:** CAL 01B — validação de compilação e execução; **Checkpoint 15 reservado**, sem declarar aprovação funcional ainda.
