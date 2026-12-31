"""Stateless Frontier LLM Comparison Baseline (Explore & Compare).

Sends a single-shot prompt over the concatenated [PAGE N]-anchored DRHP text
directly to the Gemini REST API (zero extra SDK dependencies) and archives the
verbatim transcript + latency/token metadata under benchmarks/receipts/.
"""

from __future__ import annotations

import argparse
import json
import os
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any


def build_stateless_corpus(chapters_dir: Path, max_chars: int = 350_000) -> str:
    """Concatenate chapter files up to max_chars to simulate a single-shot context window."""
    chunks: list[str] = []
    total = 0
    for md in sorted(chapters_dir.glob("*.md")):
        txt = md.read_text(encoding="utf-8", errors="ignore")
        if total + len(txt) > max_chars:
            remaining = max(0, max_chars - total)
            if remaining > 1000:
                chunks.append(txt[:remaining] + "\n\n[TRUNCATED DUE TO SINGLE-SHOT CONTEXT BUDGET]\n")
            break
        chunks.append(txt)
        total += len(txt)
    return "\n\n".join(chunks)


def run_stateless_gemini(
    company_id: str,
    chapters_dir: Path,
    task_file: Path,
    receipts_dir: Path,
    model: str = "gemini-2.5-flash",
    max_chars: int = 350_000,
) -> dict[str, Any]:
    api_key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY is not set in environment.")

    receipts_dir.mkdir(parents=True, exist_ok=True)
    rubric = task_file.read_text(encoding="utf-8")
    corpus = build_stateless_corpus(chapters_dir, max_chars=max_chars)
    prompt = f"{rubric}\n\n---\n\n# SOURCE DRHP EXCERPTS\n\n{corpus}"

    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
    payload = {
        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.1, "maxOutputTokens": 8192},
    }
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=180) as resp:
            body = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        err_text = e.read().decode("utf-8", errors="ignore")
        raise RuntimeError(f"Gemini API HTTP {e.code}: {err_text[:500]}") from e
    elapsed = round(time.time() - t0, 2)

    candidates = body.get("candidates") or []
    text_out = ""
    if candidates:
        parts = candidates[0].get("content", {}).get("parts", [])
        text_out = "\n".join(p.get("text", "") for p in parts if "text" in p)

    usage = body.get("usageMetadata", {})
    receipt = {
        "companyId": company_id,
        "system": f"Stateless {model}",
        "elapsedSeconds": elapsed,
        "inputCharsSent": len(corpus),
        "usageMetadata": usage,
        "outputChars": len(text_out),
    }

    (receipts_dir / f"{company_id}_stateless_{model.replace('.', '_')}.md").write_text(text_out, encoding="utf-8")
    (receipts_dir / f"{company_id}_stateless_{model.replace('.', '_')}_meta.json").write_text(
        json.dumps(receipt, indent=2), encoding="utf-8"
    )
    print(f"  [Compare] Saved stateless {model} receipt for {company_id} ({elapsed}s, {len(text_out)} chars)")
    return receipt


def main() -> None:
    parser = argparse.ArgumentParser(description="Run single-shot stateless Gemini comparison on a DRHP.")
    parser.add_argument("--company-id", required=True)
    parser.add_argument("--chapters", type=Path, required=True)
    parser.add_argument("--task", type=Path, default=Path("tasks/sebi_icdr_10point_rubric.md"))
    parser.add_argument("--receipts", type=Path, default=Path("benchmarks/receipts"))
    parser.add_argument("--model", default="gemini-2.5-flash")
    args = parser.parse_args()
    run_stateless_gemini(args.company_id, args.chapters, args.task, args.receipts, args.model)


if __name__ == "__main__":
    main()
