"""
Excel export for SMPS Test Plans.
Generates .xlsx with per-process sheets, dynamic columns based on output channels.
"""

import io
from datetime import datetime
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, Border, Side, PatternFill
from openpyxl.utils import get_column_letter


# Styles
HEADER_FONT = Font(name="Arial", size=11, bold=True)
NORMAL_FONT = Font(name="Arial", size=10)
TITLE_FONT = Font(name="Arial", size=14, bold=True)
INFO_FONT = Font(name="Arial", size=10, bold=True)

CENTER = Alignment(horizontal="center", vertical="center", wrap_text=True)
LEFT = Alignment(horizontal="left", vertical="center", wrap_text=True)

THIN_BORDER = Border(
    left=Side(style="thin"),
    right=Side(style="thin"),
    top=Side(style="thin"),
    bottom=Side(style="thin"),
)

HEADER_FILL = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
HEADER_FONT_WHITE = Font(name="Arial", size=10, bold=True, color="FFFFFF")
MODIFIED_FILL = PatternFill(start_color="FFFF00", end_color="FFFF00", fill_type="solid")
ALT_ROW_FILL = PatternFill(start_color="D9E2F3", end_color="D9E2F3", fill_type="solid")


def build_columns(output_channels: list[dict]) -> list[dict]:
    """Build dynamic column list based on output channels."""
    columns = [
        {"key": "no", "header": "NO", "width": 5},
        {"key": "test_item", "header": "Test Item", "width": 22},
        {"key": "input_condition", "header": "Input Condition", "width": 16},
    ]

    # Dynamic: Output Load per channel
    for ch in output_channels:
        columns.append({
            "key": f"load_{ch['name']}",
            "header": f"Output Load\n({ch['name']})",
            "width": 14,
            "channel": ch["name"],
            "field": "load",
        })

    # Dynamic: Spec MIN/MAX per channel
    for ch in output_channels:
        columns.append({
            "key": f"min_{ch['name']}",
            "header": f"MIN\n({ch['name']})",
            "width": 12,
            "channel": ch["name"],
            "field": "min",
        })
        columns.append({
            "key": f"max_{ch['name']}",
            "header": f"MAX\n({ch['name']})",
            "width": 12,
            "channel": ch["name"],
            "field": "max",
        })

    columns.append({"key": "remarks", "header": "Remarks", "width": 20})
    return columns


def _get_item_load(item: dict, channel_name: str, channels: list[dict]) -> str:
    """Get load description for a specific channel."""
    load_text = item.get("output_load", "")
    if load_text == "No Load":
        return "No Load"
    if load_text == "Short Circuit":
        return "Short"

    for ch in channels:
        if ch["name"] == channel_name:
            if "MIN~MAX" in load_text.upper() or "MIN" in load_text.upper():
                c_min = ch.get("current_min", 0)
                c_max = ch.get("current_max", 0)
                return f"{c_min}~{c_max}A"
            elif "MAX" in load_text.upper():
                return f"{ch.get('current_max', 0)}A"
            elif "TYP" in load_text.upper():
                return f"{ch.get('current_typ', 0)}A"
    return load_text


def _get_spec_value(item: dict, channel_name: str, field: str) -> str:
    """Get spec value (min/max) for a specific channel."""
    specs = item.get("specs", {})

    # Check channel-specific spec
    if channel_name in specs:
        val = specs[channel_name].get(field)
        if val is not None and val != 0:
            unit = specs[channel_name].get("unit", "")
            return f"{val}{unit}"

    # Check global spec
    if "_global" in specs:
        global_spec = specs["_global"]
        if field == "min" and "value" in global_spec and global_spec["value"]:
            return str(global_spec["value"])
        val = global_spec.get(field)
        if val is not None and val != 0:
            unit = global_spec.get("unit", "")
            return f"{val}{unit}"
        if field == "max" and "value" in global_spec and global_spec["value"]:
            return ""

    return ""


def generate_excel(
    product_info: dict,
    test_items: list[dict],
    output_channels: list[dict],
    processes: dict,
    all_items_map: dict,
) -> bytes:
    """
    Generate Excel workbook with per-process sheets.

    Args:
        product_info: dict with model_name, part_number, revision, etc.
        test_items: list of all available test items
        output_channels: list of output channel dicts
        processes: dict of {process_name: [item_ids_in_order]}
        all_items_map: dict of {item_id: item_dict} for quick lookup

    Returns:
        bytes of the .xlsx file
    """
    wb = Workbook()
    columns = build_columns(output_channels)

    process_names = ["FT1", "FT2", "OQC"]
    process_labels = {"FT1": "FT#1", "FT2": "FT#2", "OQC": "OQC"}

    for idx, proc_name in enumerate(process_names):
        if idx == 0:
            ws = wb.active
            ws.title = process_labels[proc_name]
        else:
            ws = wb.create_sheet(title=process_labels[proc_name])

        _write_sheet(ws, columns, product_info, proc_name, process_labels[proc_name],
                     processes.get(proc_name, {}), all_items_map, output_channels)

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def _write_sheet(
    ws, columns, product_info, proc_name, proc_label,
    proc_data, all_items_map, output_channels
):
    """Write a single process sheet."""
    # Title
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=len(columns))
    title_cell = ws.cell(row=1, column=1)
    title_cell.value = f"Test Plan - {proc_label}"
    title_cell.font = TITLE_FONT
    title_cell.alignment = CENTER

    # Product info row
    info_items = [
        f"Model: {product_info.get('model_name', '')}",
        f"P/N: {product_info.get('part_number', '')}",
        f"Rev: {product_info.get('revision', '')}",
        f"Type: {product_info.get('product_type', '')}",
        f"Date: {datetime.now().strftime('%Y-%m-%d')}",
    ]
    for i, info in enumerate(info_items):
        col = 1 + i * (len(columns) // len(info_items))
        if col > len(columns):
            col = len(columns)
        cell = ws.cell(row=2, column=col)
        cell.value = info
        cell.font = INFO_FONT

    # Header row
    header_row = 4
    for col_idx, col_def in enumerate(columns, 1):
        cell = ws.cell(row=header_row, column=col_idx)
        cell.value = col_def["header"]
        cell.font = HEADER_FONT_WHITE
        cell.fill = HEADER_FILL
        cell.alignment = CENTER
        cell.border = THIN_BORDER
        ws.column_dimensions[get_column_letter(col_idx)].width = col_def["width"]

    # Data rows
    items_list = proc_data.get("items", [])
    for row_idx, item_entry in enumerate(items_list, 1):
        item_id = item_entry.get("item_id", "")
        item = all_items_map.get(item_id, {})
        if not item:
            continue

        spec_overrides = item_entry.get("spec_overrides", {})
        data_row = header_row + row_idx

        for col_idx, col_def in enumerate(columns, 1):
            cell = ws.cell(row=data_row, column=col_idx)
            cell.border = THIN_BORDER
            cell.alignment = CENTER
            cell.font = NORMAL_FONT

            if row_idx % 2 == 0:
                cell.fill = ALT_ROW_FILL

            key = col_def["key"]
            if key == "no":
                cell.value = row_idx
            elif key == "test_item":
                cell.value = item.get("name", "")
                cell.alignment = LEFT
            elif key == "input_condition":
                cell.value = item.get("input_condition", "")
            elif key == "remarks":
                cell.value = item.get("remarks", "")
                cell.alignment = LEFT
            elif "channel" in col_def:
                ch_name = col_def["channel"]
                field = col_def["field"]
                if field == "load":
                    cell.value = _get_item_load(item, ch_name, output_channels)
                else:
                    # Check for overrides
                    override = spec_overrides.get(ch_name, {})
                    if field in override:
                        cell.value = str(override[field])
                        cell.fill = MODIFIED_FILL
                    else:
                        cell.value = _get_spec_value(item, ch_name, field)

    # Freeze panes
    ws.freeze_panes = ws.cell(row=header_row + 1, column=1)
