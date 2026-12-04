# CHECKPOINT TG2–DOC 01 — GOVERNANÇA, AUDITORIA E PLANO DE REVISÃO

**Projeto:** Bancada de Medição de Empuxo — Equipe BRAVO / UNIVAP  
**Curso:** Engenharia da Computação — Trabalho de Graduação II (TG2)  
**Data de consolidação:** 17/11/2026 (horário de Brasília)  
**Tipo:** checkpoint **organizacional e documental**, NÃO é novo checkpoint de homologação técnica  
**Situação:** REFERÊNCIA VIGENTE para o chat **“Coordenação TG2 — Documentação Final”**, até revisão explícita  
**Base documental:** `TG2_Revisado_Orientador_2026-11-16.docx` (25 páginas, versão destinada ao orientador)  
**Escopo da presente entrega:** consolidar decisões, constatações, fontes, responsabilidades e delegações; **nenhum DOCX foi alterado**.

> **REGRA CENTRAL:** este chat é EXCLUSIVAMENTE de **COORDENAÇÃO E GERENCIAMENTO DA DOCUMENTAÇÃO TG2**. Não redigir capítulos finais, não editar o DOCX, não produzir versões reescritas do TG2, não programar firmware/GUI, não executar testes de hardware. A execução da redação, dos ajustes e da formatação caberá a **outros chats especializados**, abertos somente por decisão da coordenação. Elaborar checkpoints, planos, pareceres, matrizes de evidência, nomes e prompts de chats **é função da coordenação**, não redação do TG2.

---

## 1. Mandato permanente da coordenação TG2

A coordenação deve:

1. Guardar e atualizar a linha-base, o escopo e a cronologia documental.
2. Analisar documentos originais, checkpoints, relatórios e evidências antes de autorizar alterações.
3. Distinguir fatos históricos, implementação, validação em software, validação física limitada e pendências.
4. Determinar **quando** uma nova etapa exige chat próprio; **nomear** o chat e criar seu **prompt inicial completo**.
5. Informar quais **arquivos obrigatórios e opcionais** devem ser anexados a cada novo chat.
6. Delimitar para o executor seções autorizadas, arquivos proibidos, referências, critérios de aceite e entregáveis.
7. Receber o DOCX alterado e o relatório técnico/documental do executor, auditar consistência e decidir **APROVAR / APROVAR COM RESSALVAS / DEVOLVER PARA CORREÇÃO**.
8. Autorizar a etapa seguinte apenas depois de registrar a decisão e a versão de entrada/saída.
9. Preparar a versão consolidada para avaliação do orientador; posteriormente, coordenar a incorporação das correções acadêmicas recebidas.

**Limites explícitos:** a coordenação NÃO pode se transformar em chat executor só porque dispõe das ferramentas para editar arquivos. Não autoriza expansão de escopo, nova funcionalidade ou teste físico por conta própria. Em caso de conflito, solicitar ao chat técnico responsável o esclarecimento documental, sem alterar código aqui.

**Validade temporal:** as regras são obrigatórias em todas as interações futuras deste chat até que o usuário aprove expressamente um checkpoint sucessor. O texto atual pode receber emendas controladas, nunca alterações silenciosas.

## 2. Hierarquia de fontes e tratamento de divergências

1. **Documento acadêmico de partida:** `TG2_Revisado_Orientador_2026-11-16.docx`; preservar a estrutura e o conteúdo ainda correto.
2. **Versões reais e artefatos implementados:** firmware oficial e interface oficial/candidata, conforme checkpoints de coordenação e versões verificadas.
3. **Checkpoints aprovados:** especialmente firmware R1, CP 10 (USB 03), CP 11 (USB 04), CP 12 (USB 05), CP 13 (USB 06), CP 14 (CAL 01), CP 16 (CAL 01B EXP2) e complemento de compilação EXP2.
4. **Relatórios de testes e evidências reais:** JSON, CSV, XLSX, logs, capturas, resultados de compilação/execução, sempre identificando versão e ambiente.
5. **Documento comparativo de 2024:** `TCCEstacaoSoloFinal.pdf`; apenas **referência acadêmica e de apresentação visual**, não fonte de resultados ou método do protótipo atual.
6. Conversas anteriores e resumos auxiliam localização, mas **não substituem** código, evidências e arquivos oficiais.

Na divergência entre fontes: **não resolver por suposição**. Registrar a divergência, identificar a fonte mais próxima do fato e pedir relatório comprobatório ao chat especializado se necessário. Datas de testes, resultados de software e registros de hardware são categorias distintas.

## 3. Estado oficial de implementação e validação em 17/11/2026

| Componente/linha | Estado admissível na documentação | Evidência e ressalva |
|---|---|---|
| Protótipo | **Montado e utilizado em protoboard** | ESP32 DevKit V1, HX711, célula de 20 kg usada em testes, LoRa, três LEDs e auxiliares; sem comprovação metrológica |
| Firmware de referência | **V0.17.1 R1, instalada e fisicamente verificada em cenários determinados** | LittleFS interno, USB/Serial JSON v2, arquivo de ensaio formato 3; não substituir por ramo experimental |
| Interface USB 03 | **Integrada; demonstração física básica + validação em software** | Controle de ensaio, recepção de amostras, gráfico real; ver distinção 297/295 |
| Interface USB 04 | **Integrada; recuperação real demonstrada + validação em software** | Catálogo, consulta, recuperação não destrutiva de 297 registros e CSV |
| Interface USB 05 v0.1.2 | **Implementada e validada em software** | Exportação XLSX e novo layout LittleFS; aceite final da revisão no Windows ainda era pendência documentada |
| Interface USB 06 v0.1.0 | **Candidata consolidada, aprovada em software COM RESSALVAS** | CP 13: correção de identidade entre seleção/recuperação; **91/91 testes**; aceite final Windows e Excel pendente; não alegar teste físico novo na USB 06 |
| CAL 01 v0.1.0 (Python) | **Experimental em simulação, validada em software** | CP 14: **114/114 testes**; fonte sintética; NÃO é calibração física ou assistência real integrada |
| CAL 01B EXP2 | **Experimental, validada em software e compilação-alvo demonstrada** | CP 16: **174/174 testes nativos**; relatório complementar Arduino IDE: compilação da EXP2 por evidência visual; **não houve upload nem validação física** |
| CAL 01C/CAL 01D | **Não concluídas fisicamente** | Não apresentar como entregas efetivas; quando aplicável, classificar como proposta/pendência |
| Calibração metrológica | **PENDENTE** | Célula de 20 kg com suspeita de defeito; coeficiente histórico 1 contagem/kgf é provisório e não estabelece força calibrada |
| Comunicação LoRa | **Transmissor implementado, receptor ponta a ponta não validado nesta fase** | Não afirmar recepção física, alcance ou transferência completa ponto a ponto |
| Hardware final | **FORA DO ESCOPO EXECUTADO** | PCBs, Flash SPI externa, baterias, sistema de ignição, integração com célula M&C HZ 2.000 kgf e estrutura final; motores classe M apenas contexto de aplicação |

**Terminologia obrigatória em textos e tabelas:**
- **IMPLEMENTADO:** presente no código/artefato, independentemente de execução real.
- **VALIDADO EM SOFTWARE:** testes automatizados, simulados, revisão estrutural, compilação ou verificações específicas de software; indicar precisamente qual.
- **VALIDADO FISICAMENTE:** resultados observados em ESP32/circuito nas condições efetivamente documentadas; não implica exatidão da força, homologação, durabilidade ou aptidão para motor.
- **PENDENTE / FORA DO ESCOPO:** não apresentar como concluído.

## 4. Auditoria do TG2 de 16/11/2026 — diagnóstico consolidado

**Estrutura observada:** documento com 25 páginas e 7 capítulos: 1 Introdução; 2 Fundamentação Teórica; 3 Materiais e Métodos; 4 Desenvolvimento do Projeto; 5 Resultados e Discussão; 6 Cronograma de Atividades; 7 Considerações Finais; Referências, Resumo e Abstract. **Preservar a estrutura** salvo justificativa editorial e autorização da coordenação.

**Pontos fortes identificados:**
- Delimitação transparente entre protótipo em protoboard e aplicação final da bancada BRAVO.
- Base de instrumentação, empuxo/impulso, HX711 e calibração já tratada com cautela.
- Distinção entre campo de protocolo `empuxo_kgf` e leitura historicamente não calibrada com coeficiente provisório.
- Resultados do firmware R1 documentados com contagem de amostras, fechamento e recuperação pós-reset.
- Fontes bibliográficas existentes; evitar substituições sem verificar necessidade e adequação.

**Defasagem central e correções indispensáveis:**
- Resumo, Abstract, §§1.4, 3.1, 3.2, 3.5, 4.4, 5.3, 5.4, cronograma e conclusão ainda afirmam que a interface Python não se comunica com o ESP32. **Isso era histórico em 16/11 e está desatualizado para 17/11.**
- Quadro 1 e Quadro 2 classificam a GUI como apenas visual e integração/exportação como ausentes. Atualizar, mantendo restrições de validação.
- O Capítulo 5 tem foco principal no ensaio R1 de 122 amostras; faltam os resultados posteriores de integração USB, aquisição/gráfico real, recuperação de 297 registros, exportação e testes de software.
- Precisam ser distinguidos recursos reais do submenu `ESP32 · LittleFS real` e ações **demonstrativas** do painel inicial (`Salvar teste (demonstração)`, `Transmitir por LoRa (demonstração)`); botão de motor permanece desabilitado.
- O funcionamento sem computador é característica da arquitetura de aquisição e persistência no ESP32; **não afirmar que houve teste formal de desconexão/corte de energia** sem evidência.
- Confirmar visualmente a renderização das Equações 1, 2 e 3 no Word, pois não aparecem integralmente na extração textual.
- Revisar apresentação visual (arquitetura, fotos, fluxos e telas) e citações; não inflar artificialmente o texto.

**Título:** o título atual “Desenvolvimento de Hardware para uma Bancada de Empuxo para Foguetes Tipo M” destaca apenas hardware, embora a contribuição abranja software; **não alterá-lo até decisão do orientador**. “Motores-foguete classe M” é redação tecnicamente mais específica para eventual proposta, sujeita à aprovação acadêmica.

## 5. Evidências verificáveis que os editores poderão incorporar

| Origem | Resultado documentado | Uso permitido no TG2 |
|---|---|---|
| Validação R1 16/11 | 122 amostras, duração reportada **11.448 ms**, arquivo **8.256 bytes** (392 + 122×64 + 56), rodapé/fechamento confirmado, índices 119–122 coincidentes após reinício | Resultado físico **limitado à sessão e aos blocos documentados** |
| Relatório complementar R1 | Três fechamentos consecutivos: **117, 21 e 75 amostras** (213 no total); recuperação integral de um ensaio de 117 amostras; preservação após reinício | Complementar robustez funcional limitada, sem generalizar durabilidade |
| USB 03 / CP 10 | Ensaio de aproximadamente **28 s**: **297** amostras informadas gravadas no ESP32, **295** recebidas ao vivo e gráfico real | Relatar a diferença sem presumir perda no arquivo nem conhecer causa do streaming |
| USB 04 / CP 11 | Ensaio `778D1746CF2931CC-1`: **297/297** registros recuperados, índices 1–297, sem lacunas, tempo **0–27.964 ms**, CSV real; **67/67** testes automatizados na etapa | Evidência integrada da recuperação histórica e não destrutiva |
| Análise CSV USB 04 | Intervalo médio observado **94,47 ms**, mínimo 61 ms, máximo 197 ms | Estatística descritiva **do ensaio**, não garantia da taxa nem prova de resposta em 100 ms |
| USB 05 / CP 12 | **85/85** testes de software; estrutura XLSX e gráfico XY conferidos; comparação histórica de **297/297** registros CSV/XLSX | Validação de software e coerência de exportação; **não** afirmar aceite final no Excel Windows |
| USB 06 / CP 13 | **91/91** testes de software; correção de defeito P1 que poderia associar resultado de recuperação à seleção errada; rotulagem de demonstrações | Versão-candidata da interface; **sem novo ensaio físico** na USB 06 |
| CAL 01 / CP 14 | **114/114** testes de software em simulação | Mencionar, se relevante, como pesquisa/desdobramento experimental, **não** como calibração real |
| CAL 01B EXP2 / CP 16 + complemento | **174/174** casos nativos; resumo de compilação-alvo Arduino IDE com **397.176 bytes** de programa e **63.252 bytes** globais | Candidata experimental compilada, **não gravada**, sem alterar firmware oficial |

**Advertência metrológica universal:** coeficiente 1 contagem/kgf não é calibração. Números contidos em `empuxo_kgf` são leituras não calibradas na condição histórica. Meta de até 2% e tempo de resposta de até 100 ms são **requisitos propostos**, não resultados comprovados. Não inserir gráficos como se demonstrassem curva real calibrada de empuxo.

## 6. Comparação com TG2 de 2024 — decisão editorial

**Documento:** `TCCEstacaoSoloFinal.pdf` — “Plataforma de Recebimento e Análise de Dados de Nanossatélites”, UNIVAP (2024), **35 páginas**, lista de **18 figuras**.

**Elementos de boa apresentação que servem de referência:**
- Diagrama de blocos de sistema (p. 14).
- Fluxograma de execução do firmware (p. 22).
- Capturas de telas/experiência do usuário (pp. 26–28).
- Fotografia de protoboard e esquema eletrônico (pp. 29–30).

**Limites do comparativo:** não copiar texto, imagens ou resultados alheios; não importar afirmações de transmissão, alcance, protocolos ou segurança da estação de solo para o TG2 de empuxo. O trabalho de 2024 **não substitui regras de apresentação da UNIVAP nem orientações do orientador**. O TG2 atual tem tratamento de limitações mais explícito, que deverá ser preservado.

**Conjunto recomendado de até seis ilustrações novas, somente com material verificável:** (i) arquitetura célula–HX711–ESP32–LittleFS–USB–Python, distinguindo LoRa sem recepção validada; (ii) fotografia da protoboard; (iii) fluxograma de estados de ensaio; (iv) captura da GUI integrada; (v) gráfico de um ensaio com leitura **não calibrada**; (vi) catálogo/recuperação LittleFS real. A numeração final das figuras e a disponibilidade dos originais serão avaliadas em DOC 01/02 e conferidas em DOC 05.

## 7. Plano de revisão em chats especializados

| Ordem | Identificação e nome recomendado do chat | Escopo da edição | Condição para abertura |
|---|---|---|---|
| 1 | **TG2 — DOC 01 | Desenvolvimento e Arquitetura** | Capítulo 4 e Quadro 2; integração ESP32/Python, arquitetura e figuras técnicas disponíveis | **AUTORIZADO COMO PRÓXIMO CHAT** por este checkpoint |
| 2 | **TG2 — DOC 02 | Resultados e Evidências** | Capítulo 5; tabelas, gráficos, números e limites da validação | Somente após análise/aceite DOC 01 |
| 3 | **TG2 — DOC 03 | Metodologia e Objetivos** | Capítulo 3 e pontos correspondentes do Capítulo 1 | Somente após aceite DOC 02 |
| 4 | **TG2 — DOC 04 | Síntese e Encerramento** | Capítulo 6, Capítulo 7, Resumo e Abstract | Somente após aceite DOC 03 |
| 5 | **TG2 — DOC 05 | Revisão Acadêmica e Consolidação** | Revisão global, citações, formatação, sumário, figuras, equações e coerência | Somente após aceite DOC 04 |

**Todos os chats executores devem devolver à coordenação:**
1. **DOCX completo**, editável, derivado da **versão recebida** (nunca produzir apenas trechos soltos como entrega principal), preservando seções fora de seu escopo.
2. **Relatório de alterações** por capítulo/seção/figura/quadro, com justificativas, conteúdo preservado, fontes e lacunas.
3. **Tabela de evidências e ressalvas**, distinguindo o que foi extraído do sistema, de testes em software e de material acadêmico.
4. **Lista de pendências** e questões para o orientador.
5. **Identificação da versão de entrada e saída**, nomes de arquivos e, quando possível, hashes para rastreabilidade.
6. **Verificações documentais executadas e limites**; nunca alegar compilação, ensaio ou medição que não ocorreu.

**Controle de edição:** nunca sobrescrever o DOCX-base; usar versões com sufixos `DOC01`, `DOC02` etc. Preservar as referências existentes e não reescrever capítulos não autorizados. Cada chat especializado recebe o **DOCX aprovado da etapa anterior**; não retornar ao original 16/11 para etapas posteriores. Havendo necessidade de mudança transversal, registrar pedido à coordenação antes de alterar capítulo fora do escopo.

## 8. Primeiro chat: abertura, anexos e prompt de transferência

### 8.1 Nome exato sugerido

**`TG2 — DOC 01 | Desenvolvimento e Arquitetura`**

### 8.2 Arquivos obrigatórios a anexar

1. **`TG2_Revisado_Orientador_2026-11-16.docx`** — documento acadêmico original que deverá ser editado.
2. **`CHECKPOINT_TG2_DOC_01_GOVERNANCA_AUDITORIA_2026-11-17.md`** — este checkpoint, com as decisões e limites.
3. **`CHECKPOINT_TCC_13_USB06_CONSOLIDADA_SOFTWARE_2026-11-17(1).md`** — status de versão Python consolidada em software.
4. **`USB06_RELATORIO_AUDITORIA_FINAL_2026-11-17(1).md`** — inventário da integração, distinção entre interface real/demonstrativa e correção P1.
5. **`RELATORIO_VALIDACAO_FIRMWARE_V017_V0171_R1_2026-11-16(2).docx`** (ou equivalente integral R1 validado) — linha-base embarcada e resultados físicos.
6. **`RELATORIO_TECNICO_TCC_USB04_CATALOGO_RECUPERACAO_2026-11-17(2).docx`** — consulta e recuperação LittleFS reais.

**Anexos recomendados (não obrigatórios para iniciar a redação de texto):** Checkpoints 10/12, relatórios USB 03/05, relatório complementar R1, `TCCEstacaoSoloFinal.pdf` como comparativo estritamente visual, fotografias da montagem real, esquemas de GPIO correspondentes à V0.17.1 R1, capturas reais USB 03/04 e arquivo CSV recuperado. **Para inserir uma foto/diagrama/captura, o respectivo original verificável passa a ser obrigatório; se indisponível, deixar marcador editorial e solicitar à coordenação, sem inventar a imagem.**

### 8.3 Prompt inicial completo para copiar ao novo chat

```markdown
# TG2 — DOC 01: DESENVOLVIMENTO E ARQUITETURA

Projeto: Bancada de Medição de Empuxo — Equipe BRAVO/UNIVAP.
Modalidade: chat especializado EXECUTOR de edição documental.
Coordenação responsável: “Coordenação TG2 — Documentação Final”.

## Ordem recebida
Execute EXCLUSIVAMENTE a etapa DOC 01 da documentação TG2, conforme o arquivo CHECKPOINT_TG2_DOC_01_GOVERNANCA_AUDITORIA_2026-11-17.md anexo. Use o DOCX `TG2_Revisado_Orientador_2026-11-16.docx` como BASE OBRIGATÓRIA.

## Escopo autorizado
1. Atualizar o CAPÍTULO 4 — DESENVOLVIMENTO DO PROJETO, especialmente as seções 4.3 e 4.4, preservando 4.1 e 4.2 quando já corretas.
2. Atualizar o Quadro 2 — Estado de implementação das funções de software — para refletir corretamente as etapas USB 03, USB 04, USB 05 e a versão-candidata USB 06, sempre distinguindo implementação, testes em software, evidência física e pendências.
3. Descrever de maneira tecnicamente verificável a arquitetura: célula de carga 20 kg para testes → HX711 → ESP32 V0.17.1 R1 → LittleFS interno/USB Serial JSON v2 → interface Python. A gravação é local; a recuperação e exportação pela GUI não devem apagar os originais.
4. Separar aquisição em tempo real de recuperação histórica; esclarecer a diferença entre controles reais e ações demonstrativas, LoRa transmissor e receptor não validado, calibração operacional e calibração metrológica pendente.
5. Propor os locais para diagrama de blocos, fluxograma, fotografia da protoboard e captura da GUI. Inserir somente figuras provenientes de evidência verdadeira fornecida; não criar imagens que pareçam fotografias reais nem apresentar simulação como resultado físico.

## Limites inegociáveis
- NÃO alterar firmware, Python, protocolo, GPIO, software ou hardware.
- NÃO reescrever o restante do TG2. Não modificar capítulos 1–3 e 5–7, Resumo, Abstract ou referências nesta etapa, exceto correção mínima inevitável com justificativa e autorização explícita da coordenação.
- Preservar estrutura acadêmica, estilos, figuras, tabelas e referências existentes que estejam corretos.
- Firmware oficial instalado: V0.17.1 R1. USB 06 v0.1.0: aprovada em software COM RESSALVAS, sem novo ensaio físico; aceite Windows final pendente no checkpoint. CAL 01 e CAL 01B EXP2: experimentais, não homologadas fisicamente.
- Nenhum resultado com coeficiente provisório 1 contagem/kgf pode ser apresentado como força calibrada.
- PCBs, Flash SPI externa, baterias, ignição, célula de 2.000 kgf e motores classe M não são entregas executadas do protótipo em protoboard.
- Não inventar medições, gráficos, fontes, imagens, datas ou evidências. Não importar do TG2 de 2024 resultados de outros sistemas.

## Procedimento editorial
A) Leia integralmente o checkpoint e as seções atuais do Capítulo 4 antes de modificar.
B) Analise as fontes obrigatórias; para cada nova afirmação, identifique a origem e o nível da validação.
C) Faça alterações localizadas no DOCX-base, mantendo conteúdo válido.
D) Verifique consistência do Quadro 2, seções e legendas; não formule conclusões além da evidência.
E) Entregue o DOCX COMPLETO revisado e relatório objetivo de tudo o que mudou.

## Entregáveis obrigatórios
- `TG2_DOC01_CAP04_DESENVOLVIMENTO_2026-11-17.docx` (ou data efetiva da execução).
- `RELATORIO_TG2_DOC01_2026-11-17.md`: versão-base, seções alteradas e preservadas, justificativas, fontes usadas, testes/verificações documentais, limitações, pendências e proposta de próximas ações.
- Lista de imagens que faltam, com local de inserção e tipo de registro original necessário.

## Critério de conclusão
A etapa só poderá ser considerada FINALIZADA depois de a Coordenação TG2 analisar o DOCX e o relatório, emitir parecer e autorizar a DOC 02. Não afirmar aprovação por conta própria. Não iniciar DOC 02 automaticamente.
```

**Convenção de anexos:** ao abrir o chat executor, enviar o prompt acima e os seis arquivos obrigatórios; se houver imagens autênticas, anexá-las separadamente. O novo chat não deve presumir acesso a anexos desta conversa sem verificar.

## 9. Riscos documentais e controles

| Risco | Controle de coordenação |
|---|---|
| Afirmar que o Python segue apenas demonstrativo | Corrigir com CP 10–13; distinguir painel demonstrativo e integração USB real |
| Chamar a leitura de força em kgf calibrado | Identificar coeficiente provisório e ausência de verificação metrológica |
| Apresentar CAL 01B EXP2 como firmware instalado | Referência exclusiva R1; EXP2 é ramo experimental compilado sem upload |
| Confundir 295 no streaming com perda de dois registros | Usar evidência de 297 slots recuperados, declarar causa do streaming não investigada |
| Atribuir à USB 06 novos testes físicos | Classificar 91/91 como testes de software, preservar evidências físicas das etapas anteriores |
| Ilustrações e gráficos sem lastro | Exigir foto/captura/esquema e identificar versão, momento e escala; não gerar evidência fictícia |
| Apagar conteúdo correto ou descaracterizar texto do autor | Alterações localizadas, comparação com baseline, arquivos completos por etapa |
| Atraso devido à expansão de escopo | Somente cinco etapas, sem criar capítulos novos sem aprovação |
| Requisitos acadêmicos desconhecidos | Conferir padrão oficial/orientador em DOC 05, sem afirmar norma com base no TG2 de 2024 |
| Correções do orientador chegarem depois | Registrar nova versão e executar revisão dirigida; não descartar trabalho validado |

## 10. Critérios da versão final a ser enviada ao orientador

Uma versão consolidada estará pronta para **avaliação acadêmica** quando:
- a situação de hardware/software for coerente em Resumo, Objetivos, Métodos, Desenvolvimento, Resultados, Cronograma e Conclusão;
- todos os números apresentarem origem e classe de validação;
- os resultados reais e demonstrativos estiverem separados;
- os recursos fora do escopo não forem descritos como entregas realizadas;
- as figuras pertinentes forem verificáveis e estiverem devidamente identificadas;
- as seções, sumário, quadros, equações, citações e referências forem conferidos;
- todos os chats especializados tiverem relatórios e pareceres aprovados pela coordenação.

**Aprovação documental não significa** homologação da bancada, calibração, segurança de ignição, prontidão para motores ou aceite final do orientador.

## 11. Registro de decisões desta consolidação

- **D-TG2-01:** usar `TG2_Revisado_Orientador_2026-11-16.docx` como base; nenhuma reescrita integral.
- **D-TG2-02:** congelar desenvolvimento enquanto a documentação for prioridade.
- **D-TG2-03:** firmware oficial = V0.17.1 R1; integração USB 06 = candidata aprovada em software com ressalvas; CAL 01/01B EXP2 experimentais.
- **D-TG2-04:** registrar separadamente IMPLEMENTADO, VALIDADO EM SOFTWARE e VALIDADO FISICAMENTE.
- **D-TG2-05:** células, montagens e ensaios finais fora da conclusão física do protótipo.
- **D-TG2-06:** usar TG2 de 2024 apenas como comparação de clareza e ilustrações, nunca copiar dados/texto.
- **D-TG2-07:** cinco etapas DOC 01–05 com aprovação intercalada e um chat executor por etapa.
- **D-TG2-08:** coordenação cria nomes, prompts, listas de anexos, critérios e pareceres; **não edita capítulos**.
- **D-TG2-09:** iniciar pelo Capítulo 4, por ser a base técnica da narrativa posterior.
- **D-TG2-10:** título depende de decisão do orientador; não mudar unilateralmente.
- **D-TG2-11:** não produzir imagens fictícias ou resultados metrológicos não existentes.
- **D-TG2-12:** preservar dados originais; exportação/consulta nunca devem implicar exclusão automática.

## 12. Próxima ação autorizada

**Abrir o chat `TG2 — DOC 01 | Desenvolvimento e Arquitetura`**, encaminhar o prompt da Seção 8.3 e os anexos da Seção 8.2. Após sua entrega, retornar **a este chat de coordenação** com DOCX e relatório para análise e emissão de parecer.

**Nenhuma outra etapa DOC 02–05 está autorizada automaticamente.** O próximo checkpoint será emitido somente após nova decisão expressa, registrando aprovações e alterações em relação a este documento.

---

**Estado final deste checkpoint:** auditoria preliminar e comparação acadêmica consolidadas; planejamento e primeira delegação definidos; **DOCX original não editado**; **nenhum novo teste, compilação, gravação ou medição executado por esta coordenação**.
