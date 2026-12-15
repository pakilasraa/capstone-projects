# Build a release APK for Project 3.
# Usage: .\scripts\build-apk.ps1 [-ApiBaseUrl "http://10.0.2.2:8000/api"]
# Builds against the Vercel server unless -ApiBaseUrl is given.

param(
    [string]$ApiBaseUrl = "https://project-3-internship-ojt.vercel.app/api"
)

$ErrorActionPreference = "Stop"
Set-Location (Join-Path $PSScriptRoot "..\mobile")
flutter pub get
flutter build apk --release --dart-define=API_BASE_URL=$ApiBaseUrl
if ($LASTEXITCODE -ne 0) {
    throw "flutter build apk failed with exit code $LASTEXITCODE"
}
$apk = Join-Path (Get-Location) "build\app\outputs\flutter-apk\app-release.apk"
if (-not (Test-Path $apk)) {
    throw "APK was not produced at $apk"
}
Write-Host "APK: $apk"
