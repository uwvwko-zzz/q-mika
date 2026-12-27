$ErrorActionPreference='Stop'
Set-Location $PSScriptRoot
$py='.\.pack\Scripts\python.exe'
if (!(Test-Path $py)) { python -m venv .pack }
& $py -m pip install --disable-pip-version-check pyinstaller PyQt5==5.15.11 imageio-ffmpeg numpy
if ($LASTEXITCODE) { throw 'Dependencies failed' }
$bank = Get-Item -LiteralPath Mika-v12.dat -ErrorAction SilentlyContinue
$inputs = @(Get-ChildItem -LiteralPath clips -Filter '*.webm' -File) + @(Get-Item freeze_frames.py)
if (!$bank -or ($inputs | Where-Object { $_.LastWriteTimeUtc -gt $bank.LastWriteTimeUtc })) {
    & $py freeze_frames.py
    if ($LASTEXITCODE) { throw 'Frame export failed' }
}
& $py -m PyInstaller --noconfirm --windowed --onedir --name Mika --icon Mika.ico --exclude-module imageio_ffmpeg pet.py
if ($LASTEXITCODE) { throw 'Build failed' }
Copy-Item Mika-v12.dat -Destination dist/Mika/Mika.dat
Copy-Item Mika.ico -Destination dist/Mika
New-Item -ItemType Directory -Force -Path dist/Mika/skins | Out-Null
Copy-Item skins/kitty.png,skins/snow.png -Destination dist/Mika/skins
