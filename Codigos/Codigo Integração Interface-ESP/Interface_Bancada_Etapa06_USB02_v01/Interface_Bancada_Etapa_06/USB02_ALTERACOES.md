# Relatório de implementação — USB 02 (calibração e tara)

**Data:** 16/11/2026  
**Projeto:** TCC — Bancada de Empuxo BRAVO / UNIVAP  
**Base da interface:** USB 01 v0.1, SHA-256 `1178cc069aab2cfdf1dda0a34adb7ea6ca39cb48d359a229f195c3183dfb34c1`  
**Firmware referência:** V0.17.1 R1, SHA-256 `0c077d4e5c61982fb58cc73fb96214bb412a03a6369b5f125acaa7f404a4b3af`. **Nenhuma alteração no firmware.**

## Arquivos Python alterados

- `comunicacao_usb.py`: aproveitada thread + filas USB 01; adicionados comandos `CONFIGURAR_CALIBRACAO`, `CONSULTAR_CALIBRACAO` e `TARA`. Um comando por vez; IDs crescentes na sessão; validação de coeficiente finito não nulo; timeouts e retransmissão de *payload idêntico*; resposta `aceito` de tara não significa conclusão; evento terminal com ID e sessão precede a confirmação; novo `STATUS` reconcilia o estado. Em desconexão ou sessão inválida, operação pendente é interrompida sem envio automático em outra sessão.
- `main.py`: comandos explícitos no painel USB, seleção de perfil local separada de aplicação no ESP, confirmação visual, estado de calibração e tara reportado por STATUS, bloqueio de controles em operações pendentes, sensor indisponível, ensaio demonstrativo ou ESP não ocioso; logs e erros sem bloquear Tk. Botão antigo Tara agora chama a comunicação real. Versão visual USB 02.
- `calibracao.py`: rótulo e texto explicam **contagens/kgf**; seleção de perfil continua exclusivamente local.
- `perfis_calibracao.py`: leitura do JSON local usa o mesmo parser estrito da importação, rejeitando chaves duplicadas e constantes não finitas sem regravar ou substituir o cadastro.

## Arquivos adicionados ou atualizados

- `test_usb02.py`: 16 novos testes (com mock da porta), incluindo sucesso, erros, estados bloqueados, timeout, sessão nova, desconexão e preservação de perfis.
- `test_gui_usb02.py`: 3 testes da integração real Tk + worker + porta simulada, com confirmações automatizadas e sem envio a motor.
- `USB02_VALIDACAO.md`: sequência de ensaios **físicos ainda pendentes**.
- `LEIA_ME.md`, `VERSAO.txt`, `requirements-usb02.txt`: atualização de uso e versionamento. Mantidos `requirements-usb01.txt`, `USB01_VALIDACAO.md` e `test_usb01.py` para regressão.

## Ensaios de software realmente executados

- `python -m unittest -v test_usb01.py test_usb02.py`: **27/27 passaram** (11 USB 01 + 16 USB 02), no ambiente Linux do desenvolvimento.
- `xvfb-run -a python -m unittest -v test_gui_usb02.py`: **3/3 passaram** com interface Tk em display virtual.
- `python -m compileall -q .`: verificação sintática Python aprovada.

Total: **30 testes automatizados aprovados no ambiente de desenvolvimento**. Mocks não substituem placa e HX711 reais; o ambiente físico Windows não foi testado nesta etapa.

## Limites e segurança

- Selecionar perfil não transmite configuração. É preciso ação e confirmação explícita.
- Enviar `CONFIGURAR_CALIBRACAO` invalida a tara; `TARA` exige dez leituras do HX711 e confirmação terminal.
- O ESP32 continua sendo autoridade sobre aceitação e estado; `pronta_para_uso` significa prontidão **operacional**, não validação metrológica.
- O coeficiente `1` ou qualquer valor arbitrário usado em teste não é medida física validada.
- Nenhum ensaio foi comandado, recuperado, apagado ou transmitido pela USB 02; LittleFS e firmware não foram alterados.
- O botão visual **Iniciar teste** continua demonstrativo; ignição permanece fora do código de integração e deve ser fisicamente desabilitada na bancada.
- Verificação física com a placa, cabos, sensor e COM real: **PENDENTE**; aplicar roteiro `USB02_VALIDACAO.md` antes de aprovar.
