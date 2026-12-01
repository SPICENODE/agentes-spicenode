<#
.SYNOPSIS
  Instala el mod SPICENODE para OpenCode (agentes, comandos y skills).

.EXAMPLE
  .\instalar.ps1                       # en el proyecto de la carpeta actual
  .\instalar.ps1 -Proyecto C:\mi\app   # en otro proyecto
  .\instalar.ps1 -Global               # para todos tus proyectos
  .\instalar.ps1 -Global -Desinstalar  # quitarlo
#>
param(
  [string]$Proyecto = (Get-Location).Path,
  [switch]$Global,
  [switch]$Desinstalar
)
$ErrorActionPreference = 'Stop'

$origen = Join-Path $PSScriptRoot '.opencode'
if (-not (Test-Path $origen)) { throw "No encuentro $origen. Ejecuta el script desde la carpeta de agentes-spicenode." }

if ($Global) {
  $destino = Join-Path $HOME '.config\opencode'
} else {
  if (-not (Test-Path $Proyecto)) { throw "La carpeta del proyecto no existe: $Proyecto" }
  $destino = Join-Path (Resolve-Path $Proyecto).Path '.opencode'
}

$skills = 'cavernicola', 'contexto-por-capas', 'fragmentacion', 'examen-proyecto'

if ($Desinstalar) {
  Get-ChildItem (Join-Path $destino 'agents') -Filter 'spice*.md' -ErrorAction SilentlyContinue | Remove-Item -Force
  Get-ChildItem (Join-Path $destino 'commands') -Filter 'sp-*.md' -ErrorAction SilentlyContinue | Remove-Item -Force
  foreach ($s in $skills) {
    $ruta = Join-Path $destino "skills\$s"
    if (Test-Path $ruta) { Remove-Item $ruta -Recurse -Force }
  }
  Write-Host "SPICENODE desinstalado de $destino" -ForegroundColor Yellow
  exit 0
}

foreach ($dir in 'agents', 'commands', 'skills') {
  New-Item -ItemType Directory -Force -Path (Join-Path $destino $dir) | Out-Null
}
Copy-Item (Join-Path $origen 'agents\spice*.md') (Join-Path $destino 'agents') -Force
Copy-Item (Join-Path $origen 'commands\sp-*.md') (Join-Path $destino 'commands') -Force
foreach ($s in $skills) {
  $ruta = Join-Path $destino "skills\$s"
  if (Test-Path $ruta) { Remove-Item $ruta -Recurse -Force }
  Copy-Item (Join-Path $origen "skills\$s") (Join-Path $destino 'skills') -Recurse -Force
}

$agentes = (Get-ChildItem (Join-Path $destino 'agents') -Filter 'spice*.md').Count
$comandos = (Get-ChildItem (Join-Path $destino 'commands') -Filter 'sp-*.md').Count
Write-Host ""
Write-Host "  SPICENODE instalado en $destino" -ForegroundColor Green
Write-Host "  $agentes agentes | $comandos comandos | $($skills.Count) skills"
Write-Host ""
Write-Host "  Siguiente paso: abre OpenCode en tu proyecto y escribe  /sp-inicio"
Write-Host ""
