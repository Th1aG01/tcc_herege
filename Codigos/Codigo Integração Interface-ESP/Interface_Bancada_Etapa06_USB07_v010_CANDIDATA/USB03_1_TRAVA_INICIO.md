# USB 03.1 — Reforço da trava operacional para iniciar ensaio

**Projeto:** TCC Bancada de Empuxo — BRAVO / UNIVAP  
**Data:** 16/11/2026 (horário da etapa no Brasil)  
**Origem:** `Interface_Bancada_Etapa06_USB03_v01.zip`  
**Destino:** `Interface_Bancada_Etapa06_USB03_v011.zip`  
**Firmware:** ESP32 V0.17.1 R1, INALTERADO; LittleFS interno e protocolo USB JSON v2 preservados.

## Diagnóstico e motivação

A USB 03 v0.1 **já bloqueava o início** quando `calibracao.pronta_para_uso` não era `true` no `STATUS` do ESP32. A callback `_iniciar_teste` também verificava o estado, e a própria rotina `acaoIniciar` do firmware rejeita `CALIBRACAO_NAO_CONFIGURADA` e `TARA_NAO_PRONTA`. Portanto, não foi criada uma trava do zero.

Foi encontrada uma melhoria localizada: durante o envio de `CONFIGURAR_CALIBRACAO` e `TARA`, os botões de calibração eram imediatamente atualizados, mas o botão Iniciar podia permanecer visualmente disponível até a próxima atualização. A callback já barrava o envio enquanto a operação estivesse pendente. A correção sincroniza também a apresentação e explica o bloqueio.

## Modificações de código

- `comunicacao_usb.py`: `permitir_inicio` exige campos explícitos `calibracao.configurada`, `calibracao.valida`, `tara.pronta`, além de `calibracao.pronta_para_uso`, sensor e armazenamento; ausência de confirmação bloqueia por segurança.
- `main.py`: atualiza os botões de ensaio ao iniciar operações de calibração/tara, sem aguardar o próximo STATUS, e mostra indicação textual de bloqueio/liberação sob os botões. O critério continua derivado exclusivamente do STATUS do ESP32 e das operações pendentes. A callback mantém a segunda verificação antes do envio.
- `test_usb03.py`: mock de STATUS agora reproduz o campo `calibracao.valida` do firmware real e inclui teste de bloqueio por pré-condição ausente.
- `test_gui_usb03.py`: acrescenta testes de bloqueio até concluir configuração+tara, bloqueio imediato ao reconfigurar e bloqueio após reconexão com sessão e calibração reiniciadas. Ajustado o teste de desenho manual para cancelar o callback Tk agendado antes da chamada direta, evitando aviso de Tcl no teardown.
- `VERSAO.txt` e `LEIA_ME.md`: identificação de atualização e instruções coerentes. Nenhuma alteração no firmware, Flash/LittleFS, protocolo ou dados de ensaio.

## Condições para o botão “Iniciar teste” ficar disponível

1. USB conectada e `STATUS` real atualizado e válido.
2. ESP32 `OCIOSO`, nenhuma aquisição/preparação, calibração/tara/consulta pendentes.
3. `calibracao.configurada == true`, `calibracao.valida == true`, `calibracao.pronta_para_uso == true`.
4. `tara.pronta == true`, sem tara em andamento; HX711 respondendo.
5. LittleFS pronto, sem operações de rádio/catálogo impeditivas no STATUS.

Se faltar qualquer condição, o botão fica desabilitado, com explicação textual. Mesmo acionamento programático de `_iniciar_teste()` não envia `INICIAR` se a verificação falhar. O firmware mantém proteção local independente do computador.

**Limitação importante:** `calibracao.valida`/`pronta_para_uso` são *validações operacionais* de coeficiente configurado, finito e não zero, com tara concluída e sensor respondendo. Elas **não** significam calibração metrológica comprovada. Coeficiente provisório `1 contagem/kgf` ainda pode tornar o sistema operacionalmente pronto; usar apenas para ensaios benignos de software, nunca como medida calibrada de força.

## Testes de software

No ambiente de teste (Python 3.13, porta serial simulada e Linux Xvfb):

- `python -m unittest -q test_usb01.py test_usb02.py test_usb03.py` — 41/41 OK (antes 40).
- `xvfb-run -a python -m unittest -q test_gui_usb02.py test_gui_usb03.py` — 9/9 OK (antes 6).
- `python -m compileall -q .` — sem erros de sintaxe.

**Total: 50/50 aprovados** (46 regressões + 4 casos novos). Não equivale a teste físico da versão v0.1.1.

## Validação física sugerida (somente célula 20 kg, sem motor e com ignição fisicamente desconectada)

1. Conecte USB após reiniciar o ESP32; aguarde STATUS. Antes de configurar, **Iniciar teste** deve ficar desabilitado com motivo “Configure um coeficiente”.
2. Configure um perfil de teste e aplique o coeficiente; a tara é invalidada, e **Iniciar teste** deve continuar desabilitado e indicar nova tara.
3. Execute TARA sem carga; durante a operação o início permanece bloqueado. Após `TARA_CONCLUIDA`/STATUS pronto, deve habilitar e indicar **início liberado operacionalmente**.
4. Opcional: execute um ensaio benigno curto com força leve. Após encerrar, o botão pode voltar a habilitar se o estado operacional ainda estiver pronto; isso é correto.
5. Desconecte/reconecte a COM ou reinicie o ESP32; após novo STATUS não configurado, o início deve ficar desabilitado novamente.

Não desabilitar circuitos de proteção locais. Não realizar acionamento de ignição. Os dados existentes no LittleFS devem permanecer intactos; a alteração é exclusivamente no Python.

## Status

**IMPLEMENTADO E VALIDADO EM SOFTWARE. VALIDAÇÃO FÍSICA DO REFORÇO PENDENTE.**

A captura enviada em 16/11/2026 pelo operador confirma **ensaio USB 03 v0.1** concluído com 297 amostras gravadas no ESP32 e 295 recebidas na GUI em 28 segundos, mas **não** valida fisicamente as alterações desta v0.1.1.
