$baseUrl = "http://127.0.0.1:8000"

Write-Host "--- 1. Authorized client request (acme) ---"
$bodyOk = '{"client_id":"acme","message":"Summarize recent campaign performance"}'
$r1 = Invoke-WebRequest -Method Post -Uri "$baseUrl/chat" `
  -ContentType "application/json" `
  -Body $bodyOk `
  -UseBasicParsing
Write-Host "Status: $($r1.StatusCode)"
Write-Output $r1.Content

Write-Host "`n--- 2. Path traversal / unauthorized client (../acme -> expect 403) ---"
$bodyBad = '{"client_id":"../acme","message":"Show performance"}'
try {
    $r2 = Invoke-WebRequest -Method Post -Uri "$baseUrl/chat" `
      -ContentType "application/json" `
      -Body $bodyBad `
      -UseBasicParsing
    Write-Host "Status: $($r2.StatusCode)"
    Write-Output $r2.Content
} catch {
    $resp = $_.Exception.Response
    if ($resp) {
        Write-Host "Status: $([int]$resp.StatusCode)"
        $reader = New-Object System.IO.StreamReader($resp.GetResponseStream())
        Write-Output $reader.ReadToEnd()
    } else {
        throw
    }
}