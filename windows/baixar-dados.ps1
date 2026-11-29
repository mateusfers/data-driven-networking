# Copia os experimentos (.tar.gz) do nó col (dentro da GNS3 VM) para a pasta dados/ do repositório.
#   .\baixar-dados.ps1 -GNS3VM 192.168.x.y
# O IP da GNS3 VM aparece na tela azul da própria VM (no VMware) e no GNS3 (Servers Summary).
# Usuário/senha padrão da GNS3 VM: gns3 / gns3 (o scp vai pedir a senha).
param(
    [Parameter(Mandatory = $true)][string]$GNS3VM,
    [string]$Usuario = "gns3",
    [switch]$Consolidar
)
$raiz = Split-Path -Parent $PSScriptRoot
$destino = Join-Path $raiz "dados"
New-Item -ItemType Directory -Force -Path $destino | Out-Null

# O diretório persistente /opt/pibic/data do container col fica dentro do projeto GNS3:
#   /opt/gns3/projects/<projeto>/project-files/docker/<nó>/opt/pibic/data/runs/*.tar.gz
$remoto = "/opt/gns3/projects/*/project-files/docker/*/opt/pibic/data/runs/*.tar.gz"
Write-Host "Copiando $remoto de $Usuario@$GNS3VM para $destino ..." -ForegroundColor Cyan
scp -o StrictHostKeyChecking=accept-new "${Usuario}@${GNS3VM}:$remoto" "$destino\"
if ($LASTEXITCODE -ne 0) {
    Write-Host "Falhou. Se for permissão, rode na GNS3 VM: sudo chmod -R a+rX /opt/gns3/projects" -ForegroundColor Yellow
    exit 1
}
Get-ChildItem $destino -Filter *.tar.gz | Sort-Object LastWriteTime | Format-Table Name, Length, LastWriteTime

if ($Consolidar) {
    Push-Location $raiz
    Get-ChildItem $destino -Filter *.tar.gz | ForEach-Object { python -m pibic.consolidar $_.FullName }
    Pop-Location
}
