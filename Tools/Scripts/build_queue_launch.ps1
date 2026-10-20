# build_queue_launch.ps1
# Lanza el armador (build_queue.ps1) SUELTO, creado por WMI: así no queda colgado de la terminal
# que lo pidió. Con Start-Process quedaba dentro del "grupo" de procesos de VS Code / WSL y se
# cortaba en silencio al recargar VS Code (le pasó a la cola 702_parana el 2026-10-20).
# Ejemplo: build_queue_launch.ps1 -Queue C:\...\Tools\BuildQueue\702_parana.json
param([Parameter(Mandatory = $true)][string]$Queue)
$runner = Join-Path $PSScriptRoot "build_queue.ps1"
$cmd = "powershell.exe -NoProfile -ExecutionPolicy Bypass -File `"$runner`" -Queue `"$Queue`""
# Ventana oculta (ShowWindow = 0).
$startup = New-CimInstance -ClassName Win32_ProcessStartup -ClientOnly -Property @{ ShowWindow = [uint16]0 }
$r = Invoke-CimMethod -ClassName Win32_Process -MethodName Create -Arguments @{ CommandLine = $cmd; ProcessStartupInformation = $startup }
if ($r.ReturnValue -ne 0) { Write-Output "No se pudo lanzar el armador (WMI devolvió $($r.ReturnValue))"; exit 1 }
Write-Output "Armador lanzado (proceso $($r.ProcessId))."
