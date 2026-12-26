$baseUrl = "http://127.0.0.1:8000"
curl.exe -N -X POST "$baseUrl/chat" -H "Content-Type: application/json" -d '{"client_id":"acme","message":"Summarize recent campaign performance"}'
curl.exe -i -X POST "$baseUrl/chat" -H "Content-Type: application/json" -d '{"client_id":"../acme","message":"Show performance"}'
