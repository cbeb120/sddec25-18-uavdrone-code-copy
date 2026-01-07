# startup_script.ps1
# make sure to run ./startup.ps1 in ../sddec25-18/webapp

# Get the directory where this script is located
$scriptDir = $PSScriptRoot

Write-Host "Starting setup from script directory: $scriptDir"

# --- CLIENT ---
Write-Host "Opening client in a new window..."
Start-Process powershell -ArgumentList "-NoExit", "-Command", "Set-Location '$scriptDir\client'; npm install; Write-Host 'Client dependencies installed.'; npm start"

Write-Host "Client window started. You can close it anytime to stop the client."

# --- SERVER ---
Write-Host "Opening server in a new window..."
Start-Process powershell -ArgumentList "-NoExit", "-Command", "Set-Location '$scriptDir\server'; Write-Host 'Starting server...'; node server.js"

Write-Host "Server window started. You can close it anytime to stop the server."

Write-Host "Startup script finished. Both client and server are running in separate windows."