# Protocolo USB 2 — firmware V0.17

## Transporte e identidade

USB/UART 115200 baud, 8N1. Um objeto JSON por linha, terminado por LF; CRLF também aceito. Limite 512 bytes antes de LF, incluindo espaços e CR. Mensagens fragmentadas são acumuladas sem executar antes do LF. Inatividade de recepção de 1000 ms descarta a linha parcial até o próximo LF. Tamanho excessivo/controle inválido também descarta a linha inteira. No máximo 64 bytes e uma linha processados por passagem do loop.

A saída usa fila de 8192 bytes, respostas de até 1535 bytes e escrita de até 64 bytes por passagem, conforme espaço na UART. Amostras USB podem ser descartadas para reservar espaço aos controles; a gravação não depende de ACK nem da presença do computador. O catálogo também aguarda espaço para emitir resultados. O firmware da aplicação produz JSON; ROM, bootloader e mensagens de depuração do core/bibliotecas não fazem parte desse protocolo.

Descoberta especial, repetível e sem efeitos:

```json
{"protocolo":2,"tipo":"comando","id":0,"comando":"IDENTIFICAR"}
```

Retorna dispositivo, firmware 0.17, sessão do boot, protocolo 2, baud 115200, maior ID de pedido consumido, limites de recepção, `formato_amostra: 2` e `formato_gravacao: 3` e `protocolo_lora_gravado: 1`.

Comandos normais:

```json
{"protocolo":2,"tipo":"comando","sessao":"0123456789ABCDEF","id":1,"comando":"STATUS"}
```

Substitua a sessão pelo valor real. IDs de pedidos são inteiros 1–4294967295, novos em ordem crescente por sessão. `ensaio_id` é uma string independente: identifica o arquivo persistente. O nome do comando usa A–Z, `0`–`9` e `_`, até 24 caracteres (EXP2: dígitos necessários aos comandos `HX711`; os nomes não previstos continuam rejeitados). Campos não previstos são rejeitados; não são ignorados.

## Comandos

| Comando | Parâmetros além do envelope | Resultado |
| --- | --- | --- |
| IDENTIFICAR | Nenhum | Identidade, sessão, versões e limites |
| STATUS | Nenhum | Aquisição, sensor, calibração, tara, armazenamento, rádio, USB e operação de catálogo |
| AJUDA | Nenhum | Lista de comandos |
| CONFIGURAR_CALIBRACAO | coeficiente numérico, obrigatório | Fator finito e não zero em contagens/kgf; invalida tara |
| CONSULTAR_CALIBRACAO | Nenhum | Estado operacional da calibração e tara |
| TARA | Nenhum | Aceitação e evento terminal; dez leituras brutas, timeout 3000 ms |
| INICIAR / INICIAR_LORA | nome, data, observacoes, celula_id, perfil_id opcionais | Cria arquivo novo; aceitação e confirmação real após primeira amostra |
| FINALIZAR | Nenhum | Encerra gravação; evento terminal vinculado ao pedido de início |
| LORA_LIGAR / LORA_DESLIGAR / LORA_ALTERNAR | Nenhum | Controla LoRa ao vivo, sem controlar a aquisição |
| ENVIAR | ensaio_id obrigatório | Aceita transferência completa BT/1 de registro concluído do formato 3 |
| CONSULTAR_ENVIO | transferencia_id opcional | Retrato da transferência atual ou última desta sessão |
| CANCELAR | transferencia_id opcional | Aborta transferência local, inclusive TX atual; preserva arquivo |
| LISTAR_ENSAIOS | limite 1–4, apos, revisao | Aceitação e evento LISTA_ENSAIOS com uma página |
| CONSULTAR_ENSAIO | ensaio_id obrigatório | Metadados e condição de um arquivo |
| LER_AMOSTRAS | ensaio_id obrigatório; inicio ≥1 e limite 1–4 opcionais | Bloco identificado; padrões inicio 1, limite 4 |
| EXCLUIR_ENSAIOS | ensaio_ids: array de 1–4 IDs distintos | Uma resposta com resultado de cada exclusão |
| EXCLUIR_TODOS | confirmacao: "EXCLUIR_TODOS" obrigatório | Aceitação, resultado por arquivo e evento terminal |
| ESPACO | Nenhum | Bytes totais, usados, livres e reserva |

Não existe comando de motor, formatação, offset externo ou seleção de unidade. Todos os comandos chegam pela serial USB. FINALIZAR e CANCELAR continuam sendo operações diferentes.

Na V0.17, ENVIAR exige ensaio_id: não existe mais escolha implícita do último arquivo. A recuperação integral usa BT/1 binário com ACK por bloco e confirmação final; a telemetria ao vivo mantém JSON sem ACK. Consulte PROTOCOLO_LORA.md para comandos, estados e contrato do futuro receptor. O envio gravado anterior em JSON não é compatível com BT/1. Os arquivos formato 3 da V0.16 continuam compatíveis, sem migração.

## Metadados de início

| Campo | Limite do texto decodificado | Regra |
| --- | --- | --- |
| nome | 48 bytes UTF-8 | Opcional, padrão vazio |
| data | 10 bytes | Vazio ou YYYY-MM-DD válido, inclusive regra de ano bissexto |
| observacoes | 128 bytes UTF-8 | Opcional; aceita `\n`, `\r`, `\t` escapados |
| celula_id | 32 bytes UTF-8 | Identificação fornecida pelo computador |
| perfil_id | 32 bytes UTF-8 | Identificação fornecida pelo computador |

O limite de 512 bytes continua valendo para o JSON completo, inclusive escapes. Caracteres com acentos podem ocupar mais de um byte. NUL, UTF-8 inválido, tipos errados, controles não permitidos e textos acima do limite são rejeitados. Não há truncamento silencioso. Esses campos não são usados para formar nomes de arquivo.

Coeficiente e referência interna de tara são obtidos do estado operacional e gravados no cabeçalho. Não envie coeficiente dentro de INICIAR: configure-o antes com CONFIGURAR_CALIBRACAO. `tara_interna`, `offset` e `unidade` como parâmetros são rejeitados.

O envelope permanece plano; a única estrutura composta de entrada permitida é o array de strings `ensaio_ids`. Objetos aninhados e outros arrays/tipos não previstos são rejeitados. Números JSON usam ponto decimal; não use strings numéricas.

## Repetições

O ESP retém oito pedidos em RAM, protegendo os pendentes contra remoção. Mesmo ID/sessão/comando/parâmetros reapresenta a resposta original e eventual evento terminal, sem executar novamente. Trocar parâmetros com o mesmo ID gera ID_CONFLITO. Isso cobre metadados, paginação, seleção de ensaio, blocos e exclusões. Ordem das chaves e escapes equivalentes em strings não mudam a identidade; ordem dos IDs no array faz parte do pedido. Parâmetro opcional omitido e parâmetro explicitamente enviado podem ser considerados pedidos diferentes. O coeficiente é comparado numericamente em double, preservando a equivalência de 1000 e 1e3.

Se um ID já consumido saiu do cache, retorna ID_EXPIRADO e não executa novamente. Erros de envelope/parâmetros antes de reservar ID não o consomem; erros de execução são retidos. Use novo ID para novas consultas, novas tentativas após corrigir uma falha operacional e próxima página/bloco. Repetir STATUS devolve o retrato anterior, não atualiza a consulta.

Após reconectar: IDENTIFICAR e STATUS com ID novo. Sessão diferente significa reset: os arquivos persistem, o cache de pedidos não. Não converta automaticamente uma exclusão pendente da sessão antiga em um novo pedido. Confira o catálogo primeiro. Exclusão total não é retomada após reset.

## Listagem

LISTAR_ENSAIOS responde `fase: aceito` e mantém seu ID pendente. A varredura avança por uma entrada de diretório por passagem. O evento terminal LISTA_ENSAIOS contém o mesmo ID, `fase: concluido`, `ensaios`, `apos`, `proximo`, `mais` e `catalogo_revisao`.

A página contém no máximo quatro resumos com ID, formato, condição, nome, tamanho, contagem disponível e indicação de uso. A ordem é lexicográfica por ID. Para a próxima página envie `apos` igual ao `proximo` anterior e `revisao` igual à revisão retornada; `apos` não vazio exige revisão. Comece sem esses dois campos. Revise a paginação quando receber CATALOGO_ALTERADO.

A revisão muda ao criar, fechar ou excluir registros, e é relativa ao boot. Amostras de um ensaio ativo continuam sendo gravadas: suas contagens podem crescer enquanto o catálogo é percorrido. A listagem não é uma fotografia atômica de todas as medições em andamento.

Somente uma operação extensa de catálogo (listagem ou exclusão total) pode estar ativa. STATUS informa `catalogo.ocupado`, operação, solicitação e contadores. Em falha da varredura, o evento FLASH_LISTAGEM termina com fase falhou, código, origem e descrição; não apresenta a página como completa.

## Detalhes e blocos

CONSULTAR_ENSAIO devolve o objeto `ensaio` com os dados documentados em FORMATO_E_RECUPERACAO.md. Pode consultar metadados do ensaio ativo sem alterar a gravação. Arquivo inexistente ou que não pode ser aberto gera ENSAIO_INDISPONIVEL.

LER_AMOSTRAS devolve:

```json
{"protocolo":2,"tipo":"resposta","sessao":"0123456789ABCDEF","ms":12345,"id":10,"comando":"LER_AMOSTRAS","ok":true,"fase":"concluido","ensaio_id":"0123456789ABCDEF-1","bloco_id":"0123456789ABCDEF-1:1:4","inicio":1,"condicao":"concluido","total_disponivel":2,"amostras":[{"indice":1,"valida":true,"tempo_ms":0,"empuxo_kgf":1.5},{"indice":2,"valida":true,"tempo_ms":100,"empuxo_kgf":1.6}],"quantidade":2,"proximo":3,"fim":true,"erros":0}
```

`bloco_id` combina ID do ensaio, início e limite pedido. Use o ID do ensaio e índice da amostra para evitar duplicação no computador. A próxima posição indica o próximo slot, inclusive se algum slot retornou erro. O total disponível conta registros completos pela estrutura do arquivo; cada CRC e identidade são verificados na recuperação. Um registro corrompido recebe `valida: false`, código/origem/descrição, sem tempo ou empuxo inventados. Se houve erro, `erros > 0`; o envelope ok confirma que a consulta foi processada.

Consultar `inicio = total_disponivel + 1` retorna bloco vazio e fim true. Posição posterior gera BLOCO_FORA_LIMITE. A consulta de blocos não altera arquivos e é recusada para arquivo em gravação/transmissão, incluindo pacote LoRa pendente. Não há sessão de download persistente: cada bloco é autossuficiente e o arquivo fica fechado ao terminar a resposta. Se outra operação o excluir entre blocos, o próximo pedido informará a indisponibilidade.

A amostra espontânea USB/LoRa **ao vivo** permanece:

```json
{"protocolo":2,"tipo":"amostra","ensaio_id":"0123456789ABCDEF-1","indice":1,"tempo_ms":0,"empuxo_kgf":1.5}
```

## Exclusões

EXCLUIR_ENSAIOS aceita de um a quatro IDs distintos. A validação de todo o pedido ocorre antes da primeira remoção. Os resultados individuais contêm ensaio_id, ok, codigo, origem e descricao. O comando não é uma transação de tudo ou nada: arquivos não protegidos podem ser excluídos enquanto outros falham ou estão protegidos. Confira `todos_excluidos` e cada item.

EXCLUIR_TODOS exige o texto de confirmação. A resposta inicial é aceito; cada resultado intermediário tem código EXCLUSAO_RESULTADO, fase andamento, ID original e sequência. O evento EXCLUSAO_TOTAL_CONCLUIDA informa contadores e todos_excluidos. Fase concluido informa que a operação terminou de percorrer seus candidatos, não que arquivos protegidos foram removidos. Falhas de varredura terminam em fase falhou.

A exclusão total percorre páginas internas de até quatro IDs. Diretórios são fechados antes das remoções; a próxima página é procurada depois do último ID, evitando depender do comportamento do iterador durante exclusões. Arquivos protegidos na aceitação são preservados durante toda a operação; novas operações de início/envio/exclusão são bloqueadas até ela terminar. Aquisição/envio existentes, FINALIZAR, CANCELAR e consultas continuam sendo atendidos.

O cache reapresenta a aceitação e o evento terminal, não todo o fluxo intermediário de exclusões. A serial não possui ACK por evento. Para reconciliação após perda de conexão, consulte STATUS e liste os registros restantes. Erros de exclusão não causam formatação.

## Fases, erros e limites

Respostas instantâneas: concluido. Operações demoradas: aceito, seguido de evento terminal. Aquisição: AQUISICAO_INICIADA após a primeira amostra; ENSAIO_ENCERRADO ao terminar, com duração, contagem e motivo. A tara aplica o offset somente após dez leituras; o timeout continua sendo 3000 ms. Sensor sem leituras por 2000 ms invalida tara e encerra aquisição como falha. Rádio sem TX_DONE por 5000 ms é desabilitado, sem impedir a gravação.

Erros possuem codigo, origem e descricao. Rejeições usam fase rejeitado; falhas durante operação/fechamento usam falha ou evento terminal falhou. Eventos sem comando atual mantêm o ID da operação quando disponível; erros assíncronos gerais podem ter ID null.

| Grupo novo/alterado | Códigos |
| --- | --- |
| Parâmetros | PARAMETRO_INVALIDO, CAMPO_DESCONHECIDO, ID_CONFLITO |
| Catálogo | CATALOGO_OCUPADO, CATALOGO_ALTERADO, FLASH_DIRETORIO, FLASH_LISTAGEM |
| Identificação | ENSAIO_ID_OBRIGATORIO, ENSAIO_ID_COLISAO, ENSAIO_ID_ESGOTADO, ENSAIO_INDISPONIVEL |
| Leitura/versão | FORMATO_NAO_SUPORTADO, BLOCO_FORA_LIMITE, FLASH_LEITURA, FLASH_AMOSTRA_INVALIDA, FLASH_ENSAIO_NAO_CONCLUIDO |
| Exclusão | EXCLUIDO, ENSAIO_PROTEGIDO, NAO_ENCONTRADO, FLASH_EXCLUSAO |
| Gravação/espaço | FLASH_ESPACO, FLASH_SEM_ESPACO, FLASH_CABECALHO, FLASH_GRAVACAO, FLASH_FECHAMENTO |

Continuam os erros de RX, JSON, sessão, IDs, sensor, calibração e rádio da V0.15. A mensagem de emergência JSON_MEMORIA pode omitir alguns campos quando não houver memória ou espaço de serialização; as respostas normais foram verificadas contra o limite.

## Transferência de ensaio salvo — V0.17

ENVIAR responde `fase: aceito` com `transferencia.id`, `ensaio_id`, `solicitacao_id`, estado VALIDANDO e contagens. O firmware valida as amostras e calcula CRC do arquivo de forma cooperativa antes do primeiro pacote. TRANSFERENCIA_INICIADA confirma o primeiro TX_DONE local, ainda sem provar recepção. TRANSFERENCIA_PROGRESSO informa avanço dos blocos ACK. ENVIO_LOCAL_CONCLUIDO é **intermediário**: todos os dados e FIM foram transmitidos, mas ainda falta confirmação integral. Somente ENVIO_CONFIRMADO termina com `fase: concluido` e `recebimento_confirmado: true`.

Falhas encerram com evento de `fase: falhou`, código, origem e descrição. ENVIO_SEM_CONFIRMACAO pode acontecer antes ou depois do fim local; confira ambos os booleanos. CANCELAR termina com ENVIO_CANCELADO, `fase: cancelado`, no ID do ENVIAR e `causado_por` igual ao ID do CANCELAR. A resposta do CANCELAR confirma o cancelamento local; não confirma nenhuma ação no receptor.

CONSULTAR_ENVIO usa novo ID de solicitação para cada atualização. `transferencia_id` pode ser omitido para obter a atual/última. Se fornecido, precisa coincidir; caso contrário retorna TRANSFERENCIA_NAO_ENCONTRADA. O mesmo filtro opcional protege CANCELAR contra cancelar outra transferência. Mesmo comando/ID/parâmetros reapresenta o retrato original. Nova consulta precisa de ID novo.

STATUS inclui `radio.transferencia_id`, `radio.estado_transferencia` e `radio.recebimento_confirmado`. Depois de reconectar sem reset, IDENTIFICAR retorna sessão/maior_id; use CONSULTAR_ENVIO com ID maior. Depois de reset, a transferência em RAM é perdida e não é retomada: estado NENHUMA, arquivos preservados. Consulte catálogo e inicie outro ENVIAR explicitamente. A confirmação remota não é persistida no arquivo da bancada.

Códigos adicionados: TRANSFERENCIA_ID_ESGOTADO, TRANSFERENCIA_NAO_ENCONTRADA, RADIO_OCUPADO, ENVIO_SEM_CONFIRMACAO, ENVIO_PRAZO_TOTAL, LORA_ENVIO. Erros FLASH_LEITURA/FLASH_AMOSTRA_INVALIDA continuam identificando origem Flash. LORA_TX_TIMEOUT desabilita o rádio até reset e encerra o envio com ENVIO_INTERROMPIDO. Não interrompe uma aquisição ao vivo em andamento.

---

## Extensão experimental CAL 01B — captura diagnóstica HX711 (V0.17.2-CAL01B-EXP1)

**Situação:** implementada em ramificação experimental, não homologada; este documento não autoriza regravação ou uso físico. A V0.17.1 R1 não conhece os comandos abaixo. A versão do envelope permanece `protocolo:2`; uma linha JSON é delimitada por LF; USB 115200 baud.

### Capacidade, requisitos e estados

- `IDENTIFICAR` retorna `coleta_hx711_bruta_max:32` como indicador de suporte nesta versão.
- `COLETAR_HX711_BRUTO` aceita `quantidade` opcional, de 5 a 32 amostras inteiras (12 por omissão). `null`, bool, string, negativo, zero, decimal não inteiro, valor fora dos limites ou campo desconhecido são rejeitados. Não há conversão de unidade: os valores são **contagens brutas assinadas de 24 bits**, intervalo -8388608 a 8388607, sem subtrair offset/tara.
- Não se exige coeficiente ou tara pronta, mas o HX711 precisa ter registro recente e responder. A coleta somente começa ociosa, sem tara, ensaio, transferência LoRa, TX de rádio, listagem/exclusão em andamento ou outro diagnóstico. Não requer LittleFS disponível.
- Enquanto ativa, `estado` em `STATUS` é `COLETANDO_HX711` e existe o objeto `diagnostico_hx711` com `ativo:true`, `solicitacao_id`, `recebidas`, `solicitadas`. O objeto é **omitido** se não houver coleta. Permanecem permitidos `STATUS`, `IDENTIFICAR`, `AJUDA`, `CONSULTAR_CALIBRACAO` e `CANCELAR_COLETA_HX711`; comandos incompatíveis retornam `COLETA_OCUPADA`.
- Apenas a rotina original do `loop()` consome conversões: no modo diagnóstico ela chama `celula.read()` uma vez por conversão em vez de `celula.get_value()`. `TARA` e coleta não são simultâneas. Coeficiente, offset e `taraPronta` não são alterados por coleta/cancelamento normais. O watchdog **preexistente** pode invalidar a tara em falha física do HX711.
- Máximo local de **8000 ms**, sem `delay()`, sem gravação. Se não houver conversões por 2000 ms, atua a falha existente do sensor. Os tempos relativos correspondem a `millis()` no instante de leitura; não pressupõem 10 ou 80 amostras/s.

### Início

```json
{"protocolo":2,"tipo":"comando","sessao":"0123456789ABCDEF","id":120,"comando":"COLETAR_HX711_BRUTO","quantidade":5}
```

Aceitação ilustrativa (ainda **não** é conclusão):

```json
{"protocolo":2,"tipo":"resposta","sessao":"0123456789ABCDEF","ms":10000,"id":120,"comando":"COLETAR_HX711_BRUTO","ok":true,"fase":"aceito","estado":"COLETANDO_HX711","coleta":{"solicitacao_id":120,"solicitadas":5,"recebidas":0,"timeout_ms":8000}}
```

Conclusão ilustrativa com valores **sintéticos**, sem criação de ensaio:

```json
{"protocolo":2,"tipo":"evento","sessao":"0123456789ABCDEF","ms":10403,"id":120,"codigo":"COLETA_HX711_CONCLUIDA","fase":"concluido","origem":"HX711","unidade":"contagens","quantidade":5,"solicitadas":5,"duracao_ms":403,"leituras_brutas":[-102340,-102344,-102341,-102339,-102343],"tempos_ms":[0,100,201,301,403]}
```

- Dois vetores de comprimentos idênticos e igual a `solicitadas`. `tempos_ms` é tempo relativo, não instante de boot. A GUI deve validar assinatura de sessão/ID, código/fase, cardinalidade, faixa numérica e cronologia antes de aceitar dados. Um evento `aceito` ou parcial **não** constitui série utilizável.
- Eventos de falha não fornecem vetores parciais. Código `COLETA_HX711_FALHOU`, `fase:"falhou"`, `recebidas`, `solicitadas`, `motivo` em `COLETA_TIMEOUT`, `HX711_TIMEOUT`, `VALOR_FORA_FAIXA` ou `JSON_LIMITE`. O terminal pode ser recuperado por retransmissão **idêntica** do pedido com mesmo ID enquanto retido na memória. Não realizar uma nova coleta automaticamente.
- Erros síncronos (`tipo:"erro"`, `fase:"rejeitado"`) incluem `PARAMETRO_INVALIDO`, `COLETA_OCUPADA`, `HX711_INDISPONIVEL` e os códigos gerais de sessão/ID. A resposta com `fase:"aceito"` não é um sucesso final.

### Cancelamento

```json
{"protocolo":2,"tipo":"comando","sessao":"0123456789ABCDEF","id":121,"comando":"CANCELAR_COLETA_HX711","coleta_id":120}
```

O firmware envia primeiro resposta do cancelamento (`id:121`, `fase:"concluido"`) e depois evento terminal da coleta original (`id:120`, `codigo:"COLETA_HX711_CANCELADA"`, `fase:"cancelado"`, `causado_por:121`). O comando rejeita IDs divergentes (`COLETA_ID_DIVERGENTE`) e ausência de coleta (`COLETA_INATIVA`). Não interfere no `CANCELAR` do LoRa BT/1.

### Deduplicação, filas e queda de USB

Os parâmetros `quantidade` e `coleta_id` entram na normalização já usada no histórico de oito IDs. Mesmo ID e parâmetros: replay da resposta/evento retidos, **sem consumir nova conversão**. Mesmo ID com parâmetros diferentes: `ID_CONFLITO`. ID antigo expulso: `ID_EXPIRADO`. Reinício muda a sessão; resultados da sessão anterior não são válidos.

O terminal usa um **único JSON** e permanece armazenado no registro USB. Se a fila de 8192 bytes estiver lotada, o registro fica protegido e o `loop()` tenta enfileirá-lo novamente quando houver espaço; uma coleta subsequente é bloqueada enquanto esse terminal estiver pendente. Resultado terminal gerado e enfileirado não é sinônimo de dados efetivamente entregues ao computador. O cliente deve manter timeout próprio superior a 8 s, retentar mesmo ID e tratar reinicialização/desconexão de forma explícita.

Limites herdados: RX 512 bytes, resposta até 1535 bytes, TX 8192 bytes, até 64 bytes de entrada/saída por iteração. Estimativa independente em JSON Python para 32 amostras e tempos extremos: **914 bytes**, não substitui `measureJson()` e teste real com ArduinoJson na compilação nativa/ESP32. O firmware checa `overflowed()`/`measureJson()` antes de serializar o terminal.

**Importante:** a coleta não configura calibração, não executa tara e não valida metrologicamente o sensor. Não se devem usar leituras da célula suspeita de 20 kg para declarar calibração física.
