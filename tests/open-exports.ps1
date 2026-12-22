# Opens with Windows itself what tests/test_exports.py took from the site: each size of each icon, and the ZIP.
# Then compiles and runs the Win32 code with the Iodine font.
param([Parameter(Mandatory)][string]$Folder, [Parameter(Mandatory)][string]$Font)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing
Add-Type -TypeDefinition @'
using System;
using System.Runtime.InteropServices;
public static class Icons {
    [DllImport("user32.dll", CharSet = CharSet.Unicode, EntryPoint = "LoadImageW")]
    public static extern IntPtr LoadImage(IntPtr module, string name, uint type, int width, int height, uint flags);
    [DllImport("user32.dll")]
    public static extern bool DestroyIcon(IntPtr icon);
}
'@
$made = Get-Content (Join-Path $Folder 'made.json') -Raw | ConvertFrom-Json

$icons = @($made | Where-Object kind -eq 'ico')
if ($icons.Count -lt 5) { throw "only $($icons.Count) icons" }
foreach ($one in $icons) {
    $path = Convert-Path (Join-Path $Folder $one.file)
    foreach ($size in 16, 20, 24, 32, 40, 48, 64, 256) {
        $handle = [Icons]::LoadImage([IntPtr]::Zero, $path, 1, $size, $size, 0x10)     # an icon, from a file
        if ($handle -eq [IntPtr]::Zero) { throw "$($one.file): Windows does not load it at $size" }
        $icon = [System.Drawing.Icon]::FromHandle($handle)
        if ($icon.Width -ne $size -or $icon.Height -ne $size) { throw "$($one.file): asked for $size, got $($icon.Width)" }
        $picture = $icon.ToBitmap()
        $seen = 0
        for ($y = 0; $y -lt $size; $y++) { for ($x = 0; $x -lt $size; $x++) { if ($picture.GetPixel($x, $y).A -gt 100) { $seen++ } } }
        if ($seen -lt $size -or $seen -eq $size * $size) { throw "$($one.file): $seen pixels seen at $size" }
        $picture.Dispose(); $icon.Dispose(); [Icons]::DestroyIcon($handle) | Out-Null
    }
}

$zip = $made | Where-Object kind -eq 'zip'
$new = Join-Path $Folder 'opened'
Expand-Archive (Join-Path $Folder $zip.file) $new
$files = @(Get-ChildItem $new -Recurse -File)
$wanted = 2 + 2 * @($zip.names).Count
if ($files.Count -ne $wanted) { throw "$($files.Count) files in the ZIP, not $wanted" }
foreach ($name in $zip.names) {
    $style = if ($zip.plain -contains $name) { 'regular' } else { 'filled' }
    foreach ($end in '.svg', '.20.svg') { [xml](Get-Content (Join-Path $new "$style/$name$end") -Raw) | Out-Null }
}

$codes = @($made | Where-Object kind -eq 'win32')
if ($codes.Count -lt 2) { throw "only $($codes.Count) Win32 files" }
$program = Join-Path $Folder 'win32.exe'
foreach ($one in $codes) {
    $path = (Convert-Path (Join-Path $Folder $one.file)).Replace('\', '/')
    clang -Wall -Werror "-DSNIPPET=`"$path`"" (Join-Path $PSScriptRoot 'win32.c') -o $program -Xlinker /subsystem:console -lgdi32 -luser32
    if ($LASTEXITCODE) { throw "$($one.file) does not compile" }
    $said = & $program (Convert-Path $Font)
    if ($LASTEXITCODE) { throw "$($one.file): $said" }
}
foreach ($one in $made | Where-Object kind -eq 'xaml') {
    $icon = ([xml](Get-Content (Join-Path $Folder $one.file) -Raw)).FontIcon
    if ($icon.Glyph.Length -ne 1 -or $icon.FontSize -ne '20') { throw "$($one.file): $($icon.OuterXml)" }
}
"$($icons.Count) icons in 8 sizes and a ZIP of $wanted files open, $($codes.Count) Win32 files draw"
