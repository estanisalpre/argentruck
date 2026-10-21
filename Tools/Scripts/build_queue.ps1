# build_queue.ps1
# ARMADOR DESATENDIDO de regiones (D-053). Corre del lado de Windows: si se cierra VS Code o se
# cae WSL, sigue. Hace, región por región, los pasos del pipeline (en WSL, con wsl.exe) y las
# etapas de Unreal (una sesión del editor por etapa: poca memoria), anota lo hecho, retoma
# donde quedó, reintenta lo que se cae y deja un informe.
# Ejemplo:
#   powershell -ExecutionPolicy Bypass -File Tools\Scripts\build_queue.ps1 -Queue Tools\BuildQueue\701_arreglo.json
#   (desde WSL: Tools/Scripts/build_queue.sh Tools/BuildQueue/701_arreglo.json  -> lo lanza aparte)
# La cola (JSON):
#   {"name": "701_arreglo", "test": true,
#    "regions": [{"region": "rn8_pilar_pergamino", "pipeline": ["build_water", "build_fields"],
#                 "stages": ["towns", "water", "field", "globals"]}]}
# Salida en Saved\BuildQueue\: <name>.log (todo), <name>.state.json (lo hecho), <name>.report.md.
param(
    [Parameter(Mandatory = $true)][string]$Queue,
    [int]$Retries = 2,
    [int]$StageTimeoutMin = 120
)
$ErrorActionPreference = "Stop"
$Root = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
$UE = "C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe"
$Project = Join-Path $Root "ArgenTruck.uproject"
$QueuePath = if ([IO.Path]::IsPathRooted($Queue)) { $Queue } else { Join-Path $Root $Queue }
$Q = Get-Content -Raw -Encoding UTF8 $QueuePath | ConvertFrom-Json
$Out = Join-Path $Root "Saved\BuildQueue"
New-Item -ItemType Directory -Force -Path $Out | Out-Null
$LogFile = Join-Path $Out "$($Q.name).log"
$StateFile = Join-Path $Out "$($Q.name).state.json"
$ReportFile = Join-Path $Out "$($Q.name).report.md"
$LinuxRoot = "/mnt/c/Users/$env:USERNAME/Documents/Unreal Projects/ArgenTruck"

function Log([string]$msg) {
    $line = "[$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')] $msg"
    # Solo al archivo: si la ventana queda en "modo selección" (un clic adentro), escribir en
    # pantalla congela el script (le pasó a la cola 701_arreglo el 2026-10-19).
    Add-Content -Path $LogFile -Value $line -Encoding UTF8
}

# Lo hecho: { "rn8_pilar_pergamino:build_water": "2026-10-19 10:15:00", ... }
$State = @{}
if (Test-Path $StateFile) {
    (Get-Content -Raw -Encoding UTF8 $StateFile | ConvertFrom-Json).PSObject.Properties | ForEach-Object { $State[$_.Name] = $_.Value }
}
function Save-State { $State | ConvertTo-Json | Set-Content -Path $StateFile -Encoding UTF8 }
$Report = New-Object System.Collections.Generic.List[string]

# Cualquier Unreal Editor abierto (el del usuario incluido): al empezar, la cola no arranca si hay
# uno (ocupa la memoria). Cerrar a la fuerza, solo los que lanzó esta cola (por su número).
# Un "zombi" (terminó pero el driver de video no lo suelta: sigue en la lista, no se puede cerrar
# y se va recién al reiniciar Windows) no cuenta como abierto.
function Get-AnyEditor {
    Get-CimInstance Win32_Process -Filter "Name='UnrealEditor.exe'" | Where-Object {
        $proc = Get-Process -Id $_.ProcessId -ErrorAction SilentlyContinue
        $proc -and -not $proc.HasExited
    }
}
function Stop-Mine([System.Diagnostics.Process]$proc) {
    if ($proc -and -not $proc.HasExited) { Stop-Process -Id $proc.Id -Force -ErrorAction SilentlyContinue }
}

# Un paso del pipeline (Python en WSL). Ejemplo: Run-Pipeline "build_water" "rn8_pilar_pergamino".
function Run-Pipeline([string]$step, [string]$region) {
    # stderr se junta con la salida DENTRO de bash ("2>&1" en el comando): en Windows PowerShell,
    # una línea en stderr de un programa (un aviso, un traceback) con ErrorActionPreference = Stop
    # mata el armador en el acto, sin dejar rastro (le pasó a la cola 702_parana el 2026-10-20).
    $ErrorActionPreference = "Continue"
    $cmd = "cd '$LinuxRoot' && Tools/GeoPipeline/run.sh $step.py --region $region 2>&1"
    $output = & wsl.exe -e bash -lc $cmd
    $code = $LASTEXITCODE
    $output | ForEach-Object { Add-Content -Path $LogFile -Value "    $_" -Encoding UTF8 }
    return ($code -eq 0)
}

# Una etapa de Unreal: escribe job.json, abre el editor con build_stage.py y mira su log.
function Run-Stage([string]$stage, [string]$region) {
    @{ region = $region; stage = $stage } | ConvertTo-Json | Set-Content -Path (Join-Path $Out "job.json") -Encoding UTF8
    $stageLog = Join-Path $Out "$($Q.name)_$($region)_$stage.log"
    $script = (Join-Path $Root "Tools\EditorPython\build_stage.py") -replace '\\', '/'
    $argList = @("`"$Project`"", "-ExecutePythonScript=`"$script`"", "-unattended", "-nosplash", "-nop4", "-NoSound", "-abslog=`"$stageLog`"")
    $p = Start-Process -FilePath $UE -ArgumentList $argList -PassThru
    # Se espera al editor, mirando su log: a veces termina ("Log file closed") pero el proceso
    # queda colgado al cerrar. En ese caso se lo cierra a los 30 s (antes se esperaban 2 horas:
    # le pasó a la cola mvp_agua el 2026-10-19).
    $deadline = (Get-Date).AddMinutes($StageTimeoutMin)
    $closedAt = $null
    while (-not $p.HasExited) {
        Start-Sleep -Seconds 5
        if ((Get-Date) -gt $deadline) { Log "  la etapa $stage pasó los $StageTimeoutMin min: se cierra el editor a la fuerza"; break }
        if (-not $closedAt -and (Test-Path $stageLog) -and (Select-String -Path $stageLog -Pattern "Log file closed" -Quiet)) { $closedAt = Get-Date }
        if ($closedAt -and ((Get-Date) - $closedAt).TotalSeconds -gt 30) { Log "  el editor terminó pero quedó colgado al cerrar: se lo cierra"; break }
    }
    # Si quedó colgado al cerrar (ya guardó y escribió STAGE_DONE), ocupa memoria y hace caer al
    # siguiente: se lo cierra. Solo este, el que lanzó la cola.
    Start-Sleep -Seconds 5
    Stop-Mine $p
    if (-not (Test-Path $stageLog)) { return $false }
    $text = Get-Content -Raw -Encoding UTF8 $stageLog
    if ($text -match "Ran out of memory") { Log "  sin memoria (ver $stageLog)" }
    return ($text -match "STAGE_DONE")
}

# Repite un paso hasta $Retries veces más si sale mal; anota el resultado.
function Do-Step([string]$key, [scriptblock]$action) {
    if ($State.ContainsKey($key)) { Log "ya hecho: $key"; return $true }
    for ($try = 0; $try -le $Retries; $try++) {
        $t0 = Get-Date
        Log "empieza: $key (intento $($try + 1))"
        $ok = & $action
        $min = [math]::Round(((Get-Date) - $t0).TotalMinutes, 1)
        if ($ok) {
            $State[$key] = (Get-Date -Format 'yyyy-MM-dd HH:mm:ss'); Save-State
            Log "bien: $key ($min min)"; $Report.Add("| $key | bien | $min min | $($try + 1) |"); return $true
        }
        Log "MAL: $key ($min min)"
    }
    $Report.Add("| $key | **MAL** | - | $($Retries + 1) |")
    return $false
}

if (Get-AnyEditor) { Log "Hay un Unreal Editor abierto: cerralo y volvé a lanzar la cola."; exit 1 }
Log "=== Cola $($Q.name): $($Q.regions.Count) regiones ==="
$T0 = Get-Date
$failed = $false
foreach ($r in $Q.regions) {
    $region = $r.region
    foreach ($step in @($r.pipeline)) {
        if (-not $step) { continue }
        if (-not (Do-Step "$($region):$step" { Run-Pipeline $step $region })) { $failed = $true; break }
    }
    if ($failed) { break }   # sin sus datos, las etapas de Unreal no tienen sentido
    foreach ($stage in @($r.stages)) {
        if (-not $stage) { continue }
        if (-not (Do-Step "$($region):unreal:$stage" { Run-Stage $stage $region })) { $failed = $true; break }
    }
    if ($failed) { break }
}

# Prueba de la provincia (con la partida del usuario respaldada y devuelta).
if (-not $failed -and $Q.test) {
    $save = Join-Path $Root "Saved\SaveGames\Partida_L_BuenosAires.sav"
    $backup = Join-Path $Root "Saved\SaveBackup\Partida_L_BuenosAires_usuario.sav"
    New-Item -ItemType Directory -Force -Path (Split-Path $backup) | Out-Null
    if (Test-Path $save) { Copy-Item $save $backup -Force }
    $tmp = Join-Path $env:TEMP "argentruck"; New-Item -ItemType Directory -Force -Path $tmp | Out-Null
    Copy-Item (Join-Path $Root "Tools\EditorPython\capture_province.py") $tmp -Force
    $testLog = Join-Path $Out "$($Q.name)_prueba.log"
    $py = ((Join-Path $tmp "capture_province.py") -replace '\\', '/')
    $p = Start-Process -FilePath $UE -ArgumentList @("`"$Project`"", "-ExecCmds=`"py $py`"", "-unattended", "-nosplash", "-nop4", "-NoSound", "-abslog=`"$testLog`"") -PassThru
    $null = $p.WaitForExit(30 * 60 * 1000)
    Start-Sleep -Seconds 5
    Stop-Mine $p
    if (Test-Path $backup) { Copy-Item $backup $save -Force }
    $res = (Select-String -Path $testLog -Pattern "PROVCAP" -ErrorAction SilentlyContinue | ForEach-Object { $_.Line -replace '^.*LogPython: ', '' })
    $Report.Add(""); $Report.Add("## Prueba de la provincia"); $Report.Add("")
    $res | ForEach-Object { $Report.Add("- $_") }
    Log "prueba: $(($res | Select-Object -Last 1))"
}

$total = [math]::Round(((Get-Date) - $T0).TotalMinutes, 1)
$head = @("# Cola $($Q.name)", "", "Terminó $(Get-Date -Format 'yyyy-MM-dd HH:mm') en $total min. " + $(if ($failed) { "**Con fallas** (se paró en la primera que no salió)." } else { "Todo bien." }), "",
          "| Paso | Resultado | Tiempo | Intentos |", "|---|---|---|---|")
($head + $Report) | Set-Content -Path $ReportFile -Encoding UTF8
Log "=== Fin: $total min. Informe: $ReportFile ==="
if ($failed) { exit 1 }
