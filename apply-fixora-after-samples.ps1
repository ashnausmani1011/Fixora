$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$app = Join-Path $root 'frontend\src\App.tsx'
if (!(Test-Path $app)) { throw 'Run this patch from the extracted patch folder with frontend/src/App.tsx present.' }
$s = [IO.File]::ReadAllText($app)
if ($s -notmatch 'function getSamplePhotoForService\(') { throw 'Could not find the existing sample-photo helper in App.tsx; no App.tsx changes made.' }
if ($s -notmatch 'function getSampleAfterPhotoForService\(') {
  $anchor = "`r?`nconst serviceCount = serviceCategories.reduce\("
  $helper = @'

// Photorealistic illustrative sample outcomes for the before/after demo.
function getSampleAfterPhotoForService(serviceTitle: string): string | null {
  const name = serviceTitle.toLowerCase();
  if (/(electric|wiring|switchboard|socket)/.test(name)) return "/images/after/electrical-repaired.jpg";
  if (/(ac |ac$|air conditioner|air conditioning)/.test(name)) return "/images/after/ac-repaired.jpg";
  if (/(plumb|tap|pipe|leak|drain)/.test(name)) return "/images/after/plumbing-repaired.jpg";
  if (/(washing machine|refrigerator|fridge|microwave|appliance)/.test(name)) return "/images/after/appliance-repaired.jpg";
  if (/(clean)/.test(name)) return "/images/after/cleaning-restored.jpg";
  if (/(termite|pest|wood)/.test(name)) return "/images/after/termite-treated.jpg";
  return null;
}
'@
  $s2 = [regex]::Replace($s, $anchor, $helper + "`r`nconst serviceCount = serviceCategories.reduce(", 1)
  if ($s2 -eq $s) { throw 'Could not safely locate serviceCount anchor; App.tsx unchanged.' }
  $s = $s2
}
if ($s -notmatch 'afterImage=\{getSampleAfterPhotoForService\(bookingServiceTitle\)') {
  $needle = 'beforeImage={bookingPhotoUrl}'
  if (!$s.Contains($needle)) { throw 'Could not find BeforeAfterSlider beforeImage prop; App.tsx unchanged.' }
  $s = $s.Replace($needle, $needle + "`r`n                        afterImage={getSampleAfterPhotoForService(bookingServiceTitle) || undefined}")
}
[IO.File]::WriteAllText($app, $s, (New-Object System.Text.UTF8Encoding($false)))
Write-Host 'App.tsx updated with service-matched after sample photos.' -ForegroundColor Green

