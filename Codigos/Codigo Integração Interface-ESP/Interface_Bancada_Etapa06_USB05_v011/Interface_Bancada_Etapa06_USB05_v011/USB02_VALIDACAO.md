# USB 02 — roteiro de verificação física (pendente)

**Data de desenvolvimento:** 16/11/2026  
**Base:** Python Etapa 06 + USB 01 v0.1 / firmware ESP32 V0.17.1 R1 (congelado).  
**Estado:** implementado e validado em software com mocks; **não validado fisicamente nesta entrega**.

## Preparação

1. Use o ZIP completo desta entrega (USB 02), não a Etapa 06 nem a USB 01 original.
2. Mantenha ignição e motor **fisicamente desconectados**. Trabalhe apenas com ESP32, HX711 e célula de 20 kg de testes, sem carga aplicada durante a tara.
3. Feche o Monitor Serial da Arduino IDE e qualquer programa que ocupe a mesma COM. A abertura da porta pode reiniciar o ESP32 e mudar a sessão.
4. Instale a dependência (`py -3 -m pip install -r requirements-usb02.txt` no Windows) e execute `INICIAR.bat` ou `py -3 main.py` na pasta da interface.
5. Anote COM, horário, firmware, sessão e estado de calibração/tara informado pelo ESP; **não assuma persistência da tara/calibração após reboot**.

## Sequência recomendada

| # | Ação | Resultado a observar | Campo de resultado |
|---|---|---|---|
| 1 | Conectar COM; aguardar `IDENTIFICAR` + `STATUS` | Firmware 0.17.1, sessão válida, estado ESP `OCIOSO`, USB conectada | PENDENTE |
| 2 | Consultar calibração sem perfil carregado | `CONSULTAR_CALIBRACAO` concluído, novo `STATUS`, sem alterar coeficiente/tara | PENDENTE |
| 3 | Criar perfil **provisório para teste de comunicação**, com coeficiente `1` contagem/kgf, e clicar **Carregar perfil** | Seleção local apenas; valor não enviado automaticamente ao ESP32 | PENDENTE |
| 4 | Clicar **Aplicar coeficiente do perfil ao ESP32** e confirmar | `CONFIGURAR_CALIBRACAO` concluído + novo `STATUS`; `configurada=true`; `tara.pronta=false`, independentemente da tara anterior | PENDENTE |
| 5 | Com célula sem carga, clicar **Tara / zerar leitura** e confirmar | Primeiro `aceito`; **somente** `TARA_CONCLUIDA` com ID do pedido confirma a tara; `STATUS` mostra pronta (dez leituras) | PENDENTE |
| 6 | Clicar **Consultar calibração no ESP32** | Coeficiente, tara, sensor e `pronta_para_uso` coincidem com estado reportado pelo ESP32 | PENDENTE |
| 7 | Reaplicar explicitamente o coeficiente | Tara volta a **não pronta**; executar nova tara antes de qualquer ensaio físico | PENDENTE |
| 8 | Clicar Desconectar; reconectar | Identificação e STATUS novos; valores apenas os reportados pelo ESP; nenhum comando de configuração/tara executado automaticamente | PENDENTE |
| 9 | Retirar o cabo USB com segurança em bancada sem ignição, preferencialmente fora de aquisição, e reconectar | GUI não trava; perda da porta registrada, botões bloqueados, reconexão restaura STATUS | PENDENTE |
| 10 | Reboot pela porta USB, consultar novamente | Nova sessão; estado real de calibração/tara reconsultado, sem restauração automática | PENDENTE |

### Testes de falha opcionais e controlados

- Verificar que o botão de tara fica desabilitado com sensor não respondendo ou firmware não ocioso, **sem iniciar um ensaio físico**.
- O timeout físico de tara e a desconexão no meio das dez leituras dependem de condições controladas; registrar como **não executados** se não ocorrerem. Não retirar fios do HX711 com motor/ignição conectados.
- Se aparecer `TARA_FALHOU` ou `HX711_TARA_TIMEOUT`, registrar o código, sessão, ID e `STATUS` posterior. `aceito` isolado não significa sucesso.
- Se a GUI exibir timeout, não repetir cegamente com novo ID; primeiro consultar o estado do ESP.

## Interpretação de calibração

O coeficiente do protocolo é **contagens por kgf**. O valor `1` é adequado apenas como marcador provisório para teste de fluxo USB; mesmo que `configurada=true` e `pronta_para_uso=true`, **não há validação metrológica**, nem empuxo calibrado. Para testes quantitativos futuros, obter coeficiente com cargas de referência e registrar método, incerteza e repetibilidade.

## Como registrar a evidência

Para cada teste, guardar data/hora, porta COM, versão, sessão, status antes/depois, códigos do log e capturas de tela; registrar **executado e aprovado**, **executado e reprovado**, ou **não executado**. Nunca marcar como executado apenas por existir um teste automatizado no PC. Testes de software: `python -m unittest -v test_usb01.py test_usb02.py`; GUI com display: `python -m unittest -v test_gui_usb02.py`.

**Fora do escopo:** aquisição integrada, gráfico real, arquivos na LittleFS, exclusão, recepção LoRa e ignição.
