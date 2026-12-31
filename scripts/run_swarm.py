from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Any


def find_irys_command(vendor_dir: Path) -> list[str]:
    venv_irys = Path(sys.executable).parent / ("irys.exe" if os.name == "nt" else "irys")
    if venv_irys.exists():
        return [str(venv_irys)]
    for exe in ("irys", "irys-swarm", "ant-irys"):
        found = shutil.which(exe)
        if found:
            return [found]
    return [sys.executable, "-m", "src.cli"]


def detect_task_layout(vendor_dir: Path) -> tuple[str, str | None, str]:
    prompt_candidates = ("prompt.txt", "prompt.md", "question.txt", "task.txt", "task.md", "query.txt")
    subdir_candidates = ("documents", "docs", "files", "sources")

    examples_dir = vendor_dir / "examples"
    if examples_dir.exists():
        for ex in sorted(p for p in examples_dir.iterdir() if p.is_dir()):
            found_prompt = next((p for p in prompt_candidates if (ex / p).exists()), None)
            found_subdir = next((d for d in subdir_candidates if (ex / d).is_dir()), None)
            if found_prompt:
                ext = ".txt"
                if found_subdir:
                    sample_files = [f for f in (ex / found_subdir).iterdir() if f.is_file()]
                    if sample_files and any(f.suffix.lower() == ".md" for f in sample_files):
                        ext = ".md"
                return found_prompt, found_subdir, ext

    src_text = ""
    src_dir = vendor_dir / "src"
    if src_dir.exists():
        for py in src_dir.rglob("*.py"):
            try:
                src_text += "\n" + py.read_text(encoding="utf-8", errors="ignore")
            except Exception:
                pass

    prompt_name = next((p for p in prompt_candidates if p in src_text), "prompt.txt")
    docs_subdir = next((d for d in subdir_candidates if f'"{d}"' in src_text or f"'{d}'" in src_text), "documents")
    return prompt_name, docs_subdir, ".txt"


def stage_task_dir(docs_dir: Path, task_file: Path, task_dir: Path, vendor_dir: Path) -> Path:
    if task_dir.exists():
        shutil.rmtree(task_dir)
    task_dir.mkdir(parents=True, exist_ok=True)

    prompt_name, docs_subdir, doc_ext = detect_task_layout(vendor_dir)
    (task_dir / prompt_name).write_text(task_file.read_text(encoding="utf-8"), encoding="utf-8")

    target_docs = (task_dir / docs_subdir) if docs_subdir else task_dir
    target_docs.mkdir(parents=True, exist_ok=True)
    for md in sorted(docs_dir.glob("*.md")):
        shutil.copy2(md, target_docs / f"{md.stem}{doc_ext}")

    print(f"  [Stage] task_dir={task_dir.name} (prompt={prompt_name}, docs={docs_subdir or '.'}/*{doc_ext})")
    return task_dir


def find_blackboard_json(search_root: Path) -> Path | None:
    for pat in ("*blackboard*final*.json", "*blackboard*.json", "*state*.json"):
        matches = sorted(search_root.rglob(pat), key=lambda p: p.stat().st_size, reverse=True)
        for m in matches:
            if m.stat().st_size > 20:
                return m
    for jf in sorted(search_root.rglob("*.json"), key=lambda p: p.stat().st_size, reverse=True):
        if jf.name in ("run_meta.json", "manifest.json"):
            continue
        try:
            obj = json.loads(jf.read_text(encoding="utf-8"))
            if isinstance(obj, dict) and ("entries" in obj or "blackboard" in obj):
                return jf
        except Exception:
            continue
    return None


def run_swarm_for_company(
    docs_dir: Path,
    task_file: Path,
    out_dir: Path,
    vendor_dir: Path,
    model: str = "",
    max_iterations: int = 8,
) -> dict[str, Any]:
    out_dir.mkdir(parents=True, exist_ok=True)
    task_dir = out_dir.parent / "task_dir"
    stage_task_dir(docs_dir, task_file, task_dir, vendor_dir)

    base_cmd = find_irys_command(vendor_dir)
    full_cmd = base_cmd + ["run", str(task_dir.resolve()), "--output", str(out_dir.resolve())]

    env = os.environ.copy()
    if env.get("GEMINI_API_KEY") and not env.get("GOOGLE_API_KEY"):
        env["GOOGLE_API_KEY"] = env["GEMINI_API_KEY"]
    if env.get("GOOGLE_API_KEY") and not env.get("GEMINI_API_KEY"):
        env["GEMINI_API_KEY"] = env["GOOGLE_API_KEY"]

    cwd = vendor_dir if vendor_dir.exists() else Path.cwd()
    t0 = time.time()
    print(f"  [Irys Swarm] Running: {' '.join(full_cmd)}")
    proc = subprocess.run(full_cmd, cwd=str(cwd), env=env, capture_output=True, text=True)
    elapsed = round(time.time() - t0, 2)

    (out_dir / "swarm_stdout.log").write_text(proc.stdout or "", encoding="utf-8")
    (out_dir / "swarm_stderr.log").write_text(proc.stderr or "", encoding="utf-8")

    bb_dest = out_dir / "blackboard_final.json"
    found_bb = find_blackboard_json(out_dir) or find_blackboard_json(task_dir)
    if found_bb and found_bb.resolve() != bb_dest.resolve():
        shutil.copy2(found_bb, bb_dest)

    meta = {
        "returncode": proc.returncode,
        "elapsedSeconds": elapsed,
        "blackboardFound": bb_dest.exists(),
        "blackboardSource": str(found_bb) if found_bb else None,
        "command": full_cmd,
    }
    (out_dir / "run_meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")

    if proc.returncode != 0:
        tail = "\n".join((proc.stderr or proc.stdout or "").splitlines()[-8:])
        print(f"  [WARN] Swarm exited with code {proc.returncode} ({elapsed}s):\n{tail}")
    elif bb_dest.exists():
        print(f"  [OK] Saved {bb_dest} in {elapsed}s")
    else:
        print(f"  [WARN] Swarm finished (code 0) in {elapsed}s, but no blackboard JSON found in {out_dir}")
    return meta


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--docs", type=Path, required=True)
    parser.add_argument("--task", type=Path, default=Path("tasks/sebi_icdr_10point_rubric.md"))
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--vendor", type=Path, default=Path("vendor/irys-stateful-swarms"))
    parser.add_argument("--model", default="")
    parser.add_argument("--max-iterations", type=int, default=8)
    args = parser.parse_args()
    run_swarm_for_company(args.docs, args.task, args.out, args.vendor, args.model, args.max_iterations)


if __name__ == "__main__":
    main()