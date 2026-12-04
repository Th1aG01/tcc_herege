# TCC BRAVO — USB 03: Aquisição real (v0.1)

**Data de implementação:** 16/11/2026  
**Base ativa:** Interface_Bancada_Etapa06_USB02_v01 (anexo `Interface_Bancada_Etapa06_USB02_v01(2).zip`)  
**Firmware congelado:** V0.17.1 R1 / LittleFS interno / protocolo USB JSON v2  
**Estado:** IMPLEMENTADO e VALIDADO EM SOFTWARE. **SEM validação física nova nesta entrega.**

## Arquitetura preservada

A GUI Tkinter envia intenções para o worker existente em `comunicacao_usb.py`. **Só o worker abre/lê/escreve a COM**; a GUI consome a fila. O firmware permanece dono da aquisição, temporização, tara, proteção do sensor e gravação LittleFS. Nenhuma amostra recebida pelo PC é reenviada para o ESP32 ou necessária para gravar seu arquivo.

## Alterações de código

- **`comunicacao_usb.py` (modificado):** acrescentadas as ações `iniciar_ensaio` → `INICIAR` (sem rádio) e `finalizar_ensaio` → `FINALIZAR`, sem mudar o envelope JSON v2; identificação do pedido de início e do `ensaio.id`; associação do evento `AQUISICAO_INICIADA` e do evento terminal `ENSAIO_ENCERRADO` pelo ID original do pedido de início; `FINALIZAR` utiliza outro ID; reconciliação por `STATUS` para perda de evento; comunicação de amostras espontâneas (`tipo: amostra`, sem `sessao`) apenas do ensaio ativo; descarte de mensagens atrasadas não correlacionadas; tratamento de erros/timeouts/sessão nova sem declarar o ensaio encerrado; preservados comandos de USB 01/02.
- **`aquisicao_usb.py` (novo):** validação de metadados em bytes UTF-8 (`nome` 48, `data` 10, `observacoes` 128, `celula_id` 32 e `perfil_id` 32), data real e limite de 512 bytes do envelope; modelo isolado de amostras com deduplicação por `(ensaio_id, indice)`, tempo original `tempo_ms`, e verificação rigorosa de `resultado`, `amostras`, `duracao_ms` e `fechamento_confirmado`.
- **`main.py` (modificado):** botões Iniciar/Parar agora atuam no ESP32 e respeitam confirmação de início, bloqueios de STATUS e finalização; gráfico do canvas existente recebe amostras reais, com redesenho limitado, sem Matplotlib adicional; relógio deriva do `tempo_ms` das amostras e da duração final informada pelo ESP32; atenção explícita à falta de calibração metrológica; distinção entre contagem USB e contagem gravada; reconexão não presume que aquisição parou; confirmação ao fechar durante estado incerto. ID de perfil só é incluído no início quando seu envio/configuração foi confirmado nesta sessão; caso contrário, campos de perfil são omitidos/vazios. `Salvar`, histórico demonstrativo, LoRa e botão de motor mantêm-se sem integração.
- **`test_usb03.py` (novo):** testes do protocolo, estado e amostras com UART simulada, sem motor/ignição.
- **`test_gui_usb03.py` (novo):** testes de integração Tkinter + worker + porta simulada, incluindo gráfico, início e finalização, tema e reconexão.
- **`test_gui_usb02.py` (ajuste de teste, não da função USB 02):** substituída a premissa obsoleta “início demonstrativo” por teste do bloqueio de calibração durante estado de aquisição ativo. Os demais testes originais USB 01/02 permanecem sem alteração.
- **Documentação/versão:** adicionados `USB03_VALIDACAO.md`, `USB03_DIFF_CODIGO.patch`, `requirements-usb03.txt` e atualização de `VERSAO.txt`/`LEIA_ME.md`.

## Condições de protocolo especialmente importantes

1. `INICIAR` com `fase: aceito` significa **PREPARANDO**, não adquiriu ainda.
2. A GUI só marca **ativo** após `AQUISICAO_INICIADA` (ID original e ensaio correlacionados) ou `STATUS` indicando aquisição efetiva.
3. O evento de fim `ENSAIO_ENCERRADO` carrega o **ID do INICIAR**, não o ID de `FINALIZAR`.
4. Fechamento com sucesso exige `resultado: CONCLUIDO`, `fechamento_confirmado: true`, `iniciado: true` e contagem/duração válidas. `FINALIZAR` confirmado isoladamente não é suficiente.
5. Amostras ao vivo podem ser descartadas pelo ESP32 na USB; **a quantidade exibida não é garantia de totalidade**. Para recuperação integral, aguardar a futura USB 04.
6. `empuxo_kgf` é um campo *já processado pelo ESP32* e **não deve ser dividido/multiplicado** por coeficiente novamente no Python. Se foi usado coeficiente provisório, a GUI indica **não calibrado** e não reivindica exatidão física.
7. Não houve comandos novos para ignição, LoRa, exclusão, formatação, recuperação de arquivos ou exportação. O firmware permanece intocado.

## Arquivos congelados

A distribuição inclui código Python completo e arquivos históricos USB01/USB02. O firmware não é incluído nem modificado. Consultar `USB03_VALIDACAO.md` para resultados e testes físicos ainda pendentes.
