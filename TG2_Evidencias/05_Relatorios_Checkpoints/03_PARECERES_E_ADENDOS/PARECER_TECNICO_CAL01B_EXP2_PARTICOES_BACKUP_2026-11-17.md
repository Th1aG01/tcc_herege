# PARECER TÉCNICO PRELIMINAR — CAL 01B EXP2

**Projeto:** TCC — Bancada de Medição de Empuxo BRAVO/UNIVAP  
**Data:** 17/11/2026 (horário local do operador)  
**Objeto:** riscos de partições, preservação de ensaios LittleFS, backup e eventual rollback  
**Firmware oficial preservado:** V0.17.1 R1  
**Firmware candidato:** V0.17.2-CAL01B-EXP2  
**Decisão:** **não liberar gravação no ESP32 nesta etapa**. Encaminhar à Coordenação avaliação condicionada à leitura real da tabela de partições, backup integral verificado e escolha controlada do método de gravação.

## 1. Materiais efetivamente inspecionados

1. ZIP `Bancada_Empuxo_V0_17_2_CAL01B_EXP2_2026-11-17 (1)(2).zip`, incluindo fontes `.ino`/`.h`, contrato e logs de validação, documento de rollback e manifesto de arquivos.
2. Log `resultado(3).txt`, do processo de verificação da Arduino IDE 2.3.10 para o projeto EXP2.
3. CSV `default(1).csv`, fornecido separadamente.
4. `CHECKPOINT_TCC_16_CAL01B_EXP2_VALIDADA_SOFTWARE_2026-11-17(2).md` e `CAL01B_EXP2_RELATORIO_VALIDACAO_2026-11-17 (1)(1).md`.

Nenhum dispositivo físico foi conectado neste ambiente. Não há dump da Flash do ESP32, tabela atual gravada, prova de backup dos ensaios nem compilação independente no ambiente da análise. O ZIP oficial R1 não foi disponibilizado nesta sessão para comparação binária direta com a EXP2; a preservação da linha-base apoia-se em registros e testes históricos, não em nova comparação local.

## 2. Verificações independentes concluídas

| Verificação | Resultado e evidência | Classificação |
|---|---|---|
| ZIP EXP2 | Arquivo legível, 179 entradas, sem erro de CRC com `ZipFile.testzip()` | VERIFICADO NESTA ANÁLISE |
| SHA-256 do ZIP EXP2 | `9341677626224c856f2a1bf9136075590ea48bb2ad3520463216495d24779f4b` | VERIFICADO NESTA ANÁLISE |
| Manifesto `SHA256_ARQUIVOS_CAL01B.txt` | 178/178 correspondentes, sem ausências ou arquivos extras não listados (exceto o manifesto) | VERIFICADO NESTA ANÁLISE |
| Testes nativos C++ | JSON contém 174 registros, logs informam `TOTAL 174/174`; nenhum teste foi reexecutado aqui | EVIDÊNCIA DOCUMENTAL CONFERIDA |
| Testes estáticos | Log informa 15/15 | EVIDÊNCIA DOCUMENTAL CONFERIDA |
| Compilação-alvo EXP2 | Log de Arduino informa geração de binário e `Sketch uses 397176 bytes`; nenhuma falha visível; usa caches de objeto e núcleo | EVIDÊNCIA DE COMPILAÇÃO, NÃO REPRODUZIDA |
| Identificação do projeto | Fonte `.ino` contém `0.17.2-CAL01B-EXP2` | VERIFICADO NESTA ANÁLISE |
| Montagem LittleFS | Fonte chama `LittleFS.begin(false)`; não há `LittleFS.format()` nas fontes operacionais inspecionadas | VERIFICADO NO CÓDIGO, NÃO FISICAMENTE |
| Comparação da tabela de partições real R1 × EXP2 | Não há dump da tabela atual da placa | **PENDENTE / BLOQUEANTE** |
| Backup físico LittleFS e catálogo | Não há backup físico fornecido | **PENDENTE / BLOQUEANTE** |
| Testes com a EXP2 na placa | Não houve upload nem execução | NÃO AUTORIZADOS |

**Nota de rastreabilidade:** `SHA256SUMS.txt` no ZIP é histórico do R1; somente `SHA256_ARQUIVOS_CAL01B.txt` corresponde à EXP2.

## 3. Partições de referência da EXP2

O log cita FQBN `esp32:esp32:esp32doit-devkit-v1`, core Espressif 3.3.12, `esptool` 5.3.1 e copia `tools/partitions/default.csv` para o diretório de build. Não há `partitions.csv` próprio dentro do ZIP. O log registra a geração de `*.partitions.bin` e a criação de um arquivo binário combinado de 4 MB. Não há confirmação de um esquema selecionável no menu da placa; a evidência é **o caminho efetivo no log**, não o nome de uma opção da interface.

O arquivo `default(1).csv` recebido contém:

| Partição | Tipo/subtipo | Offset | Tamanho | Intervalo (fim exclusivo) |
|---|---|---|---|---|
| nvs | data/nvs | `0x9000` | `0x5000` | `0x9000–0xE000` |
| otadata | data/ota | `0xE000` | `0x2000` | `0xE000–0x10000` |
| app0 | app/ota_0 | `0x10000` | `0x140000` | `0x10000–0x150000` |
| app1 | app/ota_1 | `0x150000` | `0x140000` | `0x150000–0x290000` |
| spiffs | data/spiffs | **`0x290000`** | **`0x160000` (1.441.792 B)** | `0x290000–0x3F0000` |
| coredump | data/coredump | `0x3F0000` | `0x10000` | `0x3F0000–0x400000` |

Sem sobreposição, os endereços deste CSV cabem em flash de 4 MB. O nome/tipo `spiffs` é uma identificação de partição e não prova que os arquivos estejam no formato SPIFFS: no core Arduino-ESP32, `LittleFS.begin(false)` usa por padrão uma partição com rótulo `spiffs`.

**Limitação crucial:** o caminho de compilação e o CSV separado não demonstram que a **tabela realmente gravada no ESP32 oficial R1** tem os mesmos offsets. A tabela embarcada precisa ser lida da placa, verificada e comparada. Uma simples opção “Erase All Flash = Disabled” não basta.

## 4. Diferença entre preservar o layout e preservar fisicamente a tabela

O log da IDE prepara uma sequência de gravação com endereços `0x1000` (bootloader), `0x8000` (tabela de partições), `0xE000` (boot_app0) e `0x10000` (aplicação). Isto **não significa que a IDE gravou a placa**: aparece somente na preparação de compilação.

Mesmo com CSV idêntico, o upload habitual pode **reescrever fisicamente** o setor da tabela de partições e a área de seleção de boot. Portanto:

- **Layout sem alterações** = mesmas partições, offsets e tamanhos antes/depois.
- **Tabela sem escrita física** = método futuro expressamente limitado ao slot correto da aplicação, sem programação de `0x8000`/bootloader/otadata. Esse método depende de identificar qual slot realmente é selecionado pelo bootloader e de verificar sua compatibilidade.

Não escolher automaticamente `app0` apenas porque seu offset é `0x10000`: o estado OTA/boot da placa deve ser conferido antes. Não usar como ferramenta de upload o `*.merged.bin` com 4 MB: por ser combinado e preenchido até o tamanho total, pode sobrescrever a região de dados se gravado desde `0x0`.

## 5. Procedimento seguro de backup proposto — **não executado**

**Condição inicial:** autorização da Coordenação para leituras não destrutivas; motor/ignição fisicamente desconectados, fonte estável, nenhuma aquisição ou transferência ativa; fechar Monitor Serial e aplicativos que ocupem a COM. Registrar versão identificada da R1, porta, modelo, número de ensaios, espaço e estado de catálogo via `IDENTIFICAR`, `STATUS`, `ESPACO`, `LISTAR_ENSAIOS` e `CONSULTAR_ENSAIO`, sem comandos de exclusão.

**Usar exclusivamente leitura**, com `esptool.exe` 5.3.1 que aparece no log de compilação (exemplos PowerShell; executar *somente após autorização de leitura* e ajustar caminhos reais):

```powershell
$esptool = "$env:LOCALAPPDATA\Arduino15\packages\esp32\tools\esptool_py\5.3.1\esptool.exe"
& $esptool --chip esp32 --port COM3 --baud 115200 flash-id
& $esptool --chip esp32 --port COM3 --baud 115200 read-flash 0x0 0x400000 "flash_R1_integral_A.bin"
Get-FileHash -Algorithm SHA256 "flash_R1_integral_A.bin"
```

1. Confirmar que a capacidade detectada é de pelo menos 4 MB e que a leitura retornou exatamente 4.194.304 bytes. Caso não corresponda, **parar**; não usar offsets assumidos.
2. Executar a ferramenta offline `validar_particoes_backup_exp2.py --flash flash_R1_integral_A.bin --csv default.csv`, para comparar a tabela binária obtida do dispositivo com o CSV candidato. Ela só abre arquivos locais.
3. **Somente se a tabela real coincidir com o CSV**, obter segunda leitura independente e isolada da partição (não antes, pois o offset precisa estar validado):

```powershell
& $esptool --chip esp32 --port COM3 --baud 115200 read-flash 0x290000 0x160000 "littlefs_R1_B.bin"
Get-FileHash -Algorithm SHA256 "littlefs_R1_B.bin"
python validar_particoes_backup_exp2.py --flash flash_R1_integral_A.bin --csv default.csv --littlefs littlefs_R1_B.bin
```

4. Comparar SHA-256/bytes da região LittleFS do dump total com a segunda leitura, arquivar ambos em mídia local segura separada do projeto experimental, com cópia redundante. A captura integral pode conter dados NVS; não publicar indiscriminadamente.
5. Conferir pelo USB todo o catálogo original, incluindo ensaios **concluídos e incompletos**, usando `CONSULTAR_ENSAIO` e `LER_AMOSTRAS` por blocos; registrar contagem, condição, erros CRC e identidade. Salvar/exportar cópias lógicas preservando o formato de origem e os registros inválidos/incompletos como evidência, sem apagá-los.
6. Para caracterizar backup **restaurável**, ainda será necessário comprovar o procedimento de reconstrução em ambiente de testes compatível, preferivelmente placa reserva, sem escrever na bancada oficial. Correspondência de bytes e catálogo é evidência importante, mas não comprova restauração física.

**Aborto obrigatório:** erro de leitura; inconsistência de hash entre as duas capturas da partição; tabela diferente; partição ausente/inesperada; dados não listáveis; catálogo com falhas não documentadas; mudança no conteúdo durante a captura; eventual mecanismo de criptografia da flash não esclarecido.

## 6. Procedimento de gravação futura — condicionado à liberação da Coordenação

1. **Gate 1:** comprovar table R1 atual == CSV EXP2 e backups integral/isolado conferidos, com ensaios exportados e verificados logicamente.
2. **Gate 2:** preservar ZIP R1 cujo SHA-256 histórico é `0c077d4e5c61982fb58cc73fb96214bb412a03a6369b5f125acaa7f404a4b3af`, binário de aplicação/artefatos de compilação, core e bibliotecas compatíveis; obter hashes dos artefatos que seriam gravados.
3. **Gate 3:** inspecionar `otadata` e boot efetivo; decidir e documentar o slot a programar, a extensão de bytes e se a operação tocará bootloader, tabela ou `boot_app0`. A opção preferencial para o requisito estrito *não escrever na tabela* é uma gravação apenas do aplicativo no slot corretamente identificado, **se demonstrada viável**. A operação padrão Arduino deve ser tratada como potencial escrita da tabela, mesmo quando idêntica.
4. **Gate 4:** fazer compilação limpa verificável da EXP2 (o log atual reutilizou objetos de cache) e capturar hash/identidade do `.bin` final; exigir **autorização escrita específica** da Coordenação para a gravação escolhida.
5. **Na futura sessão autorizada:** ignição desconectada; sem carga/ensaio; efetuar somente a gravação dos endereços aprovados; registrar log, setores escritos e status; nunca `erase-flash`, `erase-region`, `--erase-all`, upload de imagem combinada completa, formatação ou remoção de ensaios.
6. **Pós-gravação:** `IDENTIFICAR` deve mostrar EXP2; `STATUS` deve estar estável; `ESPACO`, `LISTAR_ENSAIOS`, `CONSULTAR_ENSAIO` e `LER_AMOSTRAS` devem comprovar preservação lógica dos registros, preferindo uma amostra antiga completa e uma incompleta caso existam. Sem calibrar a célula suspeita ou iniciar ensaios.

**Nenhum comando de escrita foi executado ou disponibilizado neste procedimento preliminar**, pois o método e o slot efetivo ainda não estão autorizados/confirmados.

## 7. Rollback R1 — previsto, não validado na placa

- Interromper a avaliação da EXP2 e preservar logs, backup inicial, artefatos R1 e EXP2.
- Conferir condições físicas e documentação do `otadata`/slot ativo. Voltar à R1 **somente por procedimento de escrita específico autorizado**, preservando layout, NVS e LittleFS; não usar a imagem completa como alternativa automática.
- Confirmar `IDENTIFICAR.firmware == "0.17.1"`, `STATUS` e todo catálogo antigo; comparar contagens e CRC das amostras com os registros pré-gravação.
- Se a partição não montar, houver corrupção ou o chip não inicializar, **não formatar nem gravar o backup bruto por conta própria**. Suspender e encaminhar à Coordenação estratégia de recuperação; o backup pode ser a única cópia de dados de teste.

O documento incluído no ZIP `CAL01B_ROLLBACK_R1.md` ainda menciona EXP1 e precisa de atualização de redação antes de ser adotado operacionalmente. O hash oficial nele informado coincide com o hash histórico registrado, mas o arquivo oficial não foi revalidado nesta sessão.

## 8. Testes que cabem nesta etapa

| Teste | Situação | Restrição |
|---|---|---|
| Integridade do ZIP, manifesto e dos logs | Conferido | Local/offline |
| Leitura estática de fonte e de layout CSV | Conferido | Local/offline |
| Compilação ESP32 EXP2 conforme log do operador | Evidenciada, não reproduzida | Sem placa |
| Testes sintéticos do validador offline do backup | 3/3 aprovados | Dados **sintéticos**, não reais |
| Leitura de tabela efetivamente gravada na placa | Pendente de autorização/execução | Somente leitura |
| Backup real LittleFS + segunda cópia + CRC | Pendente de autorização/execução | Somente leitura |
| Gravação EXP2 e rollback físico | **Proibidos nesta etapa** | Exigem autorização expressa |
| Calibração/ensaio metrológico com célula de 20 kg | **Não usar** | Célula suspeita |

## 9. Parecer à Coordenação

**Favorável à continuação da preparação técnica, não à gravação imediata.** A EXP2 apresenta evidências documentais suficientes de compilação-alvo e regressões nativas, e o fonte mantém a montagem LittleFS sem formatação automática. Entretanto, a segurança de atualização **não está demonstrada** enquanto não forem comprovados: partições reais da R1, backup bruto coerente, catálogo/CRC antigos, ativo de boot/OTA, compatibilidade dos binários de rollback e um método de gravação que atenda à política de preservação de partições.

**Classificações:** IMPLEMENTADO (EXP2); VALIDADO EM SOFTWARE (174 cenários reportados + manifesto verificado + compilação-alvo evidenciada); VALIDADO FISICAMENTE (EXP2): NÃO; PROCEDIMENTO DE BACKUP/ROLLBACK: PREPARADO, NÃO EXECUTADO.

**Próxima decisão a solicitar:** autorização somente de **leitura física não destrutiva** da Flash e inventário USB do firmware R1, sem upload. Após conferir as evidências, retornar à Coordenação para decidir, separadamente, sobre a EXP2.

### Referências externas de comando e arquitetura

- Espressif, *esptool: Basic Commands*: https://docs.espressif.com/projects/esptool/en/latest/esp32/esptool/basic-commands.html
- Espressif, *Arduino-ESP32 Partition Table*: https://github.com/espressif/arduino-esp32/blob/master/docs/en/tutorials/partition_table.rst
- Espressif, `LittleFS.h`, interface `begin(formatOnFail=false, ..., partitionLabel="spiffs")`: https://github.com/espressif/arduino-esp32/blob/master/libraries/LittleFS/src/LittleFS.h
