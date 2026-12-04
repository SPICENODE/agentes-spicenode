<#
.SYNOPSIS
  Instala el mod SPICENODE para Claude Code: subagentes, comandos, skills, estilo de salida y barra de estado.

.EXAMPLE
  .\instalar.ps1 -Global -Ajustes        # para todos tus proyectos + barra de estado, estilo y bloqueos de Git
  .\instalar.ps1 -Global                 # solo los archivos
  .\instalar.ps1 -Proyecto C:\mi\app     # solo en un proyecto
  .\instalar.ps1 -Global -Actualizar     # descarga la ultima version y reinstala
  .\instalar.ps1 -Global -Desinstalar    # quitarlo
#>
param(
  [string]$Proyecto = (Get-Location).Path,
  [switch]$Global,
  [switch]$Ajustes,
  [switch]$Actualizar,
  [switch]$Desinstalar
)
$ErrorActionPreference = 'Stop'

if ($Actualizar) {
  Write-Host "Descargando la ultima version..."
  git -C $PSScriptRoot pull --ff-only
  if ($LASTEXITCODE -ne 0) { throw "No se pudo actualizar el repositorio. Revisa si tienes cambios locales en $PSScriptRoot." }
}

if ($Global) {
  $destino = Join-Path $HOME '.claude'
} else {
  if (-not (Test-Path $Proyecto)) { throw "La carpeta del proyecto no existe: $Proyecto" }
  $destino = Join-Path (Resolve-Path $Proyecto).Path '.claude'
}
$skills = 'cavernicola', 'contexto-por-capas', 'fragmentacion', 'examen-proyecto'

function Remove-Mod {
  Get-ChildItem (Join-Path $destino 'agents') -Filter 'spice-*.md' -ErrorAction SilentlyContinue | Remove-Item -Force
  Get-ChildItem (Join-Path $destino 'commands') -Filter 'sp-*.md' -ErrorAction SilentlyContinue | Remove-Item -Force
  foreach ($s in $skills) {
    $ruta = Join-Path $destino "skills\$s"
    if (Test-Path $ruta) { Remove-Item $ruta -Recurse -Force }
  }
  foreach ($ruta in (Join-Path $destino 'output-styles\spicenode.md'), (Join-Path $destino 'spicenode')) {
    if (Test-Path $ruta) { Remove-Item $ruta -Recurse -Force }
  }
}

if ($Desinstalar) {
  Remove-Mod
  # Quita de settings.json la barra de estado y el estilo SPICENODE (solo si son los nuestros).
  $ajustesRuta = Join-Path $destino 'settings.json'
  if (Test-Path $ajustesRuta) {
    $json = Get-Content $ajustesRuta -Raw -Encoding UTF8 | ConvertFrom-Json
    $cambiado = $false
    if ($json.PSObject.Properties.Name -contains 'statusLine' -and "$($json.statusLine.command)" -match 'spicenode') {
      $json.PSObject.Properties.Remove('statusLine'); $cambiado = $true
    }
    if ($json.PSObject.Properties.Name -contains 'outputStyle' -and $json.outputStyle -eq 'SPICENODE') {
      $json.PSObject.Properties.Remove('outputStyle'); $cambiado = $true
    }
    if ($cambiado) {
      [System.IO.File]::WriteAllText($ajustesRuta, ($json | ConvertTo-Json -Depth 20), (New-Object System.Text.UTF8Encoding($false)))
      Write-Host "Barra de estado y estilo SPICENODE quitados de $ajustesRuta"
    }
  }
  Write-Host "SPICENODE desinstalado de $destino" -ForegroundColor Yellow
  exit 0
}

Remove-Mod
foreach ($dir in 'agents', 'commands', 'skills', 'output-styles', 'spicenode') {
  New-Item -ItemType Directory -Force -Path (Join-Path $destino $dir) | Out-Null
}
Copy-Item (Join-Path $PSScriptRoot 'agents\spice-*.md') (Join-Path $destino 'agents') -Force
Copy-Item (Join-Path $PSScriptRoot 'commands\sp-*.md') (Join-Path $destino 'commands') -Force
foreach ($s in $skills) { Copy-Item (Join-Path $PSScriptRoot "skills\$s") (Join-Path $destino 'skills') -Recurse -Force }
Copy-Item (Join-Path $PSScriptRoot 'output-styles\spicenode.md') (Join-Path $destino 'output-styles') -Force
Copy-Item (Join-Path $PSScriptRoot 'statusline\*') (Join-Path $destino 'spicenode') -Force

$mensaje = "Ajustes: anade -Ajustes para la barra de estado, el estilo SPICENODE y el bloqueo de comandos Git peligrosos."
if ($Ajustes) {
  $ajustesRuta = Join-Path $destino 'settings.json'
  $copia = ''
  if (Test-Path $ajustesRuta) {
    Copy-Item $ajustesRuta "$ajustesRuta.bak" -Force
    $copia = ' (copia del anterior en settings.json.bak)'
    $json = Get-Content $ajustesRuta -Raw -Encoding UTF8 | ConvertFrom-Json
  } else {
    $json = New-Object PSObject
  }
  $script = (Join-Path $destino 'spicenode\spicenode.ps1') -replace '\\', '/'
  $estado = New-Object PSObject -Property ([ordered]@{ type = 'command'; command = "powershell -NoProfile -ExecutionPolicy Bypass -File `"$script`""; padding = 0 })
  $bloqueos = @('Bash(git push --force:*)', 'Bash(git push -f:*)', 'Bash(git reset --hard:*)', 'Bash(git clean -f:*)')

  if (-not ($json.PSObject.Properties.Name -contains 'permissions')) { $json | Add-Member -NotePropertyName permissions -NotePropertyValue (New-Object PSObject) }
  $actuales = @()
  if ($json.permissions.PSObject.Properties.Name -contains 'deny') { $actuales = @($json.permissions.deny) }
  $nuevos = [object[]](@($actuales + $bloqueos) | Select-Object -Unique)
  if ($json.permissions.PSObject.Properties.Name -contains 'deny') { $json.permissions.deny = $nuevos }
  else { $json.permissions | Add-Member -NotePropertyName deny -NotePropertyValue $nuevos }

  foreach ($par in @(@('statusLine', $estado), @('outputStyle', 'SPICENODE'))) {
    if ($json.PSObject.Properties.Name -contains $par[0]) { $json.($par[0]) = $par[1] }
    else { $json | Add-Member -NotePropertyName $par[0] -NotePropertyValue $par[1] }
  }
  $texto = $json | ConvertTo-Json -Depth 20
  [System.IO.File]::WriteAllText($ajustesRuta, $texto, (New-Object System.Text.UTF8Encoding($false)))
  $mensaje = "Ajustes aplicados en $ajustesRuta$copia"
}

Write-Host ""
Write-Host "  SPICENODE instalado en $destino" -ForegroundColor Green
Write-Host "  5 subagentes | 11 comandos | 4 skills | estilo SPICENODE | barra de estado"
Write-Host "  $mensaje"
Write-Host ""
Write-Host "  Siguiente paso: abre Claude Code en tu proyecto y escribe  /sp-inicio"
Write-Host ""
