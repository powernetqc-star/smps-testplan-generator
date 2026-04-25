"""
Page 3: Output Preview
- Tab-based process view (FT#1, FT#2, OQC)
- Table preview with dynamic columns
- Excel and PDF export buttons
"""

import streamlit as st
import pandas as pd
from datetime import datetime
from i18n.translations import t
from export.excel_export import generate_excel, build_columns, _get_item_load, _get_spec_value
from export.pdf_export import generate_pdf


def render():
    """Render the Output Preview page."""
    if "parsed_result" not in st.session_state:
        st.warning(t("error_no_file"))
        return

    if "builder_state" not in st.session_state:
        st.warning(t("error_no_items"))
        return

    result = st.session_state["parsed_result"]
    info = result["product_info"]
    channels = result["output_channels"]
    items = result["test_items"]
    builder = st.session_state["builder_state"]
    item_map = {item["id"]: item for item in items}

    st.header(t("nav_output"))

    # Product info summary
    st.markdown(
        f"**{info.get('model_name', '')}** | "
        f"{info.get('part_number', '')} | "
        f"Rev {info.get('revision', '')} | "
        f"{info.get('product_type', '')}"
    )

    # Process tabs
    tab_labels = [t("ft1"), t("ft2"), t("oqc")]
    tabs = st.tabs(tab_labels)
    proc_names = ["FT1", "FT2", "OQC"]

    for tab, proc_name in zip(tabs, proc_names):
        with tab:
            _render_process_table(proc_name, builder, item_map, channels)

    # Export buttons
    st.divider()
    exp_cols = st.columns(2)

    with exp_cols[0]:
        if st.button(t("export_excel"), type="primary", use_container_width=True):
            excel_bytes = generate_excel(info, items, channels, builder, item_map)
            st.download_button(
                label=f"Download {info.get('model_name', 'TestPlan')}.xlsx",
                data=excel_bytes,
                file_name=f"TestPlan_{info.get('model_name', '')}_{info.get('revision', '')}.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                key="dl_excel",
            )

    with exp_cols[1]:
        if st.button(t("export_pdf"), use_container_width=True):
            pdf_bytes = generate_pdf(info, items, channels, builder, item_map)
            st.download_button(
                label=f"Download {info.get('model_name', 'TestPlan')}.pdf",
                data=pdf_bytes,
                file_name=f"TestPlan_{info.get('model_name', '')}_{info.get('revision', '')}.pdf",
                mime="application/pdf",
                key="dl_pdf",
            )


def _render_process_table(proc_name: str, builder: dict, item_map: dict, channels: list[dict]):
    """Render a process test plan table."""
    proc_data = builder.get(proc_name, {"items": []})
    proc_items = proc_data.get("items", [])

    if not proc_items:
        st.info(f"No items assigned to this process.")
        return

    columns = build_columns(channels)

    # Build table data
    rows = []
    for row_idx, entry in enumerate(proc_items, 1):
        item_id = entry.get("item_id", "")
        item = item_map.get(item_id, {})
        if not item:
            continue

        spec_overrides = entry.get("spec_overrides", {})
        row = {}

        for col_def in columns:
            key = col_def["key"]
            header = col_def["header"].replace("\n", " ")

            if key == "no":
                row[header] = row_idx
            elif key == "test_item":
                row[header] = item.get("name", "")
            elif key == "input_condition":
                row[header] = item.get("input_condition", "")
            elif key == "remarks":
                row[header] = item.get("remarks", "")
            elif "channel" in col_def:
                ch_name = col_def["channel"]
                field = col_def["field"]
                if field == "load":
                    row[header] = _get_item_load(item, ch_name, channels)
                else:
                    override = spec_overrides.get(ch_name, {})
                    if field in override:
                        row[header] = f"*{override[field]}*"
                    else:
                        row[header] = _get_spec_value(item, ch_name, field)

        rows.append(row)

    if rows:
        df = pd.DataFrame(rows)
        st.dataframe(df, use_container_width=True, hide_index=True)
        st.caption(f"* = modified spec")
    else:
        st.info("No items to display.")
