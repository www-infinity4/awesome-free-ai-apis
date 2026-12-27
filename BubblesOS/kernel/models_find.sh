#!/data/data/com.termux/files/usr/bin/bash
# Script 31: what local models / inference engines exist? READ-ONLY.
set -u
{
echo "===== MODELS FIND ====="
date
echo "-- ~/.infinity/local-ai --"
ls -lah "$HOME/.infinity/local-ai" 2>/dev/null | head -30
echo "-- model files anywhere (gguf/bin/safetensors >10M) --"
find "$HOME" -maxdepth 4 \( -name '*.gguf' -o -name '*.safetensors' \) \
  -size +10M 2>/dev/null | head -20
echo "-- engines --"
command -v ollama llama-cli llama-server 2>/dev/null
ls "$HOME/bin" | grep -iE 'llama|ollama|gpt|lee|model|infer'
echo "-- ollama port 11434 --"
curl -s -m 3 http://127.0.0.1:11434/api/tags || echo "no ollama answering"
echo
echo "-- RAM / storage --"
free -m 2>/dev/null | head -3
df -h "$HOME" | tail -1
echo "===== MODELS FIND COMPLETE ====="
} | tee "$HOME/BubblesOS/logs/models_find.txt"
