<#
.SYNOPSIS
  Instalador unico de SPICENODE. Detecta que asistentes tienes (OpenCode, Claude Code, Codex)
  e instala el metodo en cada uno.

.EXAMPLE
  .\instalar.ps1 -Global                      # todas las herramientas detectadas, para todos tus proyectos
  .\instalar.ps1 -Global -Tema -Ajustes       # ademas: tema en OpenCode y barra de estado en Claude Code
  .\instalar.ps1 -Proyecto C:\mi\app          # solo en un proyecto
  .\instalar.ps1 -Global -Solo claude,codex   # elegir herramientas
  .\instalar.ps1 -Global -Actualizar          # descargar la ultima version y reinstalar
  .\instalar.ps1 -Global -Desinstalar         # quitarlo de todas
#>
param(
  [string]$Proyecto = (Get-Location).Path,
  [switch]$Global,
  [string[]]$Solo,
  [switch]$Todas,
  [switch]$Tema,
  [switch]$Ajustes,
  [switch]$Actualizar,
  [switch]$Desinstalar
)
$ErrorActionPreference = 'Stop'

$codexHome = if ($env:CODEX_HOME) { $env:CODEX_HOME } else { Join-Path $HOME '.codex' }
$herramientas = [ordered]@{
  opencode = @{ nombre = 'OpenCode';    comando = 'opencode'; carpeta = (Join-Path $HOME '.config\opencode') }
  claude   = @{ nombre = 'Claude Code'; comando = 'claude';   carpeta = (Join-Path $HOME '.claude') }
  codex    = @{ nombre = 'Codex';       comando = 'codex';    carpeta = $codexHome }
}

if ($Actualizar) {
  Write-Host "Descargando la ultima version..."
  git -C $PSScriptRoot pull --ff-only
  if ($LASTEXITCODE -ne 0) { throw "No se pudo actualizar el repositorio. Revisa si tienes cambios locales en $PSScriptRoot." }
}

# Que herramientas instalar
if ($Solo) {
  $elegidas = @($Solo | ForEach-Object { $_ -split ',' } | ForEach-Object { $_.Trim().ToLower() } | Where-Object { $_ })
  foreach ($h in $elegidas) {
    if (-not $herramientas.Contains($h)) { throw "Herramienta desconocida: $h. Usa opencode, claude o codex." }
  }
} elseif ($Todas) {
  $elegidas = @($herramientas.Keys)
} else {
  $elegidas = @($herramientas.Keys | Where-Object {
      $h = $herramientas[$_]
      (Get-Command $h.comando -ErrorAction SilentlyContinue) -or (Test-Path $h.carpeta)
    })
}

Write-Host ""
Write-Host "  SPICENODE" -ForegroundColor Red
foreach ($clave in $herramientas.Keys) {
  $h = $herramientas[$clave]
  $marca = if ($elegidas -contains $clave) { '[x]' } else { '[ ]' }
  $detalle = if (Get-Command $h.comando -ErrorAction SilentlyContinue) { 'detectado' } elseif (Test-Path $h.carpeta) { 'configuracion encontrada' } else { 'no encontrado' }
  Write-Host ("  {0} {1,-12} {2}" -f $marca, $h.nombre, $detalle)
}
Write-Host ""

if (-not $elegidas) {
  Write-Host "No he encontrado OpenCode, Claude Code ni Codex." -ForegroundColor Yellow
  Write-Host "Instala alguno, o fuerza la instalacion con -Todas o -Solo opencode,claude,codex."
  exit 1
}

$resultado = [ordered]@{}
foreach ($clave in $elegidas) {
  $script = Join-Path $PSScriptRoot "$clave\instalar.ps1"
  $parametros = @{}
  if ($Global) { $parametros.Global = $true } else { $parametros.Proyecto = $Proyecto }
  if ($Desinstalar) { $parametros.Desinstalar = $true }
  if ($Tema -and $clave -eq 'opencode') { $parametros.Tema = $true }
  if ($Ajustes -and $clave -eq 'claude') { $parametros.Ajustes = $true }

  Write-Host "---- $($herramientas[$clave].nombre) ----" -ForegroundColor Cyan
  try {
    & $script @parametros
    $resultado[$clave] = 'ok'
  } catch {
    Write-Host "  Error: $($_.Exception.Message)" -ForegroundColor Red
    $resultado[$clave] = 'error'
  }
}

Write-Host "---- Resumen ----" -ForegroundColor Cyan
foreach ($clave in $resultado.Keys) {
  $color = if ($resultado[$clave] -eq 'ok') { 'Green' } else { 'Red' }
  Write-Host ("  {0,-12} {1}" -f $herramientas[$clave].nombre, $resultado[$clave]) -ForegroundColor $color
}
if (-not $Desinstalar) {
  Write-Host ""
  Write-Host "  Primer paso en tu proyecto:  /sp-inicio  (en Codex:  `$sp-inicio)"
}
Write-Host ""
if ($resultado.Values -contains 'error') { exit 1 }
