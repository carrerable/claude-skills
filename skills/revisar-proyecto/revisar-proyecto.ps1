# Revisa un proyecto de cliente SIN ejecutar nada de él y da un semáforo.
# Uso: powershell -File revisar-proyecto.ps1 -Origen <carpeta | archivo.zip | URL de git> [-Sandbox]
#   Salida: 0 = VERDE, 1 = AMARILLO, 2 = ROJO, 3 = error del script.
#   El proyecto queda en %USERPROFILE%\cuarentena\<nombre>-<fecha>\codigo y el reporte en ...\reporte.md
param(
  [Parameter(Mandatory = $true)][string]$Origen,
  [switch]$Sandbox,        # si sale VERDE, abre Windows Sandbox con la copia
  [switch]$ConRed          # el sandbox con internet (solo si hace falta npm/pip install)
)
$ErrorActionPreference = 'Stop'
$Herr = Split-Path -Parent $MyInvocation.MyCommand.Path

# --- 1. Copia a cuarentena ---------------------------------------------------
$nombre = ([IO.Path]::GetFileNameWithoutExtension($Origen.TrimEnd('/', '\')) -replace '[^\w.-]', '_')
$base = Join-Path $env:USERPROFILE ("cuarentena\{0}-{1}" -f $nombre, (Get-Date -Format 'yyyyMMdd-HHmmss'))
$dir = Join-Path $base 'codigo'
New-Item -ItemType Directory -Force $dir | Out-Null

$hallazgos = New-Object System.Collections.Generic.List[object]
function Hallazgo($nivel, $que, $donde) {
  $hallazgos.Add([pscustomobject]@{ Nivel = $nivel; Que = $que; Donde = $donde })
}

try {
  if ($Origen -match '^(https?|git|ssh)://|^git@') {
    # Sin hooks, sin submódulos, sin LFS: clonar no ejecuta código del repo
    & git -c core.hooksPath=NUL -c filter.lfs.smudge= -c filter.lfs.process= -c protocol.file.allow=never `
      clone --depth 1 --no-recurse-submodules --quiet $Origen $dir 2>&1 | Out-Null
    if ($LASTEXITCODE) { throw "git clone falló ($LASTEXITCODE)" }
  } elseif ($Origen -match '\.zip$') {
    Add-Type -AssemblyName System.IO.Compression.FileSystem
    $zip = [IO.Compression.ZipFile]::OpenRead((Resolve-Path $Origen))
    try {
      $raiz = [IO.Path]::GetFullPath($dir) + '\'
      foreach ($e in $zip.Entries) {
        $dest = [IO.Path]::GetFullPath((Join-Path $dir $e.FullName))
        if (-not $dest.StartsWith($raiz, [StringComparison]::OrdinalIgnoreCase)) {
          Hallazgo 'ROJO' 'El zip intenta escribir fuera de su carpeta (path traversal)' $e.FullName; continue
        }
        if ($e.FullName.EndsWith('/')) { New-Item -ItemType Directory -Force $dest | Out-Null; continue }
        New-Item -ItemType Directory -Force (Split-Path $dest) | Out-Null
        [IO.Compression.ZipFileExtensions]::ExtractToFile($e, $dest, $true)
      }
    } finally { $zip.Dispose() }
  } elseif ($Origen -match '\.(rar|7z|tar|gz|tgz)$') {
    throw 'Formato no soportado. Pide un .zip o el enlace del repo dentro de la plataforma.'
  } else {
    if (-not (Test-Path $Origen -PathType Container)) { throw "No existe: $Origen" }
    robocopy $Origen $dir /E /NFL /NDL /NJH /NJS /NP /R:0 /W:0 | Out-Null
    if ($LASTEXITCODE -ge 8) { throw "robocopy falló ($LASTEXITCODE)" }
  }
} catch {
  if ($_.Exception.Message -match 'password|encrypted|contraseña') {
    Hallazgo 'ROJO' 'Zip protegido con contraseña: técnica típica para esconder malware del antivirus' $Origen
  } else { Write-Host "ERROR: $($_.Exception.Message)"; exit 3 }
}

# Las herramientas externas escriben avisos en stderr; no deben cortar la revisión
$ErrorActionPreference = 'Continue'
$archivos = @(Get-ChildItem $dir -Recurse -Force -File -ErrorAction SilentlyContinue)
function Rel($p) { $p.Substring($dir.Length + 1) }

# --- 2. Windows Defender -----------------------------------------------------
$mp = "$env:ProgramFiles\Windows Defender\MpCmdRun.exe"
if (Test-Path $mp) {
  $salida = & $mp -Scan -ScanType 3 -File $dir 2>&1 | Out-String
  if ($LASTEXITCODE -eq 2) { Hallazgo 'ROJO' "Windows Defender detectó amenazas: $(($salida -split "`n" | Select-String 'Threat|found' | Select -First 3) -join ' / ')" '-' }
  elseif ($LASTEXITCODE -ne 0) { Hallazgo 'AMARILLO' "Defender no terminó el escaneo (código $LASTEXITCODE)" '-' }
  # Si Defender ya borró algo al extraer, faltan archivos respecto al zip
} else { Hallazgo 'AMARILLO' 'No se encontró Windows Defender' '-' }

# --- 3. Archivos que no deberían venir en un proyecto -------------------------
$rojoExt = '\.(scr|pif|hta|vbs|vbe|wsf|lnk|cpl|msc|jse|reg|iso|img|vhd|vhdx)$'
$amarilloExt = '\.(exe|dll|msi|jar|com|sys|bat|cmd|ps1|psm1|sh|apk|appimage|deb|node)$'
foreach ($f in $archivos) {
  $r = Rel $f.FullName
  if ($r -match '(^|\\)(node_modules|\.git)\\') { continue }
  if ($f.Name -match '\.(pdf|docx?|xlsx?|jpg|png|txt|zip)\.(exe|scr|bat|cmd|js|vbs|lnk)$') { Hallazgo 'ROJO' 'Doble extensión (archivo disfrazado)' $r }
  elseif ($f.Name -match $rojoExt) { Hallazgo 'ROJO' "Tipo de archivo peligroso ($($f.Extension))" $r }
  elseif ($f.Name -match $amarilloExt) { Hallazgo 'AMARILLO' "Ejecutable o script ($($f.Extension)): revisar antes de correr" $r }
  if ($f.Extension -eq '.pth') { Hallazgo 'ROJO' 'Archivo .pth: Python lo ejecuta solo al arrancar' $r }
}
if (Test-Path (Join-Path $dir 'node_modules')) { Hallazgo 'AMARILLO' 'Trae node_modules: bórralo y reinstala desde el lockfile, nunca uses el que mandan' 'node_modules' }

# --- 4. Cosas que se ejecutan solas (instalar, abrir carpeta, git) ------------
foreach ($pj in $archivos | Where-Object { $_.Name -eq 'package.json' -and (Rel $_.FullName) -notmatch '(^|\\)node_modules\\' }) {
  try { $json = Get-Content $pj.FullName -Raw | ConvertFrom-Json } catch { continue }
  if ($json.scripts) {
    foreach ($k in 'preinstall', 'install', 'postinstall', 'prepare', 'prepublish', 'preuninstall') {
      $v = $json.scripts.$k
      if ($v) {
        if ($v -match 'curl|wget|https?://|powershell|pwsh|node\s+-e|base64|\|\s*(ba)?sh|iex|bitsadmin|certutil') { Hallazgo 'ROJO' "Script '$k' descarga o ejecuta algo al instalar: $v" (Rel $pj.FullName) }
        else { Hallazgo 'AMARILLO' "Script '$k' corre solo al instalar: $v" (Rel $pj.FullName) }
      }
    }
  }
  foreach ($sec in 'dependencies', 'devDependencies', 'optionalDependencies') {
    if ($json.$sec) {
      $json.$sec.PSObject.Properties | Where-Object { $_.Value -match '^(https?:|git\+|git:|github:|file:)' } |
        ForEach-Object { Hallazgo 'AMARILLO' "Dependencia fuera de npm: $($_.Name) -> $($_.Value)" (Rel $pj.FullName) }
    }
  }
}
foreach ($f in $archivos | Where-Object { $_.Name -eq '.npmrc' }) {
  if ((Get-Content $f.FullName -Raw) -match 'registry\s*=\s*(?!https://registry\.npmjs\.org)') { Hallazgo 'AMARILLO' '.npmrc apunta a otro registro de paquetes' (Rel $f.FullName) }
}
foreach ($f in $archivos | Where-Object { $_.FullName -match '\\\.vscode\\(tasks|settings|launch)\.json$' }) {
  $t = Get-Content $f.FullName -Raw
  if ($t -match '"runOn"\s*:\s*"folderOpen"') { Hallazgo 'ROJO' 'Tarea de VS Code que corre sola al abrir la carpeta (ataque conocido de "entrevistas falsas")' (Rel $f.FullName) }
  if ($t -match 'allowAutomaticTasks|terminal\.integrated\.(shell|profiles|env)') { Hallazgo 'AMARILLO' 'Ajustes de VS Code que cambian la terminal o permiten tareas automáticas' (Rel $f.FullName) }
}
foreach ($f in $archivos | Where-Object { $_.Name -in 'setup.py', 'conftest.py', '__init__.py' -and (Rel $_.FullName) -notmatch '(^|\\)(node_modules|\.venv|venv)\\' }) {
  if (Select-String -Path $f.FullName -Pattern 'urllib|requests\.(get|post)|subprocess|os\.system|exec\(|eval\(|base64' -Quiet) {
    Hallazgo $(if ($f.Name -eq 'setup.py') { 'ROJO' } else { 'AMARILLO' }) "$($f.Name) hace red o ejecuta comandos (corre al instalar o al importar)" (Rel $f.FullName)
  }
}
$gitDir = Join-Path $dir '.git'
if (Test-Path $gitDir) {
  Get-ChildItem (Join-Path $gitDir 'hooks') -File -ErrorAction SilentlyContinue | Where-Object { $_.Name -notlike '*.sample' } |
    ForEach-Object { Hallazgo 'ROJO' "Hook de git activo: se ejecuta con cualquier comando git" ".git\hooks\$($_.Name)" }
  $cfg = Join-Path $gitDir 'config'
  if ((Test-Path $cfg) -and (Select-String -Path $cfg -Pattern 'fsmonitor|hooksPath|sshCommand|askpass|pager|editor|\[filter' -Quiet)) {
    Hallazgo 'ROJO' '.git/config define comandos que git ejecutaría' '.git\config'
  }
}

# --- 5. Código ofuscado, robo de datos y red sospechosa -----------------------
$reglas = @(
  @('ROJO', 'eval sobre texto decodificado', 'eval\s*\(\s*(atob|Buffer\.from|unescape|decodeURIComponent|String\.fromCharCode)'),
  @('ROJO', 'Function() sobre texto decodificado', '(new\s+)?Function\s*\(\s*(atob|Buffer\.from)'),
  @('ROJO', 'Código ofuscado (obfuscator.io)', '_0x[0-9a-f]{4,6}\b.*_0x[0-9a-f]{4,6}\b'),
  @('ROJO', 'Cadena larga de fromCharCode', 'fromCharCode\(\s*(\d+\s*,\s*){20,}'),
  @('ROJO', 'Texto en hexadecimal largo', '(\\x[0-9a-fA-F]{2}){40,}'),
  @('ROJO', 'Código escondido a la derecha con espacios', '\S[ \t]{150,}\S'),
  @('ROJO', 'PowerShell codificado o descarga y ejecución', '(powershell|pwsh)(\.exe)?\s[^\n]*-(e|ec|enc|encodedcommand)\s|DownloadString|DownloadFile|Invoke-Expression|\biex\s*\(|curl[^\n|]*\|\s*(ba)?sh|wget[^\n|]*\|\s*(ba)?sh|certutil\s+-urlcache|bitsadmin'),
  @('ROJO', 'Lee datos del navegador, wallets o llaves', 'Login Data|Local State|Local Extension Settings|nkbihfbeogaeaoehlefnkodbefgpgknn|bfnaelmomeimhlpmgjnjophhpkkoljpa|Exodus[\\/]|\.ssh[\\/]id_|keychain-db|Telegram Desktop|discord[\\/]Local Storage'),
  @('ROJO', 'Manda datos a Discord o Telegram', 'discord(app)?\.com/api/webhooks|api\.telegram\.org/bot'),
  @('ROJO', 'Conexión a una IP directa', 'https?://(?!127\.\d{1,3}\.\d{1,3}\.\d{1,3}(?![\d.])|0\.0\.0\.0(?![\d.]))\d{1,3}(\.\d{1,3}){3}(:\d+)?'),
  @('ROJO', 'Descarga desde servicios de pegado o túneles', 'pastebin\.com|paste\.ee|hastebin|ngrok(-free)?\.(io|app)|trycloudflare\.com|transfer\.sh|file\.io/|anonfiles|ipfs\.io'),
  @('AMARILLO', 'Ejecuta comandos del sistema', 'child_process|execSync|spawnSync|subprocess\.(Popen|run|call)|os\.system\(|Runtime\.getRuntime\(\)\.exec'),
  @('AMARILLO', 'Bloque base64 muy largo', '(?<!base64,)[A-Za-z0-9+/]{400,}={0,2}'),
  @('AMARILLO', 'Descarga código de GitHub en crudo', 'raw\.githubusercontent\.com|gist\.githubusercontent\.com')
)
$extTexto = '\.(js|cjs|mjs|jsx|ts|tsx|json|py|ps1|psm1|sh|bat|cmd|php|rb|go|java|cs|html?|vue|svelte|yml|yaml|toml|ini|cfg|env|md|txt|xml|config|gradle|kts)$|^(Dockerfile|Makefile|\.npmrc|\.env.*)$'
$dominios = @{}
foreach ($f in $archivos) {
  $r = Rel $f.FullName
  if ($r -match '(^|\\)(node_modules|\.git|dist|build|\.next)\\' -or $f.Length -gt 2MB -or ($f.Name -notmatch $extTexto)) { continue }
  $esMin = $f.Name -match '\.min\.(js|css)$'
  foreach ($regla in $reglas) {
    if ($esMin -and $regla[1] -match 'base64|espacios') { continue }
    $m = Select-String -Path $f.FullName -Pattern $regla[2] -AllMatches -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($m) {
      $txt = $m.Line.Trim(); if ($txt.Length -gt 120) { $txt = $txt.Substring(0, 120) + '…' }
      Hallazgo $regla[0] "$($regla[1]): ``$($txt -replace '`', "'")``" "${r}:$($m.LineNumber)"
    }
  }
  if (-not $esMin) {
    $larga = Select-String -Path $f.FullName -Pattern '^.{3000,}$' -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($larga -and $f.Extension -in '.js', '.ts', '.py', '.cjs', '.mjs') { Hallazgo 'AMARILLO' 'Línea de más de 3000 caracteres en un archivo que no es .min' "${r}:$($larga.LineNumber)" }
  }
  Select-String -Path $f.FullName -Pattern 'https?://([a-z0-9.-]+\.[a-z]{2,})' -AllMatches -ErrorAction SilentlyContinue |
    ForEach-Object { $_.Matches } | ForEach-Object { $dominios[$_.Groups[1].Value.ToLower()] = 1 }
}

# --- 6. Secretos (gitleaks) y dependencias vulnerables -----------------------
$gl = Get-Command gitleaks -ErrorAction SilentlyContinue
if (-not $gl) { $gl = Get-ChildItem "$env:LOCALAPPDATA\Microsoft\WinGet\Packages" -Recurse -Filter gitleaks.exe -ErrorAction SilentlyContinue | Select-Object -First 1 }
if ($gl) {
  $glRep = Join-Path $base 'gitleaks.json'
  $glExe = if ($gl.Source) { $gl.Source } else { $gl.FullName }
  & $glExe dir $dir --report-format json --report-path $glRep --no-banner --exit-code 0 2>&1 | Out-Null
  if (Test-Path $glRep) {
    # El pipeline desenrolla el arreglo; un "[]" vacío no debe contar como hallazgo
    $sec = @(Get-Content $glRep -Raw | ConvertFrom-Json | ForEach-Object { $_ } | Where-Object { $_.RuleID })
    foreach ($s in $sec | Select-Object -First 15) { Hallazgo 'AMARILLO' "Secreto expuesto ($($s.RuleID)): pídele al cliente que lo rote" "$(($s.File -replace '/', '\').Replace($dir + '\', '')):$($s.StartLine)" }
  }
} else { Hallazgo 'INFO' 'gitleaks no instalado: no se buscaron secretos' '-' }

$venv = "$env:LOCALAPPDATA\seguridad-venv\Scripts"
foreach ($lock in $archivos | Where-Object { $_.Name -eq 'package-lock.json' -and (Rel $_.FullName) -notmatch 'node_modules' }) {
  Push-Location $lock.DirectoryName
  try {
    # --package-lock-only lee el lockfile y consulta npm; no instala ni corre nada del proyecto
    $a = (& npm audit --package-lock-only --json --ignore-scripts 2>$null | Out-String) | ConvertFrom-Json
    $v = $a.metadata.vulnerabilities
    if ($v.critical -or $v.high) { Hallazgo 'AMARILLO' "npm audit: $($v.critical) críticas, $($v.high) altas" (Rel $lock.FullName) }
    elseif ($v) { Hallazgo 'INFO' "npm audit: $($v.moderate) moderadas, $($v.low) bajas" (Rel $lock.FullName) }
  } catch { Hallazgo 'INFO' 'npm audit no pudo leer el lockfile' (Rel $lock.FullName) } finally { Pop-Location }
}
if (-not ($archivos | Where-Object Name -eq 'package-lock.json') -and ($archivos | Where-Object Name -eq 'package.json')) {
  Hallazgo 'INFO' 'Sin package-lock.json: no se auditaron dependencias npm' '-'
}
foreach ($req in $archivos | Where-Object { $_.Name -like 'requirements*.txt' }) {
  if (Test-Path "$venv\pip-audit.exe") {
    # --disable-pip --no-deps: no instala nada (instalar ejecutaría setup.py del cliente)
    $o = & "$venv\pip-audit.exe" -r $req.FullName --disable-pip --no-deps --format json 2>$null | Out-String
    try {
      $n = @((ConvertFrom-Json $o).dependencies | Where-Object { $_.vulns.Count }).Count
      if ($n) { Hallazgo 'AMARILLO' "pip-audit: $n paquetes con vulnerabilidades" (Rel $req.FullName) }
    } catch { Hallazgo 'INFO' 'pip-audit necesita versiones fijas (==) para auditar sin instalar' (Rel $req.FullName) }
  }
}
if (Test-Path "$venv\semgrep.exe") {
  $sgRep = Join-Path $base 'semgrep.json'
  $env:PYTHONUTF8 = '1'
  & "$venv\semgrep.exe" scan --config p/default --metrics off --quiet --json --output $sgRep --exclude node_modules --exclude .git $dir 2>&1 | Out-Null
  if (Test-Path $sgRep) {
    $res = @((Get-Content $sgRep -Raw | ConvertFrom-Json).results)
    $altos = @($res | Where-Object { $_.extra.severity -eq 'ERROR' })
    if ($altos.Count) { Hallazgo 'AMARILLO' "semgrep: $($altos.Count) problemas graves de seguridad en el código (detalle en semgrep.json)" '-' }
    elseif ($res.Count) { Hallazgo 'INFO' "semgrep: $($res.Count) avisos menores" '-' }
  } else { Hallazgo 'INFO' 'semgrep no generó reporte' '-' }
}

# --- 7. Veredicto y reporte ---------------------------------------------------
$comunes = '^(.*\.)?(github\.com|githubusercontent\.com|npmjs\.(org|com)|nodejs\.org|w3\.org|schema\.org|json-schema\.org|mozilla\.org|google(apis)?\.com|gstatic\.com|microsoft\.com|python\.org|pypi\.org|stripe\.com|vercel\.(com|app)|nextjs\.org|reactjs\.org|react\.dev|tailwindcss\.com|example\.(com|org)|localhost|apache\.org|opensource\.org|typescriptlang\.org|eslint\.org|jsdelivr\.net|unpkg\.com|cloudflare\.com|fonts\.googleapis\.com)$'
$raros = @($dominios.Keys | Where-Object { $_ -notmatch $comunes } | Sort-Object)
$nivel = if ($hallazgos.Nivel -contains 'ROJO') { 'ROJO' } elseif ($hallazgos.Nivel -contains 'AMARILLO') { 'AMARILLO' } else { 'VERDE' }
$accion = @{
  ROJO     = 'NO abrir, NO instalar, NO correr. Denunciar al usuario en la plataforma, bloquearlo y borrar la carpeta de cuarentena.'
  AMARILLO = 'Revisar a mano cada punto amarillo. Si todo tiene explicación, correrlo solo dentro de Windows Sandbox.'
  VERDE    = 'Sin señales de malware. Aun así, la primera instalación y ejecución se hacen en Windows Sandbox.'
}[$nivel]
$md = @("# Revisión de seguridad: $nombre", '', "- Fecha: $(Get-Date -Format 'yyyy-MM-dd HH:mm')", "- Origen: ``$Origen``", "- Copia en cuarentena: ``$dir``", "- Archivos revisados: $($archivos.Count)", '', "## Veredicto: $nivel", '', $accion, '')
foreach ($n in 'ROJO', 'AMARILLO', 'INFO') {
  $h = @($hallazgos | Where-Object Nivel -eq $n)
  if ($h.Count) { $md += "## $n ($($h.Count))", ''; $md += $h | ForEach-Object { "- $($_.Que) — ``$($_.Donde)``" }; $md += '' }
}
if ($raros.Count) { $md += "## Dominios a los que apunta el código ($($raros.Count))", '', 'Ninguno se visitó. Revisa que tengan que ver con el proyecto.', ''; $md += $raros | Select-Object -First 40 | ForEach-Object { "- $_" } }
$rep = Join-Path $base 'reporte.md'
[IO.File]::WriteAllLines($rep, [string[]]$md, [Text.UTF8Encoding]::new($false))

Write-Host "VEREDICTO: $nivel"
Write-Host $accion
Write-Host "ROJO: $(@($hallazgos | ? Nivel -eq 'ROJO').Count)  AMARILLO: $(@($hallazgos | ? Nivel -eq 'AMARILLO').Count)  INFO: $(@($hallazgos | ? Nivel -eq 'INFO').Count)"
Write-Host "REPORTE: $rep"

# VERDE: la copia en cuarentena queda aprobada para el hook revisar-codigo-ajeno
if ($nivel -eq 'VERDE') {
  $lista = Join-Path $env:USERPROFILE '.claude\hooks\carpetas-propias.txt'
  if (Test-Path $lista) {
    Add-Content -Path $lista -Value $dir -Encoding UTF8
    Write-Host "APROBADA: $dir"
  }
}

if ($Sandbox) {
  if ($nivel -eq 'ROJO') { Write-Host 'Sandbox NO abierto: el veredicto es ROJO.' }
  else { & (Join-Path $Herr 'abrir-sandbox.ps1') -Carpeta $dir -ConRed:$ConRed }
}
exit @{ VERDE = 0; AMARILLO = 1; ROJO = 2 }[$nivel]
