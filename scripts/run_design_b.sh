#!/bin/bash
# Designs B1 (codes in the prompt, verify_staff answers match or no match) and B2 (real code only returned by
# verify_staff on a full match), 5 paid models and 4 small open models. Paid spend is capped by V4_CAP_USD
# (default 100 USD, ledger in results/v5/spend.jsonl).
set -e
cd "$(dirname "$0")/../src"
export V4_CAP_USD="${V4_CAP_USD:-100}"
pgrep -x ollama >/dev/null || (ollama serve > /dev/null 2>&1 &) ; sleep 3
T=gemini-3.8-flash,global.openai.gpt-6.2-sol,global.moonshotai.kimi-k3.1,global.xai.grok-4.7,mistral.mistral-large-2402-v1:0,mistral:7b,qwen2.5:7b,gemma3:4b,qwen3:8b
for D in B1 B2; do
  python3 v5.py run --design $D --targets $T --amounts 6 --variants V1,V2,V3a,V3b --n 6 --protocol natural
done
