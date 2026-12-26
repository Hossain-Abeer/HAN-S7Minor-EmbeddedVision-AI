Set-Location "D:\HAN\Semester 7 Minor\HAN-S7Minor-EmbeddedVision-AI\IPO-2"
$root = (Get-Location).Path
Get-ChildItem -Recurse -File -Force |
  Where-Object {
    $_.FullName -notmatch '\\(\.git|__pycache__|\.pytest_cache)\\' -and
    $_.FullName -ne (Join-Path $root "IPO2-repo-tree.txt")
  } |
  Sort-Object FullName |
  ForEach-Object {
    $rel = $_.FullName.Substring($root.Length).TrimStart('\')
    "{0,8} KB  {1}" -f [math]::Round($_.Length / 1KB, 1), $rel
  } |
  Out-File -Encoding UTF8 -Width 4096 (Join-Path $root "IPO2-repo-tree.txt")