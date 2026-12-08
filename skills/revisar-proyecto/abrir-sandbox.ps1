# Abre Windows Sandbox con un proyecto de cliente: Windows desechable que se borra al cerrarlo.
# Uso: powershell -File abrir-sandbox.ps1 -Carpeta <ruta> [-ConRed]
#   - El proyecto, Node y Python entran en SOLO LECTURA; adentro se copian a C:\trabajo.
#   - Sin red por defecto. -ConRed solo para npm/pip install (el sandbox ve internet y tu red local).
#   - Sin portapapeles, micrófono, cámara ni impresoras: nada sale del sandbox.
param(
  [Parameter(Mandatory = $true)][string]$Carpeta,
  [switch]$ConRed
)
$ErrorActionPreference = 'Stop'
$exe = "$env:windir\System32\WindowsSandbox.exe"
if (-not (Test-Path $exe)) {
  Write-Host 'Windows Sandbox no está activado. Para activarlo (una sola vez), abre PowerShell como administrador y corre:'
  Write-Host '  Enable-WindowsOptionalFeature -Online -FeatureName Containers-DisposableClientVM -All'
  Write-Host 'Luego reinicia la PC.'
  exit 4
}
$Carpeta = (Resolve-Path $Carpeta).Path
$aux = Join-Path $env:TEMP "sandbox-aux-$(Get-Random)"
New-Item -ItemType Directory -Force $aux | Out-Null

$nodeCmd = Get-Command node -ErrorAction SilentlyContinue
$node = if ($nodeCmd) { Get-Item (Split-Path $nodeCmd.Source) } else { $null }
$nodeDir = if ($node -and $node.Target) { @($node.Target)[0] } elseif ($node) { $node.FullName } else { $null }
$py = Get-Command python -ErrorAction SilentlyContinue
$pyDir = if ($py) { Split-Path $py.Source } else { $null }
$U = 'C:\Users\WDAGUtilityAccount\Desktop'

# Script de inicio dentro del sandbox
$ini = @"
@echo off
robocopy "$U\proyecto-solo-lectura" C:\trabajo /E /NFL /NDL /NJH /NJS >nul
setx PATH "%PATH%;$U\node;$U\python;$U\python\Scripts" >nul
start "" explorer C:\trabajo
start "" cmd /k "cd /d C:\trabajo && set PATH=%PATH%;$U\node;$U\python;$U\python\Scripts && echo Proyecto copiado en C:\trabajo. Todo se borra al cerrar el sandbox. && echo Instala con: npm ci --ignore-scripts   (o)   python -m venv .venv"
"@
[IO.File]::WriteAllText((Join-Path $aux 'inicio.cmd'), $ini, [Text.Encoding]::ASCII)

function Mapa($host_, $nombre) {
  "    <MappedFolder><HostFolder>$host_</HostFolder><SandboxFolder>$U\$nombre</SandboxFolder><ReadOnly>true</ReadOnly></MappedFolder>"
}
$mapas = @((Mapa $Carpeta 'proyecto-solo-lectura'), (Mapa $aux 'aux'))
if ($nodeDir) { $mapas += Mapa $nodeDir 'node' }
if ($pyDir) { $mapas += Mapa $pyDir 'python' }

$wsb = @"
<Configuration>
  <Networking>$(if ($ConRed) { 'Enable' } else { 'Disable' })</Networking>
  <vGPU>Disable</vGPU>
  <ClipboardRedirection>Disable</ClipboardRedirection>
  <AudioInput>Disable</AudioInput>
  <VideoInput>Disable</VideoInput>
  <PrinterRedirection>Disable</PrinterRedirection>
  <ProtectedClient>Enable</ProtectedClient>
  <MemoryInMB>4096</MemoryInMB>
  <MappedFolders>
$($mapas -join "`n")
  </MappedFolders>
  <LogonCommand><Command>$U\aux\inicio.cmd</Command></LogonCommand>
</Configuration>
"@
$archivo = Join-Path $aux 'proyecto.wsb'
[IO.File]::WriteAllText($archivo, $wsb, [Text.UTF8Encoding]::new($false))
Write-Host "Abriendo Windows Sandbox (red: $(if ($ConRed) { 'SÍ' } else { 'NO' }))..."
Start-Process $archivo
