"""
Page 1: Upload & Parse
- PDF file upload with styled upload area
- Auto-parse approval document
- Display product info in card grid and extracted test items in styled table
"""

import html as html_lib
import streamlit as st
from i18n.translations import t
from parser.pdf_parser import parse_document
from parser.spec_extractor import extract_all_specs
from data.storage import save_parsed_data


CATEGORY_BADGES = {
    "voltage": ("Voltage", "badge-voltage"),
    "current": ("Current", "badge-current"),
    "power": ("Power", "badge-power"),
    "safety": ("Safety", "badge-safety"),
}


def _esc(val, fallback="-"):
    """Escape value for HTML, using fallback for empty/None."""
    if val is None or val == "" or val == "None":
        return fallback
    return html_lib.escape(str(val))


def render():
    """Render the Upload & Parse page."""
    # Page header
    st.markdown(
        '<div class="page-header-custom">'
        f'<h2>📄 {t("upload_title")}</h2>'
        f'<span class="breadcrumb">Home &gt; {t("nav_upload")}</span>'
        '</div>',
        unsafe_allow_html=True,
    )

    # Upload section
    st.markdown(f'<h3>📄 {t("upload_title")}</h3>', unsafe_allow_html=True)

    uploaded = st.file_uploader(
        t("upload_hint"),
        type=["pdf"],
        help=t("upload_supported"),
        label_visibility="collapsed",
    )

    if uploaded is not None:
        if st.session_state.get("_last_uploaded_name") != uploaded.name:
            st.session_state["_last_uploaded_name"] = uploaded.name
            _process_upload(uploaded)

    # Display results if available
    if "parsed_result" in st.session_state:
        _display_results()


def _process_upload(uploaded):
    """Parse the uploaded PDF and store results in session state."""
    with st.spinner(t("upload_hint") + "..."):
        pdf_bytes = uploaded.read()
        doc = parse_document(pdf_bytes)
        if "error" in doc:
            st.error(t("error_parse_failed") + f": {doc['error']}")
            return

        result = extract_all_specs(
            doc["pages"],
            doc["spec_pages"],
            doc["spec_tables"],
        )

        st.session_state["parsed_result"] = result
        st.session_state["pdf_bytes"] = pdf_bytes
        st.session_state["output_channels"] = result["output_channels"]


def _display_results():
    """Display parsed product info and test items with mockup styling."""
    result = st.session_state["parsed_result"]
    info = result["product_info"]
    channels = result["output_channels"]
    items = result["test_items"]

    # Status bar
    st.markdown(
        '<div class="status-bar">'
        '<div class="dot"></div>'
        f'<span>{t("parsing_success")} - {len(items)} {t("items_extracted")}</span>'
        '</div>',
        unsafe_allow_html=True,
    )

    # Product Information Card
    _render_product_info(info, channels)

    # Output Channel Specs Card
    if channels:
        _render_channel_specs(channels)

    # Test Items Card
    if items:
        _render_test_items(items)

    # Action buttons
    col_save, col_next = st.columns(2)
    with col_save:
        if st.button(f"💾 {t('save_draft')}", use_container_width=True):
            _save_parsed(result)
    with col_next:
        if st.button(f"➡️ {t('next_build')}", type="primary", use_container_width=True):
            st.session_state["current_page"] = "builder"
            st.rerun()


def _render_product_info(info: dict, channels: list):
    """Render product info card with grid layout."""
    channel_names = ", ".join(ch["name"] for ch in channels) if channels else "N/A"

    html = (
        '<div class="custom-card">'
        f'<h3>📌 {t("product_info")}</h3>'
        '<div class="model-info-grid">'
        '<div class="info-item">'
        f'<div class="label">{t("model_name")}</div>'
        f'<div class="value">{_esc(info.get("model_name"))}</div>'
        '</div>'
        '<div class="info-item">'
        f'<div class="label">{t("part_number")}</div>'
        f'<div class="value">{_esc(info.get("part_number"))}</div>'
        '</div>'
        '<div class="info-item">'
        f'<div class="label">{t("product_type")}</div>'
        f'<div class="value">{_esc(info.get("product_type"))}</div>'
        '</div>'
        '<div class="info-item">'
        f'<div class="label">{t("revision")}</div>'
        f'<div class="value">{_esc(info.get("revision"))}</div>'
        '</div>'
        '</div>'
        '<div class="model-info-grid" style="margin-top:16px;">'
        '<div class="info-item">'
        f'<div class="label">{t("input_voltage")}</div>'
        f'<div class="value">{_esc(info.get("input_voltage"))}</div>'
        '</div>'
        '<div class="info-item">'
        f'<div class="label">{t("output_channels")}</div>'
        f'<div class="value">{_esc(channel_names)}</div>'
        '</div>'
        '<div class="info-item">'
        f'<div class="label">{t("applied_to")}</div>'
        f'<div class="value">{_esc(info.get("applied_to"))}</div>'
        '</div>'
        '<div class="info-item">'
        f'<div class="label">{t("maker")}</div>'
        f'<div class="value">{_esc(info.get("maker", "Powernet"))}</div>'
        '</div>'
        '</div>'
        '</div>'
    )
    st.markdown(html, unsafe_allow_html=True)


def _render_channel_specs(channels: list):
    """Render output channel specifications table."""
    rows_html = ""
    for ch in channels:
        rows_html += (
            '<tr>'
            f'<td><strong>{_esc(ch.get("name"))}</strong></td>'
            f'<td>{_esc(ch.get("voltage_typ"))}</td>'
            f'<td><span class="spec-value">{_esc(ch.get("voltage_min"))}</span></td>'
            f'<td><span class="spec-value">{_esc(ch.get("voltage_max"))}</span></td>'
            f'<td><span class="spec-value">{_esc(ch.get("current_min"))}</span></td>'
            f'<td><span class="spec-value">{_esc(ch.get("current_typ"))}</span></td>'
            f'<td><span class="spec-value">{_esc(ch.get("current_max"))}</span></td>'
            f'<td><span class="spec-value">{_esc(ch.get("current_peak"))}</span></td>'
            '</tr>'
        )

    html = (
        '<div class="custom-card">'
        f'<h3>⚡ {t("channel_specs")}</h3>'
        '<div style="overflow-x:auto;">'
        '<table class="custom-table">'
        '<thead><tr>'
        '<th>Output</th>'
        '<th>V (TYP)</th>'
        '<th>V (MIN)</th>'
        '<th>V (MAX)</th>'
        '<th>I (MIN)</th>'
        '<th>I (TYP)</th>'
        '<th>I (MAX)</th>'
        '<th>I (PEAK)</th>'
        '</tr></thead>'
        f'<tbody>{rows_html}</tbody>'
        '</table>'
        '</div>'
        '</div>'
    )
    st.markdown(html, unsafe_allow_html=True)


def _render_test_items(items: list):
    """Render parsed test items table with category badges."""
    rows_html = ""
    for idx, item in enumerate(items, 1):
        cat = item.get("category", "other")
        badge_label, badge_class = CATEGORY_BADGES.get(cat, (cat.title(), "badge-voltage"))

        # Build spec string
        specs = item.get("specs", {})
        spec_parts = []
        for ch_name, spec in specs.items():
            if ch_name == "_global":
                val = spec.get("value", "")
                if val:
                    spec_parts.append(str(val))
                elif spec.get("min") or spec.get("max"):
                    spec_parts.append(f"{spec.get('min', '')}~{spec.get('max', '')}{spec.get('unit', '')}")
            else:
                mn = spec.get("min", "")
                mx = spec.get("max", "")
                unit = spec.get("unit", "")
                spec_parts.append(f"{ch_name}: {mn}~{mx}{unit}")
        spec_str = " / ".join(spec_parts) if spec_parts else "-"

        rows_html += (
            '<tr>'
            f'<td>{idx}</td>'
            f'<td><strong>{_esc(item.get("name"))}</strong></td>'
            f'<td><span class="badge {badge_class}">{badge_label}</span></td>'
            f'<td>{_esc(item.get("input_condition"))}</td>'
            f'<td>{_esc(item.get("output_load"))}</td>'
            f'<td><span class="spec-value">{_esc(spec_str)}</span></td>'
            f'<td class="text-sm">{_esc(item.get("remarks", ""))}</td>'
            '</tr>'
        )

    html = (
        '<div class="custom-card">'
        f'<h3>📋 {t("parsed_items")} ({len(items)})</h3>'
        '<div style="overflow-x:auto;">'
        '<table class="custom-table">'
        '<thead><tr>'
        f'<th style="width:40px;">{t("no")}</th>'
        f'<th>{t("test_item")}</th>'
        f'<th>{t("category")}</th>'
        f'<th>{t("input_condition")}</th>'
        f'<th>{t("output_load")}</th>'
        f'<th>{t("spec_criteria")}</th>'
        f'<th>{t("remarks")}</th>'
        '</tr></thead>'
        f'<tbody>{rows_html}</tbody>'
        '</table>'
        '</div>'
        '</div>'
    )
    st.markdown(html, unsafe_allow_html=True)


def _save_parsed(result: dict):
    """Save parsed data to local storage."""
    info = result["product_info"]
    model = info.get("model_name", "unknown")
    pn = info.get("part_number", "unknown")
    rev = info.get("revision", "RA")

    save_data = {
        "product_info": info,
        "output_channels": result["output_channels"],
        "test_items": result["test_items"],
        "input_specs": result.get("input_specs", {}),
        "protection_specs": result.get("protection_specs", {}),
        "led_specs": result.get("led_specs"),
    }

    save_parsed_data(model, pn, rev, save_data)
    st.success(f"Saved: {model} / {pn} / {rev}")
