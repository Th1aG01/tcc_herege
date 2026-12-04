# CAL 01B — Verificação lógica R1 por USB (somente leitura)

**Escopo:** auditoria de metadados e blocos via USB JSON v2 em firmware oficial `0.17.1`.
Não altera código, partições, calibração, estado de ensaio nem arquivos. Não faz upload, erase, formatação ou reparo. Somente os comandos `IDENTIFICAR`, `STATUS`, `ESPACO`, `LISTAR_ENSAIOS`, `CONSULTAR_ENSAIO` e `LER_AMOSTRAS` estão presentes na lista permitida.

## Pré-condições

- Ignição e motor **fisicamente desconectados**, placa ociosa.
- Backups brutos da R1 preservados em local privado; não os copie para o ZIP nem para Git.
- Fechar **Monitor Serial da Arduino IDE** e **interface Python** antes de abrir a porta.
- Se a COM for diferente de COM3, ajustar o argumento `--porta`.
- PySerial instalado (`py -m pip install pyserial`). Este script é independente do app da bancada.
- Abrir o PowerShell na pasta do ZIP extraído.

## 1. Verificar somente o registro incompleto (primeiro)

```powershell
py .\verificar_littlefs_r1.py --porta COM3 --modo incompleto
```

Digitar `CONFIRMO_IGNICAO_DESCONECTADA` somente após conferir fisicamente.
A ferramenta identifica a sessão atual, verifica que o firmware é `0.17.1`, consulta o estado/ESPACO,
refaz o inventário por leitura e **confere as 90 amostras do arquivo incompleto** em blocos de até quatro.
Ela interrompe se houver erro de CRC informado pelo firmware, amostra inválida, mudança de contagem/revisão,
cursor incorreto, arquivo alterado ou estado diferente de `OCIOSO`.

## 2. Verificar todos os registros (somente se o passo 1 terminar aprovado)

```powershell
py .\verificar_littlefs_r1.py --porta COM3 --modo todos
```

Confere os blocos de todos os arquivos formato 3; o registro legado é mantido e marcado `NAO_VERIFICAVEL`, pois não suporta leitura de amostras pelo protocolo atual. A ferramenta não acessa nem tenta reparar o arquivo legado.

## Resultado

Somente o resumo textual `RESULTADO_*` e as linhas de progresso podem ser compartilhados, omitindo endereços pessoais ou dados privados. A ferramenta grava metadados e hashes das amostras reconstruídas em `EVIDENCIAS_PRIVADAS_R1` **localmente**, sem gravar amostras brutas do ensaio nesse JSON. Trate esse resumo como privado e mantenha-o fora do Git e de serviços públicos.

A ferramenta **não** compara os bytes da Flash com o backup e **não** demonstra que um rollback físico seja possível.
`hash_amostras_usb` é SHA-256 calculado sobre os valores e tempos retornados pelo firmware, não um hash de arquivo LittleFS.

**Se `RESULTADO_AUDITORIA=INTERROMPIDA`, parar e enviar o erro textual. Não reiniciar automaticamente e não efetuar qualquer escrita.**

## Verificacoes automatizadas da ferramenta

`test_offline.py` executa quatro testes simulados, incluindo 90/90 amostras sintéticas do incompleto, 3.452/3.452 amostras sintéticas no modo todos, registro legado não verificável, detecção de erro de CRC reportado e garantia da lista fechada de comandos. A execução local desses testes de software não implica que os arquivos reais passaram.

```powershell
py -m unittest -q test_offline
```
