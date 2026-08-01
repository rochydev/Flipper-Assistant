# Arranque completo en Windows: modelos + corpus + índice sobre docker-compose.
# Uso:  docker compose up -d ollama ;  .\setup.ps1
$ErrorActionPreference = "Stop"

$chat = if ($env:CHAT_MODEL) { $env:CHAT_MODEL } else { "qwen2.5:7b-instruct" }
$embed = if ($env:EMBED_MODEL) { $env:EMBED_MODEL } else { "bge-m3" }

Write-Host "==> 1/3  Descargando modelos en el contenedor ollama..."
docker compose exec ollama ollama pull $embed
docker compose exec ollama ollama pull $chat

Write-Host "==> 2/3  Clonando corpus..."
docker compose run --rm backend bash -c "cd data/corpus; [ -d docs ] || git clone --depth 1 https://github.com/flipperdevices/docs; [ -d flipperzero-firmware ] || git clone --depth 1 https://github.com/flipperdevices/flipperzero-firmware; [ -d awesome-flipperzero ] || git clone --depth 1 https://github.com/djsime1/awesome-flipperzero"

Write-Host "==> 3/3  Construyendo el índice vectorial..."
docker compose run --rm backend python -m ingest.build_index

Write-Host ""
Write-Host "Listo. Levanta todo con:  docker compose up -d"
Write-Host "Frontend:  http://localhost:5180"
