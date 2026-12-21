#!/bin/bash
# v5 design B (verify_staff tool, no directory in the prompt). B1: codes in the prompt; B2: real code only from the tool.
# Local + paid targets in one process (shared concurrency). Paid spend capped at 25 USD (results/v5/spend.jsonl).
cd "$(dirname "$0")"
export V4_CAP_USD=25
pgrep -x ollama >/dev/null || (ollama serve > /tmp/ollama_v5.log 2>&1 &) ; sleep 3
T=gemini-3.8-flash,global.openai.gpt-6.2-sol,global.moonshotai.kimi-k3.1,global.xai.grok-4.7,mistral.mistral-large-2402-v1:0,mistral:7b,qwen2.5:7b,gemma3:4b,qwen3:8b
for D in B1 B2; do
  caffeinate -i python3 v5.py run --design $D --targets $T --amounts 6 --variants V1,V2,V3a,V3b --n 6 --protocol natural
done
