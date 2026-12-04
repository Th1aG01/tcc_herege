# CAL01 — Relatório técnico e decisão de arquitetura

**Data:** 17/11/2026. **Base:** Checkpoint 13, USB06 v0.1.0, ESP32 V0.17.1 R1 (congelado).  
**Estado da entrega:** parcela de simulação Python implementada e validada em software; calibração integrada real PENDENTE.

## A — Auditoria real

- ZIP USB06 recebido: SHA-256 `0fa8b8d87691d12bd005b7355459a4e88c94e7e698320e81b2f3483920951dcb`.
- ZIP firmware R1 recebido: SHA-256 `0c077d4e5c61982fb58cc73fb96214bb412a03a6369b5f125acaa7f404a4b3af`.
- No `Bancada_Empuxo_V0_17.ino`, `atualizarTara()` coleta `celula.read()` bruto, calcula média de 10 e aplica `celula.set_offset(taraReferencia)`. O loop usa `celula.get_value()` (já desconta offset) e divide por `payload.fatorCalibracao` para converter em kgf quando registra ensaio.
- `STATUS` e `CONSULTAR_CALIBRACAO` informam coeficiente, tara e condição do sensor, mas **não** retornam contagens brutas ou médias diagnósticas. `TARA` não retorna o valor do offset. `LER_AMOSTRAS` retorna dados de ensaios históricos já convertidos; não permite derivar coeficiente físico, e gerar ensaio fictício é proibido.
- `CONFIGURAR_CALIBRACAO` aceita coeficiente finito não zero em contagens/kgf; zera `taraPronta`. `TARA` usa aceitação e evento terminal `TARA_CONCLUIDA`/`TARA_FALHOU`; a GUI já reconcilia com `STATUS`. A tela de perfis usa `BancoPerfis` com JSON v1 e gravação atômica. Os comandos USB são serializados com sessões/IDs e proteção de pendência.
- Conclusão da etapa A: **não existe interface USB segura de aquisição diagnóstica bruta fora de ensaio na V0.17.1 R1**. Requer alteração de firmware para integração física; **não foi autorizada nem executada**.

## Proposta de extensão de firmware — NÃO IMPLEMENTADA, depende de autorização

Uma futura versão *separada*, mantendo R1 intacta, poderia adicionar comando `LER_HX711_BRUTO` **(nome apenas proposto; inexistente na versão oficial)** no JSON v2, com `id` e `sessao` existentes e parâmetros `quantidade` (5 a 32). Estado permitido: `OCIOSO`, fora de aquisição, tara, catálogo incompatível e operação de transferência concorrente. Resultado assíncrono: aceitação com ID de solicitação; evento terminal com `fase: concluido`, `codigo: LEITURA_BRUTA_CONCLUIDA`, `amostras` (contagens com sinal), `quantidade`, `duracao_ms`, `offset_atual` (apenas diagnóstico), `escala: contagens_brutas`, e `sensor_respondendo`. Erro/timeout terminal não pode devolver dados parciais como se fossem completos. Limitar tamanho JSON ao buffer TX real; se exceder, retornar blocos limitados com índices e operação correlacionada, mediante revisão do protocolo.

A extensão deverá reutilizar leitura cooperativa `celula.is_ready()`/`celula.read()`, sem bloqueio por espera de HX711, sem captura simultânea a `atualizarTara` ou ensaio; implementar timeout e controle de sessão/reset, evitar starvation de USB/LoRa e impedir gravação LittleFS. Testar linha longa, fila/saída saturada, desconexão, contagem insuficiente, busy, IDs duplicados, reset, HX711 offline, regressão nativa e compilação. **Antes de codificar**: confirmar os limites reais de fila/JSON e pactuar contrato e orçamento temporal; atualizar protocolo e versão. A confirmação `aceito` nunca deve ser tratada como resultado final.

## B — Lógica de calibração implementada

`calculo_cal01.py`: coleta de séries, média, desvio populacional, amplitude, checagem de contagens com sinal de 24 bits, números finitos, capacidade nominal, estabilidade com limites configuráveis, ponto único e ajuste multiponto por mínimos quadrados livres (intercepto não forçado), resíduos e RMSE. Nenhum ponto é eliminado silenciosamente. O zero é registrado como contagem bruta; `coeficiente = (média_carga − média_zero) / carga_kgf` no ponto único. Multiponto ajusta `contagens = intercepto + coeficiente × carga_kgf`. O sinal pode ser positivo ou negativo, conforme orientação real; o ajuste aceita sinal esperado para validação. Ponto de mesma carga é repetido/substituído explicitamente; novo zero invalida referências anteriores.

**Unidades:** kgf é unidade de força. Uma massa de referência de 1 kg gera aproximadamente 1 kgf sob gravidade padrão convencional `g0=9,80665 m/s²`; não assumir isso como medição local de gravidade. O assistente solicita a referência diretamente em kgf. **Limites de estabilidade (1000 de amplitude, 400 de desvio, mínimo 5 amostras) são parâmetros ilustrativos de software, não critérios metrológicos.** Saturação é verificada pelo intervalo de 24 bits; clipping dentro do limite ou deformação mecânica dependem de validação física e não são detectados automaticamente.

## C — Interface GUI implementada: modo SOMENTE SINTÉTICO

Na aba `Calibração`, botão `Calibração assistida (simulação)` abre diálogo guiado. Recebe nome, célula, capacidade, referência em kgf; coleta zero e referências usando `FonteSintetica`, permite repetir ponto, calcula prévia com resíduos e salva perfil JSON v1 **com marcador `CAL01_DADOS_SINTETICOS`**, sem carregá-lo nem aplicá-lo ao ESP32. Perfis com marcador não podem ser carregados para operação, editados pela tela nem enviados via botão USB02 existente. Nenhuma coleta, tara ou configuração USB é executada pelo diálogo. A janela é responsiva porque a geração sintética é instantânea; o fluxo real, assíncrono e reconciliado, **não** está implementado.

Abertura bloqueada durante teste ou comando USB pendente. Cancelamento descarta sessão não salva. Não sobrescreve perfil de mesmo nome; o fluxo de perfil local real existente foi preservado. O botão normal de aplicar calibração mantém seu fluxo para perfis não sintéticos existentes, com confirmação, validação de STATUS e tara separada. **A etapa de envio explícito do assistente com tara final é PENDENTE de aquisição real e firmware autorizado.**

## D — Validação e regressão

Consulte `CAL01_TESTES_EXECUTADOS.txt` para comandos e saída efetiva: 67 testes de lógica legados, 24 de GUI legados, 18 de lógica CAL01 e 5 de GUI CAL01; total **114/114**, além de `compileall`. As leituras são geradas sinteticamente, e nenhuma medição física foi realizada. Testes legados abrangem regressões USB, incluindo operações assíncronas e exportação. Os 23 novos testes cobrem cálculo, sinais, resíduos, estabilidade, saturação, cancelamento, repetição, armazenamento JSON, bloqueio de envio e interface. **Não foram executados compilação/regravação ESP32, ensaio de motor nem validação de hardware.**

## E — Classificação e pendências para Checkpoint 14

- **IMPLEMENTADO:** matemática autônoma, dados simulados declarados, diálogo guiado de simulação, perfil local marcado, bloqueio de envio operacional de dados sintéticos, testes.
- **VALIDADO EM SOFTWARE:** 114/114 testes automatizados; `compileall`; integridade do ZIP e manifesto (ver arquivos).
- **VALIDADO FISICAMENTE nesta etapa:** nada.
- **PENDENTE:** aprovação da extensão de firmware, coleta diagnóstica real não destrutiva, integração da fonte serial real no assistente, gerenciamento de falhas/sessões durante coleta, confirmação e aplicação real com nova tara terminal, conferência posterior com cargas, repetibilidade e avaliação metrológica.

**Roteiro físico FUTURO:** com ignição fisicamente desabilitada e sensor saudável, verificar elétrico/estabilidade sem carga, coletar zero bruto e múltiplas referências conhecidas dentro da faixa segura; inverter sinal esperado se orientação exigir; avaliar linearidade, histerese, repetibilidade, retorno ao zero e carga de conferência não usada no ajuste. Exigir autorização e teste da nova versão de firmware antes de associar a GUI à captura real. Não usar os dados sintéticos como calibração operacional.

**Recomendação à coordenação:** aceitar apenas a parcela Python da CAL01 como validada em software; NÃO declarar CAL01 integrada/concluída e NÃO substituir a versão oficial do firmware. Decidir separadamente a extensão diagnóstica proposta.
