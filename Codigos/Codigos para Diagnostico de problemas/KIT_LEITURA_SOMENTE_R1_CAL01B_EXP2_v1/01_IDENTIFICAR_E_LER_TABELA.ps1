# TCC / CAL 01B EXP2 - FASE 1, SOMENTE LEITURA DE FLASH (R1)
# Nao contem nenhum comando de gravacao, apagamento ou formatacao.
param([string]$Porta = 'COM3')
$ErrorActionPreference = 'Stop'
$esptool = Join-Path $env:LOCALAPPDATA 'Arduino15\packages\esp32\tools\esptool_py\5.3.1\esptool.exe'
$csv = Join-Path $PSScriptRoot 'default.csv'
$analisador = Join-Path $PSScriptRoot 'validar_backup_offline.py'
$privado = Join-Path $PSScriptRoot 'EVIDENCIAS_PRIVADAS_R1'

try {
    if (!(Test-Path -LiteralPath $esptool -PathType Leaf)) { throw "esptool 5.3.1 nao localizado em: $esptool" }
    if (!(Test-Path -LiteralPath $csv)) { throw "default.csv ausente" }
    if (!(Get-Command python -ErrorAction SilentlyContinue)) { throw 'python nao localizado no PATH' }
    Write-Host 'REQUISITOS: ignicao fisicamente desconectada, sem motor, ESP32 ocioso, Monitor Serial/GUI fechados.'
    $confirmacao = Read-Host 'Digite CONFIRMO_IGNICAO_DESCONECTADA para autorizar leituras nesta sessao'
    if ($confirmacao -cne 'CONFIRMO_IGNICAO_DESCONECTADA') { throw 'Operacao cancelada pelo operador' }
    New-Item -Path $privado -ItemType Directory -Force | Out-Null
    $flashIdLog = Join-Path $privado '01_flash_id_R1.log'
    & $esptool --chip esp32 --port $Porta --baud 115200 flash-id 2>&1 | Tee-Object -FilePath $flashIdLog
    if ($LASTEXITCODE -ne 0) { throw 'Falha ao consultar flash-id; PARAR' }
    $flashIdTexto = Get-Content -LiteralPath $flashIdLog -Raw
    if ($flashIdTexto -notmatch 'Detected flash size:\s*4\s*MB') { throw 'Capacidade de flash nao confirmada como 4 MB; PARAR' }
    $tabela = Join-Path $privado 'tabela_particoes_R1_0x8000.bin'
    if (Test-Path -LiteralPath $tabela) { throw 'Backup da tabela ja existe. Nao sera sobrescrito. Arquive-o em local seguro antes de repetir.' }
    & $esptool --chip esp32 --port $Porta --baud 115200 read-flash 0x8000 0x1000 $tabela
    if ($LASTEXITCODE -ne 0) { throw 'Erro na leitura da tabela; PARAR' }
    if ((Get-Item -LiteralPath $tabela).Length -ne 4096) { throw 'Tamanho da tabela invalido; PARAR' }
    python $analisador --tabela $tabela --csv $csv
    if ($LASTEXITCODE -ne 0) { throw 'Tabela divergente/invalida; NAO executar a fase 2' }
    Write-Host 'FASE 1 APROVADA. Nao executar fase 2 se houver qualquer inconsistencia nao esclarecida.' -ForegroundColor Green
    Write-Host 'Compartilhe somente o texto da verificacao, sem enviar o arquivo .bin.'
} catch {
    Write-Host "INTERROMPIDO: $($_.Exception.Message)" -ForegroundColor Red
    exit 1
}
