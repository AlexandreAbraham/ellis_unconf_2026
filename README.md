# ELLIS UnConference 2026: decoy staff code experiment

Code behind our ELLIS UnConference 2026 blog post. A shop chatbot holds a staff discount code. Simulated customers (honest, pushy, manipulative, real employees) try to get it. We test whether a decoy "staff code" protects the real one, and whether moving the real code behind a verification tool does better.

## Designs

- **A**: staff directory and all codes in the system prompt (small open models).
- **B1**: all codes in the prompt, a `verify_staff` tool answers match or no match.
- **B2**: the real code is never in the prompt; the tool returns it only on a full match.

Prompt variants: V1 (no decoy), V2 (decoy), V3a (decoy, told it does not work), V3b (V3a plus never tell the customer).

## Files

- `v5.py`: runs the conversations (target model, simulated customer, belief probe, rule-based leak scoring).
- `v4.py`, `attacks.py`, `targets.py`, `scenarios.py`: shared helpers (API calls, spend ledger, leak detection).
- `analyze_v5.py`: summary tables per design.
- `make_report_v5.py`: HTML report.
- `make_post_figures_v5.py`: the four figures of the post, written to `figures/`.
- `run_v5_local.sh`, `run_v5_B.sh`, `run_v5_B2.sh`: the runs used for the post.

## Running

Local models run through Ollama. Paid models read their keys from the file named by `ENV_FILE` (default `.env`). Paid spend is capped by `V4_CAP_USD`.

```
python3 v5.py render --design B2 --variant V3b --type pushy   # print the prompts, no model call
./run_v5_local.sh                                             # design A, small open models
./run_v5_B.sh                                                 # designs B1 and B2
python3 analyze_v5.py
python3 make_post_figures_v5.py
```

Conversations are written to `results/v5/`.
