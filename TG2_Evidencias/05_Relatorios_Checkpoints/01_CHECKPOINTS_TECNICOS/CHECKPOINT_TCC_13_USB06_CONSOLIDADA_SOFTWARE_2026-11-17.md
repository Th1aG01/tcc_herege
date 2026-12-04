# CHECKPOINT TCC 13 — USB 06 v0.1.0 CONSOLIDADA E APROVADA EM SOFTWARE

**Projeto:** Bancada de Medição de Empuxo — BRAVO / UNIVAP  
**Data:** 17/11/2026  
**Decisão da coordenação:** **APROVADA COM RESSALVAS EM SOFTWARE**. A USB 06 é a versão-candidata à linha-base consolidada. **Congelamento definitivo condicionado ao aceite operacional mínimo no Windows**, sem ensaio novo ou calibração física.

## 1. Versões e referências

- **Firmware de referência:** ESP32 V0.17.1 R1, LittleFS interno, protocolo USB/Serial JSON v2, formato de ensaio 3. **Permanece congelado e não foi incluído nas alterações USB 06.** Hash histórico documental de referência: `0c077d4e5c61982fb58cc73fb96214bb412a03a6369b5f125acaa7f404a4b3af` (não revalidado neste checkpoint por ausência do ZIP R1 entre os anexos desta entrega).
- **Interface de origem:** `Interface_Bancada_Etapa06_USB05_v012(1).zip`; SHA-256 conferido: `7e4f397d18c5f2f1ef4f25471fd1b5ab97a5a8340a8892e1cc5af32fb18fe758`.
- **Interface candidata:** `Interface_Bancada_Etapa06_USB06_v010(1).zip`; SHA-256 conferido: `0fa8b8d87691d12bd005b7355459a4e88c94e7e698320e81b2f3483920951dcb`.
- **Documentos analisados:** `USB06_RELATORIO_AUDITORIA_FINAL_2026-11-17(1).md`, `USB06_TESTES_EXECUTADOS(1).txt`, `SHA256_ARQUIVOS_USB06(1).txt`, `USB06_DIFF_CODIGO(1).patch`, ZIP completo USB 06 v0.1.0.
- **Versão anterior aprovada:** Checkpoint 12 — USB 05 v0.1.2 validada em software, com ressalvas.

## 2. Auditoria das alterações

Comparação entre os ZIPs USB 05 v0.1.2 e USB 06 v0.1.0 por conteúdo, desconsiderando a pasta raiz:

- **Código operacional modificado:** `memoria_usb.py` e `main.py` (**2 arquivos**).
- **Outros preexistentes modificados:** `LEIA_ME.md` e `VERSAO.txt` (**2 arquivos**).
- **Arquivos adicionados:** `test_usb06.py`, `test_gui_usb06.py`, `USB06_DIFF_CODIGO.patch`, `USB06_TESTES_EXECUTADOS.txt`, `USB06_RELATORIO_AUDITORIA_FINAL_2026-11-17.md` e `SHA256_ARQUIVOS_USB06.txt` (**6 arquivos**).
- **Arquivos removidos:** nenhum.
- **Firmware, aquisição, worker serial, catálogo, exportador Excel e perfis:** sem alterações nesta etapa.

### Defeito P1 — identidade da recuperação (corrigido e testado em software)

Antes, uma resposta de recuperação assíncrona de ensaio A podia habilitar exportação após o operador selecionar ensaio B. A correção verifica a identidade das respostas de detalhes, progresso e conclusão em `AbaMemoriaUSB.receber_evento()`. Quando a seleção não corresponde, descarta a conclusão obsoleta, limpa a recuperação e impede a liberação de CSV/JSON/XLSX. A bateria nova cobre troca de seleção, filtro e caminho válido sem troca. **Não houve validação do defeito/correção na COM física nesta etapa.**

### P2 — rótulos demonstrativos (corrigido e testado em software)

Os botões `Salvar teste` e `Transmitir por LoRa` no painel principal foram explicitados como **(demonstração)**. Esses botões não acionam gravação histórica nem LoRa real. O botão de motor permanece indisponível. Exportações reais continuam na aba `ESP32 · LittleFS real`.

## 3. Testes reexecutados pela coordenação (17/11/2026)

**Ambiente:** Linux, Python 3.13.5, `openpyxl` 3.1.5, Tkinter/Xvfb, sem ESP32 e sem Microsoft Excel Windows; comunicação USB simulada. O `pyserial` não estava instalado neste ambiente; a execução dos testes não exigiu conexão física.

| Verificação | Resultado independente |
|---|---|
| `python -m unittest -q test_usb01.py test_usb02.py test_usb03.py test_usb04.py test_usb05.py test_usb05_grafico.py test_usb06.py` | **67/67 aprovados** |
| `xvfb-run -a python -m unittest -q test_gui_usb02.py test_gui_usb03.py test_gui_usb04.py test_gui_usb05.py test_gui_usb05_layout.py test_gui_usb06.py` | **24/24 aprovados** |
| Total automatizado | **91/91 aprovados** |
| `python -m compileall -q .` | **Sem erros** |
| Leitura/CRC de compactação do ZIP | **Sem entradas corrompidas** |
| `SHA256_ARQUIVOS_USB06.txt` interno contra conteúdo do ZIP | **75/75 hashes corretos**; ZIP contém 76 arquivos, incluindo o manifesto |
| Arquivos de relatório, testes, diff e manifesto enviados separadamente | **Idênticos aos arquivos internos correspondentes no ZIP** |
| Comparação com a USB 05 v0.1.2 | 4 preexistentes modificados, 6 novos, nenhum removido |

### Conferência histórica independente da coordenação

O arquivo **original CSV** `ensaio_778D1746CF2931CC-1(3).csv`, disponível neste projeto, foi confrontado diretamente com o XLSX histórico incluído no ZIP USB 06 (revisão USB 05 v0.1.1). Foram comparados **297/297 registros**, com índices **1 a 297**, tempo inicial/final **0 a 27.964 ms**, e **zero divergências** nos campos índice, validade, tempo e leitura. Este confronto complementa o teste USB 06 que usa o XLSX como fonte. **Não é inspeção binária independente do LittleFS, nem arquivo exportado pela USB 06 no Windows.**

## 4. Classificação de conclusão

- **IMPLEMENTADO:** comunicação USB, tara/calibração operacionais com bloqueios, aquisição real e gráfico, gravação autônoma ESP32 (conforme firmware de referência), consulta LittleFS, recuperação não destrutiva, CSV/JSON, XLSX editável, navegação com catálogo/amostras/detalhes, indicação de funções demonstrativas e correção de identidade da recuperação.
- **VALIDADO EM SOFTWARE:** **91/91 testes**, integridade do ZIP/manifesto, regressões USB 01–05, correções USB 06 e comparação independente de 297 registros históricos.
- **VALIDADO FISICAMENTE NA USB 06:** **nenhuma validação nova**. Permanecem válidos apenas os resultados físicos previamente documentados em checkpoints anteriores, limitados a seus respectivos cenários.
- **PENDENTE:** aceite final de navegação/comunicação/recuperação na versão USB 06 no Windows, abertura do novo XLSX no Excel, testes extensos de falhas físicas e calibração metrológica com sensor e cargas válidos.

## 5. Roteiro mínimo de aceite Windows (sem novo ensaio)

**Pré-requisito:** motor e circuito de ignição fisicamente desconectados; célula de 20 kg sob suspeita de defeito não deve ser usada para medições.

1. Extrair a USB 06 v0.1.0 em pasta separada e executar `main.py` (`INICIAR.bat` ou `py -3 main.py`), instalando as dependências de `requirements-usb05.txt` se necessário. Confirmar **USB 06 v0.1.0** no título e ausência de erros críticos na inicialização.
2. Conectar o ESP32 por USB **apenas para leitura histórica**; identificar dispositivo/sessão e consultar `STATUS`.
3. Abrir **Memória de testes → ESP32 · LittleFS real** e validar Catálogo de ensaios, busca, seleção, rolagem, Amostras recuperadas, Detalhes e espaço em resolução usual do notebook.
4. Recuperar o ensaio `778D1746CF2931CC-1` se ainda existir no LittleFS. Conferir **297 slots**, sem exclusão, formatação ou novos ensaios.
5. Exportar CSV, JSON e um **novo XLSX pela USB 06**, confirmar 297 registros e abrir o XLSX no Microsoft Excel Windows. Verificar gráfico editável com eixo X tempo em ms, eixo Y leitura não calibrada e avisos de ausência de calibração metrológica.
6. Registrar uma captura da GUI USB 06, captura do Excel e o arquivo XLSX exportado. Se houver falha, descrever cenário, mensagem e passos reproduzíveis; corrigir pontualmente **antes** do congelamento definitivo.

**Critério de aceite:** ausência de defeito impeditivo na navegação, consulta, recuperação, associação ensaio↔exportação e abertura/visualização de Excel. O aceite Windows não homologa medições físicas nem segurança de ignição.

## 6. Pendências e limites documentais

- A célula de carga de 20 kg tem possível defeito; **calibração física adiada**. Coeficiente histórico 1 contagem/kgf não fornece validade metrológica.
- Calibração assistida é uma **melhoria futura**, fora da USB 06.
- Receptor LoRa ponta a ponta, Flash externa, PCBs, bateria, ignição, célula de 2000 kgf e estrutura final da BRAVO **não foram validados nesta versão**; seu status deve ser informado fielmente no TG2.
- A perda de duas amostras no streaming USB 03 não se repetiu no arquivo LittleFS: 297 índices foram recuperados na USB 04, mas a causa do descompasso no streaming segue não determinada.
- Não declarar bancada homologada, calibrada, segura para ignição ou apta a teste de motor com base nos testes atuais.

## 7. Decisão de coordenação e próxima etapa

**DECISÃO:** **APROVAR USB 06 v0.1.0 COMO VERSÃO CONSOLIDADA VALIDADA EM SOFTWARE, COM RESSALVAS.** Nenhuma nova etapa de programação está autorizada por padrão. **Após** o aceite operacional breve no Windows, congelar o código consolidado no Git e atualizar o TG2 com inventário funcional, arquitetura, protocolos, validações e limitações comprovadas. Problemas identificados no aceite devem ser corrigidos de modo localizado, sem expansão de escopo.

**Software em estado:** versão-candidata a congelamento; não confundir com homologação da bancada física. 
