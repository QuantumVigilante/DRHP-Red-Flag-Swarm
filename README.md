# India IPO Red-Flag Index — DRHP Red-Flag Swarm (v2)

Scalable Multi-IPO SEBI DRHP Due-Diligence Engine & Public Risk Leaderboard built natively on `dl1683/irys-stateful-swarms`.
Dual-track submission for **IRYS Presents Prove & Build** (Challenge 01: Research & Product Insights + Challenge 02: Open-Source Engineering).

## What's Inside
1. **Auto-Discovery Batch Pipeline (`scripts/batch_run.py` + `run_all.ps1`)**: Drop 1, 10, or 20+ SEBI DRHP PDFs into `raw_pdfs/` (checklist in `raw_pdfs/SEBI_DEC2026_SOURCES.md`). The runner splits each filing into `[PAGE N]`-anchored ICDR chapters, executes `irys-stateful-swarms` with pause/resume checkpointing, and runs stateless LLM comparisons on your top flagship filings.
2. **Pre-Indexed December 2026 Cohort (10 Flagship Indian IPOs)**: Straive, Battery Smart, Acko, FarEye, MoveInSync, Navi, Razorpay (UDRHP-I), Quest Global, MSEDCL, and PhonePe (Addendum) — automatically upgrading to `LIVE SWARM` receipts as each local run finishes, and scaling smoothly to 20+ filings.
3. **Interactive IPO Risk Leaderboard (`web/`)**: Institutional editorial web app (React + Vite + Tailwind + Recharts) featuring a sortable multi-IPO screener, Cross-IPO Pattern Analytics, Deep Audit cards, multi-file `blackboard_final.json` upload, and an editable Explore & Compare scorecard.

## Quickstart (Windows PowerShell)

```powershell
# 1. Smoke test with 1 SEBI DRHP PDF in raw_pdfs\ (see raw_pdfs\SEBI_DEC2026_SOURCES.md)
powershell -ExecutionPolicy Bypass -File .un_all.ps1 -MaxCompanies 1 -CompareTop 1

# 2. Scale to your full batch (completed runs are skipped automatically)
powershell -ExecutionPolicy Bypass -File .un_all.ps1 -MaxCompanies 20 -CompareTop 4 -DelaySeconds 10

# 3. Preview locally or deploy to Vercel
cd web && npm run dev
npx vercel --cwd web --prod
```

## Disclaimer
Open-source financial research tool built for IRYS Presents Prove & Build. Not SEBI-registered investment advice.
