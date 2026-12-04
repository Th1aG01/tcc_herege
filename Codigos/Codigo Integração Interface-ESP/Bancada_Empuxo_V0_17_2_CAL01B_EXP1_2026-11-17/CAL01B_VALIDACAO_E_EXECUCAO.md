# CAL 01B — reprodução de testes, critérios de aceite e validação física FUTURA

## Condição desta entrega

Código C++ modificado, **não compilado/validado em execução nesta rodada**. 15/15 verificações estáticas aprovadas. 141 cenários de regressão e 33 novos foram preparados, total 174, ainda não executados com EXP1. A compilação nativa falhou por dependência ausente; toolchain ESP32 indisponível.

## 1. Reproduzir em computador sem conectar ESP32

Requisitos: Python 3, `g++` C++17, ArduinoJson **7.4.2** (biblioteca real). Não incluir `ArduinoJson` dentro do código da aplicação; usar instalação separada.

Na pasta extraída:

```bash
# Verificações estáticas, com ZIP oficial R1 acessível
CAL01B_R1_ZIP=/caminho/Bancada_Empuxo_V0_17_R1.zip python3 -m unittest -v validacao_nativa.test_cal01b_static

# Compilação nativa com sanitizadores
# Substitua /caminho/ArduinoJson-7.4.2/src pelo local da biblioteca REAL

g++ -std=c++17 -Wall -Wextra -Werror -pedantic \
  -fsanitize=address,undefined -fno-omit-frame-pointer -g -no-pie \
  -Ivalidacao_nativa/mocks -I/caminho/ArduinoJson-7.4.2/src \
  validacao_nativa/test_firmware.cpp -o validacao_nativa/test_firmware

python3 validacao_nativa/run_tests.py
```

Rejeitar aceite se qualquer cenário falhar. O executor grava `resultados.json` e `*.jsonl`; diferenciar esses **novos** arquivos gerados dos históricos originários do ZIP R1. Não aceitar 141/141 históricos como regressão da EXP1. Fazer análise de firmware por compilação com a toolchain ESP32 nas mesmas bibliotecas da R1; confirmar tamanho de programa/RAM e `measureJson()` nos casos extremos.

## 2. Critérios para a coordenação aceitar a etapa de software

1. Compilação nativa C++17 sem erro, sanitizadores sem falha, **174/174 cenários** passando ou ajuste documentado após análise.
2. Compilação ESP32 Arduino Core + bibliotecas R1 sem alteração de GPIO, rádio, partições ou armazenamento.
3. Verificar bytes do JSON `STATUS` no pior cenário e eventos com 32 pares extremos abaixo dos 1536 bytes. Verificar fila de 8192 bytes e cache de oito pedidos, inclusive desligamento de USB e `availableForWrite()=0`.
4. Confirmar retorno e rejeições para 5, 12, 32, valor assinado e extremos; `TARA`/coeficiente inalterados; nenhum segundo `read()` no mesmo ciclo.
5. Confirmar ausência de abertura, escrita, remoção, formatação de LittleFS e manutenção dos dados históricos.
6. Validar comportamento ao transmitir LoRa, listar/excluir catálogo, executar ensaio, cancelar, repetir ID, usar sessão inválida e sofrer timeout/reset.
7. Executar teste de carga de RAM/heap e tempos reais após autorização formal específica de gravação/ensaios.

## 3. Roteiro físico futuro — SOMENTE depois de nova autorização

1. Manter motor/ignição fisicamente desconectados. Não usar a célula de 20 kg suspeita.
2. Guardar captura de versão e inventário dos ensaios LittleFS do ESP32, verificar que existe backup dos registros e da R1. Conferir hash do ZIP R1.
3. Após liberação expressa da coordenação, gravar EXP1 e validar primeiro `IDENTIFICAR`/`STATUS` e passagem de sessão/ID **sem iniciar aquisição**.
4. Com HX711 e célula/simulador confiáveis, realizar coleta limitada, conferir ausência de novos ensaios ou alteração nos arquivos existentes, observar tempo entre amostras e verificar tara/coefficient antes/depois.
5. Testar comunicação intermitente, sensor desconectado, cancelamento e retomada sem aplicação automática de perfil.
6. Somente após liberação de integração Python, implementar e validar a fonte USB real, depois calibrar com carga de referência apropriada. Não confundir captura com validação metrológica.

**Nenhum desses testes físicos ou integração Python foi executado na CAL 01B EXP1.**
