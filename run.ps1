param(
    [switch]$Foreground,
    [int]$Port = 8001
)

$env:PYTHONUNBUFFERED = "1"
$pythonCmd = if (Test-Path ".\.venv\Scripts\python.exe") {
    ".\.venv\Scripts\python.exe"
} else {
    "python"
}

Write-Host "AgroVision AI - iniciando na porta $Port"

if ($Foreground) {
    & $pythonCmd -m uvicorn app:app --reload --port $Port --host 127.0.0.1
} else {
    Start-Process -NoNewWindow -FilePath $pythonCmd `
        -ArgumentList "-m", "uvicorn", "app:app", "--reload", "--port", $Port, "--host", "127.0.0.1"
    Write-Host "Servidor iniciado: http://127.0.0.1:$Port"
    Write-Host "Painel:            http://127.0.0.1:$Port"
    Write-Host "Health:            http://127.0.0.1:$Port/health"
    Write-Host "Camera status:     http://127.0.0.1:$Port/camera/status"
    Write-Host "Eventos:           http://127.0.0.1:$Port/events"
    Write-Host "Agente status:     http://127.0.0.1:$Port/agent/status"
}