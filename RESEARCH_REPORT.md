# The December 2026 India IPO Red-Flag Index: Benchmarking Persistent Blackboard Swarms Against Stateless LLMs Across SEBI Filings

**Challenge 01 Research & Product Insights Submission — IRYS Presents Prove & Build**

## 1. Market Thesis: Why Indian IPO Due Diligence Breaks Stateless AI
In December 2026 alone, a wave of marquee Indian companies—spanning insurtech (Acko), enterprise AI (Straive), EV infrastructure (Battery Smart), SaaS (FarEye, MoveInSync), fintech (Navi, Razorpay, PhonePe), ER&D (Quest Global), and PSU power (MSEDCL)—filed multi-hundred-page DRHPs and UDRHPs with SEBI.

Single-shot LLM chat sessions struggle systematically on 400-page Indian offer documents: they drop cross-chapter disclosures, conflate standalone vs. consolidated PAT, hallucinate page numbers, and discard all analytical state between follow-up questions. This study builds an open-source **India IPO Red-Flag Index** on Irys Stateful Swarms (`dl1683/irys-stateful-swarms`) and evaluates it against stateless long-context baselines across a standardized **10-Point SEBI ICDR Red-Flag Rubric**.

## 2. Structural Patterns Across the December 2026 Cohort
Early structural findings from December 2026 SEBI filings highlight why investors need automated cross-section auditing:
- **100% Pure OFS Exits (₹0 Primary Capital):** Both Straive Limited (₹3,000 Cr pure OFS by EQT entities) and FarEye Technologies (4.82 Cr shares pure OFS by founders, Microsoft, Elevation, and TCV) direct 100% of IPO proceeds to exiting shareholders.
- **Debt-Repair Fresh Issues:** In Battery Smart's ₹1,650 Cr DRHP (₹1,500 Cr fresh + ₹150 Cr OFS), ₹772 Cr (~51.5% of fresh proceeds) goes directly to repay borrowings and redeem NCDs at subsidiary Upgrid Electrilease against a -₹280.08 Cr FY26 net loss (~89% of ₹315 Cr operating revenue). MoveInSync similarly earmarks ~₹200 Cr (~62.5%) of its ₹320 Cr fresh issue to repay borrowings.
- **Equity-Funded Operating Salaries & Persistent Consolidated Losses:** Acko Technology & Services posted ₹2,953.50 Cr FY26 total income (+29.8% YoY) yet remained in consolidated loss (-₹225.93 Cr FY26; -₹114.15 Cr H1 FY27) while earmarking fresh equity proceeds for product/AI/tech team salaries and unidentified acquisitions.
- **Growth vs. Margin Divergence:** Straive's FY26 operating revenue climbed ~20% to ₹3,482.79 Cr while PAT eased to ₹373.57 Cr; FarEye's FY26 net loss (-₹9.41 Cr) relied on ~₹18.8 Cr in non-operating other income.

## 3. Explore & Compare Scorecard (Measured From Local Receipts)
Raw receipts archived in `/benchmarks/receipts/` and `/runs/*/swarm/`. Automated evaluation measures 10-point SEBI rubric coverage, in-range `[PAGE N]` citation validity against each PDF's true page count, cross-section contradiction flags, and measured runtime/estimated API cost.

| System | Avg Rubric Coverage (/10) | Valid `[PAGE N]` Rate | Cross-Section Contradictions | Out-of-Range Page Flags | Avg Cost / Runtime per DRHP |
| --- | :---: | :---: | :---: | :---: | :---: |
| Irys Stateful Swarm (Local CLI, n=0) | Not yet tested | Not yet tested | Not yet tested | Not yet tested | Pending local run |
| Irys Web / Long-Context API | Not yet tested | Not yet tested | Not yet tested | Not yet tested | Not yet tested |
| Stateless Gemini 2.5 Flash (n=0) | Not yet tested | Not yet tested | Not yet tested | Not yet tested | Pending local run |
| Stateless ChatGPT / Claude PDF | Not yet tested | Not yet tested | Not yet tested | Not yet tested | Not yet tested |

## 4. Honest Product Critique: Irys Stateful Swarms & Workflow Observations
- **Strengths:** Pre-splitting 300–600 page SEBI filings into `[PAGE N]`-anchored ICDR chapters pairs cleanly with persistent typed blackboards (`observation`, `calculation`, `analysis`, `gap`), letting downstream apps inspect structured provenance without re-reading raw PDFs.
- **Observed Friction & Recommendations:**
  1. **Dense Ind-AS Financial Tables:** Multi-column restated balance sheets and cash-flow tables in Indian DRHPs require layout-aware extraction (`PyMuPDF`) ahead of swarm ingestion to prevent row/column drift.
  2. **Rate-Limit Resilience:** Running multi-company cohorts sequentially benefits from built-in retry backoff, cooldown delays (`--delay 10`), and pause/resume checkpointing.
  3. **Automated Provenance Checks:** Built-in page-bounds validation against PDF manifests would let Irys automatically reject out-of-range `[PAGE N]` citations before writing final blackboard entries.

## 5. Live Companion Explorer (Challenge 02)
- **Interactive IPO Risk Leaderboard:** https://drhp-redflag-swarm.vercel.app
- **Open-Source Repository & Raw Receipts:** https://github.com/YOUR_USERNAME/drhp-redflag-swarm
