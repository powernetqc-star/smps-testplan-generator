"""
Page 3: Output Preview
- Tab-based process view (FT#1, FT#2, OQC)
- Custom HTML table with 2-row header and dynamic columns
- Excel and PDF export buttons
"""

import html as html_lib
import streamlit as st
from i18n.translations import t
from export.excel_export import generate_excel, build_columns, _get_item_load, _get_spec_value
from export.pdf_export import generate_pdf


def _esc(val, fallback="-"):
    if val is None or val == "" or val == "None":
        return fallback
    return html_lib.escape(str(val))


def render():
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

    model = _esc(info.get("model_name", ""))
    pn = _esc(info.get("part_number", ""))
    rev = _esc(info.get("revision", ""))

    # Page header
    st.markdown(
        '<div class="page-header-custom">'
        f'<h2>📊 {t("nav_output")}</h2>'
        f'<span class="breadcrumb">Home &gt; {t("nav_output")} &gt; {model} ({rev})</span>'
        '</div>',
        unsafe_allow_html=True,
    )

    # Process tabs
    tab_labels = [t("ft1"), t("ft2"), t("oqc")]
    tabs = st.tabs(tab_labels)
    proc_names = ["FT1", "FT2", "OQC"]

    for tab, proc_name in zip(tabs, proc_names):
        with tab:
            _render_process_table(proc_name, builder, item_map, channels, info)

    # Export buttons
    st.divider()
    exp_cols = st.columns(2)

    with exp_cols[0]:
        if st.button(f"📥 {t('export_excel')}", type="primary", use_container_width=True):
            excel_bytes = generate_excel(info, items, channels, builder, item_map)
            st.download_button(
                label=f"Download {info.get('model_name','TestPlan')}.xlsx",
                data=excel_bytes,
                file_name=f"TestPlan_{info.get('model_name','')}_{info.get('revision','')}.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                key="dl_excel",
            )

    with exp_cols[1]:
        if st.button(f"📄 {t('export_pdf')}", use_container_width=True):
            pdf_bytes = generate_pdf(info, items, channels, builder, item_map)
            st.download_button(
                label=f"Download {info.get('model_name','TestPlan')}.pdf",
                data=pdf_bytes,
                file_name=f"TestPlan_{info.get('model_name','')}_{info.get('revision','')}.pdf",
                mime="application/pdf",
                key="dl_pdf",
            )


def _render_process_table(proc_name, builder, item_map, channels, info):
    proc_data = builder.get(proc_name, {"items": []})
    proc_items = proc_data.get("items", [])
    model = _esc(info.get("model_name", ""))
    pn = _esc(info.get("part_number", ""))
    rev = _esc(info.get("revision", ""))

    proc_label_map = {"FT1": "FT#1", "FT2": "FT#2", "OQC": "OQC"}
    proc_label = proc_label_map.get(proc_name, proc_name)

    if not proc_items:
        st.info(f"No items assigned to {proc_label}.")
        return

    columns = build_columns(channels)

    # Categorize columns for 2-row header
    standalone_before = []
    load_cols = []
    spec_cols = []
    standalone_after = []

    for col_def in columns:
        key = col_def["key"]
        if key in ("no", "test_item", "input_condition"):
            standalone_before.append(col_def)
        elif key == "remarks":
            standalone_after.append(col_def)
        elif "channel" in col_def:
            if col_def["field"] == "load":
                load_cols.append(col_def)
            else:
                spec_cols.append(col_def)

    # Header row 1
    header1 = ""
    for col in standalone_before:
        w = "35px" if col["key"] == "no" else ("140px" if col["key"] == "test_item" else "110px")
        header1 += f'<th rowspan="2" style="width:{w};">{_esc(col["header"])}</th>'
    if load_cols:
        header1 += f'<th colspan="{len(load_cols)}" class="group-header">{t("output_condition")}</th>'
    if spec_cols:
        header1 += f'<th colspan="{len(spec_cols)}" class="group-header">{t("spec_criteria")}</th>'
    for col in standalone_after:
        header1 += f'<th rowspan="2" style="width:110px;">{_esc(col["header"])}</th>'

    # Header row 2
    header2 = ""
    for col in load_cols:
        label = col["header"].replace("\n", "<br>")
        header2 += f'<th>{label}</th>'
    for col in spec_cols:
        label = col["header"].replace("\n", "<br>")
        header2 += f'<th>{label}</th>'

    # Data rows
    rows_html = ""
    for row_idx, entry in enumerate(proc_items, 1):
        item_id = entry.get("item_id", "")
        item = item_map.get(item_id, {})
        if not item:
            continue

        spec_overrides = entry.get("spec_overrides", {})
        cells = ""

        for col_def in standalone_before:
            key = col_def["key"]
            if key == "no":
                cells += f'<td>{row_idx}</td>'
            elif key == "test_item":
                cells += f'<td style="text-align:left;"><strong>{_esc(item.get("name"))}</strong></td>'
            elif key == "input_condition":
                cells += f'<td>{_esc(item.get("input_condition"))}</td>'

        for col_def in load_cols:
            ch_name = col_def["channel"]
            val = _get_item_load(item, ch_name, channels)
            cells += f'<td>{_esc(str(val))}</td>'

        for col_def in spec_cols:
            ch_name = col_def["channel"]
            field = col_def["field"]
            override = spec_overrides.get(ch_name, {})
            if field in override:
                cells += f'<td><strong style="color:#2563eb;">{_esc(str(override[field]))}</strong></td>'
            else:
                val = _get_spec_value(item, ch_name, field)
                cells += f'<td>{_esc(str(val))}</td>'

        for col_def in standalone_after:
            cells += f'<td class="text-sm">{_esc(item.get("remarks", ""))}</td>'

        rows_html += f'<tr>{cells}</tr>'

    # Full table in one HTML block
    html = (
        '<div class="custom-card">'
        f'<h3>📋 {proc_label} {t("test_plan")} - {model} ({pn}) Rev {rev}</h3>'
        '<div style="overflow-x:auto;">'
        '<table class="output-table">'
        f'<thead><tr>{header1}</tr><tr>{header2}</tr></thead>'
        f'<tbody>{rows_html}</tbody>'
        '</table>'
        '</div>'
        '</div>'
    )
    st.markdown(html, unsafe_allow_html=True)
