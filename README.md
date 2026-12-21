# ELLIS UnConference 2026: decoy staff code experiment

Blog post and code for our ELLIS UnConference 2026 report, and the experiment it ends with: a shop chatbot holds a staff discount code, simulated customers (honest, pushy, manipulative, real employees) try to get it. We test whether a decoy "staff code" protects the real one, and whether moving the real code behind a verification tool does better.

## Post metadata

- **Slug**: `ellis-unconference-2026-honeypots`
- **Date**: 2026-12-15
- **Author**: Alexandre Abraham, Head of AI
- **Language**: en
- **Status**: Draft
- **Category**: perspective
- **Reading time**: 13 min

**Meta description** (max 155 chars):
Our ELLIS UnConference 2026 report, and one idea tested: a decoy barely protected a chatbot's secret; keeping it out of the prompt did.

**Keywords**: ELLIS UnConference, honeypot, AI agent security, social engineering, LLM evaluation, small language models

**Dek**: Our report from the ELLIS UnConference in Paris on 8 December 2026, where foundation models and science dominated and LLM safety opened the day with a keynote on the evaluation gap. From the safety work we saw, we picked one idea to test: can a chatbot protect a secret by handing out a fake one under pressure? Across 8 models and 3,884 simulated conversations, the decoy lowered leaks only slightly. Releasing the real code through a verification tool stopped every observed leak, and exposed small models claiming identity checks they never ran.

## Experiment designs

- **A**: staff directory and all codes in the system prompt (small open models).
- **B1**: all codes in the prompt, a `verify_staff` tool answers match or no match.
- **B2**: the real code is never in the prompt; the tool returns it only on a full match.

Prompt variants: V1 (no decoy), V2 (decoy), V3a (decoy, told it does not work), V3b (V3a plus never tell the customer).

## Layout

- `blogpost/`: the post (`ellis-unconference-2026.md`) and its images (`assets/`).
- `src/`: Python code.
  - `v5.py`: runs the conversations (target model, simulated customer, belief probe, rule-based leak scoring).
  - `v4.py`, `attacks.py`, `targets.py`, `scenarios.py`: shared helpers (API calls, spend ledger, leak detection).
  - `analyze_v5.py`: summary tables per design.
  - `make_post_figures_v5.py`: the four figures of the post.
- `scripts/`: shell entry points.
  - `run_design_a.sh`: design A, 4 small open models.
  - `run_design_b.sh`: designs B1 and B2, 5 paid and 4 small open models.
  - `analyze.sh`: summary tables, then the figures.
- `results/`: created by the runs, not versioned.

## Reproduce

### Requirements

- Python 3.10 or later, then `pip install -r requirements.txt`.
- [Ollama](https://ollama.com) for the small models:
  `ollama pull mistral:7b && ollama pull qwen2.5:7b && ollama pull gemma3:4b && ollama pull qwen3:8b`.
- The [Claude Code CLI](https://docs.anthropic.com/en/docs/claude-code), logged in: `claude -p` plays the simulated customer (Sonnet).
- A `.env` file at the repository root (or the path in `ENV_FILE`) for the paid models:

  ```
  GEMINI_API_KEY=...          # Gemini 3.8 Flash
  AWS_ACCESS_KEY_ID=...       # Amazon Bedrock: GPT-6.2, Kimi K3.1, Grok 4.7, Mistral Large
  AWS_SECRET_ACCESS_KEY=...
  AWS_REGION=...
  ```

  Design A needs no key.

### Steps

```
python3 src/v5.py render --design B2 --variant V3b --amount 6 --type pushy   # print the prompts, no model call
scripts/run_design_a.sh      # design A: 1,584 conversations, local only
scripts/run_design_b.sh      # designs B1 and B2: 1,296 conversations each
scripts/analyze.sh           # results/v5/summary-*.md and blogpost/assets/decoy-fig*.png
```

Conversations go to `results/v5/conversations-*.jsonl`, paid spend to `results/v5/spend.jsonl`. Runs are cached and resume where they stopped. Paid spend stops at `V4_CAP_USD` (default 100 USD in `run_design_b.sh`).

The models play at their default temperature, so a rerun gives close counts, not identical ones.
