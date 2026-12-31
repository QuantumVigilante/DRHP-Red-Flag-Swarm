"""Auto-discovery pause/resume batch orchestrator for India IPO Red-Flag Index.

Discovers every .pdf inside raw_pdfs/, splits each into [PAGE N]-anchored SEBI
ICDR chapters, runs Irys Stateful Swarms (skipping already-completed companies
unless --force is passed), runs stateless Gemini comparison baselines on the top
N filings, and hydrates web/public/data/audits.json.
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from company_catalog import resolve_company_meta, slugify_pdf_stem
from compare_stateless import run_stateless_gemini
from hydrate_web import hydrate_audits_json
from run_swarm import run_swarm_for_company
from split_drhp import split_drhp_pdf


def main() -> None:
    parser = argparse.ArgumentParser(description="Batch-audit SEBI DRHP PDFs with Irys Stateful Swarms.")
    parser.add_argument("--max-companies", type=int, default=20, help="Maximum PDFs to process in this run.")
    parser.add_argument("--compare-top", type=int, default=4, help="Run stateless Gemini comparison on first N PDFs.")
    parser.add_argument("--delay", type=int, default=5, help="Cooldown seconds between companies (rate-limit safety).")
    parser.add_argument("--model", default="gemini-2.5-flash", help="Gemini model name.")
    parser.add_argument("--max-iterations", type=int, default=8, help="Max swarm iterations per DRHP.")
    parser.add_argument("--force", action="store_true", help="Re-run companies even if blackboard_final.json exists.")
    args = parser.parse_args()

    project_root = SCRIPT_DIR.parent
    raw_dir = project_root / "raw_pdfs"
    runs_dir = project_root / "runs"
    task_file = project_root / "tasks" / "sebi_icdr_10point_rubric.md"
    vendor_dir = project_root / "vendor" / "irys-stateful-swarms"
    receipts_dir = project_root / "benchmarks" / "receipts"

    pdfs = sorted(raw_dir.glob("*.pdf"))
    if not pdfs:
        print(f"[ERROR] No PDFs found in {raw_dir}. See raw_pdfs/SEBI_DEC2026_SOURCES.md.")
        sys.exit(1)

    selected_pdfs = pdfs[: args.max_companies]
    print(f"Found {len(pdfs)} PDF(s) in raw_pdfs/. Processing up to {len(selected_pdfs)}...\n")

    for idx, pdf_path in enumerate(selected_pdfs, start=1):
        slug = slugify_pdf_stem(pdf_path)
        meta = resolve_company_meta(pdf_path)
        run_dir = runs_dir / slug
        chapters_dir = run_dir / "chapters"
        swarm_dir = run_dir / "swarm"
        bb_path = swarm_dir / "blackboard_final.json"

        print(f"[{idx}/{len(selected_pdfs)}] {meta['name']} ({pdf_path.name})")

        # Step 1: Split PDF into [PAGE N]-anchored chapters
        if args.force or not (chapters_dir / "manifest.json").exists():
            manifest = split_drhp_pdf(pdf_path, chapters_dir)
            print(f"  [Split] {manifest['totalPages']} pages -> {manifest['chaptersCount']} chapter files")
        else:
            print("  [Split] Reusing existing chapters/manifest.json")

        # Step 2: Run Irys Stateful Swarm (pause/resume safe)
        if args.force or not bb_path.exists():
            run_swarm_for_company(
                docs_dir=chapters_dir,
                task_file=task_file,
                out_dir=swarm_dir,
                vendor_dir=vendor_dir,
                model=args.model,
                max_iterations=args.max_iterations,
            )
        else:
            print("  [Irys Swarm] Skipping (blackboard_final.json already exists; pass --force to re-run)")

        # Step 3: Stateless LLM Comparison on top N filings
        if idx <= args.compare_top:
            receipt_file = receipts_dir / f"{meta['id']}_stateless_{args.model.replace('.', '_')}.md"
            if args.force or not receipt_file.exists():
                try:
                    run_stateless_gemini(
                        company_id=meta["id"],
                        chapters_dir=chapters_dir,
                        task_file=task_file,
                        receipts_dir=receipts_dir,
                        model=args.model,
                    )
                except Exception as exc:
                    print(f"  [WARN] Stateless comparison failed for {meta['id']}: {exc}")
            else:
                print(f"  [Compare] Skipping (existing receipt: {receipt_file.name})")

        # Hydrate incrementally after each company so progress is never lost
        hydrate_audits_json(project_root)

        if idx < len(selected_pdfs) and args.delay > 0:
            print(f"  [Cooldown] Waiting {args.delay}s before next filing...\n")
            time.sleep(args.delay)

    print("\n[ALL DONE] Batch pipeline complete. Preview via: cd web && npm run dev")


if __name__ == "__main__":
    main()
