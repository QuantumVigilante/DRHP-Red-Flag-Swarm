"""Hydrate web/public/data/audits.json from completed local Irys Swarm runs.

Preserves the 10-company December 2026 baseline, automatically upgrades any
company that has a completed runs/<slug>/blackboard_final.json to
`dataStatus = "live_swarm_run"`, and appends any additional PDFs (#11-#20+).
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any

from company_catalog import FLAGSHIP_FILINGS, resolve_company_meta


def parse_blackboard_json(bb_path: Path, run_dir: Path, meta: dict[str, Any]) -> dict[str, Any]:
    raw = json.loads(bb_path.read_text(encoding="utf-8"))
    raw_entries = raw.get("entries", [])
    if isinstance(raw_entries, dict):
        raw_entries = [
            {"id": k, **(v if isinstance(v, dict) else {"content": str(v)})}
            for k, v in raw_entries.items()
        ]

    entries: list[dict[str, Any]] = []
    for idx, e in enumerate(raw_entries, start=1):
        src = e.get("source") if isinstance(e.get("source"), dict) else {}
        content = str(e.get("content") or e.get("summary") or e.get("text") or "")
        evidence = str(src.get("evidence") or src.get("quote") or e.get("evidence") or "")
        page_match = re.search(r"\[PAGE\s+(\d+)\]|page\s+(\d+)", content + " " + evidence, re.I)
        page_num = int(page_match.group(1) or page_match.group(2)) if page_match else None
        entries.append(
            {
                "id": str(e.get("id") or e.get("entry_id") or f"e{idx}"),
                "type": str(e.get("type") or e.get("kind") or "observation").lower(),
                "iteration": int(e.get("iteration", e.get("created_at_iteration", 0)) or 0),
                "content": content,
                "sourceDoc": str(src.get("document") or src.get("file") or e.get("source_document") or "drhp_chapter"),
                "evidence": evidence,
                "page": page_num,
                "supports": e.get("supports") if isinstance(e.get("supports"), list) else [],
                "contradicts": e.get("contradicts") if isinstance(e.get("contradicts"), list) else [],
                "createdBy": str(e.get("created_by") or e.get("agent") or "worker"),
            }
        )

    max_iter = max((e["iteration"] for e in entries), default=0)
    trace: list[dict[str, Any]] = []
    running = {"observation": 0, "calculation": 0, "analysis": 0, "gap": 0, "strategy": 0}
    for it in range(max_iter + 1):
        for e in entries:
            if e["iteration"] != it:
                continue
            t = e["type"].rstrip("s")
            if t.startswith("obs"):
                running["observation"] += 1
            elif t.startswith("calc"):
                running["calculation"] += 1
            elif t.startswith("analys"):
                running["analysis"] += 1
            elif t.startswith("gap"):
                running["gap"] += 1
            elif t.startswith("strat"):
                running["strategy"] += 1
            else:
                running["observation"] += 1
        trace.append(
            {
                "iteration": it,
                "observations": running["observation"],
                "calculations": running["calculation"],
                "analyses": running["analysis"],
                "gaps": running["gap"],
                "strategies": running["strategy"],
                "totalEntries": sum(running.values()),
            }
        )

    selected = [
        e for e in entries if e["type"] in ("analysis", "analyses", "calculation", "gap") or e["contradicts"]
    ][:30]
    findings = []
    for idx, e in enumerate(selected, start=1):
        sev = "critical" if e["contradicts"] else "medium" if e["type"] == "gap" else "high"
        headline = (e["content"].split(".")[0][:120]).strip() or f"Blackboard Entry {e['id']}"
        findings.append(
            {
                "id": f"{meta['id']}-live-{idx}",
                "severity": sev,
                "category": e["type"].upper(),
                "headline": headline,
                "summary": e["content"],
                "metric": f"Iter {e['iteration']} · {e['id']}",
                "pageRef": f"PAGE {e['page']}" if e["page"] else "Cited in chapter",
                "sourceDoc": e["sourceDoc"],
                "verbatimQuote": e["evidence"] or e["content"],
                "supportingEntryIds": [e["id"], *e["supports"]],
                "contradictingEntryIds": e["contradicts"],
                "dataOrigin": "live_swarm_run",
            }
        )

    crit = sum(1 for f in findings if f["severity"] == "critical")
    high = sum(1 for f in findings if f["severity"] == "high")

    manifest_path = run_dir / "chapters" / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8")) if manifest_path.exists() else {}
    run_meta_path = run_dir / "swarm" / "run_meta.json"
    run_meta = json.loads(run_meta_path.read_text(encoding="utf-8")) if run_meta_path.exists() else {}

    signals = raw.get("signals")
    sig_count = len(signals) if isinstance(signals, (list, dict)) else 0

    return {
        **meta,
        "dataStatus": "live_swarm_run",
        "riskScore": min(98, 25 + crit * 18 + high * 7),
        "stats": {
            "pagesAudited": manifest.get("totalPages", "Local PDF"),
            "chaptersSplit": manifest.get("chaptersCount", len({e["sourceDoc"] for e in entries})),
            "redFlagsFound": len(findings),
            "criticalCount": crit,
            "highCount": high,
            "swarmEntries": len(entries),
            "signalsGenerated": sig_count,
            "iterations": max_iter,
            "elapsedSeconds": run_meta.get("elapsedSeconds"),
        },
        "findings": findings,
        "trace": trace,
        "blackboardSample": entries[:250],
    }


def hydrate_audits_json(project_root: Path) -> Path:
    audits_path = project_root / "web" / "public" / "data" / "audits.json"
    scorecard_path = project_root / "benchmarks" / "scorecard.json"
    runs_dir = project_root / "runs"

    audits = json.loads(audits_path.read_text(encoding="utf-8"))
    by_id: dict[str, dict[str, Any]] = {c["id"]: c for c in audits.get("companies", [])}

    if runs_dir.exists():
        for run_dir in sorted(p for p in runs_dir.iterdir() if p.is_dir()):
            bb_path = run_dir / "swarm" / "blackboard_final.json"
            if not bb_path.exists():
                continue
            pdf_guess = project_root / "raw_pdfs" / f"{run_dir.name}.pdf"
            meta = resolve_company_meta(pdf_guess)
            # Preserve richer baseline fields if already indexed
            existing = by_id.get(meta["id"], {})
            merged_meta = {
                **meta,
                "fy26RevenueCr": existing.get("fy26RevenueCr", meta.get("fy26RevenueCr")),
                "fy26PatCr": existing.get("fy26PatCr", meta.get("fy26PatCr")),
                "offerType": existing.get("offerType", meta.get("offerType")),
                "issueSizeLabel": existing.get("issueSizeLabel", meta.get("issueSizeLabel")),
                "issueSummary": existing.get("issueSummary", meta.get("issueSummary")),
            }
            live_card = parse_blackboard_json(bb_path, run_dir, merged_meta)
            by_id[live_card["id"]] = live_card
            print(f"  [Hydrate] Upgraded {live_card['name']} -> LIVE SWARM ({live_card['stats']['swarmEntries']} entries)")

    if scorecard_path.exists():
        audits["benchmark"] = json.loads(scorecard_path.read_text(encoding="utf-8"))

    # Sort: live swarm runs first, then risk score descending
    audits["companies"] = sorted(
        by_id.values(),
        key=lambda c: (0 if c.get("dataStatus") == "live_swarm_run" else 1, -(c.get("riskScore") or 0)),
    )
    audits_path.write_text(json.dumps(audits, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"[Hydrate] Updated {audits_path} ({len(audits['companies'])} total companies).")
    return audits_path


def main() -> None:
    parser = argparse.ArgumentParser(description="Hydrate web/public/data/audits.json with live swarm outputs.")
    parser.add_argument("--root", type=Path, default=Path("."))
    args = parser.parse_args()
    hydrate_audits_json(args.root.resolve())


if __name__ == "__main__":
    main()
