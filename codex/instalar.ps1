<#
.SYNOPSIS
  Instala el mod SPICENODE para Codex: skills ($sp-...), subagentes y reglas del metodo en AGENTS.md.

.EXAMPLE
  .\instalar.ps1 -Global                 # para todos tus proyectos (recomendado)
  .\instalar.ps1 -Proyecto C:\mi\app     # solo en un proyecto
  .\instalar.ps1 -Global -Actualizar     # descarga la ultima version y reinstala
  .\instalar.ps1 -Global -Desinstalar    # quitarlo
#>
param(
  [string]$Proyecto = (Get-Location).Path,
  [switch]$Global,
  [switch]$Actualizar,
  [switch]$Desinstalar
)
$ErrorActionPreference = 'Stop'

if ($Actualizar) {
  Write-Host "Descargando la ultima version..."
  git -C $PSScriptRoot pull --ff-only
  if ($LASTEXITCODE -ne 0) { throw "No se pudo actualizar el repositorio. Revisa si tienes cambios locales en $PSScriptRoot." }
}

$codexHome = if ($env:CODEX_HOME) { $env:CODEX_HOME } else { Join-Path $HOME '.codex' }
if ($Global) {
  $skillsDestino = Join-Path $HOME '.agents\skills'
  $agentesDestino = Join-Path $codexHome 'agents'
  $agentsMd = Join-Path $codexHome 'AGENTS.md'
} else {
  if (-not (Test-Path $Proyecto)) { throw "La carpeta del proyecto no existe: $Proyecto" }
  $raiz = (Resolve-Path $Proyecto).Path
  $skillsDestino = Join-Path $raiz '.agents\skills'
  $agentesDestino = Join-Path $raiz '.codex\agents'
  $agentsMd = Join-Path $raiz 'AGENTS.md'
}

$skills = Get-ChildItem (Join-Path $PSScriptRoot 'skills') -Directory | ForEach-Object { $_.Name }
$inicio = '<!-- spicenode:inicio -->'
$fin = '<!-- spicenode:fin -->'

function Remove-Bloque([string]$texto) {
  $patron = '(?s)\r?\n?' + [regex]::Escape($inicio) + '.*?' + [regex]::Escape($fin) + '\r?\n?'
  return [regex]::Replace($texto, $patron, "`n").TrimEnd()
}

function Remove-Mod {
  foreach ($s in $skills) {
    $ruta = Join-Path $skillsDestino $s
    if (Test-Path $ruta) { Remove-Item $ruta -Recurse -Force }
  }
  Get-ChildItem $agentesDestino -Filter 'spice-*.toml' -ErrorAction SilentlyContinue | Remove-Item -Force
  if (Test-Path $agentsMd) {
    $texto = Remove-Bloque (Get-Content $agentsMd -Raw -Encoding UTF8)
    if ($texto) { [System.IO.File]::WriteAllText($agentsMd, "$texto`n", (New-Object System.Text.UTF8Encoding($false))) }
    else { Remove-Item $agentsMd -Force }
  }
}

if ($Desinstalar) {
  Remove-Mod
  Write-Host "SPICENODE desinstalado (skills en $skillsDestino, agentes en $agentesDestino, bloque de $agentsMd)" -ForegroundColor Yellow
  exit 0
}

Remove-Mod
New-Item -ItemType Directory -Force -Path $skillsDestino, $agentesDestino | Out-Null
foreach ($s in $skills) { Copy-Item (Join-Path $PSScriptRoot "skills\$s") $skillsDestino -Recurse -Force }
Copy-Item (Join-Path $PSScriptRoot 'agents\spice-*.toml') $agentesDestino -Force

$bloque = Get-Content (Join-Path $PSScriptRoot 'AGENTS.spicenode.md') -Raw -Encoding UTF8
$actual = if (Test-Path $agentsMd) { Get-Content $agentsMd -Raw -Encoding UTF8 } else { '' }
$nuevo = if ($actual.Trim()) { "$($actual.TrimEnd())`n`n$bloque" } else { $bloque }
New-Item -ItemType Directory -Force -Path (Split-Path $agentsMd) | Out-Null
[System.IO.File]::WriteAllText($agentsMd, $nuevo, (New-Object System.Text.UTF8Encoding($false)))

$agentes = (Get-ChildItem $agentesDestino -Filter 'spice-*.toml').Count
Write-Host ""
Write-Host "  SPICENODE instalado para Codex" -ForegroundColor Green
Write-Host "  $($skills.Count) skills en $skillsDestino"
Write-Host "  $agentes subagentes en $agentesDestino"
Write-Host "  Reglas del metodo en $agentsMd"
Write-Host ""
Write-Host '  Siguiente paso: abre Codex en tu proyecto y escribe  $sp-inicio'
Write-Host ""
