"""Split a multi-hundred-page SEBI DRHP PDF into [PAGE N]-anchored chapter files.

Uses PyMuPDF (fitz) when installed for fast layout-preserving extraction and falls
back automatically to pypdf. Detects standard SEBI ICDR section boundaries
(Risk Factors, Objects of the Offer, Industry, Business, Financial Information,
Outstanding Litigation, etc.) and chunks cleanly when bookmarks are absent.
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any

ICDR_PATTERNS = [
    ("01_summary_and_general", re.compile(r"(SECTION\s+I|SUMMARY\s+OF\s+THE\s+OFFER|GENERAL\s+INFORMATION)", re.I)),
    ("02_risk_factors", re.compile(r"(SECTION\s+II|RISK\s+FACTORS)", re.I)),
    ("03_capital_and_objects", re.compile(r"(OBJECTS\s+OF\s+THE\s+OFFER|OBJECTS\s+OF\s+THE\s+ISSUE|CAPITAL\s+STRUCTURE|BASIS\s+FOR\s+OFFER\s+PRICE)", re.I)),
    ("04_business_and_industry", re.compile(r"(SECTION\s+IV|OUR\s+BUSINESS|INDUSTRY\s+OVERVIEW|KEY\s+REGULATIONS)", re.I)),
    ("05_management_and_promoters", re.compile(r"(OUR\s+MANAGEMENT|OUR\s+PROMOTERS|RELATED\s+PARTY\s+TRANSACTIONS)", re.I)),
    ("06_financial_information", re.compile(r"(SECTION\s+V|RESTATED\s+CONSOLIDATED\s+FINANCIAL|FINANCIAL\s+INFORMATION|MANAGEMENT'?S\s+DISCUSSION)", re.I)),
    ("07_litigation_and_approvals", re.compile(r"(SECTION\s+VI|OUTSTANDING\s+LITIGATION|GOVERNMENT\s+AND\s+OTHER\s+APPROVALS)", re.I)),
    ("08_offer_terms_and_other", re.compile(r"(SECTION\s+VII|TERMS\s+OF\s+THE\s+OFFER|OFFER\s+STRUCTURE|MAIN\s+PROVISIONS\s+OF\s+ARTICLES)", re.I)),
]


def extract_pages(pdf_path: Path) -> tuple[list[str], list[tuple[int, str]]]:
    """Return (list_of_page_texts, toc_entries[(page_1based, title)])."""
    try:
        import fitz  # type: ignore

        doc = fitz.open(str(pdf_path))
        toc = [(int(item[2]), str(item[1]).strip()) for item in doc.get_toc() if len(item) >= 3 and item[2] >= 1]
        pages = [doc.load_page(i).get_text("text") or "" for i in range(len(doc))]
        doc.close()
        return pages, toc
    except Exception:
        from pypdf import PdfReader

        reader = PdfReader(str(pdf_path))
        pages = [(p.extract_text() or "") for p in reader.pages]
        return pages, []


def assign_sections(pages: list[str], toc: list[tuple[int, str]], chunk_size: int = 60) -> dict[str, list[tuple[int, str]]]:
    """Group (page_num, text) into SEBI ICDR chapters or fixed page chunks."""
    total = len(pages)
    boundaries: list[tuple[int, str]] = []

    # 1. Try PDF TOC bookmarks first
    seen_buckets: set[str] = set()
    for page_no, title in toc:
        if page_no < 1 or page_no > total:
            continue
        for bucket, pat in ICDR_PATTERNS:
            if bucket not in seen_buckets and pat.search(title):
                boundaries.append((page_no, bucket))
                seen_buckets.add(bucket)
                break

    # 2. If TOC is sparse, scan top 400 chars of each page for section headers
    if len(boundaries) < 4:
        boundaries = []
        seen_buckets = set()
        for idx, text in enumerate(pages, start=1):
            head = text[:450]
            for bucket, pat in ICDR_PATTERNS:
                if bucket not in seen_buckets and pat.search(head):
                    boundaries.append((idx, bucket))
                    seen_buckets.add(bucket)
                    break

    boundaries.sort(key=lambda x: x[0])

    # 3. Fallback: uniform chunks if document is scanned/unindexed
    if len(boundaries) < 3:
        sections: dict[str, list[tuple[int, str]]] = {}
        for start in range(0, total, chunk_size):
            end = min(total, start + chunk_size)
            key = f"chunk_{start + 1:04d}_to_{end:04d}"
            sections[key] = [(p, pages[p - 1]) for p in range(start + 1, end + 1)]
        return sections

    # Ensure page 1 is covered
    if boundaries[0][0] > 1:
        boundaries.insert(0, (1, "00_cover_and_toc"))

    sections = {}
    for i, (start_p, name) in enumerate(boundaries):
        end_p = (boundaries[i + 1][0] - 1) if i + 1 < len(boundaries) else total
        if end_p < start_p:
            continue
        # Sub-split very large chapters (>90 pages) so swarm workers stay sharp
        if (end_p - start_p + 1) > 90:
            part = 1
            for sub_start in range(start_p, end_p + 1, 80):
                sub_end = min(end_p, sub_start + 79)
                sections[f"{name}_part{part}"] = [(p, pages[p - 1]) for p in range(sub_start, sub_end + 1)]
                part += 1
        else:
            sections[name] = [(p, pages[p - 1]) for p in range(start_p, end_p + 1)]
    return sections


def split_drhp_pdf(pdf_path: Path, out_dir: Path) -> dict[str, Any]:
    out_dir.mkdir(parents=True, exist_ok=True)
    pages, toc = extract_pages(pdf_path)
    sections = assign_sections(pages, toc)

    chapter_files: list[dict[str, Any]] = []
    for name, page_items in sections.items():
        md_path = out_dir / f"{name}.md"
        parts = [f"# {pdf_path.name} — {name}\n"]
        for page_no, text in page_items:
            cleaned = re.sub(r"\n{3,}", "\n\n", text.strip())
            parts.append(f"\n[PAGE {page_no}]\n{cleaned}\n")
        md_path.write_text("\n".join(parts), encoding="utf-8")
        chapter_files.append(
            {
                "file": md_path.name,
                "startPage": page_items[0][0],
                "endPage": page_items[-1][0],
                "pageCount": len(page_items),
            }
        )

    manifest = {
        "sourcePdf": pdf_path.name,
        "totalPages": len(pages),
        "chaptersCount": len(chapter_files),
        "chapters": chapter_files,
    }
    (out_dir / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description="Split a SEBI DRHP PDF into [PAGE N]-anchored chapters.")
    parser.add_argument("pdf", type=Path, help="Path to DRHP PDF")
    parser.add_argument("--out", type=Path, required=True, help="Output directory for chapter .md files")
    args = parser.parse_args()
    manifest = split_drhp_pdf(args.pdf, args.out)
    print(f"Split {manifest['sourcePdf']} ({manifest['totalPages']} pages) -> {manifest['chaptersCount']} chapter files in {args.out}")


if __name__ == "__main__":
    main()
