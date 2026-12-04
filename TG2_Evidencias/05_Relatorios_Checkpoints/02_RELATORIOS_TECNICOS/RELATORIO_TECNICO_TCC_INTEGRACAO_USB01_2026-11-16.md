# RELATÓRIO TÉCNICO — INTEGRAÇÃO ESP32 ↔ PYTHON — USB 01

**Projeto:** Bancada de Medição de Empuxo — equipe BRAVO / UNIVAP  
**Data da etapa e dos registros:** 16/11/2026  
**Identificação do relatório:** RT-TCC-USB01-2026-11-16  
**Revisão:** 1.0  
**Resultado:** **APROVADA COM RESSALVAS**, exclusivamente quanto ao escopo USB 01.

## 1. Finalidade e escopo

Registrar as modificações e os resultados verificáveis da primeira etapa de integração da interface Python Etapa 06 com o firmware ESP32 V0.17.1 R1. O objetivo foi estabelecer conexão USB/Serial, identificar o dispositivo e sua sessão, consultar STATUS, interpretar respostas JSON v2, informar falhas e permitir desconexão/reconexão sem bloquear a interface.

**Não foram integrados nesta etapa:** aquisição real, gráficos com amostras do ESP32, calibração ou tara enviadas ao dispositivo, histórico e exclusão de ensaios, transferência LoRa e ignição. O circuito de ignição deve permanecer fisicamente desabilitado durante os testes.

## 2. Linha-base, referências e rastreabilidade

| Item | Referência | SHA-256 do ZIP |
|---|---|---|
| Firmware congelado | `Bancada_Empuxo_V0_17_R1_Correcao_Fechamento_LittleFS(3).zip` | `0c077d4e5c61982fb58cc73fb96214bb412a03a6369b5f125acaa7f404a4b3af` |
| Interface inicial | `Interface_Bancada_Etapa_06(2).zip` | `f1c946baf5298d609d12420f23db0e0bf2be6c3ad8cdd485b4b81a9fe1ad8853` |
| Pacote USB 01 entregue | `Interface_Bancada_Etapa06_USB01_v01.zip` | `1178cc069aab2cfdf1dda0a34adb7ea6ca39cb48d359a229f195c3183dfb34c1` |

O hash do firmware fornecido corresponde ao registrado no Checkpoint 07 para o pacote de referência, apesar do sufixo diferente no nome do arquivo. O firmware e o contrato `PROTOCOLO_USB.md` não foram alterados. Persistência do firmware de referência: LittleFS interno.

## 3. Modificações realizadas

| Arquivo | Natureza | Modificação principal |
|---|---|---|
| `comunicacao_usb.py` | Criado | Serviço serial isolado do Tkinter: thread worker, filas, enquadramento de linhas JSON, identificação, gerenciamento de sessão e IDs, STATUS, timeout/retransmissão, diagnóstico e desconexão. |
| `main.py` | Modificado pontualmente | Seletor COM, Atualizar COMs, Conectar, Desconectar, Consultar STATUS, dados de identificação/estado, indicador de conexão e processamento dos eventos do worker pela thread Tkinter. |
| `test_usb01.py` | Criado | 11 testes automatizados com porta serial simulada. |
| `requirements-usb01.txt` | Criado | Dependência de execução: `pyserial`. |
| `USB01_VALIDACAO.md` | Criado | Procedimentos de teste, critérios de aceite, limitações e linha-base. |
| `LEIA_ME.md`, `VERSAO.txt` | Atualizados | Instruções de instalação/execução e identificação USB 01. |
| `SHA256_ARQUIVOS_USB01.txt` | Criado | Manifesto de integridade dos arquivos do pacote. |

Comparação arquivo a arquivo entre os pacotes confirmou que os demais módulos preexistentes da interface permaneceram sem alteração, inclusive os de calibração, memória, gráfico, perfis, logs e diálogos. O firmware ESP32 permaneceu integralmente inalterado.

### 3.1. Fluxo e comportamento implementados

1. A seleção da porta COM e o comando Conectar são feitos pela interface, mas o acesso serial é executado exclusivamente em uma thread separada.
2. `IDENTIFICAR` é enviado com ID 0, sem sessão. Após a resposta válida, a interface registra identificação, sessão e `maior_id`.
3. `STATUS` é emitido com sessão confirmada e novo ID positivo superior ao `maior_id`. Retransmissões do pedido pendente preservam o mesmo envelope; consultas novas usam ID novo.
4. As mensagens recebidas são enquadradas por LF, validadas como JSON v2 e diferenciadas entre `resposta`, `evento`, `erro` e `amostra`. Mensagens espontâneas de amostra não alimentam gráficos nesta etapa.
5. Eventos do worker seguem por fila para o Tkinter, que atualiza indicadores, informações e logs sem realizar a leitura serial diretamente.
6. Timeout, erro de sessão, perda de conexão e desligamento da interface possuem tratamento dedicado. A interface não envia nenhum comando operacional além de `IDENTIFICAR` e `STATUS` nesta etapa.

**Parâmetros essenciais:** 115200 baud, 8N1, JSON v2, linha terminada em LF. Observação: o limite de 512 bytes aplica-se às requisições aceitas pelo ESP32; a implementação Python usa margem maior para respostas do firmware.

## 4. Testes de software

### 4.1. Testes automatizados reaplicados para este relatório

**Execução:** `python -m unittest -v test_usb01.py` na pasta da entrega. **Resultado:** 11 testes executados, 11 aprovados (OK; aproximadamente 1,1 s no ambiente de análise).

| Teste | Cobertura | Resultado |
|---|---|---|
| Enquadramento/validação JSON | Estrutura JSON v2 e validações do parser | Aprovado |
| Identificar + STATUS | Handshake, ID crescente e recepção fragmentada | Aprovado |
| Reconexão com mesma sessão | Aproveitamento correto de `maior_id` | Aprovado |
| Reinicialização/sessão nova | Nova identificação antes de STATUS | Aprovado |
| Falha na abertura da porta | Recuperação de estado da camada serial | Aprovado |
| Perda simulada da porta | Detecção e emissão de falha/desconexão | Aprovado |
| Timeout de IDENTIFICAR | Detecção de ausência de identificação | Aprovado |
| Timeout de STATUS | Retransmissão com envelope idêntico | Aprovado |
| Amostra espontânea sem sessão | Não desencadeia identificação indevida | Aprovado |
| Linha JSON malformada | Conexão preservada e aviso publicado | Aprovado |
| `SESSAO_INVALIDA` | Reidentificação após erro de sessão | Aprovado |

**Verificações complementares reaplicadas:** `python -m compileall -q .` sem erro; abertura, atualização e encerramento da interface em Xvfb, com indicador USB inicial desconectado, sem exceção. A simulação GUI + worker reportada no registro de entrega anterior é evidência adicional, mas não foi repetida nesta revisão.

Esses testes utilizam mocks/ambiente virtual e **não substituem** validação física na placa, drivers do Windows nem desconexão real de cabo.

## 5. Validação física — execução informada pelo operador

**Ambiente observado:** ESP32 conectado à porta COM3 de computador Windows; interface Python Etapa 06 / USB 01; firmware identificado na tela como `0.17.1`. O operador informou ter concluído os cinco procedimentos da checklist. As capturas comprovam parte dos estados visíveis; não foram fornecidos logs seriais brutos de todas as interações.

| Procedimento | Evidência registrada | Avaliação |
|---|---|---|
| Conectar e identificar a placa | Tela exibe COM3, USB conectado, dispositivo `ESP32-C84F57F924F0`, sessão e firmware `0.17.1` | Confirmado por captura |
| Consultar STATUS repetidamente | Operador informou execução; tela mostra `STATUS recebido`, estado `OCIOSO`, sensor respondendo, tara pronta, calibração não pronta | Concluído conforme relato; respostas sucessivas não arquivadas |
| Desconectar pelo botão | Operador informou execução do procedimento | Concluído conforme relato |
| Reconectar e identificar/consultar novamente | Operador informou execução do procedimento | Concluído conforme relato |
| Retirar cabo USB durante a conexão | Interface exibiu `Falha USB: GetOverlappedResult failed (PermissionError(13, 'Acesso negado.', None, 5))`; operador confirmou desconexão real | Detectado por captura e relato |

A calibração **não pronta** é consistente com o escopo desta etapa e com o firmware sem coeficiente metrologicamente validado; não equivale a defeito da integração. A indicação de tara pronta é um estado reportado, não uma validação de medição física.

## 6. Ocorrências, avaliação e ressalvas

**OC-01 — Aviso isolado `Tipo de mensagem USB desconhecido`.** O log da interface apresenta um aviso USB/JSON às 19:09:26 (-03:00). Pelo parser implementado, esse aviso ocorre quando uma mensagem decodificada como objeto do protocolo JSON v2 contém campo `tipo` fora do conjunto aceito (`resposta`, `evento`, `erro`, `amostra`). O registro não inclui o envelope recebido; portanto **não é possível identificar sua origem ou afirmar que houve defeito no firmware**. O aviso não impediu a exibição de STATUS na captura. Recomenda-se registrar o JSON bruto, de modo controlado, caso volte a ocorrer; investigar antes de alterar protocolo.

**OC-02 — `GetOverlappedResult failed / PermissionError(13)`.** A mensagem surgiu quando o cabo USB foi retirado. Trata-se de exceção compatível com perda física de acesso à porta serial no Windows; o programa a apresentou sem evidência de encerramento abrupto da GUI. É condição de falha esperada no teste de desconexão, e não prova de defeito na camada de comunicação. Não foram apresentados logs suficientes para avaliar todas as transições de estados internas após a falha.

**Limitações de evidência.** Os 11 testes automatizados foram repetidos no ambiente de análise, mas os cinco testes físicos são registros fornecidos pelo operador. Não há captura do tráfego JSON integral, registro de várias sessões, medição de latência/taxa USB, teste de uso prolongado, nem ensaio físico calibrado. A inconsistência anterior no parser de perfis JSON com chaves duplicadas, citada no Checkpoint 07, permanece fora do escopo deste marco.

## 7. Conclusão e decisão

A Etapa USB 01 encontra-se **IMPLEMENTADA, VALIDADA EM SOFTWARE e VALIDADA FISICAMENTE nos cenários básicos relatados/documentados**, ficando **APROVADA COM RESSALVAS** para continuidade do desenvolvimento. A decisão cobre somente conexão, identificação, sessão, STATUS, comunicação JSON e tratamento de erros/desconexão; não constitui homologação da bancada ou validação metrológica.

**Recomendação:** preservar a versão USB 01 v0.1 e o firmware V0.17.1 R1 como linha-base no Git. Investigar OC-01 apenas se recorrente ou se afetar a operação. Avançar para USB 02 — Calibração e Tara como nova etapa isolada, com testes específicos, mantendo ignição fisicamente desabilitada e sem alterar o protocolo do firmware sem justificativa técnica.

## 8. Fontes e anexos de evidência

- `CHECKPOINT_TCC_07_LIBERACAO_INTEGRACAO_USB_2026-11-16(1).md` — critérios e linha-base.
- `PROTOCOLO_USB.md` — contrato incluído no ZIP do firmware V0.17.1 R1.
- Código dos pacotes originais/entregues e testes `test_usb01.py` — modificações e resultado automatizado.
- Capturas fornecidas em 16/11/2026: tela principal com COM3 e STATUS; log com aviso de tipo USB/JSON; mensagem exibida após retirada do cabo.

**Nota de rastreabilidade:** os anexos visuais estão incorporados ao arquivo DOCX deste relatório. Não foram gerados dados experimentais de empuxo nem resultados de calibração nesta etapa.
