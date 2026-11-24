# Build a release APK for Project 5.
# Usage: .\scripts\build-apk.ps1 [-ApiBaseUrl "http://10.0.2.2:8000"]

param(
    [string]$ApiBaseUrl = "http://10.0.2.2:8000"
)

$ErrorActionPreference = "Stop"
Set-Location (Join-Path $PSScriptRoot "..\flutter_app")
flutter pub get
flutter build apk --release --dart-define=API_BASE_URL=$ApiBaseUrl
Write-Host "APK: $(Join-Path (Get-Location) 'build\app\outputs\flutter-apk\app-release.apk')"
