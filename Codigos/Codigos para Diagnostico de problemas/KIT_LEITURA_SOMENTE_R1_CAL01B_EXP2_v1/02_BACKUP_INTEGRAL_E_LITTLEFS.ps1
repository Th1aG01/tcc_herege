# TCC / CAL 01B EXP2 - FASE 2, SOMENTE LEITURA DE FLASH (R1)
# Execute APENAS se fase 1 terminou com RESULTADO_LAYOUT=COINCIDENTE.
param([string]$Porta = 'COM3')
$ErrorActionPreference = 'Stop'
$esptool = Join-Path $env:LOCALAPPDATA 'Arduino15\packages\esp32\tools\esptool_py\5.3.1\esptool.exe'
$csv = Join-Path $PSScriptRoot 'default.csv'
$analisador = Join-Path $PSScriptRoot 'validar_backup_offline.py'
$privado = Join-Path $PSScriptRoot 'EVIDENCIAS_PRIVADAS_R1'
$tabela = Join-Path $privado 'tabela_particoes_R1_0x8000.bin'
$inteiro = Join-Path $privado 'flash_R1_integral_A.bin'
$fs = Join-Path $privado 'littlefs_R1_leitura_B.bin'

try {
    if (!(Test-Path -LiteralPath $esptool -PathType Leaf)) { throw 'esptool 5.3.1 nao encontrado' }
    if (!(Test-Path -LiteralPath $tabela -PathType Leaf)) { throw 'Leia e confira a tabela na fase 1 antes de continuar' }
    if (!(Get-Command python -ErrorAction SilentlyContinue)) { throw 'python nao localizado no PATH' }
    Write-Host 'A fase 2 le todo o chip (4 MB) e compara com uma segunda leitura do LittleFS (1.408 KiB).'
    Write-Host 'Mantenha ignicao fisicamente desconectada, placa ociosa, fonte e cabo USB estaveis.'
    $confirmacao=Read-Host 'Digite CONFIRMO_IGNICAO_DESCONECTADA para autorizar apenas LEITURA'
    if ($confirmacao -cne 'CONFIRMO_IGNICAO_DESCONECTADA') { throw 'Cancelado pelo operador' }
    python $analisador --tabela $tabela --csv $csv
    if ($LASTEXITCODE -ne 0) { throw 'Tabela diferente/invalida; PARAR' }
    if ((Test-Path -LiteralPath $inteiro) -or (Test-Path -LiteralPath $fs)) {
        throw 'Existe backup anterior; nao sobrescrever. Arquive-o antes de iniciar outro.'
    }
    & $esptool --chip esp32 --port $Porta --baud 115200 read-flash 0x0 0x400000 $inteiro
    if ($LASTEXITCODE -ne 0) { throw 'Erro na leitura integral; PARAR' }
    if ((Get-Item -LiteralPath $inteiro).Length -ne 4194304) { throw 'Tamanho do dump integral errado; PARAR' }
    python $analisador --flash $inteiro --csv $csv
    if ($LASTEXITCODE -ne 5) { throw 'A analise do dump integral nao informou apenas a segunda leitura pendente; PARAR' }
    & $esptool --chip esp32 --port $Porta --baud 115200 read-flash 0x290000 0x160000 $fs
    if ($LASTEXITCODE -ne 0) { throw 'Erro ao ler o LittleFS isolado; PARAR' }
    python $analisador --flash $inteiro --csv $csv --littlefs $fs
    if ($LASTEXITCODE -ne 0) { throw 'Backups divergentes ou invalidos; PARAR' }
    Get-FileHash -Algorithm SHA256 -LiteralPath $inteiro
    Get-FileHash -Algorithm SHA256 -LiteralPath $fs
    Write-Host 'BACKUP BRUTO CONFERIDO BYTE A BYTE. Ainda falta inventario/logica dos ensaios e teste de restaurabilidade.' -ForegroundColor Green
    Write-Host 'Guarde os binarios apenas em local privado, com copia redundante fora do Git.'
} catch {
    Write-Host "INTERROMPIDO: $($_.Exception.Message)" -ForegroundColor Red
    exit 1
}
