# CHECKPOINT 07 — Firmware liberado para integração USB com Python

**Projeto:** TCC — Bancada de Empuxo BRAVO / UNIVAP  
**Data:** 16/11/2026  
**Decisão:** **APROVADO PARA INICIAR A INTEGRAÇÃO USB, COM RESSALVAS**. Não equivale à homologação da bancada ou à validação metrológica.

## 1. Referências e linha-base

- **Firmware ativo:** `V0.17.1 R1`, baseado na `V0.17`, armazenando ensaios no **LittleFS interno do ESP32**.
- **Pacote de referência identificado no relatório:** `Bancada_Empuxo_V0_17_R1_Correcao_Fechamento_LittleFS(2).zip`, SHA-256 `0c077d4e5c61982fb58cc73fb96214bb412a03a6369b5f125acaa7f404a4b3af`.
- **Relatórios de evidência:** `RELATORIO_VALIDACAO_FIRMWARE_V017_V0171_R1_2026-11-16.docx` e `RELATORIO_COMPLEMENTAR_VALIDACAO_V0171_R1_2026-11-16` (DOCX/PDF, rev. 1.0).
- **Interface de referência:** Python **Etapa 06**, ainda demonstrativa e **sem integração** com ESP32. A auditoria anterior encontrou 24 verificações da camada lógica aprovadas, mas detectou inconsistência no parser local de perfis JSON com chaves duplicadas. Não descrever a GUI como integralmente validada.
- **Flash SPI externa:** ramo V0.18 arquivado, fora do escopo imediato. O motivo da suspensão foi diagnóstico inconclusivo; não há confirmação de defeito no componente.
- **Ignição:** fora do escopo de testes; manter fisicamente desabilitada.

## 2. Evidências físicas complementares relatadas

| Verificação | Evidência registrada | Limitação |
|---|---|---|
| Três encerramentos consecutivos | REPETIBILIDADE_01: 117 amostras / 10.953 ms / 7.936 B; REPETIBILIDADE_02: 21 / 1.925 ms / 1.792 B; REPETIBILIDADE_03: 75 / 6.918 ms / 5.248 B | Repetibilidade **funcional** do fechamento, não metrológica |
| Total de aquisição | **213 amostras** distribuídas em três arquivos, com três fechamentos normais | Não representa validação de taxa garantida ou de ensaios prolongados |
| Recuperação integral | **117/117** amostras de um ensaio recuperadas em **30 consultas** via script Python independente; índices 1–117 sem lacunas; 0 erros de integridade informados pelo ESP32; CSV e JSON com 117 linhas coincidentes | CRC verificado/referido pelo firmware, não calculado independentemente a partir de dump binário |
| Persistência após reset | Três arquivos mantidos, com metadados, contagens e fechamento confirmado | A recuperação integral foi **antes** do reset; após reset, não houve comparação byte a byte integral |
| Tratamento de erros | COMANDO_DESCONHECIDO, PARAMETRO_INVALIDO, ID_CONFLITO, ENSAIO_INATIVO e SESSAO_INVALIDA; STATUS subsequente operacional | Apenas cenários selecionados; não é teste exaustivo de falhas |
| Alteração de código nesta rodada | **Nenhuma** | Preservar o firmware validado |

**Ressalva metrológica essencial:** a aquisição usou coeficiente provisório **1** com tara de dez leituras. Valores do campo `empuxo_kgf` **não são medidas físicas calibradas em kgf** nessa configuração.

## 3. Contrato essencial para a integração USB

- USB/serial **115200 baud, 8N1**, **JSON v2** em linhas terminadas por LF; linha de recepção de até **512 bytes**, timeout de linha incompleta de **1.000 ms**.
- Conectar/reconectar: `IDENTIFICAR` com ID 0, sem sessão, seguido por `STATUS`. Abrir a COM pode reiniciar o ESP32. Observar mudanças de sessão e `maior_id`.
- Cada novo comando na sessão usa ID positivo, crescente e maior que `maior_id`. Repetir mesmo ID apenas com payload idêntico para retransmissão segura; tratar conflitos/expiração.
- Tratar separadamente mensagens `resposta`, `evento`, `erro`, `amostra`. Aceitação de `INICIAR` **não** equivale ao início; aguardar `AQUISICAO_INICIADA`. Conferir `ENSAIO_ENCERRADO` e `fechamento_confirmado` ao finalizar.
- `LER_AMOSTRAS`: no máximo **quatro amostras por bloco**; verificar `indice`, `bloco_id`, `valida`, `erros`, `proximo` e `fim`. Evitar duplicações e preservar incompletos/legados.
- Não apagar, formatar ou substituir dados automaticamente após recuperação/exportação. Respeitar catálogo paginado e revisão de catálogo.
- Comunicação serial deve ocorrer em worker separado da thread principal do Tkinter. UI não deve indicar que está adquirindo até confirmação do ESP.
- Calibração e tara não são consideradas persistentes após reboot. Ao conectar, consultar estado real; configurar coeficiente validado e executar tara apropriada antes da aquisição física. Testes de software com coeficiente provisório **não** são calibração.

## 4. Pendências não bloqueantes para iniciar a integração

1. Calibração metrológica e repetibilidade com cargas de referência adequadas à célula de testes de 20 kg.
2. Ensaios de desconexão, reconexão, reboot por DTR/RTS, USB congestionada e corte abrupto de energia (em condições benignas, sem ignição).
3. Validação integral pós-reset, durações maiores, taxa temporal efetiva sob carga e falhas de espaço.
4. Receptor LoRa e protocolo BT/1 em hardware real.
5. Registro da configuração exata de core ESP32/FQBN, partições e bibliotecas instaladas.
6. Correção localizada da leitura de chaves JSON duplicadas no cadastro de perfis da GUI, antes de aplicar calibração real.

## 5. Decisão de coordenação e sequência recomendada

**Congelar o firmware V0.17.1 R1** como referência até que um defeito concreto exija mudança; arquivar fonte/ZIP/hash no Git. Não misturar nesta etapa a migração da Flash externa nem a implementação de ignição.

**Integração por marcos verificáveis:**

1. **USB 01 — Identificação e estado:** criar camada serial separada, detectar COM/sessão, `IDENTIFICAR` e `STATUS`, mostrar erro e reconexão sem travar GUI; validar em mock e na placa.
2. **USB 02 — Calibração e tara:** mapear perfil, validar coeficiente, aguardar `TARA_CONCLUIDA`; controlar intertravamentos operacionais via estado reportado.
3. **USB 03 — Aquisição:** `INICIAR`, `AQUISICAO_INICIADA`, amostras reais com índices/tempos do ESP, gráfico, `FINALIZAR`, `ENSAIO_ENCERRADO` e fechamento.
4. **USB 04 — Histórico e recuperação:** catálogo, paginação, consultas, blocos de até quatro, verificação de completude, salvar no PC, reabrir, exportar; não excluir originais.
5. **USB 05 — Erros e robustez:** perder/reconectar COM, lidar com eventos atrasados, resets, IDs e sessões; repetir ensaio ponta a ponta e registrar limitações.

**Organização de chats:** manter coordenação em chat separado. Criar chat normal `Integração ESP32 ↔ Python — USB Etapa 01`, anexando ZIP exato V0.17.1 R1, ZIP Python Etapa 06, relatórios, este checkpoint e contratos de protocolo. Analisar antes de modificar; mudanças pequenas e testes específicos. Work reservado para alterações extensas caso necessário.

## 6. Estado acadêmico

**Validado fisicamente nos cenários relatados:** identificação USB, alguns casos de erro, três fechamentos sucessivos, recuperação integral de um ensaio antes do reset e persistência de metadados de três ensaios após reset.  
**Implementado, ainda não integrado:** aplicação visual Python Etapa 06.  
**Pendente:** conexão GUI↔ESP, calibração metrológica, testes robustos, receptor LoRa.  
**Fora do escopo atual:** Flash SPI externa, PCBs integradas, alimentação autônoma e ignição.

**Conclusão:** autorizado **iniciar o desenvolvimento da integração USB**; nenhuma afirmação de validação final do sistema completo.
