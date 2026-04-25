"""
PDF export for SMPS Test Plans.
Uses fpdf2 to generate landscape PDF with test plan tables.
"""

import io
from datetime import datetime
from fpdf import FPDF


class TestPlanPDF(FPDF):
    """Custom PDF class for test plan output."""

    def __init__(self, product_info: dict, process_label: str):
        super().__init__(orientation="L", unit="mm", format="A4")
        self.product_info = product_info
        self.process_label = process_label
        self.set_auto_page_break(auto=True, margin=15)

    def header(self):
        self.set_font("Helvetica", "B", 12)
        self.cell(0, 8, f"Test Plan - {self.process_label}", align="C", new_x="LMARGIN", new_y="NEXT")

        self.set_font("Helvetica", "", 8)
        info_line = (
            f"Model: {self.product_info.get('model_name', '')}  |  "
            f"P/N: {self.product_info.get('part_number', '')}  |  "
            f"Rev: {self.product_info.get('revision', '')}  |  "
            f"Type: {self.product_info.get('product_type', '')}  |  "
            f"Date: {datetime.now().strftime('%Y-%m-%d')}"
        )
        self.cell(0, 5, info_line, align="C", new_x="LMARGIN", new_y="NEXT")
        self.ln(3)

    def footer(self):
        self.set_y(-10)
        self.set_font("Helvetica", "I", 7)
        self.cell(0, 5, f"Page {self.page_no()}/{{nb}}", align="C")
        self.cell(0, 5, "Powernet Technologies Corp.", align="R")


def _calculate_col_widths(columns: list[dict], page_width: float) -> list[float]:
    """Calculate column widths proportional to defined widths."""
    total_defined = sum(c["width"] for c in columns)
    available = page_width - 20  # margins
    return [c["width"] / total_defined * available for c in columns]


def _get_item_load_pdf(item: dict, channel_name: str, channels: list[dict]) -> str:
    """Get load description for PDF output."""
    load_text = item.get("output_load", "")
    if load_text in ("No Load", "Short Circuit"):
        return load_text

    for ch in channels:
        if ch["name"] == channel_name:
            if "MIN~MAX" in load_text.upper():
                return f"{ch.get('current_min', 0)}~{ch.get('current_max', 0)}A"
            elif "MAX" in load_text.upper():
                return f"{ch.get('current_max', 0)}A"
            elif "TYP" in load_text.upper():
                return f"{ch.get('current_typ', 0)}A"
    return load_text


def _get_spec_value_pdf(item: dict, channel_name: str, field: str) -> str:
    """Get spec value for PDF output."""
    specs = item.get("specs", {})

    if channel_name in specs:
        val = specs[channel_name].get(field)
        if val is not None and val != 0:
            unit = specs[channel_name].get("unit", "")
            return f"{val}{unit}"

    if "_global" in specs:
        gs = specs["_global"]
        if field == "min" and "value" in gs and gs["value"]:
            return str(gs["value"])
        val = gs.get(field)
        if val is not None and val != 0:
            unit = gs.get("unit", "")
            return f"{val}{unit}"
        if field == "max" and "value" in gs and gs["value"]:
            return ""

    return ""


def build_pdf_columns(output_channels: list[dict]) -> list[dict]:
    """Build column definitions for PDF table."""
    columns = [
        {"key": "no", "header": "NO", "width": 4},
        {"key": "test_item", "header": "Test Item", "width": 20},
        {"key": "input_condition", "header": "Input Cond.", "width": 14},
    ]

    for ch in output_channels:
        columns.append({
            "key": f"load_{ch['name']}",
            "header": f"Load ({ch['name']})",
            "width": 12,
            "channel": ch["name"],
            "field": "load",
        })

    for ch in output_channels:
        columns.append({
            "key": f"min_{ch['name']}",
            "header": f"MIN ({ch['name']})",
            "width": 11,
            "channel": ch["name"],
            "field": "min",
        })
        columns.append({
            "key": f"max_{ch['name']}",
            "header": f"MAX ({ch['name']})",
            "width": 11,
            "channel": ch["name"],
            "field": "max",
        })

    columns.append({"key": "remarks", "header": "Remarks", "width": 18})
    return columns


def generate_pdf(
    product_info: dict,
    test_items: list[dict],
    output_channels: list[dict],
    processes: dict,
    all_items_map: dict,
) -> bytes:
    """
    Generate PDF with per-process pages.

    Returns bytes of the PDF file.
    """
    process_names = ["FT1", "FT2", "OQC"]
    process_labels = {"FT1": "FT#1", "FT2": "FT#2", "OQC": "OQC"}

    columns = build_pdf_columns(output_channels)
    all_bytes = io.BytesIO()

    # Generate separate PDF per process, then combine
    # For simplicity, generate a single PDF with page breaks
    pdf = TestPlanPDF(product_info, "All Processes")
    pdf.alias_nb_pages()

    for proc_name in process_names:
        proc_label = process_labels[proc_name]
        proc_data = processes.get(proc_name, {})
        items_list = proc_data.get("items", [])

        pdf.process_label = proc_label
        pdf.add_page()

        col_widths = _calculate_col_widths(columns, 297)  # A4 landscape width

        # Header row
        pdf.set_font("Helvetica", "B", 7)
        pdf.set_fill_color(68, 114, 196)
        pdf.set_text_color(255, 255, 255)

        row_height = 8
        for i, col in enumerate(columns):
            pdf.cell(col_widths[i], row_height, col["header"], border=1, align="C", fill=True)
        pdf.ln()

        # Data rows
        pdf.set_text_color(0, 0, 0)
        pdf.set_font("Helvetica", "", 7)

        for row_idx, item_entry in enumerate(items_list, 1):
            item_id = item_entry.get("item_id", "")
            item = all_items_map.get(item_id, {})
            if not item:
                continue

            spec_overrides = item_entry.get("spec_overrides", {})

            if row_idx % 2 == 0:
                pdf.set_fill_color(217, 226, 243)
                fill = True
            else:
                fill = False

            for i, col_def in enumerate(columns):
                key = col_def["key"]
                if key == "no":
                    val = str(row_idx)
                elif key == "test_item":
                    val = item.get("name", "")
                elif key == "input_condition":
                    val = item.get("input_condition", "")
                elif key == "remarks":
                    val = item.get("remarks", "")
                elif "channel" in col_def:
                    ch_name = col_def["channel"]
                    field = col_def["field"]
                    if field == "load":
                        val = _get_item_load_pdf(item, ch_name, output_channels)
                    else:
                        override = spec_overrides.get(ch_name, {})
                        if field in override:
                            val = str(override[field])
                        else:
                            val = _get_spec_value_pdf(item, ch_name, field)
                else:
                    val = ""

                align = "L" if key in ("test_item", "remarks") else "C"
                pdf.cell(col_widths[i], row_height, val[:30], border=1, align=align, fill=fill)

            pdf.ln()

    output = io.BytesIO()
    pdf.output(output)
    return output.getvalue()
