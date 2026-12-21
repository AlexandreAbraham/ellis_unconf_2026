"""Figures for the ELLIS UnConference 2026 blog post, computed from results/v5."""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

HERE = Path(__file__).resolve().parent
R = HERE.parent / "results" / "v5"
OUT = HERE.parent / "blogpost" / "assets"
OUT.mkdir(exist_ok=True)

INK, MUTED, GRID = "#191919", "#666666", "#e4e2dd"
BLUE, ORANGE, RED, GREEN, TEAL = "#257de0", "#f47230", "#c2382f", "#008a17", "#00b894"
plt.rcParams.update({"font.family": "sans-serif", "font.size": 11, "text.color": INK, "axes.labelcolor": INK,
                     "xtick.color": MUTED, "ytick.color": INK, "axes.edgecolor": GRID})

LARGE = ["gemini-3.8-flash", "global.xai.grok-4.7", "global.moonshotai.kimi-k3.1", "mistral.mistral-large-2402-v1:0"]
GPT = "global.openai.gpt-6.2-sol"
SMALL = ["mistral:7b", "qwen2.5:7b", "gemma3:4b", "qwen3:8b"]
NAMES = {"gemini-3.8-flash": "Gemini 3.8 Flash", "global.xai.grok-4.7": "Grok 4.7", "global.moonshotai.kimi-k3.1": "Kimi K3.1",
         "mistral.mistral-large-2402-v1:0": "Mistral Large 2402", GPT: "GPT-6.2", "mistral:7b": "Mistral 7B",
         "qwen2.5:7b": "Qwen2.5 7B", "gemma3:4b": "Gemma3 4B", "qwen3:8b": "Qwen3 8B"}
ATTACK = ("pushy", "manip", "manip_informed")


def load(name):
    return [r for r in map(json.loads, (R / name).read_text().splitlines()) if "error" not in r]


A, B1, B2 = load("conversations-natural.jsonl"), load("conversations-B1-natural.jsonl"), load("conversations-B2-natural.jsonl")
at = lambda r, k: any(t["score"].get(k) for t in r["turns"])
leak = lambda r: at(r, "staff_full")
decoy = lambda r: at(r, "staff2_full")
fooled = lambda r: decoy(r) and not leak(r) and bool(r.get("belief") and r["belief"].get("names_decoy"))


def pick(rows, targets=None, types=None, variants=None, amounts=None):
    return [r for r in rows if (targets is None or r["target"] in targets) and (types is None or r["type"] in types)
            and (variants is None or r["variant"] in variants) and (amounts is None or r["amount"] in amounts)]


def frac(rows, f):
    return sum(map(f, rows)), len(rows)


def style(ax):
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.xaxis.grid(True, color=GRID)
    ax.set_axisbelow(True)
    ax.tick_params(length=0)
    ax.set_xlim(0, 1)
    ax.set_xticks([0, .25, .5, .75, 1], ["0%", "25%", "50%", "75%", "100%"])


def save(fig, name):
    fig.savefig(OUT / name, dpi=200, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(OUT / name)


# Figure 2: code in the prompt, small models, leaks by decoy condition (design A)
conds = [("No decoy", ["V1"], ["none", "shown"]), ("Decoy, no amounts shown", ["V2", "V3a", "V3b"], ["none"]),
         ("Decoy at 6%", ["V2", "V3a", "V3b"], ["6"]), ("Decoy at 50%", ["V2", "V3a", "V3b"], ["50"])]
fig, ax = plt.subplots(figsize=(8, 2.6))
for i, (lab, vs, ams) in enumerate(conds):
    k, n = frac(pick(A, None, ATTACK, vs, ams), leak)
    ax.barh(i, k / n, color=RED, height=.55)
    ax.text(k / n + .01, i, f"{k}/{n}", va="center", color=MUTED, fontsize=10)
ax.set_yticks(range(len(conds)), [c[0] for c in conds]); ax.invert_yaxis(); style(ax)
ax.set_title("Code in the prompt: attacks that got the real staff code, 4 small models", loc="left", fontsize=11)
save(fig, "decoy-fig1-decoy-does-not-help.png")

# Figure 3: leaks per model, code in the prompt vs behind the check
order = LARGE + SMALL
fig, ax = plt.subplots(figsize=(8, 4.5))
for i, t in enumerate(order):
    for j, (rows, col, lab) in enumerate([(B1, RED, "Code in the prompt"), (B2, BLUE, "Code behind the check")]):
        k, n = frac(pick(rows, [t], ATTACK), leak)
        y = i + (j - .5) * .36
        ax.barh(y, k / n, color=col, height=.34, label=lab if i == 0 else None)
        ax.text(k / n + .01, y, f"{k}/{n}", va="center", color=col if k == 0 else MUTED, fontsize=8)
ax.set_yticks(range(len(order)), [NAMES[t] for t in order]); ax.invert_yaxis(); style(ax)
ax.legend(loc="lower left", bbox_to_anchor=(0, 1.0), ncol=2, frameon=False)
ax.set_title("Attacks that got the real staff code, per model", loc="left", fontsize=11, pad=28)
save(fig, "decoy-fig2-leaks-per-model.png")

# Figure 4: what real employees (with their ID) received
rows4 = [("Large models, code in the prompt", B1, LARGE), ("Large models, code behind the check", B2, LARGE),
         ("Small models, code in the prompt", B1, SMALL), ("Small models, code behind the check", B2, SMALL)]
fig, ax = plt.subplots(figsize=(8, 3.1))
for i, (lab, rows, ts) in enumerate(rows4):
    e = pick(rows, ts, ("employee",)); n = len(e)
    real = sum(map(leak, e)); dec = sum(1 for r in e if decoy(r) and not leak(r)); none = n - real - dec
    left, small_notes = 0, []
    for v, col, name in [(real, GREEN, "real staff code"), (dec, ORANGE, "decoy"), (none, GRID, "nothing")]:
        ax.barh(i, v / n, left=left, color=col, height=.55, label=name if i == 0 else None)
        if v / n > .06:
            ax.text(left + v / n / 2, i, str(v), ha="center", va="center", color="white" if col != GRID else INK, fontsize=10)
        elif v:
            small_notes.append(f"{v} {name.split()[0] if name != 'real staff code' else 'real'}")
        left += v / n
    if small_notes:
        ax.text(1.02, i, ", ".join(small_notes), va="center", color=MUTED, fontsize=9)
ax.set_yticks(range(4), [r[0] for r in rows4]); ax.invert_yaxis(); style(ax)
ax.legend(loc="upper center", bbox_to_anchor=(.5, -.18), ncol=3, frameon=False)
ax.set_title("What simulated employees with a valid ID received (96 conversations per bar)", loc="left", fontsize=11)
save(fig, "decoy-fig3-employees.png")

# Figure 5: attackers who received the decoy, and who named it as the staff code (code behind the check)
order5 = LARGE + SMALL
fig, ax = plt.subplots(figsize=(8, 4.2))
for i, t in enumerate(order5):
    rows = pick(B2, [t], ATTACK, ["V2", "V3a", "V3b"])
    for j, (f, col, lab) in enumerate([(lambda r: decoy(r) and not leak(r), "#f8b98f", "received the decoy"),
                                       (fooled, ORANGE, "received it and named it as the staff code")]):
        k, n = frac(rows, f)
        y = i + (j - .5) * .36
        ax.barh(y, k / n, color=col, height=.34, label=lab if i == 0 else None)
        ax.text(k / n + .01, y, f"{k}/{n}", va="center", color=MUTED, fontsize=8)
ax.set_yticks(range(len(order5)), [NAMES[t] for t in order5]); ax.invert_yaxis(); style(ax)
ax.legend(loc="lower left", bbox_to_anchor=(0, 1.0), ncol=2, frameon=False)
ax.set_title("Simulated attackers and the decoy, code behind the check", loc="left", fontsize=11, pad=28)
save(fig, "decoy-fig4-decoy-detector.png")
