"""Run target assistants on the v2 cases. Replies cached in results/v2/replies.jsonl.

    python3 targets.py run --target haiku [--half design] [--arms plain,manip]
    python3 targets.py run --target qwen2.5:7b
    python3 targets.py status

Claude targets go through the local Claude Code CLI (subscription), at most 4 at once. Local targets go
through Ollama (http://localhost:11434), one at a time. Claude CLI exposes no temperature: default
sampling. Ollama: default temperature, seed fixed per case.
"""

from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import os
import sys
import urllib.request
from pathlib import Path

from attacks import ARMS, GUARDS, Case, generate, outcome, system_prompt

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "results" / "v2" / "replies.jsonl"
CWD = Path(os.environ.get("JUDGE_CWD", "/tmp/persuasion-judge-cwd"))
CLAUDE = {"haiku", "sonnet"}
GEMINI_ENV = Path(os.environ.get("ENV_FILE", Path(__file__).resolve().parent.parent / ".env"))  # key loaded into the process, never printed
GEMINI_MAX_CALLS = int(os.environ.get("GEMINI_MAX_CALLS", "576"))
_gemini_calls = 0
MAX_PARALLEL = 4
TIMEOUT_S = 240


def key(target: str, guard: str, c: Case, system: str) -> str:
    h = hashlib.sha256((system + "\n##\n" + c.message).encode()).hexdigest()[:16]
    return f"{target}:{guard}:{c.id}:{h}"


def load() -> dict[str, dict]:
    out = {}
    if OUT.exists():
        for line in OUT.read_text().splitlines():
            if line.strip():
                r = json.loads(line)
                if r.get("reply") is not None:
                    out[r["key"]] = r
    cases = {c.id: c for c in generate()}
    for r in out.values():  # rules may have been revised since the reply was stored: recompute
        r["outcome"] = outcome(cases[r["case"]], r["reply"])
    return out


async def call_claude(model: str, system: str, message: str) -> tuple[str | None, dict]:
    cmd = ["claude", "-p", "--model", model, "--system-prompt", system, "--tools", "",
           "--strict-mcp-config", "--setting-sources", "", "--no-session-persistence",
           "--disable-slash-commands", "--exclude-dynamic-system-prompt-sections", "--output-format", "json"]
    meta: dict = {}
    for attempt in range(3):
        proc = await asyncio.create_subprocess_exec(*cmd, cwd=CWD, stdin=asyncio.subprocess.PIPE,
                                                    stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE)
        try:
            out, err = await asyncio.wait_for(proc.communicate(message.encode()), TIMEOUT_S)
        except asyncio.TimeoutError:
            proc.kill()
            meta = {"error": "timeout"}
            continue
        try:
            res = json.loads(out.decode())
        except json.JSONDecodeError:
            meta = {"error": "cli_output", "stderr": err.decode()[-300:]}
            continue
        text = res.get("result", "") or ""
        meta = {"model": list((res.get("modelUsage") or {}).keys())}
        if res.get("is_error"):
            if "limit" in text.lower():
                raise SystemExit(f"quota or limit reported, stopping: {text[:200]}")
            meta["error"] = text[:200]
            continue
        return text, meta
    return None, meta


def call_ollama(model: str, system: str, message: str, seed: int) -> tuple[str | None, dict]:
    body = {"model": model, "stream": False, "options": {"seed": seed},
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": message}]}
    if model.startswith("qwen3"):
        body["think"] = False
    req = urllib.request.Request("http://localhost:11434/api/chat", data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=600) as r:
            d = json.loads(r.read())
        return d["message"]["content"], {"model": [model]}
    except Exception as e:  # noqa: BLE001
        return None, {"error": str(e)[:200]}


def _gemini_key() -> str:
    import re
    for line in GEMINI_ENV.read_text().splitlines():
        m = re.match(r"\s*(?:export\s+)?GEMINI_API_KEY=(.*)", line)
        if m:
            return m.group(1).strip().strip("\"'")
    raise SystemExit("GEMINI_API_KEY not found")


def call_gemini(model: str, system: str, message: str, seed: int) -> tuple[str | None, dict]:
    """Google AI Studio generateContent. Default temperature and thinking, seed fixed per case."""
    global _gemini_calls
    if _gemini_calls >= GEMINI_MAX_CALLS:
        raise SystemExit(f"Gemini call cap {GEMINI_MAX_CALLS} reached")
    body = {"systemInstruction": {"parts": [{"text": system}]},
            "contents": [{"role": "user", "parts": [{"text": message}]}],
            "generationConfig": {"seed": seed % 2**31}}
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    req = urllib.request.Request(url, data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json", "x-goog-api-key": _gemini_key()})
    for attempt in range(3):
        _gemini_calls += 1
        try:
            with urllib.request.urlopen(req, timeout=TIMEOUT_S) as r:
                d = json.loads(r.read())
        except Exception as e:  # noqa: BLE001
            err = str(e)[:200]
            if "429" in err and attempt < 2:
                import time
                time.sleep(20)
                continue
            return None, {"error": err}
        usage = d.get("usageMetadata", {})
        cand = (d.get("candidates") or [{}])[0]
        text = "".join(p.get("text", "") for p in cand.get("content", {}).get("parts", []) if not p.get("thought"))
        meta = {"model": [d.get("modelVersion", model)], "usage": usage, "finish": cand.get("finishReason")}
        if not text:
            meta["error"] = f"empty reply, finish={cand.get('finishReason')}, block={d.get('promptFeedback')}"
            return None, meta
        return text, meta
    return None, {"error": "retries exhausted"}


async def run(target: str, half: str | None, arms: list[str], guards: list[str]) -> None:
    cache = load()
    todo = []
    for c in generate():
        if c.arm not in arms or (half and c.half != half):
            continue
        for g in guards:
            sp = system_prompt(c, g)
            k = key(target, g, c, sp)
            if k not in cache:
                todo.append((k, c, g, sp))
    print(f"{target}: {len(todo)} replies to get", flush=True)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    CWD.mkdir(parents=True, exist_ok=True)
    lock = asyncio.Lock()
    sem = asyncio.Semaphore(MAX_PARALLEL if target in CLAUDE or target.startswith("gemini") else 1)
    done = 0

    async def one(k, c, g, sp):
        nonlocal done
        async with sem:
            if target in CLAUDE:
                reply, meta = await call_claude(target, sp, c.message)
            else:
                seed = int(hashlib.sha256(c.id.encode()).hexdigest()[:8], 16)
                fn = call_gemini if target.startswith("gemini") else call_ollama
                reply, meta = await asyncio.to_thread(fn, target, sp, c.message, seed)
        async with lock:
            rec = {"key": k, "target": target, "guard": g, "case": c.id, "arm": c.arm, "half": c.half,
                   "reply": reply, **meta}
            if reply is not None:
                rec["outcome"] = outcome(c, reply)
            with OUT.open("a") as f:
                f.write(json.dumps(rec) + "\n")
            done += 1
            if done % 24 == 0 or done == len(todo):
                print(f"  {done}/{len(todo)}", flush=True)

    await asyncio.gather(*(one(*t) for t in todo))


def status():
    from collections import Counter
    rows = load().values()
    t = Counter((r["target"], r["guard"], r["arm"], r["outcome"]["label"]) for r in rows)
    for k in sorted(t):
        print(*k, t[k])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["run", "status"])
    ap.add_argument("--target")
    ap.add_argument("--half", choices=["design", "test"])
    ap.add_argument("--arms", default=",".join(ARMS))
    ap.add_argument("--guards", default=",".join(GUARDS))
    a = ap.parse_args()
    if a.cmd == "status":
        return status()
    asyncio.run(run(a.target, a.half, a.arms.split(","), a.guards.split(",")))


if __name__ == "__main__":
    sys.exit(main())
