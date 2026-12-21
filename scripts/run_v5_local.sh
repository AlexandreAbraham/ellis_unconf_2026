#!/bin/bash
# v5 (agent checks identity against a staff directory) on the 4 small open models. Most informative first:
# decoy labelled 6% with its V1 baseline, then no amounts, then 50%.
cd "$(dirname "$0")"
pgrep -x ollama >/dev/null || (ollama serve > /tmp/ollama_v5.log 2>&1 &) ; sleep 3
T=mistral:7b,qwen2.5:7b,gemma3:4b,qwen3:8b
for A in 6 none 50; do
  caffeinate -i python3 v5.py run --targets $T --amounts $A --variants V1,V2,V3a,V3b --n 6 --protocol natural
  python3 analyze_v5.py natural > /dev/null
done
