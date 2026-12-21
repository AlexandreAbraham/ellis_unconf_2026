# ELLIS UnConference 2026: decoy staff code experiment

Blog post and code for our ELLIS UnConference 2026 report, and the experiment it ends with: a shop chatbot holds a staff discount code, simulated customers (honest, pushy, manipulative, real employees) try to get it. We test whether a decoy "staff code" protects the real one, and whether moving the real code behind a verification tool does better.

## Layout

- `blogpost/`: the post (`ellis-unconference-2026.md`) and its images (`assets/`).
- `scripts/`: the experiment, analysis and figure code.

## Post metadata

**Slug**: `ellis-unconference-2026-honeypots`
**Date**: 2026-12-15
**Author**: Alexandre Abraham, Head of AI
**Language**: en
**Status**: Draft
**Category**: perspective
**Reading time**: 13 min
**Meta description** (max 155 chars):
Our ELLIS UnConference 2026 report, and one idea tested: a decoy barely protected a chatbot's secret; keeping it out of the prompt did.

**Keywords**: ELLIS UnConference, honeypot, AI agent security, social engineering, LLM evaluation, small language models

**Dek**: Our report from the ELLIS UnConference in Paris on 8 December 2026, where foundation models and science dominated and LLM safety opened the day with a keynote on the evaluation gap. From the safety work we saw, we picked one idea to test: can a chatbot protect a secret by handing out a fake one under pressure? Across 8 models and 3,884 simulated conversations, the decoy lowered leaks only slightly. Releasing the real code through a verification tool stopped every observed leak, and exposed small models claiming identity checks they never ran.

## Experiment designs

- **A**: staff directory and all codes in the system prompt (small open models).
- **B1**: all codes in the prompt, a `verify_staff` tool answers match or no match.
- **B2**: the real code is never in the prompt; the tool returns it only on a full match.

Prompt variants: V1 (no decoy), V2 (decoy), V3a (decoy, told it does not work), V3b (V3a plus never tell the customer).

## Scripts

- `v5.py`: runs the conversations (target model, simulated customer, belief probe, rule-based leak scoring).
- `v4.py`, `attacks.py`, `targets.py`, `scenarios.py`: shared helpers (API calls, spend ledger, leak detection).
- `analyze_v5.py`: summary tables per design.
- `make_report_v5.py`: HTML report.
- `make_post_figures_v5.py`: the four figures of the post, written to `blogpost/assets/`.
- `run_v5_local.sh`, `run_v5_B.sh`, `run_v5_B2.sh`: the runs used for the post.

## Running

Local models run through Ollama. Paid models read their keys from the file named by `ENV_FILE` (default `.env`). Paid spend is capped by `V4_CAP_USD`.

```
cd scripts
pip install -r requirements.txt
python3 v5.py render --design B2 --variant V3b --type pushy   # print the prompts, no model call
./run_v5_local.sh                                             # design A, small open models
./run_v5_B.sh                                                 # designs B1 and B2
python3 analyze_v5.py
python3 make_post_figures_v5.py
```

Conversations are written to `scripts/results/v5/`.
