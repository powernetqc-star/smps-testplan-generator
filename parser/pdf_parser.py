"""
Core PDF parser for Powernet approval documents.
Extracts text and tables from each section using pdfplumber.
"""

import pdfplumber
import re
from io import BytesIO
from typing import Optional


def extract_all_text(pdf_bytes: bytes) -> list[dict]:
    """Extract text from all pages, returning list of {page, text}."""
    pages = []
    with pdfplumber.open(BytesIO(pdf_bytes)) as pdf:
        for i, page in enumerate(pdf.pages):
            text = page.extract_text() or ""
            pages.append({"page": i + 1, "text": text})
    return pages


def extract_tables(pdf_bytes: bytes) -> list[dict]:
    """Extract tables from all pages, returning list of {page, tables}."""
    result = []
    with pdfplumber.open(BytesIO(pdf_bytes)) as pdf:
        for i, page in enumerate(pdf.pages):
            tables = page.extract_tables() or []
            if tables:
                result.append({"page": i + 1, "tables": tables})
    return result


def find_toc_page(pages: list[dict]) -> Optional[int]:
    """Find the Table of Contents page (usually page 3)."""
    for p in pages[:10]:
        text = p["text"]
        text_upper = text.upper()
        # Look for standalone CONTENTS heading, not part of other text
        if "TABLE OF CONTENTS" in text_upper:
            return p["page"]
        # Powernet format: "( CONTENTS )" as section header
        if re.search(r"\(\s*CONTENTS\s*\)", text_upper):
            return p["page"]
        # Generic: "CONTENTS" at start of line followed by section list
        if re.search(r"^CONTENTS\s*$", text, re.MULTILINE | re.IGNORECASE):
            return p["page"]
        # Check if page has numbered section references (e.g., "P5", "P6")
        if re.search(r"CONTENTS", text_upper) and re.search(r"P\d+", text):
            # Verify it has section-like entries
            if re.search(r"\d+\.\s+(?:REVISION|ELECTRICAL|COMPONENT|CIRCUIT)", text_upper):
                return p["page"]
    return None


def parse_toc_page_numbers(pages: list[dict]) -> dict[str, tuple[int, int]]:
    """
    Parse TOC to extract actual page numbers for each section.
    Returns dict of section_name -> (start_page, end_page).
    """
    toc_page = find_toc_page(pages)
    if toc_page is None:
        return {}

    toc_text = ""
    for p in pages:
        if p["page"] == toc_page:
            toc_text = p["text"]
            break

    if not toc_text:
        return {}

    # Parse lines like "2. ELECTRICAL SPECIFICATION …… P6"
    section_entries = []
    toc_patterns = [
        (r"ELECTRICAL\s*SPECIFICATION\s*[…\.]*\s*P?(\d+)", "electrical_spec"),
        (r"COMPONENT\s*LIST\s*[…\.]*\s*P?(\d+)", "component_list"),
        (r"CIRCUIT\s*DRAWING\s*[…\.]*\s*P?(\d+)", "circuit_drawing"),
        (r"BLOCK\s*DIAGRAM\s*[…\.]*\s*P?(\d+)", "block_diagram"),
        (r"BOARD\s*PHOTOGRAPHY\s*[…\.]*\s*P?(\d+)", "board_photo"),
        (r"PCB\s*DRAWING\s*[…\.]*\s*P?(\d+)", "pcb_drawing"),
        (r"TEST\s*RESULT\s*[…\.]*\s*P?(\d+)", "test_result"),
        (r"STRESS\s*DATA\s*[…\.]*\s*P?(\d+)", "stress_data"),
        (r"EDGE\s*DATA\s*[…\.]*\s*P?(\d+)", "edge_data"),
        (r"REVISION\s*HISTORY\s*[…\.]*\s*P?(\d+)", "revision_history"),
        (r"PACKING\s*DRAWING\s*[…\.]*\s*P?(\d+)", "packing"),
        (r"LABEL\s*DRAWING\s*[…\.]*\s*P?(\d+)", "label"),
        (r"MVT\s*[…\.]*\s*P?(\d+)", "mvt_result"),
        (r"MECHANICAL\s*DRAWING\s*[…\.]*\s*P?(\d+)", "mechanical"),
    ]

    for pattern, name in toc_patterns:
        m = re.search(pattern, toc_text, re.IGNORECASE)
        if m:
            start = int(m.group(1))
            section_entries.append((start, name))

    # Sort by start page
    section_entries.sort(key=lambda x: x[0])

    # Calculate end pages
    sections = {}
    for i, (start, name) in enumerate(section_entries):
        if i + 1 < len(section_entries):
            end = section_entries[i + 1][0] - 1
        else:
            end = len(pages)
        sections[name] = (start, end)

    return sections


def find_section_pages(pages: list[dict]) -> dict[str, int]:
    """Parse TOC or headers to find section start pages."""
    # First try TOC-based detection
    toc_sections = parse_toc_page_numbers(pages)
    if toc_sections:
        return {name: start for name, (start, _) in toc_sections.items()}

    # Fallback: header-based scan
    sections = {}
    section_patterns = [
        (r"(?:1|I)[\.\s]+REVISION\s*HISTORY", "revision_history"),
        (r"(?:2|II)[\.\s]+ELECTRICAL\s*SPECIFICATION", "electrical_spec"),
        (r"(?:3|III)[\.\s]+COMPONENT\s*LIST", "component_list"),
        (r"(?:4|IV)[\.\s]+CIRCUIT\s*DRAWING", "circuit_drawing"),
        (r"(?:8|VIII)[\.\s]+TEST\s*RESULT", "test_result"),
        (r"(?:13|XIV)[\.\s]+MVT", "mvt_result"),
    ]
    for p in pages:
        for pattern, name in section_patterns:
            if re.search(pattern, p["text"], re.IGNORECASE):
                if name not in sections:
                    sections[name] = p["page"]
    return sections


def identify_section_from_header(text: str) -> Optional[str]:
    """Identify which section a page belongs to from its header."""
    header_patterns = {
        "ELECTRICAL SPECIFICATION": "electrical_spec",
        "GENERAL SPECIFICATION": "electrical_spec",
        "COMPONENT LIST": "component_list",
        "CIRCUIT DRAWING": "circuit_drawing",
        "BLOCK DIAGRAM": "block_diagram",
        "BOARD PHOTOGRAPHY": "board_photo",
        "PCB DRAWING": "pcb_drawing",
        "TEST RESULT": "test_result",
        "STRESS DATA": "stress_data",
        "EDGE DATA": "edge_data",
        "PACKING DRAWING": "packing",
        "LABEL DRAWING": "label",
        "RoHS": "rohs",
        "MVT": "mvt_result",
        "REVISION HISTORY": "revision_history",
    }
    first_lines = text[:500].upper()
    for keyword, section in header_patterns.items():
        if keyword.upper() in first_lines:
            return section
    return None


def extract_electrical_spec_pages(pages: list[dict]) -> list[dict]:
    """Get all pages belonging to the Electrical Specification section."""
    # Method 1: Use TOC page ranges (most reliable)
    toc_sections = parse_toc_page_numbers(pages)
    if "electrical_spec" in toc_sections:
        start, end = toc_sections["electrical_spec"]
        return [p for p in pages if start <= p["page"] <= end]

    # Method 2: Header-based detection, skipping TOC page
    toc_page = find_toc_page(pages)
    spec_pages = []
    in_section = False

    for p in pages:
        # Skip the TOC page itself
        if toc_page and p["page"] == toc_page:
            continue

        section = identify_section_from_header(p["text"])
        if section == "electrical_spec":
            in_section = True
        elif section is not None and section != "electrical_spec":
            if in_section:
                break

        if in_section:
            spec_pages.append(p)

    return spec_pages


def parse_document(pdf_bytes: bytes) -> dict:
    """Main entry point: parse entire PDF and return structured data."""
    pages = extract_all_text(pdf_bytes)
    if not pages:
        return {"error": "No text extracted from PDF."}

    section_pages = find_section_pages(pages)
    spec_pages = extract_electrical_spec_pages(pages)

    tables = []
    with pdfplumber.open(BytesIO(pdf_bytes)) as pdf:
        for p_info in spec_pages:
            page_idx = p_info["page"] - 1
            if page_idx < len(pdf.pages):
                page_tables = pdf.pages[page_idx].extract_tables() or []
                for tbl in page_tables:
                    tables.append({"page": p_info["page"], "data": tbl})

    return {
        "pages": pages,
        "section_pages": section_pages,
        "spec_pages": spec_pages,
        "spec_tables": tables,
        "total_pages": len(pages),
    }
