# RELATÓRIO TÉCNICO — USB 05 v0.1.2: REORGANIZAÇÃO DA MEMÓRIA LITTLEFS

**Projeto:** TCC — Bancada de Empuxo BRAVO/UNIVAP  
**Data:** 17/11/2026  
**Base:** USB 05 v0.1.1, oriunda do Checkpoint 11 (USB 04 aprovada com ressalvas)  
**Firmware:** ESP32 V0.17.1 R1 — sem alterações  
**Status:** IMPLEMENTADO e VALIDADO EM SOFTWARE; validação visual no Windows pendente.

## Problema relatado

Em resolução de notebook, a aba LittleFS real exibia o catálogo e a tabela de amostras ao mesmo tempo em áreas tão baixas que cabiam apenas uma ou duas linhas, dificultando selecionar, investigar e recuperar os ensaios.

## Diagnóstico técnico

Em `memoria_usb.py`, dois `ttk.Treeview` compartilhavam verticalmente linhas ponderadas de um único `grid`. Os títulos, comandos, resumos, espaço e exportações reservavam altura, provocando a contração das duas tabelas ao redimensionar a janela.

## Solução localizada

- `memoria_usb.py`: substituído o empilhamento simultâneo por notebook de três visualizações exclusivas:
  1. **Catálogo de ensaios**: tabela de arquivos ocupando toda a área restante, pesquisa local por ID/nome/condição e contador de resultados;
  2. **Amostras recuperadas**: tabela própria, com indicação da quantidade de registros exibidos e observação quando a prévia excede 600 slots;
  3. **Detalhes e espaço**: página reservada para metadados e ocupação LittleFS, sem encolher o catálogo.
- O comando **Ver detalhes** e a consulta de espaço abrem a página correspondente; ao terminar a recuperação, a GUI abre a página de amostras; ao listar, retorna ao catálogo.
- Duplo clique no catálogo consulta detalhes; `Esc` no campo de busca limpa o filtro. Barras horizontal e vertical nas duas tabelas.
- A busca usa somente `self.itens` já recebido e **não transmite USB**. Ocultar o ensaio selecionado elimina a seleção e impede reutilizar dados de recuperação no contexto errado.
- **Preservados:** `AbaMemoriaUSB` e métodos públicos, worker serial, comandos, estados de habilitação, recuperação, exportações, proteção de motor e histórico.
- `main.py`: somente atualização da constante de versão para USB 05 v0.1.2.
- `test_gui_usb05_layout.py`: quatro testes adicionais de comportamento da interface.
- Documentos e manifesto atualizados; nenhum arquivo operacional preexistente removido.

## Testes efetivamente executados

| Verificação | Resultado |
|---|---|
| USB 01–05 / Excel + gráficos, `unittest` | **66/66** |
| GUI USB 02–05, testes anteriores em Xvfb | **15/15** |
| GUI layout USB 05 v0.1.2 em Xvfb | **4/4** |
| **Total** | **85/85 aprovados** |
| `python -m compileall -q .` | Sem erros |
| UI em 1336×870 simulada | Aproximadamente **11 linhas do catálogo visíveis** sem rolar (12 itens de teste), contra a área muito reduzida anterior |
| UI em 960×650 simulada | Aproximadamente **3 linhas visíveis**; abas, busca e exportação acessíveis |
| Busca local e isolamento do protocolo | Sem comandos USB adicionais |
| Seleção, detalhes, recuperação e alternância entre páginas | Aprovados com porta USB simulada |
| Tema claro / variação de tamanho | Aprovados nos testes de GUI |

Os testes automatizados anteriores incluem comparações CSV/JSON/XLSX, threads e proteção de dados. Nenhum deles comprova execução física de hardware ou calibração metrológica.

## Limitações e pendências

- **Ainda precisa abrir a nova interface no Windows**, navegar pelo catálogo real de 12 registros, verificar detalhes e recuperar ensaio histórico, sem apagar nada.
- Em janelas muito pequenas como 800×600, o espaço útil continua limitado pelo cabeçalho principal do programa; maximizar a janela oferece melhor visualização. Não foi implementado modo tela cheia independente.
- O relatório visual é oriundo de captura de tela com catálogo **simulado**, não uma nova medição/consulta real.
- Dados históricos LittleFS e firmware não foram alterados, nem foram acessados fisicamente nesta revisão.
- A célula de carga de 20 kg está indisponível; coeficiente 1 provisório não é calibração física válida. Ignição fisicamente desabilitada.
- Preservar Checkpoint 11 e USB 05 v0.1.1 até aprovação do comportamento visual da revisão 0.1.2 pelo usuário e pela coordenação.

## Instrução rápida de aceite no Windows

1. Faça backup da USB 05 v0.1.1 e extraia o ZIP USB 05 v0.1.2 em outra pasta.
2. Execute `INICIAR.bat`. Verifique no título `USB 05 v0.1.2`.
3. Conecte USB com a célula danificada e ignição desconectadas. Vá em **Memória de testes → ESP32 · LittleFS real** e clique **Atualizar catálogo**.
4. Confira catálogo amplo, busca por ID/nome, seleção, **Ver detalhes**, **Consultar espaço** e **Recuperar amostras**. Exportar CSV/JSON/XLSX apenas se desejar; as funções originais são mantidas.
5. Envie captura de tela para avaliação da coordenação. Não executar novos ensaios físicos ou apagar dados.

Manifesto de integridade deste pacote: `SHA256_ARQUIVOS_USB05_2.txt`. Os manifestos `USB05.txt` e `USB05_1.txt` referem-se a versões anteriores e são mantidos por rastreabilidade.
