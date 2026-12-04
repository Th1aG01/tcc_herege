# USB 06 — Relatório de auditoria técnica final e consolidação

**TCC:** Bancada de medição de empuxo — BRAVO/UNIVAP  
**Data:** 17/11/2026  
**Linha-base:** Checkpoint 12 — USB 05 v0.1.2 aprovada com ressalvas  
**Entregável:** Interface Python Etapa 06 / **USB 06 v0.1.0**, proposta para avaliação da Coordenação/Checkpoint 13  
**Firmware congelado:** ESP32 V0.17.1 R1, LittleFS interno, USB/Serial JSON v2, arquivo de ensaio formato 3.

## 1. Parecer executivo

**AUDITORIA DE SOFTWARE CONCLUÍDA COM CORREÇÕES LOCALIZADAS. APTA A ENCAMINHAMENTO PARA A COORDENAÇÃO, COM RESSALVAS.** Os 85 testes herdados passaram sem regressão. Identificou-se e reproduziu-se **um defeito de prioridade 1**, com potencial de associar a exportação de um ensaio recuperado à seleção de outro ensaio, quando o operador mudava de seleção durante a recuperação assíncrona. O defeito foi corrigido em `memoria_usb.py` e coberto por testes novos. Corrigiram-se ainda dois rótulos de ações apenas demonstrativas, sem habilitar funções adicionais.

Após as alterações: **67 testes de lógica + 24 de GUI = 91/91 aprovados em software**; sintaxe, ZIP e manifesto verificados. Os 297 registros contidos no XLSX histórico foram conferidos após reexportação para CSV/JSON/XLSX. **Não foram efetuadas medições nem testes físicos novos.** A calibração metrológica permanece pendente, e a célula de 20 kg sob suspeita de defeito não foi utilizada.

## 2. Bases e rastreabilidade

| Objeto | Versão / referência | SHA-256 do pacote recebido |
| --- | --- | --- |
| Interface original | `Interface_Bancada_Etapa06_USB05_v012(2).zip` | `7e4f397d18c5f2f1ef4f25471fd1b5ab97a5a8340a8892e1cc5af32fb18fe758` |
| Firmware somente consultado | `Bancada_Empuxo_V0_17_R1_Correcao_Fechamento_LittleFS(5).zip` | `0c077d4e5c61982fb58cc73fb96214bb412a03a6369b5f125acaa7f404a4b3af` |
| Referência documental | Checkpoint 12 / relatório consolidado USB 05 v0.1.2 | Comparação efetuada com os arquivos anexados |
| Dados históricos no ZIP | `ensaio_778D1746CF2931CC-1_USB05_v011_CORRIGIDO.xlsx` | `34746688ccc1ded9e5f81a20da6a442fdb0bdb3a7f4454d4d8a6ebf4bea3240d` |

**Limite da evidência histórica atual:** o CSV bruto original do Checkpoint 12 **não foi anexado nesta conversa**. O novo teste USB 06 parte do XLSX histórico já exportado, que está no ZIP; não é verificação independente dos bytes binários originais do LittleFS nem nova recuperação via ESP32. O Checkpoint 12 registra a comparação anterior com o CSV bruto, sem reexecução dela nesta auditoria.

## 3. Inventário e classificação funcional

Legenda: **I — Implementada/integrada e validada em software**; **F — Implementada/integrada, mas sem nova validação física USB 06**; **D — Demonstrativa**; **E — Fora do escopo**. As categorias I e F podem coexistir. A expressão “integrada” significa interface e contrato de firmware implementados, **não** homologação elétrica/metrológica.

| Área auditada | Classificação | Evidência e conclusão |
| --- | --- | --- |
| USB/Serial JSON v2, 115200 8N1, identificação, sessão, IDs e logs | I + F | Worker em `comunicacao_usb.py` com enquadramento, validação JSON, timeout, retransmissão de mesmo ID, isolamento de sessão e reconexão; testes USB 01/02/03. Porta COM real não reexaminada na USB 06. |
| Calibração, perfis locais, tara e bloqueio de início | I + F | `perfis_calibracao.py`, `calibracao.py`, `permitir_inicio`; STATUS do ESP32 é a referência operacional. Não existe calibração metrológica comprovada. |
| INICIAR, AQUISICAO_INICIADA, FINALIZAR, ENSAIO_ENCERRADO e reconciliação por STATUS | I + F | `aquisicao_usb.py`, `comunicacao_usb.py`, `main.py`; testes com porta simulada e eventos/confirmações. Ensaio novo proibido nesta etapa. |
| Amostras ao vivo, cronômetro e gráfico | I + F | Deduplicação por ensaio e índice; tempo recebido em ms; gráfico não é cópia integral garantida do LittleFS. Sem leitura física nova. |
| Autonomia da gravação no ESP32 | I + F | Fluxo do firmware congelado inspecionado: criação, aquisição e escrita LittleFS são locais; publicação USB ocorre à parte. Não se efetuou corte físico de USB/alimentação nesta etapa. |
| ESPACO, LISTAR_ENSAIOS, CONSULTAR_ENSAIO, LER_AMOSTRAS | I + F | Paginação por revisão/ID, verificação de bloco e identidade, leitura não destrutiva, proteção de consulta na aquisição. Recuperação real USB 05 v0.1.2 no Windows ainda pendente. |
| Condições `concluido`, `incompleto`, `legado`, CRC inválido | I + F | Arquivos não suportados preservados; somente blocos válidos são interpretados como valores; inválidos geram diagnóstico sem valor inventado. Sem dump binário CRC independente. |
| CSV e JSON locais | I + F | Exportação somente após recuperação completa, sem comandos de escrita na Flash; regressão de dados de 297 registros derivados do XLSX histórico. |
| XLSX e gráfico XY editável | I + F | Três abas, cache numérico, tempo/valor originais, aviso de leitura não calibrada. A estrutura foi conferida em `openpyxl`; aparência no Excel Windows pendente. |
| Memória LittleFS: catálogo, busca, rolagem, amostras, detalhes | I + F | Layout USB 05 preservado; tests de navegação/tema e seleção; correção USB 06 descarta resultados pertencentes a outra seleção. Navegação no Windows ainda pendente. |
| Responsividade de exportação XLSX | I + F | Worker dedicado sem Tk/Serial; fila + `after`; regressão em Xvfb. CSV/JSON continuam síncronos conforme baseline, sem regressão demonstrada. |
| Memória fictícia e gráficos de exemplo | D | Subaba explicitamente intitulada **Exemplos (demonstração)**; alterações apenas locais à demonstração, não no ESP32. |
| Salvar teste (painel inicial) e Transmitir por LoRa (painel inicial) | D | Ações de prévia, agora rotuladas **(demonstração)**; não acionam gravação real/LoRa. Exportações reais permanecem na subaba LittleFS. |
| Botão iniciar motor e ignição | E | O botão permanece **desabilitado** e não existe comando de ignição enviado pela interface. Circuito deve permanecer fisicamente desabilitado. |
| Flash SPI externa, receptor LoRa, PCBs e ensaios com motor | E | Não implementados, alterados nem declarados validados nesta USB 06. |

## 4. Achados e correções

### P1 — Associação de recuperação à seleção errada (CORRIGIDO EM SOFTWARE)

**Reprodução antes da correção:** seleção visual alterada para `B-DIFERENTE` durante uma transferência iniciada para `SINTETICO-USB05`; o evento `recuperacao_concluida` ainda atribuía `SINTETICO-USB05` à aba e habilitava **Salvar Excel**, enquanto B estava selecionado. Reproduzido programaticamente em Tk/Xvfb. Não houve gravação nem amostra física.

**Causa:** `AbaMemoriaUSB.receber_evento()` recebia `catalogo_detalhes` e `recuperacao_concluida` sem comparar o identificador retornado ao selecionado atual. Os botões eram bloqueados durante o trabalho, mas a seleção da tabela permanecia interativa.

**Correção:** guarda de identidade para metadados, mensagens de progresso e recuperação concluída. Se a seleção mudou, descarta a cópia de conclusão antiga, mantém CSV/JSON/XLSX desabilitados e orienta repetir a recuperação do ensaio desejado. Se a identidade corresponde, mantém o fluxo anterior. Testes cobrem troca de seleção, filtro durante recuperação e caso válido sem troca.

### P2 — Ações de prévia sem rótulo explícito (CORRIGIDO EM SOFTWARE)

**Antes:** `Salvar teste` e `Transmitir por LoRa` no painel inicial pareciam ações reais, apesar de apenas abrirem mensagem de prévia. **Depois:** `Salvar teste (demonstração)` e `Transmitir por LoRa (demonstração)`. Comandos reais de ensaio (`INICIAR`/`FINALIZAR`), exportações LittleFS reais e botão de motor permanecem com a semântica anterior. A legibilidade dos rótulos foi verificada sob Tk em larguras 960, 800 e 640 px; não se redesenhou o layout.

### Limitações sem correção nesta versão

Não há evidência de novo defeito crítico fora dos achados acima nos caminhos verificados, **mas isso não elimina riscos não cobertos** por hardware, COM física, Windows, Excel ou falta de alimentação. Não se realizou refatoração ampla, alteração de protocolo ou habilitação de ignição.

## 5. Alterações de arquivos

| Arquivo | Alteração | Justificativa |
| --- | --- | --- |
| `memoria_usb.py` | Verificação de ID para detalhes/progresso/recuperação, aviso e descarte de conclusão obsoleta | P1: evitar metadados/exportação associados ao arquivo errado |
| `main.py` | Título de versão e rótulos de duas ações demonstrativas | P2: explicitar limites operacionais |
| `test_gui_usb06.py` | **Novo**, 5 testes de GUI | Rastrear correção da seleção, filtro e segurança dos controles |
| `test_usb06.py` | **Novo**, 1 teste de exportação histórica derivada do XLSX | Comparar 297 linhas no ciclo CSV/JSON/XLSX, sem inventar medições |
| `VERSAO.txt`, `LEIA_ME.md` | Identidade USB 06, changelog e instruções de execução/aceite | Continuidade e rastreabilidade |
| `USB06_DIFF_CODIGO.patch` | **Novo**, diff dos dois arquivos de código alterados | Auditoria das mudanças localizadas |
| `USB06_RELATORIO_AUDITORIA_FINAL_2026-11-17.md` | **Novo**, relatório técnico presente | Entrega à coordenação |
| `USB06_TESTES_EXECUTADOS.txt` | **Novo**, log de reexecução dos testes | Evidência reproduzível |
| `SHA256_ARQUIVOS_USB06.txt` | **Novo**, hashes da versão consolidada | Integridade do pacote |

**Nenhum arquivo do firmware foi modificado.** Nenhum módulo de aquisição, protocolo, recuperação, exportação ou perfil foi reescrito. O programa permanece dependente de `pyserial` e `openpyxl`, conforme `requirements-usb05.txt`; **não foi adicionada dependência**.

## 6. Testes executados nesta auditoria

**Ambiente:** Python 3.13.5 / Linux, Tkinter com Xvfb, `openpyxl` 3.1.5, sem placa ESP32 e sem Microsoft Excel. `pyserial` indisponível neste contêiner; os testes USB utilizam fábricas de porta serial simuladas. Uma tentativa de instalação não foi concluída por indisponibilidade do repositório de pacotes, não por falha do código.

| Verificação | Resultado |
| --- | --- |
| Regressão original USB 01–05, incluindo gráfico | **66/66** aprovados |
| GUI original USB 02–05 v0.1.2 | **19/19** aprovados |
| Novo teste derivado do XLSX histórico (297 registros) | **1/1** aprovado |
| Novos testes GUI USB 06 (associação, filtro e rótulos) | **5/5** aprovados |
| **Total final** | **91/91 aprovados** |
| `python -m compileall -q .` | Sem erros |
| ZIP e SHA-256 de entrada | Íntegros e hashes confirmados |
| Manifesto final/ZIP de saída | Conferidos na etapa de empacotamento; SHA-256 do ZIP informado junto à entrega |

**Dados históricos:** `778D1746CF2931CC-1`, 297 slots, índices de 1–297 e tempo de 0 a 27.964 ms no XLSX de referência. A reexportação local dessa fonte gerou CSV/JSON/XLSX com 297 registros e igualdade nos campos índice, validade, tempo e leitura. Gráfico XY nativo preservou cache de 297 pares e eixos X inferior/Y esquerdo; **não houve abertura no Microsoft Excel Windows**. O XLSX recebido já resulta de exportação anterior e não prova equivalência ao binário original do ESP32.

**Comandos reproduzíveis (Linux):**

```bash
python -m unittest -q test_usb01.py test_usb02.py test_usb03.py test_usb04.py test_usb05.py test_usb05_grafico.py test_usb06.py
xvfb-run -a python -m unittest -q test_gui_usb02.py test_gui_usb03.py test_gui_usb04.py test_gui_usb05.py test_gui_usb05_layout.py test_gui_usb06.py
python -m compileall -q .
```

## 7. Aceite operacional rápido no Windows — PENDENTE

1. Extrair a **USB 06 v0.1.0** em pasta separada; instalar `requirements-usb05.txt`, executar `INICIAR.bat` ou `py -3 main.py`, conferir o título da versão e confirmar ausência de exceções no log.
2. Com motor/ignição **fisicamente desligados** e sem novo ensaio, conectar ESP32 pela COM, aguardar identificação/STATUS e abrir **Memória de testes → ESP32 · LittleFS real**.
3. Atualizar o catálogo real, verificar **Catálogo / Amostras / Detalhes e espaço**, busca, seleção, rolagem, consulta de espaço e retorno às páginas na resolução habitual do notebook.
4. Recuperar `778D1746CF2931CC-1` (se presente), confirmar **297 slots**, e exportar CSV, JSON e **um novo XLSX gerado pela USB 06**. Não excluir, sobrescrever ou formatar o LittleFS.
5. Abrir o XLSX no **Microsoft Excel Windows**, conferir gráfico XY editável, eixos, 297 pontos e avisos de **LEITURA NÃO CALIBRADA**. Guardar captura e arquivo; comunicar qualquer anomalia à coordenação.

**Sem teste de carga, motor, ignição nem nova calibração** neste aceite. O sensor de 20 kg sob suspeita de defeito deve permanecer fora de uso para medições.

## 8. Parecer para o Checkpoint 13

**Recomendação:** aceitar a USB 06 v0.1.0 como **consolidação validada em software, com ressalvas**, preservando o firmware e a linha-base USB 05. Propor congelamento **do código** após aceite Windows do roteiro mínimo, sem confundir esse marco com liberação de ensaio físico. Se o aceite Windows revelar divergência, registrar e tratar especificamente antes do congelamento definitivo.

**Pendências técnicas não bloqueantes para auditoria de software:** validação USB real com a v0.1.2/v0.1.0 no Windows; renderização gráfica final no Microsoft Excel; ensaio físico de desconexão/reset/queda de alimentação; inspeção binária CRC independente; validação de precisão, linearidade e incerteza com sensor/cargas válidos. Não declarar bancada homologada, calibrada ou apta a ignição.

**Fim do escopo USB 06:** nenhuma etapa seguinte foi iniciada automaticamente.
