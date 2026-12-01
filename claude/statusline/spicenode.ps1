# Barra de estado SPICENODE para Claude Code (Windows).
# Muestra la marca, el contexto usado y si hay un relevo pendiente o falta /sp-inicio.
$ErrorActionPreference = 'SilentlyContinue'
[Console]::OutputEncoding = New-Object System.Text.UTF8Encoding($false)
$entrada = [Console]::In.ReadToEnd() | ConvertFrom-Json

$dir = $entrada.workspace.current_dir
if (-not $dir) { $dir = $entrada.cwd }
if (-not $dir) { $dir = (Get-Location).Path }
$uso = $entrada.context_window.used_percentage

$e = [char]27
$rojo = "$e[38;2;229;57;79m"; $gris = "$e[38;2;166;158;155m"; $ambar = "$e[38;2;240;176;58m"; $fin = "$e[0m"
$rombo = [char]0x25C6; $punto = [char]0x00B7

$linea = "$rojo$rombo SPICENODE$fin"
if ($null -ne $uso) {
  $entero = [int][math]::Floor([double]$uso)
  $color = $gris
  if ($entero -ge 50) { $color = $ambar }
  if ($entero -ge 75) { $color = $rojo }
  $linea += " $gris$punto$fin ${color}contexto $entero%$fin"
}
$relevo = Join-Path $dir 'docs\RELEVO.md'
if ((Test-Path $relevo) -and -not ((Get-Content $relevo -Raw) -match '(?i)sin relevo pendiente')) {
  $linea += " $gris$punto$fin ${ambar}relevo pendiente$fin"
} elseif (-not (Test-Path (Join-Path $dir 'AGENTS.md')) -or -not (((Get-Content (Join-Path $dir 'AGENTS.md') -Raw) -replace '(?s)<!-- spicenode:inicio -->.*?<!-- spicenode:fin -->', '').Trim())) {
  $linea += " $gris$punto$fin $rojo/sp-inicio$fin"
}
Write-Output $linea
