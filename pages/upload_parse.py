"""
Page 1: Upload & Parse
- PDF file upload
- Auto-parse approval document
- Display product info and extracted test items
"""

import streamlit as st
from i18n.translations import t
from parser.pdf_parser import parse_document
from parser.spec_extractor import extract_all_specs
from data.storage import save_parsed_data


def render():
    """Render the Upload & Parse page."""
    st.header(t("upload_title"))

    # File upload
    uploaded = st.file_uploader(
        t("upload_hint"),
        type=["pdf"],
        help=t("upload_supported"),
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

        # Step 1: Basic PDF parsing
        doc = parse_document(pdf_bytes)
        if "error" in doc:
            st.error(t("error_parse_failed") + f": {doc['error']}")
            return

        # Step 2: Extract specs and test items
        result = extract_all_specs(
            doc["pages"],
            doc["spec_pages"],
            doc["spec_tables"],
        )

        st.session_state["parsed_result"] = result
        st.session_state["pdf_bytes"] = pdf_bytes
        st.session_state["output_channels"] = result["output_channels"]

        st.success(
            f"{t('parsing_success')} - "
            f"{len(result['test_items'])} {t('items_extracted')}"
        )


def _display_results():
    """Display parsed product info and test items."""
    result = st.session_state["parsed_result"]
    info = result["product_info"]
    channels = result["output_channels"]
    items = result["test_items"]

    # Product Information Card
    st.subheader(t("product_info"))
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric(t("model_name"), info.get("model_name", "N/A"))
    with col2:
        st.metric(t("part_number"), info.get("part_number", "N/A"))
    with col3:
        st.metric(t("product_type"), info.get("product_type", "N/A"))
    with col4:
        st.metric(t("revision"), info.get("revision", "N/A"))

    extra1, extra2, extra3 = st.columns(3)
    with extra1:
        st.metric(t("input_voltage"), info.get("input_voltage", "N/A"))
    with extra2:
        st.metric(t("output_channels"), str(len(channels)))
    with extra3:
        st.metric(t("applied_to"), info.get("applied_to", "N/A"))

    # Output Channel Specifications
    if channels:
        st.subheader(t("channel_specs"))
        ch_data = []
        for ch in channels:
            ch_data.append({
                "Name": ch["name"],
                "V (TYP)": ch.get("voltage_typ", ""),
                "V (MIN)": ch.get("voltage_min", ""),
                "V (MAX)": ch.get("voltage_max", ""),
                "I (TYP)": ch.get("current_typ", ""),
                "I (MIN)": ch.get("current_min", ""),
                "I (MAX)": ch.get("current_max", ""),
                "I (PEAK)": ch.get("current_peak", ""),
            })
        st.dataframe(ch_data, use_container_width=True, hide_index=True)

    # Test Items
    if items:
        st.subheader(f"{t('parsed_items')} ({len(items)})")

        # Group by category
        categories = {}
        for item in items:
            cat = item.get("category", "other")
            if cat not in categories:
                categories[cat] = []
            categories[cat].append(item)

        category_labels = {
            "voltage": t("voltage"),
            "current": t("current"),
            "power": t("power"),
            "safety": t("safety"),
        }

        for cat, cat_items in categories.items():
            label = category_labels.get(cat, cat.title())
            with st.expander(f"{label} ({len(cat_items)} {t('items')})", expanded=True):
                for item in cat_items:
                    cols = st.columns([3, 2, 2, 3])
                    with cols[0]:
                        st.write(f"**{item['name']}**")
                    with cols[1]:
                        st.write(f"Input: {item.get('input_condition', '')}")
                    with cols[2]:
                        st.write(f"Load: {item.get('output_load', '')}")
                    with cols[3]:
                        specs = item.get("specs", {})
                        spec_strs = []
                        for ch_name, spec in specs.items():
                            if ch_name == "_global":
                                val = spec.get("value", "")
                                if val:
                                    spec_strs.append(str(val))
                                elif spec.get("min") or spec.get("max"):
                                    spec_strs.append(f"{spec.get('min', '')}~{spec.get('max', '')}{spec.get('unit', '')}")
                            else:
                                spec_strs.append(f"{ch_name}: {spec.get('min', '')}~{spec.get('max', '')}{spec.get('unit', '')}")
                        st.write(" | ".join(spec_strs) if spec_strs else "")

    # Save button
    st.divider()
    col_save, col_next = st.columns(2)

    with col_save:
        if st.button(t("save_draft"), use_container_width=True):
            _save_parsed(result)

    with col_next:
        if st.button(t("next_build"), type="primary", use_container_width=True):
            st.session_state["current_page"] = "builder"
            st.rerun()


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
