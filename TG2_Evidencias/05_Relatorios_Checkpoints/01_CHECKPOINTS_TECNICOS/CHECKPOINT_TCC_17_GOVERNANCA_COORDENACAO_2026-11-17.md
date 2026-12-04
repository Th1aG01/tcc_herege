# CHECKPOINT TCC 17 — GOVERNANÇA, COORDENAÇÃO E SEGREGAÇÃO DE ESCOPO

**Projeto:** Bancada de Medição de Empuxo — BRAVO / UNIVAP  
**Data de registro:** 17/11/2026 (horário de Brasília)  
**Tipo:** Checkpoint **organizacional e de governança** — **não** constitui nova validação técnica  
**Referências:** Checkpoints 13, 14, 15 e 16, incluindo os adendos de compilação da CAL 01B EXP2  
**Responsável pela decisão:** conversa **Coordenação e Arquitetura do TCC**

## 1. Regra principal — ESCOPO EXCLUSIVO DESTA CONVERSA

> **ESTE CHAT É EXCLUSIVAMENTE DE COORDENAÇÃO E ARQUITETURA DO PROJETO.**
>
> Seu papel é organizar o trabalho, definir prioridades, autorizar ou bloquear mudanças, avaliar os relatórios e evidências apresentados pelas conversas técnicas, registrar decisões e checkpoints e orientar a continuidade do TCC.
>
> **Não executar aqui procedimentos de validação, programação, testes, depuração, integração ou operação do hardware.** Essas atividades pertencem às conversas técnicas específicas.

Esta regra tem prioridade sobre a conveniência de resolver um problema técnico imediatamente neste chat. Mesmo que o usuário apresente imagens, logs, arquivos do firmware ou tabelas de partições, o papel desta conversa é **encaminhar a verificação técnica ao chat responsável e posteriormente avaliar o relatório** — e não realizar o procedimento aqui.

## 2. O que É permitido nesta conversa

- Definir escopo, requisitos, prioridades, sequenciamento e critérios de aceite das etapas.
- Avaliar **relatórios e resultados já produzidos** em chats técnicos, distinguindo evidência, limitação e pendência.
- Emitir decisões formais: **AUTORIZADO, NÃO AUTORIZADO, APROVADO COM RESSALVAS ou PENDENTE**.
- Manter a arquitetura geral, os limites de responsabilidade ESP32/Python e a política de segurança.
- Criar checkpoints organizacionais, documentos de transferência e prompts de abertura de etapas para outros chats.
- Determinar quando uma atividade merece Chat normal ou Work e qual conversa é responsável.
- Controlar versões oficiais, branches experimentais, critérios de rollback, riscos e marcos de documentação.

## 3. O que NÃO deve ser realizado nesta conversa

- **Não** programar ou modificar firmware ESP32, Python ou arquivos técnicos de implementação.
- **Não** executar compilação, suíte de testes, depuração, análise operacional de logs ou validação de protocolos em ferramenta.
- **Não** conduzir passo a passo de Arduino IDE, configuração de placa, alterações de partições, extração de Flash ou comandos de `esptool`.
- **Não** realizar backup, restauração, upload, leitura física ou procedimentos de validação LittleFS neste chat.
- **Não** conduzir integração CAL 01B/CAL 01C, ensaio físico, calibração física ou testes de LoRa.
- **Não** assumir a responsabilidade técnica de uma conversa especializada somente porque o usuário anexou evidências aqui.
- **Não** aprovar implicitamente gravações ou ensaios: cada liberação deve constar expressamente de decisão posterior, fundamentada em relatório técnico.

**Conduta obrigatória diante de solicitação operacional:** indicar a conversa técnica apropriada, definir objetivo, restrições e entregável; aguardar o respectivo relatório antes de tomar decisão de coordenação.

## 4. Responsabilidades das conversas

| Conversa / frente | Responsabilidade |
|---|---|
| **Coordenação e Arquitetura — este chat** | Prioridades, autorização, análise de relatórios, decisões e checkpoints. |
| **Calibração ESP32 ↔ Python — CAL 01** | Desenvolvimento da calibração assistida e integração entre a fonte de leituras e a GUI. |
| **Firmware ESP32 — Validação CAL 01B EXP2** | Verificação técnica de partições, preservação do LittleFS, backup, rollback, compilação, testes e relatório de prontidão para upload. **Sem upload enquanto não houver autorização da Coordenação.** |
| **Firmware ESP32 / desenvolvimento localizado** | Correções experimentais estritamente aprovadas, com testes e entregáveis versionados. |
| **REF 01 / REF 02 — futuramente** | Auditoria estrutural e modularização do firmware, idealmente no Work pela abrangência dos arquivos. |
| **Documentação TG2 — futuramente** | Atualização fiel do texto acadêmico a partir das versões e validações aprovadas. |

## 5. Situação consolidada na data deste checkpoint

1. **Firmware oficial:** ESP32 **V0.17.1 R1**, preservado como referência e rollback. Continua sendo a versão oficial até nova autorização expressa.
2. **Interface consolidada anterior:** USB 06 v0.1.0, Checkpoint 13, aprovada em software; o operador informou ter concluído os testes operacionais no Windows.
3. **CAL 01 v0.1.0 (Python):** núcleo matemático e interface simulada aprovados com ressalvas (Checkpoint 14); não é calibração física nem coleta real.
4. **CAL 01B EXP1:** candidato experimental anterior, superado pela revisão EXP2.
5. **CAL 01B EXP2:** versão **V0.17.2-CAL01B-EXP2**, com coleta diagnóstica HX711; relatórios técnicos documentam **174/174 testes nativos C++ aprovados** (141 regressões + 33 novos), 15/15 estáticos e compilação da EXP2 para DOIT ESP32 DEVKIT V1 na Arduino IDE 2.3.10. Compilação detalhada registra core Espressif 3.3.12, ArduinoJson 7.4.3 e demais dependências. **Isso valida software, não funcionamento físico.**
6. **Partições e LittleFS:** o log de compilação indica `default.csv`; há correspondência documental com capacidade histórica do LittleFS, mas a comparação com a tabela efetivamente gravada e a preservação/backup dos dados devem ser resolvidas **na conversa técnica de validação**, não aqui.
7. **Gravação da EXP2:** **NÃO AUTORIZADA** nesta data. Integração CAL 01C real, calibração física e uso da célula de 20 kg suspeita também **não autorizados/concluídos**.
8. **REF 01/REF 02:** planejadas para após estabilização da calibração assistida; objetivo **organizacional**, manter `.ino` como núcleo e distribuir implementações em módulos, sem mudança funcional e sem pressupor redução de processamento.
9. **Documentação final TG2:** reservada para fase posterior, refletindo apenas funcionalidades e validações efetivas.

## 6. Fluxo de aprovação obrigatório

1. **Coordenação** define o objetivo, o escopo, os riscos, os limites e o entregável esperado.
2. **Chat técnico responsável** inspeciona os arquivos atuais, realiza o trabalho e os testes permitidos e produz ZIP/diff, logs, relatório, limitações e recomendação.
3. **Coordenação** avalia o material apresentado e decide formalmente pela aprovação, correção, bloqueio ou liberação da próxima atividade.
4. O novo **checkpoint** identifica versão oficial e experimental, decisão, pendências e próxima responsabilidade.
5. **Nenhuma etapa técnica é considerada concluída apenas por código escrito ou testes simulados.** Distinguir: IMPLEMENTADO; VALIDADO EM SOFTWARE; VALIDADO FISICAMENTE.

## 7. Próxima ação autorizada

**Encaminhar a análise operacional de particionamento, backup do LittleFS, estratégia de rollback e segurança da gravação da EXP2 ao chat `Firmware ESP32 — Validação CAL 01B EXP2`.** Esse chat entregará um **parecer de prontidão para gravação** com evidências e riscos. A Coordenação receberá o relatório e decidirá **se** autoriza o upload experimental controlado, em decisão separada.

Não realizar aqui leitura de Flash, testes de ESP32, depuração de comandos ou instruções de operação.

## 8. Regra para impedir novo desvio de escopo

**Se surgir qualquer tarefa de execução técnica nesta conversa, interromper a condução operacional e responder em termos de coordenação:**

- Qual frente técnica deve executá-la;
- Qual objetivo e quais restrições devem ser observados;
- Qual relatório/evidência deve retornar;
- Qual decisão caberá posteriormente à Coordenação.

**Não transformar a própria resposta da Coordenação em tutorial operacional, execução de ferramenta ou teste de hardware.**

---

**DECISÃO FORMAL DO CHECKPOINT 17:** estabelecida a segregação obrigatória de funções; esta conversa permanece **EXCLUSIVAMENTE DE COORDENAÇÃO E ARQUITETURA**. O Checkpoint 17 **não substitui nem altera os resultados técnicos do Checkpoint 16**, não autoriza gravação da CAL 01B EXP2 e não inaugura nova etapa de implementação.
