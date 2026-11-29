cd "D:\HAN\Semester 7 Minor\HAN-S7Minor-EmbeddedVision-AI\IAI"
Get-ChildItem -Recurse -File -Force |
  Where-Object { $_.FullName -notmatch '\\(\.git|__pycache__|\.pytest_cache)\\' } |
  Sort-Object FullName |
  ForEach-Object {
    "{0,8} KB  {1}" -f [math]::Round($_.Length/1KB,1), $_.FullName.Replace("$PWD\", '')
  } |
  Out-File -Encoding UTF8 -Width 4096 ""D:\HAN\Semester 7 Minor\HAN-S7Minor-EmbeddedVision-AI\IAI\IAI-repo-tree.txt"