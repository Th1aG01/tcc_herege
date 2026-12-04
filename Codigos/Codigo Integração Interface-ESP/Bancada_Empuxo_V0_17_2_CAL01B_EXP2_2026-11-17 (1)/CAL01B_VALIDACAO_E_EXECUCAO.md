# CAL 01B EXP2 — Execução e critérios de aceite

## O que foi realizado

Em Linux, Python 3.13.5, g++ 14.2.0, ArduinoJson oficial 7.4.3, C++17 e sanitizadores ASan/UBSan:

- 15/15 testes estáticos (`validacao_nativa.test_cal01b_static`) aprovados contra ZIP R1 íntegro.
- Compilação nativa aprovada, sem advertências no comando com `-Werror`.
- 174/174 cenários executados com código EXP2, 141 herdados e 33 de diagnóstico, aprovados.
- JSON `STATUS` durante coleta: 1369 bytes na condição ensaiada; evento terminal de 32 amostras negativas extremas e id máximo: 712 bytes. Limite de 1535 bytes por resposta.
- Nenhum acesso a hardware real, nenhum upload e nenhuma escrita LittleFS real. LittleFS é mock na execução nativa.

A captura de Arduino IDE 2.3.10 enviada pelo usuário mostra estatísticas de uso do programa (397188 bytes, 30%) e variáveis globais (63252 bytes, 19%) para DOIT ESP32 DEVKIT V1, sem erros visíveis. Não há log completo da compilação-alvo nem evidência de core/partição ou bibliotecas além de ArduinoJson 7.4.3; a compilação ESP32 não foi reproduzida neste ambiente.

## Reproduzir sem conectar a placa

Na pasta extraída, instale ArduinoJson **7.4.3 real** em diretório externo, com cabeçalhos em `/caminho/ArduinoJson/src`. Não usar mocks de ArduinoJson.

```bash
CAL01B_R1_ZIP=/caminho/R1_original.zip python3 -m unittest -v validacao_nativa.test_cal01b_static

g++ -std=c++17 -Wall -Wextra -Werror -pedantic \
 -fsanitize=address,undefined -fno-omit-frame-pointer -g -no-pie \
 -Ivalidacao_nativa/mocks -I/caminho/ArduinoJson/src \
 validacao_nativa/test_firmware.cpp -o validacao_nativa/test_firmware

python3 validacao_nativa/run_tests.py
```

`run_tests.py` escreve/atualiza `validacao_nativa/resultados.json` e `*.jsonl`: **não confundir esses arquivos gerados com o histórico que veio no R1**. Para evidência reproduzida nesta entrega, consultar `CAL01B_EXP2_RESULTADOS_174.json` e `CAL01B_EXP2_TESTES_174.log` na raiz.

## Interpretação dos resultados

Os testes exercitam mocks de GPIO, Serial, HX711, LoRa, LittleFS e temporização. ASan/UBSan não reportaram falhas nos 174 processos. Isso valida o comportamento de software coberto, **não valida temporização física, sinal elétrico, calibração metrológica nem integridade de partições em eventual gravação**.

Se futuramente a coordenação autorizar um teste com hardware confiável, preservar esquema de partições, backup dos ensaios, firmware R1 e ignição fisicamente desconectada. Nenhum teste físico com célula de 20 kg suspeita está autorizado.
