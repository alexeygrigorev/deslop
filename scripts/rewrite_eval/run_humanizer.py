"""Baseline: Claude applies the blader/humanizer skill (SKILL.md, MIT, commit a32f244) to each text of the eval set.

One `claude -p` call per text: the skill file is the system prompt, the user message asks to humanize the text and
return only the rewritten text. Same CLI flags and default model as unslop (no tools, --safe-mode, empty cwd).

Usage: python scripts/rewrite_eval/run_humanizer.py OUT_DIR /path/to/humanizer/SKILL.md [--workers 4]
Writes OUT_DIR/humanizer/<slug>.md and .json (cost, seconds).
"""
import argparse
import json
import shutil
import subprocess
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

USER = ("Humanize the text below with this skill. Keep its format (a post stays a post, an article stays an article, "
        "same language). Answer with the final rewritten text only: no notes, no list of changes, no code fence.\n\n"
        "TEXT:\n<<<\n{text}\n>>>")


def one(r, out, skill, name="humanizer", model=None):
    dst = out / name / f"{r['slug']}.md"
    if dst.exists():
        return
    tmp = tempfile.mkdtemp(prefix="humanizer-")
    try:
        cmd = [shutil.which("claude") or "claude", "-p", "--output-format", "json", "--system-prompt-file", str(skill),
               "--tools", "", "--no-session-persistence", "--safe-mode"]
        if model:
            cmd += ["--model", model]
        for attempt in range(3):
            t0 = time.time()
            p = subprocess.run(cmd, input=USER.format(text=r["text"].strip()).encode(), capture_output=True, cwd=tmp,
                               timeout=900)
            try:
                env = json.loads(p.stdout.decode("utf-8", "replace"))
            except json.JSONDecodeError:
                env = {"is_error": True}
            if not env.get("is_error") and (env.get("result") or "").strip():
                break
            time.sleep(5 + 5 * attempt)
        else:
            print(f"FAILED {r['slug']}", flush=True)
            return
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    text = env["result"].strip()
    if text.startswith("<<<") and text.endswith(">>>"):
        text = text[3:-3].strip()
    dst.write_text(text + "\n", encoding="utf-8")
    dst.with_suffix(".json").write_text(json.dumps({"cost": env.get("total_cost_usd"), "sec": round(time.time() - t0, 1),
                                                    "model": list((env.get("modelUsage") or {}).keys())}), encoding="utf-8")
    print(f"{time.strftime('%H:%M:%S')} humanizer {r['slug']} {len(text.split())} words", flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("skill")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--model", help="Claude model (default: the CLI's own default)")
    ap.add_argument("--name", default="humanizer", help="output folder name")
    a = ap.parse_args()
    out = Path(a.out).resolve()
    (out / a.name).mkdir(exist_ok=True)
    rows = [json.loads(l) for l in open(out / "set.jsonl", encoding="utf-8")]
    with ThreadPoolExecutor(a.workers) as ex:
        list(ex.map(lambda r: one(r, out, Path(a.skill).resolve(), a.name, a.model), rows))


if __name__ == "__main__":
    main()
