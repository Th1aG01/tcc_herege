# CHECKPOINT TCC 14 — CAL 01: Núcleo Python em simulação aprovado com ressalvas

**Projeto:** TCC Bancada de Medição de Empuxo — BRAVO/UNIVAP  
**Data:** 17/11/2026  
**Marco:** CAL 01 v0.1.0 — parcela matemática e assistente Python com dados sintéticos  
**Decisão de coordenação:** **APROVADA COM RESSALVAS APENAS A PARCELA PYTHON EM SOFTWARE**. A CAL 01 integrada com leitura real do ESP32 **não está concluída**.

## 1. Linha-base e rastreabilidade

- **Firmware:** ESP32 **V0.17.1 R1**, LittleFS interno, protocolo USB/Serial JSON v2 e formato de ensaio 3. **Congelado, não modificado.** Hash de referência informado no relatório: `0c077d4e5c61982fb58cc73fb96214bb412a03a6369b5f125acaa7f404a4b3af`.
- **Interface de partida:** USB 06 v0.1.0 / Checkpoint 13. ZIP de referência inspecionado: SHA-256 `0fa8b8d87691d12bd005b7355459a4e88c94e7e698320e81b2f3483920951dcb`.
- **Interface CAL 01:** `Interface_Bancada_Etapa06_CAL01_v010(1).zip` — SHA-256 recalculado `899d0f8ca998386c69e0c01ae6d503579027f2e20cbd994259d08ab922b41a36`.
- **Relatório recebido:** `RELATORIO_TECNICO_CAL01_CHECKPOINT14_2026-11-17(1).pdf`.
- **Pacote:** 86 arquivos ZIP, incluindo manifesto. Integridade compactação: OK; **85/85 hashes** de arquivos do manifesto confirmados.

## 2. Alterações conferidas por comparação de ZIPs

- **Quatro arquivos anteriores alterados:** `calibracao.py`, `main.py`, `LEIA_ME.md`, `VERSAO.txt`.
- **Dez arquivos adicionados:** `assistente_cal01.py`, `calculo_cal01.py`, `fonte_cal01.py`, `test_cal01.py`, `test_gui_cal01.py`, `CAL01_DIFF_CODIGO.patch`, `CAL01_INSTRUCOES.md`, `CAL01_RELATORIO_TECNICO.md`, `CAL01_TESTES_EXECUTADOS.txt`, `SHA256_ARQUIVOS_CAL01.txt`.
- **Nenhum arquivo anterior removido**; módulos operacionais existentes de comunicação, aquisição, catálogo, exportação e LittleFS preservados na comparação.

## 3. O que está implementado

1. Análise de séries de contagens assinadas, limites ilustrativos de estabilidade e rejeição de valores inválidos.
2. Cálculo de coeficiente em contagens/kgf por zero + um ponto ou regressão linear multiponto; médias, desvios, amplitudes, resíduos, intercepto e RMSE.
3. Fonte determinística explicitamente **SINTÉTICA**, com assistente Tkinter de coleta simulada, repetição, cálculo, cancelamento e salvamento local.
4. Perfil de simulação marcado por `CAL01_DADOS_SINTETICOS`, com proteção implementada na GUI contra carregar/aplicar esse perfil ao ESP32.
5. Regra de indisponibilidade do assistente durante ensaio e comando USB pendente.

**Limite da proteção:** o bloqueio de perfis simulados depende do marcador em campo textual `observacoes`; protege o fluxo normal da aplicação, mas não autentica arquivos JSON manualmente adulterados. Antes de integrar leitura real, reavaliar se é necessário um metadado estruturado e não perder compatibilidade de perfis.

## 4. Testes independentes executados nesta revisão de coordenação

**Ambiente:** Linux, Python 3.13.5, Tkinter/Xvfb, sem hardware ESP32/célula, com comunicação USB simulada.

| Suíte | Executados | Resultado |
| --- | ---: | --- |
| USB 01–06, lógica | 67 | OK |
| CAL 01, lógica | 18 | OK |
| USB 02–06, GUI | 24 | OK |
| CAL 01, GUI | 5 | OK |
| **Total** | **114** | **114/114 aprovados** |

- `python -m compileall -q`: sem erros.
- ZIP íntegro, 85/85 hashes do manifesto confirmados.
- A comparação com USB 06 v0.1.0 confirmou quatro arquivos modificados, dez novos e zero removidos.
- **Não houve compilação do firmware, leitura física de HX711, teste com massas nem validação metrológica.**

## 5. Decisão técnica — integração real pendente

A auditoria indica que o ESP32 acessa internamente leituras brutas do HX711, mas o protocolo USB atual não oferece coleta diagnóstica bruta fora de ensaio. Logo, o módulo Python é **VALIDADO EM SOFTWARE PARA SIMULAÇÃO**, não um calibrador físico integrado.

**Próxima tarefa recomendada: CAL 01B — especificação e avaliação de extensão diagnóstica mínima do firmware.** Antes de modificar código:

1. Auditar o firmware e protocolo oficiais e confirmar limitações de leitura, concorrência e tamanho de mensagens.
2. Propor contrato USB de leitura diagnóstica com sessão/ID, amostras assinadas, início/fim/erros, controle de duração/limites e sem escrita em LittleFS.
3. Garantir operação somente em estado seguro/ocioso, sem aquisição ativa, preservando responsividade, watchdog, estados e temporização local.
4. Preparar branch experimental distinta do firmware R1, com rollback completo, testes de protocolo e regressão.
5. **Solicitar aprovação explícita da coordenação para implementar a modificação no firmware.** Nenhuma implementação do novo comando foi autorizada por este checkpoint.
6. Só depois integrar fonte real no Python e fluxo de aplicação confirmada de coeficiente seguido de nova tara, sem usar a célula de 20 kg com falha suspeita para alegar validação metrológica.

## 6. Conclusão

**Implementado:** núcleo matemático, fonte sintética, assistente, salvamento local e bloqueios.  
**Validado em software:** 114/114 testes, sintaxe e integridade.  
**Validado fisicamente:** não nesta etapa.  
**Pendente:** extensão diagnóstica no ESP32, coleta USB real, confirmação de aplicação e tara final, calibração com célula íntegra e massas de referência.  
**Estado do firmware de produção:** V0.17.1 R1 preservado.  
**Estado da documentação TG2:** não iniciar descrição da calibração como fisicamente concluída.  
**Refatoração estrutural REF 01/REF 02:** agendar depois da decisão/implementação CAL 01, evitando trabalhos concorrentes no firmware.
