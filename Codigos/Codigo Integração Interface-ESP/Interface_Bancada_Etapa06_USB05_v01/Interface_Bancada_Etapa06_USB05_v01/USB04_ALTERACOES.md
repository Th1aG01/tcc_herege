# USB 04 v0.1 — Catálogo e recuperação de ensaios LittleFS (17/11/2026)

## Linha de base

- Interface: Etapa 06 + USB 03 v0.1.1; ZIP recebido `Interface_Bancada_Etapa06_USB03_v011(2).zip`; SHA-256 **65e72596210b7c1a925a84d8cfe85a30e6bc1b3e7207c253dd23be84eae76034** (verificado nesta implementação).
- Firmware: V0.17.1 R1, JSON v2 e LittleFS formato 3; ZIP SHA-256 **0c077d4e5c61982fb58cc73fb96214bb412a03a6369b5f125acaa7f404a4b3af**; nenhum byte alterado.
- Contratos lidos: `PROTOCOLO_USB.md`, `FORMATO_E_RECUPERACAO.md`, `ComandosArmazenamento.h`, `Bancada_Empuxo_V0_17.ino` do firmware fornecido.

## Alterações localizadas

- **`comunicacao_usb.py`**: novo fluxo sequencial de somente leitura no worker existente: `ESPACO`, `LISTAR_ENSAIOS` (`aceito` → evento `LISTA_ENSAIOS` paginado), `CONSULTAR_ENSAIO` e `LER_AMOSTRAS`. Valida sessão/IDs; reenvia mesmo envelope/ID em timeout; reinicia a listagem no máximo uma vez após revisão alterada; protege contra operação concorrente, aquisição ativa ou estado incerto e encerra sem declarar sucesso diante de falhas. Eventos para Tkinter publicados na fila existente.
- **`catalogo_usb.py` (novo)**: valida resumos, paginação/revisão, metadados, identidade dos blocos (`bloco_id`), sequência `indice`, `quantidade`, `proximo`, `fim`, `total_disponivel`, `valida`, `erros`; retém registros inválidos sem inventar `tempo_ms`/`empuxo_kgf`. Exporta JSON com metadados integrais e CSV com metadados por linha. Preserva índices originais. Nenhum CRC independente é calculado; a integridade da amostra é informada pelo ESP32.
- **`memoria_usb.py` (novo)**: painel de catálogo real não destrutivo, com espaço, lista, detalhes, progresso, tabela de registros e botões explícitos para salvar JSON/CSV; selecionados e catálogos são invalidados após reconexão. A exportação exige recuperação concluída; prévia da tabela limitada a 600 slots para responsividade, mas arquivos exportados incluem todos.
- **`main.py`**: versão USB 04, subabas **ESP32 · LittleFS real** e **Exemplos (demonstração)**; integra notificações ao novo painel; sincroniza bloqueios de leitura por STATUS e estado local; botão **Iniciar motor (indisponível)** desabilitado, sem ação elétrica/serial.
- **`test_usb04.py` e `test_gui_usb04.py` (novos)**: testes de 0, 1, 4, 5, 8, 9 e 297 slots, blocos malformados, CRC inválido, lista paginada, revisão alterada, legado/incompleto, timeout e reenvio idempotente, desconexão, reconexão e GUI.
- **Documentação**: `USB04_VALIDACAO.md`, este arquivo, `USB04_TESTES_EXECUTADOS.txt`, `USB04_DIFF_CODIGO.patch`, manifesto SHA-256 e `requirements-usb04.txt`.

## Funcionalidades preservadas

- USB 01: IDENTIFICAR, STATUS, worker USB, filas, reidentificação e erros.
- USB 02: calibração, tara, perfis JSON estritos.
- USB 03: INICIAR/FINALIZAR, aquisição, cronômetro, gráfico, persistência autônoma e trava v0.1.1.
- `memoria.py` / `dados_memoria.py` demonstrativos, demais abas e layout não foram reescritos.
- **Nunca** envia `EXCLUIR_ENSAIOS`, `EXCLUIR_TODOS`, nem formato/erase; motor e ignição fora do escopo.

## Estado

**IMPLEMENTADO / VALIDADO EM SOFTWARE**, não validado fisicamente nesta rodada. O primeiro teste real da USB 04 deve ser somente leitura. Não houve modificação em dados ou partições no ESP32. O ensaio anterior de 28 s com 297/295 amostras é apenas evidência anterior da USB 03, ainda sem recuperação real nesta entrega.
