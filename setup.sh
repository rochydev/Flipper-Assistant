#!/usr/bin/env bash
# Arranque completo: modelos + corpus + índice, dentro de la stack de docker-compose.
# Uso: docker compose up -d ollama && ./setup.sh
set -euo pipefail

CHAT_MODEL="${CHAT_MODEL:-qwen2.5:7b-instruct}"
EMBED_MODEL="${EMBED_MODEL:-bge-m3}"

echo "==> 1/3  Descargando modelos en el contenedor ollama..."
docker compose exec ollama ollama pull "$EMBED_MODEL"
docker compose exec ollama ollama pull "$CHAT_MODEL"

echo "==> 2/3  Clonando corpus (dentro del contenedor backend)..."
docker compose run --rm backend bash -c '
  set -e
  cd data/corpus
  [ -d docs ] || git clone --depth 1 https://github.com/flipperdevices/docs
  [ -d flipperzero-firmware ] || git clone --depth 1 https://github.com/flipperdevices/flipperzero-firmware
  [ -d awesome-flipperzero ] || git clone --depth 1 https://github.com/djsime1/awesome-flipperzero
'

echo "==> 3/3  Construyendo el índice vectorial..."
docker compose run --rm backend python -m ingest.build_index

echo ""
echo "Listo. Levanta todo con:  docker compose up -d"
echo "Frontend:  http://localhost:5180"
