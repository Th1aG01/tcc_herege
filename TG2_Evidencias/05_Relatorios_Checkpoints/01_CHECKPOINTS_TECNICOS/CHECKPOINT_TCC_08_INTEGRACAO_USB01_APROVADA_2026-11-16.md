# CHECKPOINT 08 — Integração USB 01 aprovada com ressalvas

**Projeto:** TCC — Bancada de Medição de Empuxo BRAVO / UNIVAP  
**Data da decisão:** 16/11/2026  
**Estado:** Etapa USB 01 aprovada com ressalvas; USB 02 autorizada para desenvolvimento isolado.  
**Natureza:** consolidação documental dos relatórios recebidos, não nova execução de testes.

## 1. Referências e versões congeladas

- **Firmware ESP32 ativo:** V0.17.1 R1, LittleFS interno, protocolo USB JSON v2, formato de arquivos 3. Firmware não foi alterado na integração USB 01.
- **Firmware ZIP de referência informado:** `Bancada_Empuxo_V0_17_R1_Correcao_Fechamento_LittleFS(3).zip` — SHA-256 `0c077d4e5c61982fb58cc73fb96214bb412a03a6369b5f125acaa7f404a4b3af`.
- **Interface inicial:** `Interface_Bancada_Etapa_06(2).zip` — SHA-256 `f1c946baf5298d609d12420f23db0e0bf2be6c3ad8cdd485b4b81a9fe1ad8853`.
- **Interface da integração USB 01:** `Interface_Bancada_Etapa06_USB01_v01.zip` — SHA-256 `1178cc069aab2cfdf1dda0a34adb7ea6ca39cb48d359a229f195c3183dfb34c1`.
- **Fontes documentais:** `RELATORIO_TECNICO_TCC_INTEGRACAO_USB01_2026-11-16(1).md` e relatório DOCX de mesmo assunto; Checkpoint 07; protocolo `PROTOCOLO_USB.md` do firmware. Os hashes são os declarados no relatório, não recalculados neste checkpoint.

## 2. Mudanças efetivamente documentadas na USB 01

- **Criado `comunicacao_usb.py`:** transporte serial em thread independente; filas para o Tkinter; `IDENTIFICAR`, sessão, `maior_id`, IDs crescentes, `STATUS`, validação JSON por linha LF, timeouts/retransmissões, tratamento de desconexão.
- **Modificado pontualmente `main.py`:** seleção e atualização de portas COM, conectar/desconectar, consultar STATUS, identificação/indicadores e consumo da fila da thread serial.
- **Criado `test_usb01.py`:** 11 testes automatizados com porta simulada.
- **Adicionados/atualizados:** `requirements-usb01.txt` (pyserial), `USB01_VALIDACAO.md`, `LEIA_ME.md`, `VERSAO.txt`, `SHA256_ARQUIVOS_USB01.txt`.
- Os módulos preexistentes de calibração, perfis, memória, gráficos, logs e diálogos foram preservados. Firmware ESP32 e seus protocolos foram preservados.

## 3. Evidências e alcance da aprovação

**Software (conforme execução registrada no relatório):** 11/11 testes automatizados aprovados; `compileall` sem erro; inicialização/atualização/fechamento da GUI em Xvfb sem exceções. Abrange identificação e STATUS, IDs, sessão nova e antiga, abertura/queda da porta, timeouts, mensagem malformada e evento amostra.

**Físico (evidências e relato do operador):** cinco procedimentos concluídos, com captura confirmando conexão COM3, identificação do ESP32 como firmware 0.17.1 e STATUS; desconexão física detectada com erro de acesso à porta; ações de desconectar, reconectar e consultar repetidamente relatadas pelo operador, sem logs integrais arquivados. Não confundir esse alcance com validação completa de todas as transições e tempos no Windows.

**Decisão:** USB 01 **IMPLEMENTADA**, **VALIDADA EM SOFTWARE** e **VALIDADA FISICAMENTE nos cenários básicos documentados**. **APROVADA COM RESSALVAS** como base para USB 02. Não há aquisição, calibração, tara ou recuperação de ensaio comandadas pela GUI nesta etapa.

## 4. Ocorrências sem correção precipitada

1. **OC-01 — `Tipo de mensagem USB desconhecido`:** um aviso isolado; falta o envelope JSON original. Observar recorrência; se reaparecer, registrar mensagem recebida e contexto com proteção de dados, investigar antes de alterar protocolo/firmware.
2. **OC-02 — `GetOverlappedResult failed / PermissionError(13)`:** ocorreu no teste de desconexão física da COM no Windows; compatível com a perda da porta. Tratar como desconexão; futura melhoria visual pode apresentar mensagem amigável e preservar detalhe técnico no log.
3. **Perfis Python:** leitura local de JSON com chaves duplicadas foi inconsistente na auditoria anterior; **pendência P2 não corrigida na USB 01**. Deve ser corrigida e testada antes de utilizar perfis como fonte de coeficientes enviados ao firmware.

## 5. Próxima etapa aprovada — USB 02: calibração e tara

Continuar **no chat de integração existente**, preferencialmente Chat normal para etapa localizada; usar Work somente se a análise demonstrar necessidade de ampla alteração em múltiplos arquivos.

- Base obrigatória: **ZIP USB 01 v0.1**, não a interface Etapa 06 original; firmware **V0.17.1 R1** inalterado.
- Escopo: enviar `CONFIGURAR_CALIBRACAO`, consultar `CONSULTAR_CALIBRACAO` quando pertinente, enviar `TARA` e acompanhar os eventos de conclusão/falha; atualizar a GUI a partir do estado real, com bloqueios adequados para sessão, dispositivo, sensor, calibração, tara e ensaio.
- Preservar gramática e identificadores USB v2. Comandos assíncronos: `aceito` **não** significa operação concluída; observar evento terminal e reconciliar por `STATUS` quando necessário.
- Calibração: coeficiente em contagens/kgf, finito e não zero; configuração invalida tara. Não reaplicar a conversão em kgf nos valores já processados pelo firmware. Uma configuração provisória para teste de comunicação **não comprova calibração metrológica** e precisa ser identificada na interface e nos resultados.
- Para os testes usar célula de 20 kg, sem motor ou ignição conectada. Não ligar, disparar, testar ou integrar ignição.
- Corrigir por alteração localizada o parser de perfis JSON duplicados antes de transmitir coeficientes oriundos dos perfis, preservando backup e integridade dos cadastros.
- Criar e executar testes automatizados para erro de sessão, timeout, coeficiente inválido, mudança de estado, sucesso/falha de tara, atualização de widgets sem travamento e regressão USB 01.
- Não implementar ainda aquisição/gráfico real, exclusões, exportações ou LoRa receptor; essas etapas vêm após USB 02.

## 6. Critérios para concluir USB 02

1. Com dispositivo real conectado, aplicação exige sessão válida e reconhece calibração/tara do ESP; não presume estado a partir de clique ou resposta `aceito`.
2. Após configurar coeficiente válido, confirmar estado do dispositivo; exigir nova tara e acompanhar evento terminal (10 leituras nas condições conhecidas, não usar tempo arbitrário como prova).
3. Bloqueios e mensagens de erro para coeficiente inválido, sessão inválida, operação incompatível, timeout e desconexão; UI não fica congelada.
4. Testes automatizados novos aprovados, 11 regressões USB 01 preservadas e testes físicos relevantes documentados; explicitar o que não foi testado.
5. Nenhum arquivo de ensaio, partição de memória ou protocolo é alterado; ignição desabilitada.

## 7. Pendências separadas e não bloqueantes da integração USB 02

- Medição calibrada e repetibilidade metrológica da célula de 20 kg.
- Integração da aquisição e gráfico real, recuperação de arquivos completos pela GUI, exportação e histórico.
- Receptor LoRa BT/1, robustez prolongada, cortes de energia e latência real.
- Flash SPI externa V0.18 e ignição: suspensas/fora do escopo imediato. Não retomar depuração de SPI sem nova decisão.

**Princípio de continuidade:** preservar a versão USB 01 aprovada e o firmware V0.17.1 R1; usar o código entregue, não suposições de chats antigos. Testes documentados não equivalem a homologação integral da bancada.
