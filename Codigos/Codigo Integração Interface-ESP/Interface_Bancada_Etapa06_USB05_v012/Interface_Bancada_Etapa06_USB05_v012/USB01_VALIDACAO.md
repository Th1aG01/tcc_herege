# USB 01 — Registro de implementação e validação

Data: **16/11/2026**. Referência: Checkpoint TCC 07. **Não é homologação ou validação metrológica.**

## Linha-base conferida

- Firmware congelado: `Bancada_Empuxo_V0_17_R1_Correcao_Fechamento_LittleFS(3).zip`, SHA-256: `0c077d4e5c61982fb58cc73fb96214bb412a03a6369b5f125acaa7f404a4b3af`. O conteúdo é idêntico ao hash registrado no Checkpoint 07 para o pacote `(2).zip`; a diferença no sufixo é somente o nome do upload.
- GUI original: `Interface_Bancada_Etapa_06(2).zip`, SHA-256: `f1c946baf5298d609d12420f23db0e0bf2be6c3ad8cdd485b4b81a9fe1ad8853`.
- Protocolo consultado no arquivo `PROTOCOLO_USB.md` da distribuição do firmware. Fonte/firmware **não modificados**.

## Mudanças de software

| Arquivo | Estado | Alteração |
|---|---|---|
| `comunicacao_usb.py` | Novo | Serviço serial com thread, parser JSON v2, handshake, sessão, IDs crescentes, STATUS com retransmissão idêntica, timeout, monitoramento, desconexão e eventos por fila. |
| `main.py` | Ajuste localizado | Entrada de COM, botões conectar/status/desconectar, tratamento de eventos por `after(100, ...)`, exibição do STATUS e integração ao log. |
| `test_usb01.py` | Novo | Testes com porta simulada, sem hardware. |
| `requirements-usb01.txt` | Novo | Dependência de runtime `pyserial`. |
| `LEIA_ME.md`, `VERSAO.txt` | Atualizados | Instruções e identificação da etapa. |

O serviço **envia exclusivamente `IDENTIFICAR` e `STATUS`**. A abertura da COM pode reiniciar o ESP32. `IDENTIFICAR` usa ID 0 e não envia sessão; `STATUS` inclui a sessão confirmada e ID maior que `maior_id`. A retransmissão de `STATUS` preserva exatamente o mesmo pedido; novas consultas usam novo ID. O parser ignora mensagens não JSON de boot, trata linhas fragmentadas/CRLF, rejeita chaves duplicadas e JSON inválido, e diferencia resposta, evento, erro e amostra. Amostras são ignoradas nesta etapa; não são usadas em gráfico nem em cálculos. Para erro `SESSAO_INVALIDA` ou mudança de sessão, é feita identificação novamente, sem gerar comandos de aquisição. O worker nunca acessa Tkinter.

## Verificações de software

**Executados neste ambiente**:

- `python -m unittest -v test_usb01.py`: **11 testes aprovados**, incluindo handshake/fragmentação, ID crescente, reconexão, reset de sessão, ausência de porta, perda de COM, timeout IDENTIFICAR/STATUS com retries, erro SESSAO_INVALIDA, JSON malformado e amostra sem sessão.
- `python -m compileall -q .`: passou sem erro de sintaxe.
- Inicialização e encerramento do Tkinter com display virtual (Xvfb): passou.
- Integração GUI + worker com porta simulada: exibiu identidade/sessão/STATUS, alterou tema claro, desconectou e desativou STATUS sem exceções: passou.

**Não executados / limitações**: não havia ESP32 nem porta USB real nesta sessão, e `pyserial` não estava instalado no ambiente de execução. A abertura COM física, reinício real por DTR/RTS, interação com drivers Windows, perda de cabo real e conexão com firmware em placa **estão pendentes**. A GUI de demonstração anterior não foi auditada integralmente nesta rodada; a ressalva sobre perfis com JSON duplicado do Checkpoint 07 permanece. Taxa de aquisição, calibração, armazenamento, LoRa, ignição e validação metrológica fora do escopo.

## Validação física recomendada — Windows e ESP32

1. Manter a **ignição fisicamente desabilitada**; não conectar circuito do ignitor ao teste USB. Preservar registros na LittleFS. Confirmar placa com firmware **V0.17.1 R1**, alimentada de maneira segura.
2. Descompactar todo o ZIP. No terminal da pasta, executar `py -3 -m pip install -r requirements-usb01.txt` (ou `python -m pip install -r requirements-usb01.txt`, conforme o Python usado para executar a GUI). Iniciar `INICIAR.bat` ou `py -3 main.py`.
3. Fechar o Monitor Serial da IDE, PuTTY ou qualquer outro aplicativo que mantenha a COM aberta. Conectar o cabo USB de dados, usar **Atualizar COMs**, selecionar a COM correta e clicar **Conectar**.
4. Aguardar a identificação. Conferir **dispositivo**, **firmware**, **sessão** e **estado ESP** no painel. Confirmar indicador **USB: conectado** só após recebimento do primeiro STATUS. Não confundir `calibracao.pronta_para_uso` com validação metrológica.
5. Clicar **Consultar STATUS** várias vezes em momentos distintos. Conferir atualização do estado e ausência de `ID_CONFLITO` ou `ID_EXPIRADO` em **Log de erros**. Anotar COM, sessão, firmware e maior ID observado via Monitor Serial separado se desejar, mas nunca abrir o monitor simultaneamente na mesma COM.
6. Clicar **Desconectar** e **Conectar** novamente. A nova sessão pode ser igual (sem reset) ou diferente (com reset); ambos devem permitir STATUS. Conferir que o identificador crescente é recalculado a partir de `maior_id`.
7. Em condição segura, desconectar o cabo USB durante a conexão. Confirmar que o log mostra a falha, o indicador deixa de mostrar conectado e a GUI permanece responsiva. Reconectar o USB, atualizar COMs e repetir a identificação.
8. Verificar que `Iniciar teste`, `Iniciar motor`, `Salvar teste`, `Tara`, `Excluir` e ações similares da GUI continuam apenas demonstrativas e não afetam o firmware. **Não executar ensaio físico nesta etapa.**
9. Registrar qualquer exceção/timeout, versão do Python e `pyserial`, porta e comportamento do ESP. Em falha de conexão, validar primeiro cabo de dados, porta correta, driver e exclusividade da COM; não alterar firmware/GPIO preventivamente.

## Critério de aceite físico da etapa

Aceitar somente após: conexão COM, identificação, STATUS íntegro, consultas repetidas com IDs válidos, desconexão/reconexão, registro de erros e interface responsiva comprovados com o ESP32. Até lá: **IMPLEMENTADO + VALIDADO EM SOFTWARE / PENDENTE VALIDAR FISICAMENTE**.
