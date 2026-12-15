# Build a release APK for Project 5.
# Usage: .\scripts\build-apk.ps1 [-ApiBaseUrl "https://project-5-document-request.vercel.app"]

param(
    [string]$ApiBaseUrl = "https://project-5-document-request.vercel.app"
)

$ErrorActionPreference = "Stop"
Set-Location (Join-Path $PSScriptRoot "..\flutter_app")
flutter pub get
flutter build apk --release --dart-define=API_BASE_URL=$ApiBaseUrl
Write-Host "APK: $(Join-Path (Get-Location) 'build\app\outputs\flutter-apk\app-release.apk')"
