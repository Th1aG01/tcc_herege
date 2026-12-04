# RELATÓRIO TÉCNICO — Integração USB 03 e reforço da trava USB 03.1
**Projeto:** TCC Bancada de Medição de Empuxo — BRAVO / UNIVAP  
**Consolidação:** 17/11/2026  
**Versão atual:** Interface USB 03 v0.1.1  
**Situação:** aprovada funcionalmente com ressalvas; ver seção 9.

## 1. Identificação, objetivo e decisão técnica

| Campo | Registro |
| --- | --- |
| Projeto | TCC — Bancada de Medição de Empuxo, equipe BRAVO / UNIVAP |
| Relatório | Consolidação da integração USB 03 (aquisição real) e reforço da trava de início USB 03.1 |
| Data de consolidação | 17/11/2026; desenvolvimento e ensaio mostrado ocorreram em 16/11/2026 (horário de Brasília) |
| Firmware de referência | ESP32 V0.17.1 R1; USB JSON v2; armazenamento LittleFS interno |
| Interface de referência | Python Etapa 06 + USB 02 v0.1 |
| Implementações avaliadas | USB 03 v0.1 e correção USB 03 v0.1.1 |
| Classificação | IMPLEMENTADO e VALIDADO EM SOFTWARE; aquisição real observada fisicamente na v0.1; trava v0.1.1 relatada funcional pelo operador. APROVAÇÃO FUNCIONAL COM RESSALVAS. |

O objetivo da USB 03 foi substituir o acionamento demonstrativo de iniciar/parar teste pela integração real com o ESP32, recebendo amostras USB para gráfico e cronômetro sem comprometer a gravação autônoma. A v0.1.1 refinou a interdição de início em condições operacionais inadequadas, sem refatoração ampla nem mudança de firmware.

Esta decisão é limitada aos cenários de software reexecutados e às evidências físicas disponíveis. Não constitui homologação da bancada, validação de exatidão metrológica, certificação de segurança de ignição ou validação integral dos arquivos persistidos.

## 2. Referências e rastreabilidade

| Artefato | SHA-256 real do arquivo analisado |
| --- | --- |
| Firmware ESP32 V0.17.1 R1 | 0c077d4e5c61982fb58cc73fb96214bb412a03a6369b5f125acaa7f404a4b3af |
| Interface-base USB 02, anexo (2) | 2d79b23809b957b975eb12d9162c416e971fff0948341fb5f4f610a4e18a35de |
| Interface USB 03 v0.1 | 0252d0bdba8e86ea0120bc3e1a9bdc2fd540fb2048de122f61489979f8aec509 |
| Interface USB 03 v0.1.1 | 65e72596210b7c1a925a84d8cfe85a30e6bc1b3e7207c253dd23be84eae76034 |

Foram considerados o Checkpoint 09, o protocolo PROTOCOLO_USB.md do ZIP do firmware, as documentações USB03_ALTERACOES.md, USB03_VALIDACAO.md e USB03_1_TRAVA_INICIO.md, os códigos Python efetivos dos três pacotes e as capturas da interface fornecidas pelo operador. Os hashes acima foram recalculados nesta consolidação; identificam os ZIPs exatos, não significam equivalência binária entre pacotes reempacotados.

## 3. Arquitetura efetivamente preservada

- O firmware continua responsável por amostragem HX711, temporização, tara, lógica local de ensaio, proteção de sensor, identificação do ensaio e gravação no LittleFS, independentemente do desenho do gráfico no computador.
- A interface Tkinter emite intenções de operação e consome eventos de uma fila. A leitura e a escrita da COM permanecem na thread de comunicação em comunicacao_usb.py; o Tkinter não executa leituras seriais diretamente.
- O protocolo USB permanece JSON v2, em linhas, com identificação de sessão e IDs de solicitação. A interface não altera pinagem, rádio, LittleFS, coeficientes do firmware ou comandos existentes.
- Nenhum dado original de ensaio é apagado ao finalizar, visualizar, desconectar ou reconectar. Recuperação histórica integral permanece para etapa posterior.
## 4. Modificações da USB 03 v0.1 — Aquisição real

| Arquivo | Alteração confirmada na comparação |
| --- | --- |
| comunicacao_usb.py — modificado | Ações INICIAR/FINALIZAR; correlação de sessão, ID do pedido original e ensaio; recepção de amostras espontâneas; eventos de início/fim; tratamento de timeout, reconexão e estados incertos. |
| main.py — modificado | Botões Iniciar/Parar conectados ao ESP32; controle de estados; cronômetro e gráfico alimentados por tempo e amostras reais; feedback de fechamento, quantidade USB versus quantidade gravada; aviso de não calibração física. |
| aquisicao_usb.py — novo | Validação de metadados e tamanho do envelope; modelo AmostrasAoVivo, deduplicação por ensaio/índice e validação estrita do fechamento. |
| test_usb03.py — novo | Casos de aquisição, confirmação, estado, deduplicação, finalização, falhas e reconexão com UART simulada. |
| test_gui_usb03.py — novo | Casos Tkinter com interface e serial simuladas; início, gráfico, encerramento e reconciliação. |
| test_gui_usb02.py — ajuste pontual | Substituída premissa do início demonstrativo por teste compatível com aquisição real; funcionalidades USB 02 preservadas. |
| Documentação e distribuição | Atualizados LEIA_ME.md, VERSAO.txt e requisitos; incluídos roteiro USB03_VALIDACAO.md, descrição, diff, resultados e manifesto SHA-256. |

### 4.1. Regras de início, amostragem e encerramento

- A resposta `INICIAR` com fase `aceito` somente coloca a interface em preparação. O estado ativo exige `AQUISICAO_INICIADA` ou reconciliação segura por `STATUS`.
- O pedido `FINALIZAR` usa ID próprio, mas `ENSAIO_ENCERRADO` está associado ao ID original do `INICIAR`. A GUI exige resumo coerente, `resultado=CONCLUIDO` e `fechamento_confirmado=true`; simples aceitação de FINALIZAR não encerra com sucesso.
- Os metadados nome/data/observações/célula/perfil são limitados a 48/10/128/32/32 bytes UTF-8 e envelope total de até 512 bytes; data deve estar em formato ISO válido.
- A deduplicação ocorre por par (ensaio_id, indice). O registro conserva índice e `tempo_ms`; somente a visualização converte milissegundos em segundos. O Python não recalibra `empuxo_kgf` já calculado pelo firmware.
- O Canvas da interface, preservado, exibe pontos recebidos via USB e limita o desenho a um número administrável sem inventar amostras. As contagens recebidas e armazenadas são apresentadas separadamente.
- A perda da COM, mudança de sessão ou timeout não autoriza supor que o ESP32 interrompeu o teste; o estado é reconciliado posteriormente por STATUS.
## 5. Modificações da USB 03 v0.1.1 — Reforço da trava de início

A USB 03 v0.1 já verificava a prontidão operacional do firmware e impedia programaticamente INICIAR sem as condições básicas. A v0.1.1 não criou uma nova proteção do zero: corrigiu o intervalo em que o botão podia continuar visualmente habilitado após solicitar calibração ou tara, embora a callback já bloqueasse o envio.

| Arquivo | Correção/atualização efetiva |
| --- | --- |
| comunicacao_usb.py | A função permitir_inicio exige explicitamente calibração configurada, válida e pronta_para_uso, tara pronta, sensor respondendo, LittleFS pronto e dispositivo disponível. |
| main.py | Início desabilitado imediatamente quando configuração, tara ou consulta ficam pendentes; feedback textual explica condição de bloqueio/liberação; callback continua executando segunda verificação antes do envio. |
| test_usb03.py | Adicionada verificação de bloqueio por campos obrigatórios ausentes; mock compatibilizado com `calibracao.valida` do firmware. |
| test_gui_usb03.py | Novos cenários de bloqueio até calibrar/tarar, bloqueio imediato após nova calibração e bloqueio após reconexão com sessão reinicializada; ajuste de callback Tk nos testes. |
| VERSAO.txt, LEIA_ME.md e anexos | Versão atualizada; incluídos USB03_1_TRAVA_INICIO.md, diff específico, resultados de teste e manifesto vigente. |

### 5.1. Condições exigidas antes de habilitar Iniciar teste

- USB conectada, sessão identificada e STATUS válido; ESP32 em OCIOSO, sem aquisição ativa/preparando e sem operação local pendente.
- calibracao.configurada=true, calibracao.valida=true, calibracao.pronta_para_uso=true e tara.pronta=true, sem tara em andamento.
- HX711 respondendo, armazenamento LittleFS pronto e ausência de bloqueio por catálogo ou transmissão gravada.
- Na ausência de qualquer confirmação, aplicar comportamento conservador: Iniciar teste desabilitado e motivo visível. A rotina de clique repete a verificação, e o firmware mantém intertravamentos locais independentes do PC.
ATENÇÃO: a prontidão operacional indicada pelo firmware não certifica que o coeficiente foi determinado metrologicamente. Com coeficiente provisório de 1 contagem/kgf, o início pode ficar liberado operacionalmente após tara, mas os números não podem ser tratados como força física calibrada.

## 6. Testes de software reexecutados nesta consolidação

| Bateria | Resultado | Abrangência principal |
| --- | --- | --- |
| test_usb01.py | 11/11 OK | Porta, sessão, STATUS, JSON, erros e desconexão. |
| test_usb02.py | 16/16 OK | Coeficiente, tara assíncrona, perfis e falhas. |
| test_usb03.py | 14/14 OK | INICIAR, FINALIZAR, correlação, amostras, falhas e bloqueios. |
| test_gui_usb02.py | 3/3 OK | Regressão da interface e calibração/tara. |
| test_gui_usb03.py | 6/6 OK | Aquisição/gráfico e nova trava operacional. |
| TOTAL | 50/50 OK | 41 testes de lógica/serial + 9 testes Tkinter. |
| compileall | Sem erro | Compilação sintática dos arquivos Python. |
| SHA256_ARQUIVOS_USB03_1.txt | 40/40 OK | Integridade dos arquivos listados no manifesto do pacote. |

Ambiente reexecutado: Python 3.13.5 em Linux; testes do Tkinter com xvfb-run; UART/ESP32 simulados nos testes automatizados. Comandos usados: `python -m unittest -q test_usb01.py test_usb02.py test_usb03.py`, `xvfb-run -a python -m unittest -q test_gui_usb02.py test_gui_usb03.py`, `python -m compileall -q .` e `sha256sum -c SHA256_ARQUIVOS_USB03_1.txt`. Nenhum firmware foi recompilado, nenhuma porta COM real foi acessada e nenhum teste metrológico foi realizado por esta reexecução.

Regressão preservada: test_usb01.py, test_usb02.py, calibracao.py, grafico.py, memoria.py, perfis_calibracao.py e confirmacao_motor.py mantiveram bytes idênticos aos da interface-base USB 02. Foram alterados apenas os arquivos necessários à integração e ao reforço.

## 7. Validação física — evidências e alcance

| Evidência | Resultado observado / condição |
| --- | --- |
| Ensaio USB 03 v0.1 — captura fornecida em 16/11 | Interface exibiu ensaio concluído, cronômetro 00:28.0, gráfico real não calibrado, 297 amostras gravadas no ESP32 e 295 recebidas via USB. |
| Diferença entre contagens | 2 amostras não apareceram na GUI. A diferença não prova perda do arquivo no ESP32 e tampouco comprova integridade do total sem recuperar o arquivo. |
| Fechamento informado pela GUI | A interface indicou “concluído”. O código somente mostra sucesso após validação do resumo/fechamento; porém não foi disponibilizado frame JSON bruto de ENSAIO_ENCERRADO ou auditoria independente do arquivo. |
| USB 03 v0.1.1 — trava operacional | O operador informou em 17/11 que “está funcionando” após receber a correção; evidência de funcionamento físico relatado, sem nova captura ou log de cada transição da trava. |
| Limitação dos testes físicos | Sem ensaio com motor; sem validação independente de taxa garantida, exatidão, resistência a quedas de energia ou recuperação integral pós-reset. |

**Figura 1 — Captura enviada pelo operador: gráfico real do ensaio USB 03 v0.1 concluído, com 28,0 s e contagens 297/295. Valores explicitamente não calibrados.**

![Captura do ensaio USB 03 v0.1](evidencias/usb03_ensaio_28s.png)

## 8. Segurança, integridade dos dados e limitações

- Circuito de ignição permaneceu fora do escopo e deve continuar fisicamente desconectado durante testes de software/USB. O botão visual de motor não representa acionamento integrado nem sistema de segurança homologado.
- A medição utilizou coeficiente provisório. Os picos mostrados no gráfico não podem ser apresentados como medição quantitativa válida de empuxo em kgf. Calibração com cargas de referência e incerteza permanecem pendentes.
- O LittleFS original permanece sob controle do ESP32; a interface não apagou, formatou ou substituiu registros. Sem recuperação integral, a diferença 297/295 permanece uma observação, não um diagnóstico fechado.
- A independência de aquisição em relação à interface está definida na arquitetura, mas teste de retirada do único cabo que também fornece alimentação ao ESP32 não demonstra autonomia elétrica. Validação com alimentação própria ainda é necessária.
- A mensagem USB 01 de tipo desconhecido e as ressalvas das etapas anteriores não foram investigadas novamente; não se afirma ausência absoluta de falhas.
- Em v0.1.1 ainda é prudente arquivar captura/log das transições específicas: sem calibração; com coeficiente, sem tara; tara pendente; tara concluída; reconexão. O relato do operador não contém esse detalhamento individual.
## 9. Conclusão, classificação e próximos passos

| Aspecto | Classificação fundamentada |
| --- | --- |
| Implementação da USB 03 v0.1 | IMPLEMENTADO — código de aquisição e gráfico integrados. |
| Aquisição USB 03 v0.1 em software | VALIDADO EM SOFTWARE — regressões e casos de simulação aprovados. |
| Aquisição USB 03 v0.1 em hardware | VALIDADA FISICAMENTE no cenário benigno documentado pela captura. |
| Trava USB 03 v0.1.1 em software | VALIDADA EM SOFTWARE — testes específicos e regressão 50/50 aprovados. |
| Trava USB 03 v0.1.1 em hardware | FUNCIONAMENTO RELATADO pelo operador; documentação individual das transições ainda pendente. |
| Calibração metrológica / sistema completo | NÃO VALIDADO. |

Decisão recomendada para o repositório: registrar a USB 03 v0.1.1 como linha-base operacional para a próxima etapa, APROVADA COM RESSALVAS, preservando os dois ZIPs (v0.1 e v0.1.1), este relatório e as imagens. Essa aprovação não autoriza uso com motores, ignição ou medição de força calibrada.

Próximas atividades recomendadas: (1) arquivar evidências pontuais da trava v0.1.1, especialmente após reconexão; (2) avançar à USB 04 para catálogo, recuperação integral e checagem de lacunas, preservando originais; (3) testar autonomia com alimentação independente em condição benigna; (4) calibrar a célula de 20 kg com referências adequadas; (5) manter firmware V0.17.1 R1 congelado até defeito comprovado justificar mudança.

## 10. Identificação dos arquivos de código alterados

| Comparação | Modificados / criados |
| --- | --- |
| USB 02 → USB 03 v0.1 | Modificados: main.py, comunicacao_usb.py, test_gui_usb02.py. Criados: aquisicao_usb.py, test_usb03.py, test_gui_usb03.py; demais alterações documentais/de versão. |
| USB 03 v0.1 → USB 03 v0.1.1 | Modificados: main.py, comunicacao_usb.py, test_usb03.py, test_gui_usb03.py. Acrescidos: documentação USB03_1, diff, manifesto e registros de teste. |
| Firmware ESP32 | Nenhum arquivo modificado. |

Relatório elaborado a partir de inspeção dos códigos e documentos dos arquivos anexados, reexecução local de testes automatizados e evidências fornecidas durante a conversa. Todas as observações físicas sem logs brutos são explicitamente delimitadas.
