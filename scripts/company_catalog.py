"""Catalog of December 2026 SEBI IPO filings and baseline metadata.

Matches downloaded PDFs in raw_pdfs/ to pre-indexed flagship entries so live
Irys Stateful Swarm runs automatically upgrade matching cards on the leaderboard,
while any additional PDF (#11-#20+) is auto-registered seamlessly.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

FLAGSHIP_FILINGS: dict[str, dict[str, Any]] = {
    "straive_drhp": {
        "id": "straive",
        "name": "Straive Limited",
        "filingDate": "Dec 30, 2026",
        "filingType": "DRHP",
        "sector": "Enterprise AI & Data Solutions",
        "offerType": "Pure OFS",
        "issueSizeLabel": "₹3,000 Cr (100% OFS)",
        "issueSummary": "Pure Offer for Sale of up to ₹3,000 Cr by EQT entities; ₹0 fresh capital flows to the company.",
        "fy26RevenueCr": 3482.79,
        "fy26PatCr": 373.57,
        "sebiUrl": "https://www.sebi.gov.in/filings/public-issues/dec-2026/straive-limited-drhp_106545.html",
    },
    "battery_smart_drhp": {
        "id": "battery_smart",
        "name": "Battery Smart Limited",
        "filingDate": "Dec 29, 2026",
        "filingType": "DRHP",
        "sector": "EV Battery Swapping Infrastructure",
        "offerType": "Hybrid",
        "issueSizeLabel": "₹1,650 Cr (₹1,500 Cr Fresh)",
        "issueSummary": "₹1,500 Cr fresh issue + ₹150 Cr OFS; ~₹772 Cr (~51.5% of fresh proceeds) earmarked for debt repayment & NCD redemption at subsidiary Upgrid Electrilease.",
        "fy26RevenueCr": 315.0,
        "fy26PatCr": -280.08,
        "sebiUrl": "https://www.sebi.gov.in/filings/public-issues/dec-2026/battery-smart-limited-drhp_106505.html",
    },
    "fareye_drhp": {
        "id": "fareye",
        "name": "FarEye Technologies Limited",
        "filingDate": "Dec 28, 2026",
        "filingType": "DRHP",
        "sector": "Logistics & Supply Chain SaaS",
        "offerType": "Pure OFS",
        "issueSizeLabel": "4.82 Cr Shares (100% OFS)",
        "issueSummary": "100% Offer for Sale of up to 4.82 Cr equity shares by founders, Microsoft, Elevation Capital, and TCV; ₹0 primary capital.",
        "fy26RevenueCr": None,
        "fy26PatCr": -9.41,
        "sebiUrl": "https://www.sebi.gov.in/filings/public-issues/dec-2026/fareye-technologies-limited-drhp_106536.html",
    },
    "acko_drhp": {
        "id": "acko",
        "name": "Acko Technology & Services Limited",
        "filingDate": "Dec 24, 2026",
        "filingType": "DRHP",
        "sector": "Digital Insurtech",
        "offerType": "Hybrid",
        "issueSizeLabel": "Fresh + OFS",
        "issueSummary": "Consolidated FY26 total income rose 29.8% YoY to ₹2,953.50 Cr while consolidated losses persisted (-₹225.93 Cr FY26; -₹114.15 Cr H1 FY27); fresh equity earmarked for product/AI/tech salaries & acquisitions.",
        "fy26RevenueCr": 2953.50,
        "fy26PatCr": -225.93,
        "sebiUrl": "https://www.sebi.gov.in/filings/public-issues/dec-2026/acko-technology-and-services-limited-drhp_106477.html",
    },
    "moveinsync_drhp": {
        "id": "moveinsync",
        "name": "MoveInSync Technology Solutions Limited",
        "filingDate": "Dec 29, 2026",
        "filingType": "DRHP",
        "sector": "Workplace Mobility SaaS",
        "offerType": "Hybrid",
        "issueSizeLabel": "₹320 Cr Fresh + 2.86 Cr OFS",
        "issueSummary": "Fresh issue up to ₹320 Cr (with ~₹200 Cr / ~62.5% allocated to debt repayment and ₹64 Cr pre-IPO option) plus 2.86 Cr share OFS by promoters & Nexus/BVP/Qualcomm.",
        "fy26RevenueCr": 778.63,
        "fy26PatCr": 22.43,
        "sebiUrl": "https://www.sebi.gov.in/sebiweb/home/HomeAction.do?doListing=yes&sid=3&ssid=15&smid=10",
    },
    "navi_drhp": {
        "id": "navi",
        "name": "Navi Limited",
        "filingDate": "Dec 10, 2026",
        "filingType": "DRHP",
        "sector": "Digital Lending & Fintech",
        "offerType": "Pure Fresh",
        "issueSizeLabel": "₹3,000 Cr (100% Fresh)",
        "issueSummary": "100% fresh issue of up to ₹3,000 Cr (₹1,200 Cr for Navi Finserv NBFC capital base, ₹500 Cr debt repayment, ₹580 Cr customer acquisition & promotion); FY26 PAT -₹465.99 Cr, H1 FY27 PAT +₹130.77 Cr.",
        "fy26RevenueCr": 3006.17,
        "fy26PatCr": -465.99,
        "sebiUrl": "https://www.sebi.gov.in/sebiweb/home/HomeAction.do?doListing=yes&sid=3&ssid=15&smid=10",
    },
    "razorpay_udrhp": {
        "id": "razorpay",
        "name": "Razorpay Software Limited",
        "filingDate": "Dec 02, 2026",
        "filingType": "UDRHP-I",
        "sector": "Payments & Merchant Fintech",
        "offerType": "Hybrid",
        "issueSizeLabel": "₹2,700 Cr Fresh + 30.64 Cr OFS",
        "issueSummary": "Fresh issue up to ₹2,700 Cr (cloud ₹530 Cr, AI/tech ₹440 Cr, international hiring ₹375 Cr, brand ₹350 Cr; ~₹1,005 Cr GCP/unallocated) + 30.64 Cr share OFS led by Tiger Global & founders.",
        "fy26RevenueCr": 4400.73,
        "fy26PatCr": -391.9,
        "sebiUrl": "https://www.sebi.gov.in/sebiweb/home/HomeAction.do?doListing=yes&sid=3&ssid=15&smid=10",
    },
    "quest_global_drhp": {
        "id": "quest_global",
        "name": "Quest Global Limited",
        "filingDate": "Dec 24, 2026",
        "filingType": "DRHP",
        "sector": "Engineering R&D Services",
        "offerType": "Hybrid",
        "issueSizeLabel": "Large Multi-Entity OFS + Fresh",
        "issueSummary": "DRHP dated Dec 24, 2026 featuring multi-tranche OFS by And3 Holdings Pte. Ltd. (up to ₹1,440 Cr) and investor selling shareholders (up to ₹3,840 Cr & ₹290 Cr) plus pre-IPO placement option up to ₹960 Cr.",
        "fy26RevenueCr": None,
        "fy26PatCr": None,
        "sebiUrl": "https://www.sebi.gov.in/sebiweb/home/HomeAction.do?doListing=yes&sid=3&ssid=15&smid=10",
    },
    "phonepe_addendum": {
        "id": "phonepe",
        "name": "PhonePe Limited",
        "filingDate": "Dec 08, 2026",
        "filingType": "Addendum to UDRHP-I",
        "sector": "Digital Payments & Financial Services",
        "offerType": "Hybrid",
        "issueSizeLabel": "UDRHP-I Addendum",
        "issueSummary": "Addendum cum Corrigendum dated Dec 8, 2026 updating PhonePe's UDRHP-I disclosures ahead of SEBI review; drop local PDF to run full cross-addendum diff audit.",
        "fy26RevenueCr": None,
        "fy26PatCr": None,
        "sebiUrl": "https://www.sebi.gov.in/filings/public-issues/dec-2026/phonepe-limited-addendum-cum-corrigendum-to-the-udrhp-i_106151.html",
    },
    "msedcl_drhp": {
        "id": "msedcl",
        "name": "Maharashtra State Electricity Distribution Co. Ltd (MSEDCL)",
        "filingDate": "Dec 02, 2026",
        "filingType": "DRHP",
        "sector": "Power Distribution (State PSU)",
        "offerType": "Hybrid",
        "issueSizeLabel": "Mainboard PSU DRHP",
        "issueSummary": "State electricity distribution utility DRHP filed Dec 2, 2026 (BRLMs: SBI Caps, Axis, DAM, IIFL, Motilal Oswal); drop local PDF to audit AT&C losses, state receivables, and contingent liabilities.",
        "fy26RevenueCr": None,
        "fy26PatCr": None,
        "sebiUrl": "https://www.sebi.gov.in/filings/public-issues/dec-2026/maharashtra-state-electricity-distribution-company-limited-drhp_83102.html",
    },
}


def slugify_pdf_stem(pdf_path: Path) -> str:
    stem = pdf_path.stem.lower().strip()
    return re.sub(r"[^a-z0-9]+", "_", stem).strip("_")


def resolve_company_meta(pdf_path: Path) -> dict[str, Any]:
    stem = slugify_pdf_stem(pdf_path)
    if stem in FLAGSHIP_FILINGS:
        return dict(FLAGSHIP_FILINGS[stem])
    # Fuzzy prefix match against flagship keys
    for key, meta in FLAGSHIP_FILINGS.items():
        short_id = meta["id"]
        if stem == short_id or stem.startswith(short_id + "_"):
            return dict(meta)
    clean_title = " ".join(w.capitalize() for w in stem.replace("_drhp", "").replace("_udrhp", "").replace("_addendum", "").split("_") if w)
    filing_type = "Addendum" if "addendum" in stem else "UDRHP-I" if "udrhp" in stem else "DRHP"
    return {
        "id": stem,
        "name": clean_title or pdf_path.stem,
        "filingDate": "Dec 2026 (Local PDF)",
        "filingType": filing_type,
        "sector": "SEBI Mainboard Filing",
        "offerType": "Hybrid",
        "issueSizeLabel": "Auto-Discovered PDF",
        "issueSummary": f"Auto-discovered from raw_pdfs/{pdf_path.name} and audited by Irys Stateful Swarm.",
        "fy26RevenueCr": None,
        "fy26PatCr": None,
        "sebiUrl": "https://www.sebi.gov.in/sebiweb/home/HomeAction.do?doListing=yes&sid=3&ssid=15&smid=10",
    }
