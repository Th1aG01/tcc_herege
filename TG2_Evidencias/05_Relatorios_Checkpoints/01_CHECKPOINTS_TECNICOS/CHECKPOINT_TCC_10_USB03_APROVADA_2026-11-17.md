# CHECKPOINT 10 — TCC Bancada de Empuxo — USB 03 v0.1.1

**Data de consolidação:** 17/11/2026  
**Decisão:** APROVADA COM RESSALVAS para continuidade da integração USB, sem homologação do sistema completo.  
**Responsabilidade:** coordenação, com revisão de artefatos e reexecução local de testes automatizados.

## 1. Linha de base ativa

- Firmware embarcado: **ESP32 V0.17.1 R1**, inalterado; armazenamento LittleFS interno; USB JSON protocolo v2; registros formato 3.
- Interface Python: **Etapa 06 + USB 03 v0.1.1**, novo ponto de partida. Não partir novamente da USB 02 nem usar a USB 03 v0.1 como versão ativa.
- ZIP interface recebido: `Interface_Bancada_Etapa06_USB03_v011(1).zip`.
  - SHA-256 verificado neste checkpoint: `65e72596210b7c1a925a84d8cfe85a30e6bc1b3e7207c253dd23be84eae76034`.
- Pacote de evidências recebido: `PACOTE_RELATORIO_USB03_V011_2026-11-17(1).zip`.
  - SHA-256 verificado: `f7e44fd8ee8df0eb6e8680190ade48af586e69c0d35d934cc9e23f57aa30387f`.
- Relatório lido: `RELATORIO_TECNICO_USB03_V011.md` e arquivo DOCX correspondente; captura `evidencias/usb03_ensaio_28s.png`.
- Checkpoint 09 (USB 02) permanece histórico; decisões e funcionalidades não revogadas são preservadas.

## 2. Entregas da USB 03

- `INICIAR` e `FINALIZAR` na comunicação real com ESP32, correlação de IDs e sessões e distinção entre pedido aceito, aquisição iniciada e fechamento confirmado.
- Recepção de amostras espontâneas com índice, identificador, tempo relativo e valor; deduplicação de amostras USB; exibição de gráfico real e cronômetro derivado do tempo do ESP32.
- Estados de falha, perda de COM e sessão incerta sem inferir interrupção da gravação autônoma.
- **USB 03 v0.1.1:** reforço de bloqueio do botão Iniciar quando faltam STATUS, calibração/tara operacional, sensor, LittleFS ou outras pré-condições. Rechecagem também na callback.
- Proteção dos dados: nenhuma exclusão, formatação ou migração executada pela interface. Histórico real/recuperação/exportação ainda pendentes.

## 3. Verificação independente executada na coordenação

Ambiente de análise local: Python 3.13.5, Linux e Xvfb, com portas seriais simuladas.

| Verificação | Resultado |
|---|---|
| `python -m unittest -q test_usb01.py test_usb02.py test_usb03.py` | **41/41 aprovados** |
| `xvfb-run -a python -m unittest -q test_gui_usb02.py test_gui_usb03.py` | **9/9 aprovados** |
| `python -m compileall -q .` | **Sem erros** |
| `sha256sum -c SHA256_ARQUIVOS_USB03_1.txt` | **40/40 arquivos OK** |
| Integridade de ambos os ZIPs | **ZIPs legíveis, sem erros de CRC de arquivo compactado** |

**Limite:** testes Python automatizados usam mocks e não reproduzem ensaios na placa, porta COM real nem medição metrológica.

## 4. Evidências físicas comunicadas no relatório

- **USB 03 v0.1:** imagem do ensaio benigno de aproximadamente **28,0 s**, curva em tempo real e resumo exibido como concluído; **297 amostras gravadas** segundo o ESP32 e **295 recebidas via USB** pela GUI. Diferença de 2 no fluxo ao vivo, sem prova de perda ou corrupção no LittleFS.
- Não foi disponibilizado um dump integral e independentemente verificado das 297 amostras, nem o JSON bruto de fechamento. A captura mostra o estado exibido pela interface, não todas as trocas seriais.
- **USB 03 v0.1.1:** funcionamento da trava operacional relatado pelo operador; transições físicas individualmente documentadas ainda pendentes.
- A indicação de força não é metrologicamente calibrada: foi usado coeficiente de teste provisório. Não apresentar o gráfico como curva válida de empuxo em kgf.

## 5. Classificação e decisão

| Parte | Estado aprovado |
|---|---|
| USB 03 (aquisição/gráfico) | Implementada; validada em software; funcionamento físico básico observado na v0.1 |
| Trava USB 03.1 | Implementada; validada em software; funcionamento físico relatado, sem logs completos das transições |
| Firmware V0.17.1 R1 | Permanece congelado, validado nos limites dos checkpoints anteriores |
| Recuperação completa/histórico real/exportação | Ainda não integrado na GUI |
| Calibração metrológica, robustez prolongada, LoRa com receptor, ignição | Pendentes ou fora do escopo atual |

**Decisão:** conservar como baseline a interface USB 03 **v0.1.1**, com ressalvas. Não alterar firmware ou protocolo sem erro comprovado. Registrar ZIPs, relatórios e evidências no Git.

## 6. Próximas prioridades

1. **Validação física pontual da trava USB 03 v0.1.1**, sem motor e com ignição fisicamente desconectada: antes de calibrar, depois de configurar (tara pendente), durante a tara, após tara pronta e após reconexão. Guardar capturas/STATUS sem apagar dados.
2. **USB 04 — Catálogo e recuperação de ensaios**: usar `LISTAR_ENSAIOS`, `CONSULTAR_ENSAIO`, `LER_AMOSTRAS`, `ESPACO`, respeitando o contrato real do firmware; paginação, CRC reportado, índices, lacunas, arquivos legados/incompletos, thread não bloqueante e preservação original.
3. Recuperar pelo menos o ensaio com **297 amostras** e comparar o conjunto recuperado com as 295 amostras do fluxo ao vivo, se ainda disponíveis; documentar lacunas sem presumir corrupção.
4. Exportação simples e não destrutiva (CSV/JSON) somente após recuperação validada; Excel/relatórios avançados em etapa subsequente, se necessário.
5. Manter o botão visual de **Iniciar motor** claramente desabilitado/identificado como não operacional no protótipo sem ignição; não incluir controle energético nessa integração.

## 7. Regras de continuidade

- Chat de **coordenação**: aprovar checkpoints e prioridades. Chat normal de **integração**: implementar USB 04 sobre a v0.1.1. Work apenas se a modificação extensa justificar.
- Não confundir prontidão operacional do ESP32 com calibração metrológica.
- Não formatar, sobrescrever ou excluir automaticamente registros; não executar Erase All Flash; preservar protocolos JSON/formatos 2 e 3.
- Motor e ignição fisicamente desabilitados em todos os testes de software e aquisição benigna.
