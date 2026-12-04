# CHECKPOINT 09 — Integração USB 02 aprovada com ressalvas

**Projeto:** TCC — Bancada de Empuxo, BRAVO / UNIVAP  
**Data:** 16/11/2026  
**Natureza:** checkpoint de coordenação após leitura dos relatórios USB 02 e conferência de código/testes do pacote anexado.

## 1. Decisão

A integração **USB 02 — Calibração e Tara** é **APROVADA COM RESSALVAS** para avançar à etapa **USB 03 — Aquisição real**. A aprovação cobre comandos, estados e cenários documentados; **não** equivale à calibração metrológica, à homologação da bancada ou à validação do ensaio com motor.

**Baseline congelada:** firmware ESP32 **V0.17.1 R1**, armazenamento **LittleFS interno** e protocolo USB **JSON v2**, firmware inalterado nesta etapa.  
**Interface-base ativa:** `Interface_Bancada_Etapa06_USB02_v01`.

## 2. Funcionalidades concluídas nesta etapa

- Integração dos comandos `CONFIGURAR_CALIBRACAO`, `CONSULTAR_CALIBRACAO` e `TARA` no worker serial existente, sem bloqueio do Tkinter.
- Confirmação explícita antes de aplicar perfil e iniciar tara; perfil carregado localmente **não é enviado automaticamente**.
- Respeito a sessão/IDs, timeout e reidentificação; estado de tara e prontidão reconciliado por `STATUS` após operações.
- Leitura local de perfis JSON mais estrita, incluindo rejeição de chaves duplicadas e números não finitos.
- Preservação das funcionalidades USB 01 e dos módulos preexistentes da interface.

## 3. Evidências e verificações

**Documentação recebida:** `RELATORIO_TECNICO_TCC_INTEGRACAO_USB02_2026-11-16(1).md` e `(2).docx`, junto com o ZIP USB 02.

**Testes de software reproduzidos nesta revisão:**
- `python -m unittest -q test_usb01.py test_usb02.py` → **27/27 OK** (Python 3.13.5);
- `xvfb-run -a python -m unittest -q test_gui_usb02.py` → **3/3 OK**;
- `python -m compileall -q .` → **sem erros de sintaxe**;
- manifesto interno `SHA256_ARQUIVOS_USB02.txt` → **27/27 correspondências**.

**Testes físicos documentados pelo operador:** porta COM3, ESP32 firmware 0.17.1; aplicação explícita de coeficiente provisório 1 contagem/kgf, estado de tara pendente, realização de tara sem carga, `STATUS` indicando tara e prontidão operacionais, reconexão e identificação de nova sessão/estado de calibração não configurada. Não foram fornecidos frames JSON completos das operações de campo.

**Nota de integridade:** o ZIP recebido neste checkpoint (`Interface_Bancada_Etapa06_USB02_v01(1).zip`) tem SHA-256 `d59862d16fe5f23a95979b676d72ab3e3ba4c3da2a8ef83d8916692a5bc6af6d`, diferente do SHA-256 `0ced9935e52f91c00e3f9f42b21e35c03159b72395a2a2d0ca4f3b5c5bfc45c8` declarado no relatório para o pacote de entrega. O conteúdo pode ter sido reempacotado (o ZIP anexado também inclui relatórios técnicos e `__pycache__`); **não é possível confirmar que se trata do mesmo arquivo ZIP binário**. Os 27 arquivos relacionados no manifesto interno, porém, conferem. Para o Git, manter este SHA-256 real do anexo e registrar a diferença sem reescrever evidências históricas.

## 4. Ressalvas

- O coeficiente `1 contagem/kgf` foi utilizado **somente para testar o fluxo de comunicação**; os valores de `empuxo_kgf` não constituem medições calibradas.
- Evento bruto `TARA_CONCLUIDA` com ID não foi registrado nas capturas; `STATUS` após a operação confirmou tara pronta.
- Falhas físicas específicas de timeout, perda da porta durante tara e `TARA_FALHOU` ainda não foram provocadas no hardware; foram simuladas nos testes.
- A troca de sessão após reconectar não comprova isoladamente a causa do reset, nem persistência da tara.
- O aviso isolado de USB 01 (`Tipo de mensagem USB desconhecido`) não apresenta evidência de recorrência na USB 02.
- O botão `Iniciar teste` do `main.py` permanece **demonstrativo** na USB 02; `INICIAR`, `FINALIZAR`, amostras e gráfico real **não estão integrados**.
- O botão de motor é **somente demonstrativo** e a ignição continua **fisicamente desabilitada e fora do escopo**.

## 5. Próxima etapa: USB 03 — Aquisição real

Trabalhar **no mesmo chat normal de integração**, usando como base o ZIP USB 02, não o projeto Python original ou USB 01. Preservar firmware V0.17.1 R1, protocolos, calibração/tara e armazenamento local LittleFS.

1. Mapear o fluxo real `INICIAR` / `FINALIZAR`, eventos `AQUISICAO_INICIADA` e `ENSAIO_ENCERRADO`, mensagens `amostra` e a leitura de `STATUS`.
2. Substituir apenas o comportamento demonstrativo de iniciar/parar por uma operação dirigida pelo estado real do ESP32; não iniciar cronômetro ou mostrar aquisição antes da confirmação do dispositivo.
3. Coletar e exibir amostras em tempo real sem bloquear a GUI, mantendo ordem/índices e evitando duplicação por `(ensaio_id, indice)`; não confundir amostras recebidas pela USB com a totalidade dos registros locais.
4. Reconciliar perda e reconexão USB sem interromper ou apagar ensaios do ESP32; recuperação histórica por blocos fica para etapa posterior, se assim definido.
5. Não apresentar leituras com coeficiente provisório como força calibrada; manter representação/aviso explícito de dados não calibrados.
6. Adicionar testes com dispositivo simulado; realizar em hardware ensaio benigno com célula de 20 kg e sem circuito de ignição.
7. Não implementar ignição, Flash SPI externa, exclusões, LoRa receptor ou exportações neste ciclo.

## 6. Critério de avanço

A USB 03 poderá ser liberada com ressalvas quando a GUI demonstrar em hardware: identificar → configurar/tarar → iniciar com confirmação efetiva → receber amostras → finalizar → confirmar resultado/quantidade → permanecer responsiva durante o fluxo, sem modificar ou apagar ensaios locais automaticamente. Documentar diferenças entre amostras na GUI e amostras armazenadas no ESP32.

**Estado final:** USB 01 e USB 02 aprovadas com ressalvas; USB 03 ainda não desenvolvida/validada; V0.17.1 R1 preservada.
