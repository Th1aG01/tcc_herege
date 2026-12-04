# Interface da bancada • USB 07 v0.1.0 candidata

Base USB 06 v0.1.0. A janela comanda a transferência dos bytes do ensaio guardado pela bancada. A estação receptora usa o pacote Receptor_Empuxo_BT1_v010_CANDIDATO.

## Abrir a interface

Extraia o ZIP numa pasta própria. No Windows, execute os comandos a seguir nessa pasta com Python 3.10 ou superior e Tkinter. O arquivo de dependências da USB 05 continua aplicável.

```powershell
py -3 -m pip install -r requirements-usb05.txt
py -3 main.py
```

Após instalar as dependências também é possível usar INICIAR.bat. A janela pode ser aberta desconectada. A execução autorizada desta etapa foi offline.

## Fluxo previsto para a futura bancada autorizada

1. Com a USB da bancada identificada e o STATUS ocioso, abra **Memória de testes → ESP32 · LittleFS real → Catálogo de ensaios** e atualize a lista.
2. Selecione uma entrada concluída, formato 3, fora de uso. Clique em **Transmitir ensaio por LoRa** e confira o ID na confirmação.
3. A subaba **Transferência LoRa** exibe o ID da transferência, o ensaio, o estado reportado e os contadores. Pode-se voltar ao catálogo durante o envio. Os detalhes da transferência continuam vinculados ao ID mostrado nessa subaba.
4. **Consultar envio** pede um retrato à R1. **Cancelar envio** atua na transferência identificada no transmissor. O receptor expira o parcial por inatividade. O reconhecimento de um bloco e o primeiro FIM local são etapas intermediárias. A confirmação integral aparece quando a R1 declara ENVIO_CONFIRMADO.
5. Após reconexão, aguarde IDENTIFICAR, STATUS e a consulta automática ao ID retido, quando existente. Um novo boot pode perder o retrato anterior. Um novo envio depende de seleção e confirmação explícitas.

## Reproduzir os testes em software

```powershell
py -3 -m unittest discover -v
py -3 -m compileall -q .
```

Os testes Tk precisam de uma sessão gráfica. No Linux, use python no lugar de py -3 e um display gráfico ou virtual. Os testes de comunicação usam uma Serial simulada. fixtures_usb07/envio_r1.jsonl contém cinco mensagens históricas de simulação do arquivo lr_formato_integridade.jsonl distribuído na R1. Os relatórios, manifests e exemplos com USB01–USB06 no nome correspondem às versões anteriores.

---

## Documentação histórica distribuída com a USB 06 v0.1.0

# USB 06 v0.1.0 — Auditoria final e consolidação (Checkpoint 12)

**Versão ativa:** Interface Python Etapa 06 / USB 06 v0.1.0. Firmware ESP32 V0.17.1 R1 **congelado**, LittleFS interno, JSON USB v2 e arquivos de ensaio formato 3. Esta revisão **não** acrescenta comandos USB nem altera aquisição, sensor, ignição ou a memória do ESP32.

## Motivo da revisão

Foi reproduzido um risco na navegação da memória real: durante uma recuperação assíncrona, o usuário podia mudar a seleção do ensaio A para o B e a GUI ainda liberava exportações com o resultado de A. Em `memoria_usb.py`, respostas de metadados e resultados de recuperação somente são aceitos quando o identificador corresponde à seleção atual; resultados obsoletos são descartados e a consulta pode ser repetida. As ações *Salvar teste* e *Transmitir por LoRa* no painel de ensaio agora mostram **(demonstração)** no rótulo. A ignição permanece desabilitada.

## Executar no Windows — somente leitura histórica

1. Extraia este ZIP numa pasta **separada**; não misture arquivos com USB 05 ou versões anteriores.
2. No terminal dessa pasta, execute `py -3 -m pip install -r requirements-usb05.txt` e `py -3 main.py` (alternativa: `INICIAR.bat`).
3. Desabilite **fisicamente** toda ignição e não utilize a célula de 20 kg sob suspeita. Conecte o ESP32 por USB somente para consulta de arquivos já salvos.
4. Na aba **Memória de testes → ESP32 · LittleFS real**, atualize o catálogo, use busca/rolagem, selecione `778D1746CF2931CC-1` e recupere os **297 slots**, se esse registro continuar presente.
5. Exporte CSV, JSON e novo XLSX. Abra o Excel no Windows e inspecione a curva XY editável, os eixos e o alerta **LEITURA NÃO CALIBRADA**. Registre capturas e a identificação do arquivo gerado para a coordenação.
6. Não iniciar novo ensaio, não excluir ou formatar LittleFS, nem conectar motor/ignição nesta verificação.

**Testes de software da versão:**

```bash
python -m unittest -q test_usb01.py test_usb02.py test_usb03.py test_usb04.py test_usb05.py test_usb05_grafico.py test_usb06.py
xvfb-run -a python -m unittest -q test_gui_usb02.py test_gui_usb03.py test_gui_usb04.py test_gui_usb05.py test_gui_usb05_layout.py test_gui_usb06.py
python -m compileall -q .
```

No Windows, execute a segunda linha sem `xvfb-run`. A regressão foi executada em Linux/Xvfb sem ESP32. Não havia `pyserial` disponível no ambiente da auditoria; a porta serial foi simulada. O novo teste histórico usa o **XLSX** de USB 05 v0.1.1 contido no pacote como fonte, não o CSV bruto nem uma nova medida. Ver `USB06_RELATORIO_AUDITORIA_FINAL_2026-11-17.md` e `SHA256_ARQUIVOS_USB06.txt`.

---

## Documentação histórica USB 05 e anteriores (mantida para rastreabilidade)

# USB 05 v0.1 — Consolidação e exportação Excel (Checkpoint 11)

**Versão histórica:** Interface Python Etapa 06 / USB 05 v0.1. **Firmware ESP32 V0.17.1 R1 congelado** (LittleFS interno, protocolo USB JSON v2, formato de ensaios 3). Não modifica memória nem aciona ignição ou motor. Calibração física não comprovada por possível falha da célula de teste de 20 kg.

## Instalar e executar no Windows

1. Extraia todo o ZIP para uma pasta, sem misturar arquivos de versões anteriores.
2. Abra um terminal nessa pasta e execute `py -3 -m pip install -r requirements-usb05.txt`. Dependências: `pyserial>=3.5,<4` e `openpyxl>=3.1,<4`. É preciso Python com Tkinter/Tcl-Tk disponível.
3. Inicie com `INICIAR.bat` (ou `py -3 main.py`).
4. Na aba **Memória de testes > ESP32 · LittleFS real**, conecte a USB, atualize o catálogo, selecione o ensaio, clique em **Recuperar amostras** e aguarde a conclusão integral.
5. Use **Salvar Excel** para selecionar o destino `.xlsx`. A geração ocorre em uma thread Python separada, e a GUI exibe o resultado após a gravação. CSV e JSON continuam disponíveis.
6. Para comparar uma exportação real, abra o mesmo ensaio já recuperado e exporte também CSV/JSON. Verifique índices, tempos, validade, condição de fechamento e o aviso **LEITURA NÃO CALIBRADA**.

O Excel contém as abas **Informações do ensaio**, **Amostras** e **Gráfico temporal**. O gráfico é nativo/editável no Excel, usa `tempo_ms` do ESP32 no eixo X e o campo original `empuxo_kgf` como leitura **não calibrada** no eixo Y. Registros inválidos permanecem nas linhas, sem inventar tempo/valor. O arquivo inclui o estado da integridade reportada pelo firmware, mas não recalcula CRC binário a partir de dump LittleFS.

O arquivo `USB05_EXEMPLO_SINTETICO_297.xlsx` contém **297 registros fabricados apenas para teste de software**, não o ensaio físico `778D1746CF2931CC-1`. É proibido utilizá-lo como resultado experimental.

## Testes de software

- Regressão não gráfica: `py -3 -m unittest -q test_usb01.py test_usb02.py test_usb03.py test_usb04.py test_usb05.py`.
- Testes GUI com display: `py -3 -m unittest -q test_gui_usb02.py test_gui_usb03.py test_gui_usb04.py test_gui_usb05.py`.
- Sintaxe: `py -3 -m compileall -q .`.
- Em Linux headless, utilizar `xvfb-run -a python -m unittest -q test_gui_usb02.py test_gui_usb03.py test_gui_usb04.py test_gui_usb05.py`.

Ver `USB05_ALTERACOES.md`, `USB05_TESTES_EXECUTADOS.txt`, `VERSAO.txt` e `SHA256_ARQUIVOS_USB05.txt`. Para comprovação física: realizar a exportação XLSX do CSV real recuperado após restabelecer acesso ao ESP32 e comparar os 297 registros; a calibração metrológica permanece pendente.

---

## Documentação preservada das versões anteriores

# USB 04 v0.1 — Catálogo e recuperação LittleFS

Esta era a **versão ativa** da interface Python Etapa 06, construída sobre a USB03 v0.1.1 aprovada com ressalvas no Checkpoint 10. O firmware do ESP32 V0.17.1 R1 **não é modificado**.

No Windows: `py -m pip install -r requirements-usb04.txt`, depois `INICIAR.bat`. Conecte a COM do ESP32 e aguarde STATUS; em **Memória de testes** abra **ESP32 · LittleFS real**, consulte o espaço, atualize catálogo, selecione um arquivo, consulte detalhes e recupere as amostras. Só após recuperar integralmente, salve CSV ou JSON localmente. Os dados originais permanecem na Flash do ESP32.

A subaba **Exemplos (demonstração)** é independente da Flash e nunca modifica registros reais. Motor/ignição indisponíveis: manter circuito fisicamente desconectado. Não há exclusão USB04. Veja `USB04_VALIDACAO.md` (roteiro físico), `USB04_ALTERACOES.md` e `USB04_TESTES_EXECUTADOS.txt`. A diferença 297/295 da USB03 aguarda recuperação física deste arquivo.

---

## Documentação histórica preservada

# Interface Bancada — Etapa 06 + USB 03 v0.1.1

Interface em Python/Tkinter com empuxo padronizado em kgf e uma janela de log de erros. O formulário de calibração não tem campo de offset nem seletor de unidade. Importação, exportação e exclusão de perfis foram mantidas. A USB 01 identifica o ESP32 e consulta STATUS. A USB 02 permite enviar explicitamente o coeficiente de um perfil local, consultar calibração e executar TARA assíncrona. A USB 03 integra início, parada e amostras reais. A v0.1.1 reforça o bloqueio de início se as pré-condições não estiverem confirmadas no ESP32.

## Como abrir

1. Extraia o ZIP completo.
2. Abra a pasta `Interface_Bancada_Etapa_06`.
3. No Windows, execute `INICIAR.bat`.

Também é possível executar `python main.py` dentro da pasta do projeto. É necessário Python 3.10 ou superior com Tcl/Tk. Para usar a USB, instale `pyserial` com `python -m pip install -r requirements-usb01.txt` (no Windows, utilize `py -3 -m pip install -r requirements-usb01.txt` caso inicie por `py`). Mantenha todos os arquivos Python e `dados_demonstracao.json` juntos.

## Conexão USB/Serial — Etapa 01

1. Com ignição fisicamente desabilitada, conecte o ESP32 por USB e feche o Monitor Serial/Arduino IDE que esteja utilizando a mesma COM.
2. Em **Conexão USB · Etapas 01–02**, use **Atualizar COMs**, selecione a porta e clique em **Conectar**.
3. O programa utiliza **115200 baud / 8N1**, faz `IDENTIFICAR` com `id:0` sem sessão, lê a sessão e o `maior_id` e só então envia `STATUS` com ID maior que o anterior.
4. Após receber o STATUS, o indicador USB passa a conectado e mostra dispositivo, firmware, sessão, estado, sensor, tara e situação de calibração. **Consultar STATUS** solicita nova leitura. Uma consulta automática ocorre a cada aproximadamente sete segundos para reconhecer perda de resposta ou reinício.
5. Utilize **Desconectar** antes de retirar o cabo, quando possível; se a COM for perdida, a camada de comunicação registra o erro, fecha a porta e permite selecionar/conectar novamente.

O botão **Iniciar teste** está integrado ao ESP32 na USB 03 e só habilita com STATUS operacionalmente pronto. A verificação explícita de calibração, tara, sensor e armazenamento é reforçada nesta v0.1.1. Consulte `USB03_1_TRAVA_INICIO.md`. A memória de demonstração, gráficos históricos e perfil local não são dados reais do ESP32. A GUI envia `INICIAR`/`FINALIZAR` apenas após os bloqueios operacionais; não envia exclusão, LoRa ou ignição nesta etapa. O firmware do ESP32 não é modificado por esta atualização; ensaios reais continuam sendo gravados normalmente no LittleFS pelo próprio ESP32.

Os testes de regressão/integração são `python -m unittest -v test_usb01.py test_usb02.py`; testes gráficos, com display ativo: `python -m unittest -v test_gui_usb02.py`. Para validação na placa, consulte **USB02_VALIDACAO.md** e o roteiro USB 01 anterior. Erros e avisos aparecem em **Log de erros**.

## Aplicar coeficiente e executar tara — USB 02

1. Conecte e identifique o ESP32 pelo painel USB, com ignição e motor **fisicamente desconectados**. Aguarde o `STATUS` inicial.
2. Em **Perfis de calibração**, crie ou selecione um perfil com coeficiente **em contagens/kgf**; clique em **Carregar perfil**. Essa seleção NÃO transmite dados ao dispositivo.
3. No painel **Calibração e tara · USB 02**, clique em **Aplicar coeficiente do perfil ao ESP32** e confirme. A resposta só é aceita após `CONFIGURAR_CALIBRACAO` concluído e novo `STATUS`; **a tara anterior é invalidada**.
4. Com a célula sem carga, clique em **Tara / zerar leitura** e confirme. O firmware exige dez leituras brutas do HX711 e pode terminar por `TARA_CONCLUIDA` ou `TARA_FALHOU`; `aceito` não é conclusão.
5. Use **Consultar calibração no ESP32** para solicitar `CONSULTAR_CALIBRACAO` e reconciliar com novo `STATUS`. Observe o estado de sensor, tara e `pronta_para_uso`. Os botões são bloqueados quando a sessão/estado não permitem a operação.
6. Em caso de timeout, desconexão ou reinício, trate o resultado como **incerto** até nova consulta. Não suponha que a tara/calibração anteriores sobreviveram ao reboot.

**Atenção:** o valor `1`, mesmo configurado e indicado pelo firmware como operacionalmente pronto, **não é uma calibração física**. A interface não distingue coeficiente validado metrologicamente de provisório; essa validação é responsabilidade do operador. A USB 03 integra ensaios USB reais; ignição permanece fora do escopo. O coeficiente provisório ainda não é metrologicamente válido.

## Criar uma configuração de calibração

1. No painel esquerdo, clique em **Perfis de calibração**.
2. Clique em **Novo perfil**.
3. Preencha o nome e o coeficiente em **contagens/kgf** (empuxo de saída em kgf).
4. Clique em **Salvar perfil**.

O botão **Calibração** também abre o formulário. Se houver uma edição em andamento, ele retorna aos campos já preenchidos.

| Campo | Uso |
| --- | --- |
| Nome do perfil | Obrigatório e único; identifica a configuração na lista |
| Identificação da célula | Modelo, número de série ou outra identificação física |
| Coeficiente de calibração | Obrigatório, em contagens/kgf; aceita sinal positivo ou negativo, mas não zero |
| Capacidade nominal (kgf) | Opcional; valor positivo para identificar a célula |
| Observações | Informações sobre aquela configuração |

A data de gravação é registrada automaticamente. Os campos numéricos aceitam vírgula ou ponto decimal, sem separador de milhar. Valores inválidos e nomes repetidos são indicados no formulário, preservando os dados já salvos.

Nesta etapa os valores são informados manualmente: a tela não mede uma carga de referência, não calcula o coeficiente e não faz a calibração do sensor. Todos os perfis novos usam kgf como unidade de empuxo e contagens/kgf para o coeficiente. O botão Tara / zerar leitura agora solicita tara real pelo ESP32, somente quando habilitado.

## Carregar ou editar um perfil

Na lista, selecione uma linha e use:

- **Carregar perfil:** seleciona os valores para a interface. O nome aparece no painel do ensaio como **Perfil na interface**. Não envia os valores ao ESP32 e não altera os gráficos do histórico.
- **Editar perfil:** abre os valores salvos. **Salvar alterações** atualiza somente aquele perfil, preservando os demais.

Salvar e carregar são ações separadas. Se um perfil carregado for alterado, ele precisa ser carregado novamente. Ao reabrir o programa, os perfis continuam na lista, mas nenhum é carregado automaticamente.

Durante um teste, a troca do perfil fica desabilitada. Também não é possível salvar alterações no perfil carregado enquanto o teste estiver em andamento. Consultar os perfis preserva nome, data e observações do ensaio atual.

Alterações não salvas permanecem no formulário ao mudar de aba. Voltar à lista ou fechar o programa solicita confirmação antes de descartá-las.

O botão **Tara / zerar leitura** agora envia o comando USB `TARA` após confirmação de célula sem carga. Só habilita com ESP32 conectado, calibração configurada, sensor respondendo, equipamento ocioso e sem operação pendente. A remoção do offset da tela não altera a tara interna do ESP.

## Importar um perfil de outro computador

1. Abra a aba **Calibração** e clique em **Importar JSON**.
2. Selecione um arquivo `.json` de calibração.
3. Os perfis válidos são adicionados à lista e salvos automaticamente no cadastro local.

Não é necessário copiar o arquivo manualmente para a pasta do programa. A interface lê o conteúdo e o reúne ao arquivo `perfis_calibracao.json`, na pasta de dados indicada abaixo. O arquivo escolhido permanece intacto e não precisa continuar no mesmo lugar após a importação.

São aceitos arquivos exportados pela interface e cópias do cadastro completo das Etapas 04, 05 e 06. Um objeto JSON de perfil também é aceito quando contém `nome` e `coeficiente`; os campos opcionais são `celula`, `capacidade_kgf` e `observacoes`. A unidade ausente é interpretada como kgf. Arquivos anteriores que informam unidade e offset continuam sendo lidos conforme a compatibilidade descrita abaixo. A codificação deve ser UTF-8 e o arquivo deve ter até 5 MB.

Cada importação cria novas cópias: não substitui nem atualiza perfis existentes. Nomes repetidos recebem os sufixos **(importado)**, **(importado 2)** e assim por diante. Coeficientes já armazenados em contagens/kgf são preservados. Coeficientes de arquivos antigos marcados em N são convertidos como descrito abaixo. A data de gravação passa a ser a da importação neste computador. Se qualquer perfil do arquivo estiver inválido, nenhum deles é adicionado.

Importar não carrega o perfil no ensaio. Selecione a configuração desejada e use **Carregar perfil** depois de conferir os valores.

## Exportar e excluir

- **Exportar perfil:** selecione uma linha, clique no botão e escolha onde salvar o `.json`. A exportação contém somente o perfil selecionado e pode ser importada em outro computador. Ela também serve como uma cópia de segurança antes de excluir. O cadastro local é protegido contra substituição pela exportação.
- **Excluir perfil:** selecione uma linha e confirme na janela que identifica o perfil pelo nome. **Cancelar** mantém tudo como estava. A exclusão é persistente; para recuperar o perfil, será necessário importá-lo de uma cópia ou cadastrá-lo novamente.

Excluir um perfil carregado também o descarrega da interface. Durante um teste, esse perfil fica protegido contra exclusão; perfis que não estão em uso continuam disponíveis para gerenciamento. Se houver falha ao gravar uma importação ou exclusão, a lista anterior é preservada.

## Unidade fixa e compatibilidade com versões anteriores

O empuxo usa **kgf** em todos os testes, gráficos e tabelas. Os quatro ensaios de demonstração desta entrega já estão em kgf. O leitor de histórico também converte valores antigos explicitamente marcados em N: `kgf = N / 9.80665`.

Para os perfis anteriores marcados em N, a compatibilidade segue a fórmula do firmware enviado: `força = leitura corrigida / coeficiente`. Assim, o coeficiente para kgf é o coeficiente para N multiplicado por `9.80665`. A conversão aparece como aviso no log. O cadastro não é regravado apenas por abrir a interface; antes da primeira gravação de um cadastro convertido, uma cópia exata é criada ao lado dele com o nome `perfis_calibracao_antes_etapa06_<identificador>.json`.

O coeficiente de um perfil já em kgf não é convertido novamente. Os arquivos externos usados na importação permanecem intactos. Valores antigos de offset são mantidos apenas como metadados para preservar a compatibilidade dos arquivos; não aparecem no formulário ou no resumo e não são aplicados ao hardware. Perfis novos guardam esse metadado como `null`.

Ao criar um perfil nesta versão, informe diretamente o coeficiente em **contagens/kgf**, preferencialmente obtido com massa de referência e procedimento rastreável. O programa não realiza uma calibração automática com massa de referência.

## Log de erros

No painel esquerdo da aba **Ensaio**, clique em **Log de erros**, abaixo de **Memória de testes**. Role o painel se necessário. O atalho **Ctrl + L** abre a mesma janela a partir das abas da interface.

A janela exibe data e hora com fuso local, nível (**ERRO** ou **AVISO**), origem, mensagem e detalhes técnicos quando disponíveis. Ela é atualizada enquanto permanece aberta e acompanha os temas claro/escuro. O número ao lado do botão conta os erros e avisos da sessão.

São registrados erros de leitura, importação, exportação e gravação de perfis, avisos de validação, problemas ao carregar os exemplos e exceções não tratadas nos callbacks da interface. Os avisos de conversão de perfis antigos também ficam registrados. Uma sessão sem ocorrências mostra **Nenhum erro registrado nesta sessão**.

- **Copiar log:** copia os registros da sessão para colar em outro programa.
- **Salvar .txt:** salva uma cópia dos registros em um local escolhido.
- **Fechar:** fecha somente a janela; os registros permanecem disponíveis durante a sessão.

Os registros também são gravados automaticamente, a partir da primeira ocorrência, na subpasta `logs` da pasta de dados. Cada execução tem um arquivo próprio `erros_<data>_<hora>_<identificador>.log`. A janela mostra somente a sessão atual; os arquivos das sessões anteriores permanecem na pasta. Se a gravação automática falhar, o log informa a falha e mantém os registros em memória para copiar ou salvar.

Na USB 02, o log recebe avisos e falhas de transporte/JSON, erros reportados pelo ESP32 e rejeições/timeout de calibração e tara. O worker da porta serial publica eventos em fila, que são tratados na thread Tk; os widgets não são manipulados pelo worker. Não existe, porém, monitoramento de sensores por outro canal além dos campos de STATUS e mensagens USB do firmware.

## Onde as configurações ficam salvas

Os perfis ficam fora da pasta da interface, para não dependerem do nome da versão do ZIP:

| Sistema | Arquivo |
| --- | --- |
| Windows | `%LOCALAPPDATA%/BRAVO/BancadaEmpuxo/perfis_calibracao.json` |
| Linux | `$XDG_DATA_HOME/BRAVO/BancadaEmpuxo/perfis_calibracao.json`, ou `~/.local/share/BRAVO/BancadaEmpuxo/perfis_calibracao.json` quando a variável não estiver definida |
| macOS | `~/Library/Application Support/BRAVO/BancadaEmpuxo/perfis_calibracao.json` |

No Windows, pressione **Win + R**, cole `%LOCALAPPDATA%/BRAVO/BancadaEmpuxo` e pressione Enter para localizar a pasta, após salvar ou importar o primeiro perfil. Para transportar uma configuração, use **Exportar perfil**. Para um backup completo, copie o arquivo `perfis_calibracao.json` com o programa fechado; a cópia pode ser importada pela interface.

A pasta e o arquivo são criados automaticamente ao salvar ou importar o primeiro perfil válido. A gravação substitui o arquivo apenas depois de preparar o conteúdo completo. Se houver erro de leitura, o arquivo existente é preservado e o cadastro fica indisponível. Se outra janela modificar o arquivo, reabra a interface antes de continuar a edição.

No Windows, os logs ficam em `%LOCALAPPDATA%/BRAVO/BancadaEmpuxo/logs`.

O ZIP não inclui perfis prontos, logs das verificações ou coeficientes de exemplo para uso real.

## Recursos anteriores mantidos

- Temas claro e escuro e layout ajustável para notebook.
- Nome, calendário e observações do ensaio.
- Iniciar/parar teste e cronômetro.
- Tara e limpeza do gráfico em controles separados.
- Indicadores USB e LoRa inicialmente desconectados.
- Botão Iniciar motor com destaque vermelho e confirmação por checkbox **Sim, eu quero ligar o motor**.
- Memória de testes com seleção individual/total, confirmação de exclusão em lote e consulta de gráfico, amostras e observações.

A memória de testes ainda usa quatro registros fictícios. Excluir esses registros afeta apenas a sessão; eles voltam ao reiniciar. Isso é diferente dos **perfis de calibração**, que agora são gravados de forma persistente no computador.

Salvar teste e transmitir pelo LoRa continuam como prévias. O gráfico do ensaio atual permanece reservado para uma próxima etapa; os gráficos disponíveis são os do histórico de demonstração.

## Organização do código

| Arquivo | Responsabilidade |
| --- | --- |
| `main.py` | Janela, abas, temas e controles do ensaio |
| `calibracao.py` | Cadastro simplificado em kgf, transferência de perfis e confirmação de exclusão |
| `perfis_calibracao.py` | Validação, compatibilidade, transferência JSON e persistência local dos perfis |
| `unidades.py` | Unidade padrão kgf e conversão de registros antigos |
| `log_erros.py` | Registro em arquivo e janela de consulta, cópia e exportação do log |
| `componentes.py` | Painel com rolagem compartilhado |
| `memoria.py` | Consulta e seleção dos testes anteriores |
| `dados_memoria.py` | Memória de testes de demonstração |
| `dados_demonstracao.json` | Metadados e amostras dos quatro testes fictícios |
| `grafico.py` | Gráfico do histórico |
| `dialogos_memoria.py` | Exclusão e prévia de transmissão |
| `calendario.py` | Seleção da data |
| `confirmacao_motor.py` | Confirmação visual do motor |
| `comunicacao_usb.py` | Worker serial e estados de sessão, comandos de calibração, tara e STATUS |
| `test_usb01.py` / `test_usb02.py` | Regressão USB 01 e testes de calibração/tara com serial simulado |
| `test_gui_usb02.py` | Testes de widgets Tk com worker e porta simulada |
| `USB02_VALIDACAO.md` | Roteiro de validação física USB 02 |
| `INICIAR.bat` | Inicialização no Windows |

`perfil_carregado` contém a seleção local. O coeficiente em contagens/kgf só é enviado mediante clique e confirmação explícita. Perfis antigos em N continuam convertidos conforme regra preexistente. A USB 02 não acessa arquivos LittleFS, LoRa, aquisição real ou ignição.

## Verificação

A interface foi executada em Linux com Tkinter. Foram verificados a ausência de offset e de seletor de unidade, cadastro/edição/carregamento de perfis, importação/exportação/exclusão, conversão de arquivos antigos sem conversão repetida, cópia de segurança do cadastro original e reabertura em nova execução.

O log foi verificado vazio, com avisos de validação, erro de importação, falha de gravação e exceção de callback com traceback. Também foram verificados atualização por outra thread, cópia para a área de transferência, exportação TXT, cancelamento, fechamento/reabertura e preservação em memória quando a gravação automática falha.

A lista e o editor foram conferidos nos temas claro/escuro em 1100×700, 800×600 e 640×420. O log foi conferido em 800×500 e 520×340. Os gráficos da memória em kgf e a confirmação visual do motor foram mantidos. O iniciador `.bat` e os diálogos nativos do Windows não foram executados nesta verificação.

Os arquivos usados na verificação ficam separados e não acompanham o ZIP.

## Numeração

Entrega atual: **Interface_Bancada_Etapa_06.zip**. A Etapa 05 foi preservada. A próxima atualização será **Etapa 07**.

---

## USB 03 v0.1 — Aquisição real pelo ESP32

A partir desta versão, os botões **Iniciar teste** e **Parar teste** passam a enviar `INICIAR` e `FINALIZAR` ao ESP32. A aplicação aguarda a confirmação real da aquisição (`AQUISICAO_INICIADA` ou `STATUS`) e só aprova o fechamento com `ENSAIO_ENCERRADO`/`STATUS` e `fechamento_confirmado`. O gráfico/tempo vêm exclusivamente dos dados USB do firmware; não há cronômetro de demonstração nem curva fictícia. A curva **não atesta calibração metrológica**.

**Importante:** uma desconexão da COM **não para a aquisição do ESP32**, desde que ele permaneça alimentado. Amostras perdidas na USB não são automaticamente recuperadas nesta etapa. O histórico da interface continua demonstrativo e não oferece recuperação LittleFS real (reservado à USB 04). Motor/ignição permanecem completamente fora da integração.

Instalação: `py -3 -m pip install -r requirements-usb03.txt`; inicialização: `INICIAR.bat`. Ver `USB03_ALTERACOES.md` e `USB03_VALIDACAO.md` para comportamento e roteiro de testes físicos. Mantenha o firmware V0.17.1 R1 congelado e a ignição fisicamente desabilitada.


## Complemento USB 03 v0.1.1

A liberação do início depende de STATUS do ESP32 com calibração configurada/operacionalmente válida, tara pronta, sensor e armazenamento prontos. O botão fica desabilitado durante calibração ou tara e mostra o motivo. O firmware preserva os intertravamentos locais. Ver `USB03_1_TRAVA_INICIO.md` para limitações, testes e validação física.


### USB 05 v0.1.1 — correção de Excel

Nesta revisão, o arquivo Excel ficou mais legível e seu gráfico XY foi corrigido. Execute `INICIAR.bat`, conecte o ESP32, abra **Memória de testes > ESP32 · LittleFS real**, selecione um ensaio, consulte os detalhes, recupere todas as amostras e clique em **Salvar Excel**. Não há necessidade de um novo ensaio nem de célula de carga funcional para recuperar registros existentes. A aba **Informações do ensaio** começa com um resumo e guarda os campos originais na seção técnica.

Para instalação a partir da pasta interna da interface: `py -3 -m pip install -r requirements-usb05.txt`. Não confundir o arquivo de exemplo histórico incluído com uma nova medição. Leituras continuam **NÃO CALIBRADAS**.

Para conferência desta revisão, use `SHA256_ARQUIVOS_USB05_1.txt`. O `SHA256_ARQUIVOS_USB05.txt` foi preservado somente como registro histórico da v0.1 e não certifica os arquivos modificados na v0.1.1.

### USB 05 v0.1.2 — navegação ampla da memória LittleFS

O catálogo e a tabela de amostras foram separados em páginas **Catálogo de ensaios**, **Amostras recuperadas** e **Detalhes e espaço** dentro da subaba **ESP32 · LittleFS real**. O catálogo agora utiliza toda a altura disponível, com busca local por ID, nome ou condição (sem novas consultas USB); limpar a busca com `Esc`. É possível abrir metadados selecionando o ensaio e clicando em **Ver detalhes** ou com duplo clique. **Consultar espaço** abre a página de informações; **Recuperar amostras** muda automaticamente para a tabela ampla de registros. As tabelas permitem rolagem vertical e horizontal, e os botões CSV/JSON/XLSX permanecem no rodapé. Para melhor visualização, maximize a janela em telas menores.

Instale dependências na pasta que contém este `LEIA_ME.md`: `py -3 -m pip install -r requirements-usb05.txt`. Depois execute `INICIAR.bat` ou `py -3 main.py`. Este ajuste não altera a memória ESP32; mantenha ignição e motor desconectados. Ver `RELATORIO_TECNICO_USB05_v012_LAYOUT_2026-11-17.md`.
