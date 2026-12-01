<#
.SYNOPSIS
  Instala el mod SPICENODE para OpenCode: agentes, comandos, skills, tema y plugin de interfaz.

.EXAMPLE
  .\instalar.ps1 -Global -Tema          # para todos tus proyectos y activa el tema
  .\instalar.ps1 -Global                # para todos tus proyectos
  .\instalar.ps1 -Proyecto C:\mi\app    # solo en un proyecto
  .\instalar.ps1 -Global -Actualizar    # descarga la ultima version y reinstala
  .\instalar.ps1 -Global -Desinstalar   # quitarlo
#>
param(
  [string]$Proyecto = (Get-Location).Path,
  [switch]$Global,
  [switch]$Tema,
  [switch]$Actualizar,
  [switch]$Desinstalar
)
$ErrorActionPreference = 'Stop'

if ($Actualizar) {
  Write-Host "Descargando la ultima version..."
  git -C $PSScriptRoot pull --ff-only
  if ($LASTEXITCODE -ne 0) { throw "No se pudo actualizar el repositorio. Revisa si tienes cambios locales en $PSScriptRoot." }
}

$origen = Join-Path $PSScriptRoot '.opencode'
if (-not (Test-Path $origen)) { throw "No encuentro $origen. Ejecuta el script desde la carpeta de agentes-spicenode." }

$configGlobal = Join-Path $HOME '.config\opencode'
if ($Global) {
  $destino = $configGlobal
} else {
  if (-not (Test-Path $Proyecto)) { throw "La carpeta del proyecto no existe: $Proyecto" }
  $destino = Join-Path (Resolve-Path $Proyecto).Path '.opencode'
}

$skills = 'cavernicola', 'contexto-por-capas', 'fragmentacion', 'examen-proyecto'

function Remove-Mod {
  Get-ChildItem (Join-Path $destino 'agents') -Filter 'spice*.md' -ErrorAction SilentlyContinue | Remove-Item -Force
  Get-ChildItem (Join-Path $destino 'commands') -Filter 'sp-*.md' -ErrorAction SilentlyContinue | Remove-Item -Force
  foreach ($s in $skills) {
    $ruta = Join-Path $destino "skills\$s"
    if (Test-Path $ruta) { Remove-Item $ruta -Recurse -Force }
  }
  $plugin = Join-Path $destino 'plugins\spicenode'
  if (Test-Path $plugin) { Remove-Item $plugin -Recurse -Force }
  $temaArchivo = Join-Path $destino 'themes\spicenode.json'
  if (Test-Path $temaArchivo) { Remove-Item $temaArchivo -Force }
}

if ($Desinstalar) {
  Remove-Mod
  Write-Host "SPICENODE desinstalado de $destino" -ForegroundColor Yellow
  Write-Host "Si activaste el tema, cambia de tema con /themes en OpenCode."
  exit 0
}

Remove-Mod
foreach ($dir in 'agents', 'commands', 'skills', 'themes', 'plugins') {
  New-Item -ItemType Directory -Force -Path (Join-Path $destino $dir) | Out-Null
}
Copy-Item (Join-Path $origen 'agents\spice*.md') (Join-Path $destino 'agents') -Force
Copy-Item (Join-Path $origen 'commands\sp-*.md') (Join-Path $destino 'commands') -Force
foreach ($s in $skills) {
  Copy-Item (Join-Path $origen "skills\$s") (Join-Path $destino 'skills') -Recurse -Force
}
Copy-Item (Join-Path $origen 'themes\spicenode.json') (Join-Path $destino 'themes') -Force
Copy-Item (Join-Path $origen 'plugins\spicenode') (Join-Path $destino 'plugins') -Recurse -Force

$mensajeTema = "Tema: activalo en OpenCode con /themes -> spicenode"
if ($Tema) {
  # La eleccion de tema vive en el cli.json global de OpenCode.
  New-Item -ItemType Directory -Force -Path $configGlobal | Out-Null
  $cli = Join-Path $configGlobal 'cli.json'
  if (Test-Path $cli) {
    $json = Get-Content $cli -Raw -Encoding UTF8 | ConvertFrom-Json
  } else {
    $json = New-Object PSObject
  }
  $valor = New-Object PSObject -Property @{ name = 'spicenode'; mode = 'dark' }
  if ($json.PSObject.Properties.Name -contains 'theme') { $json.theme = $valor }
  else { $json | Add-Member -NotePropertyName theme -NotePropertyValue $valor }
  $texto = $json | ConvertTo-Json -Depth 20
  [System.IO.File]::WriteAllText($cli, $texto, (New-Object System.Text.UTF8Encoding($false)))
  $mensajeTema = "Tema: spicenode activado en $cli"
}

$agentes = (Get-ChildItem (Join-Path $destino 'agents') -Filter 'spice*.md').Count
$comandos = (Get-ChildItem (Join-Path $destino 'commands') -Filter 'sp-*.md').Count
Write-Host ""
Write-Host "  SPICENODE instalado en $destino" -ForegroundColor Green
Write-Host "  $agentes agentes | $comandos comandos | $($skills.Count) skills | tema | plugin de interfaz"
Write-Host "  $mensajeTema"
Write-Host ""
Write-Host "  Siguiente paso: abre OpenCode en tu proyecto y escribe  /sp-inicio"
Write-Host ""
