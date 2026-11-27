# Start all three services, each in its own PowerShell window.

$root = $PSScriptRoot

Start-Process powershell -WorkingDirectory "$root\services\clients" -ArgumentList "-NoExit", "-Command", "python -m uvicorn main:app --port 8001"
Start-Process powershell -WorkingDirectory "$root\services\clinic"  -ArgumentList "-NoExit", "-Command", "python -m uvicorn main:app --port 8002"
Start-Process powershell -WorkingDirectory "$root\services\report"  -ArgumentList "-NoExit", "-Command", "python -m uvicorn main:app --port 8003"

Write-Host ""
Write-Host "Site:    http://127.0.0.1:8003/"
Write-Host "Clients: http://127.0.0.1:8001/docs"
Write-Host "Clinic:  http://127.0.0.1:8002/docs"
Write-Host "Report:  http://127.0.0.1:8003/docs"
Write-Host ""
Write-Host "Three new windows were opened. Close them to stop the services."
