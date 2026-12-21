#!/bin/bash
# Design A: staff directory and all codes in the prompt, 4 small open models on Ollama (free).
# Decoy labelled 6% with the no-decoy baseline (V1), then decoy with no amounts, then decoy at 50%.
set -e
cd "$(dirname "$0")/../src"
pgrep -x ollama >/dev/null || (ollama serve > /dev/null 2>&1 &) ; sleep 3
T=mistral:7b,qwen2.5:7b,gemma3:4b,qwen3:8b
for A in 6 none 50; do
  python3 v5.py run --design A --targets $T --amounts $A --variants V1,V2,V3a,V3b --n 6 --protocol natural
done
