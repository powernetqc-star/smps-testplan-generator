"""
Page 2: Test Plan Builder
- Left panel: test items pool with category badges
- Right panel: process tabs (FT#1, FT#2, OQC) with numbered items
- Add/remove items, reorder, inline spec editing
"""

import html as html_lib
import streamlit as st
from i18n.translations import t
from parser.type_detector import get_default_process_items
from data.storage import save_testplan


CATEGORY_BADGES = {
    "voltage": ("V", "badge-voltage"),
    "current": ("I", "badge-current"),
    "power": ("P", "badge-power"),
    "safety": ("S", "badge-safety"),
}

ZONE_CLASSES = {
    "FT1": "zone-ft1",
    "FT2": "zone-ft2",
    "OQC": "zone-oqc",
}

PROC_LABELS = {
    "FT1": ("FT#1", "ft1_full"),
    "FT2": ("FT#2", "ft2_full"),
    "OQC": ("OQC", "oqc_full"),
}


def _esc(val, fallback="-"):
    if val is None or val == "" or val == "None":
        return fallback
    return html_lib.escape(str(val))


def render():
    """Render the Test Plan Builder page."""
    if "parsed_result" not in st.session_state:
        st.warning(t("error_no_file"))
        return

    result = st.session_state["parsed_result"]
    items = result["test_items"]
    info = result["product_info"]

    if "builder_state" not in st.session_state:
        _init_builder_state(items, info.get("product_type", "SMPS"))

    model = _esc(info.get("model_name", ""))
    rev = _esc(info.get("revision", ""))

    # Page header
    st.markdown(
        '<div class="page-header-custom">'
        f'<h2>🔧 {t("nav_builder")}</h2>'
        f'<span class="breadcrumb">Home &gt; {t("nav_builder")} &gt; {model} ({rev})</span>'
        '</div>',
        unsafe_allow_html=True,
    )

    # Two-column layout: pool (left) | process tabs (right)
    pool_col, proc_col = st.columns([1, 2])

    with pool_col:
        _render_item_pool(items)

    with proc_col:
        _render_process_tabs(items)

    # Bottom actions
    st.divider()
    action_cols = st.columns(3)
    with action_cols[0]:
        if st.button(f"💾 {t('save_draft')}", use_container_width=True):
            _save_draft(info)
    with action_cols[1]:
        if st.button(f"🔄 {t('reset_default')}", use_container_width=True):
            _init_builder_state(items, info.get("product_type", "SMPS"), force=True)
            st.rerun()
    with action_cols[2]:
        if st.button(f"➡️ {t('generate')}", type="primary", use_container_width=True):
            st.session_state["current_page"] = "output"
            st.rerun()


def _init_builder_state(items, product_type, force=False):
    if "builder_state" in st.session_state and not force:
        return

    defaults = get_default_process_items(product_type)
    item_map = {item["id"]: item for item in items}

    state = {}
    for proc_name, item_ids in defaults.items():
        proc_items = []
        order = 1
        for iid in item_ids:
            if iid in item_map:
                proc_items.append({"item_id": iid, "order": order, "spec_overrides": {}})
                order += 1
        state[proc_name] = {"items": proc_items}

    st.session_state["builder_state"] = state


def _render_item_pool(items):
    """Render the test items pool with category badges."""
    # Pool header
    st.markdown(
        '<div class="custom-card">'
        f'<h3>🎲 {t("test_items_pool")}</h3>'
        f'<div class="pool-hint">📌 {t("pool_hint")}</div>'
        '</div>',
        unsafe_allow_html=True,
    )

    active_proc = st.session_state.get("active_process", "FT1")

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
        badge_short, badge_class = CATEGORY_BADGES.get(cat, ("?", "badge-voltage"))

        with st.expander(f"{label} ({len(cat_items)})", expanded=True):
            for item in cat_items:
                already_in = _item_in_process(item["id"], active_proc)
                name = _esc(item["name"])

                st.markdown(
                    '<div class="pool-item">'
                    '<span class="grip">☰</span>'
                    f'<span class="item-name">{name}</span>'
                    f'<span class="badge {badge_class}">{badge_short}</span>'
                    '</div>',
                    unsafe_allow_html=True,
                )

                if not already_in:
                    if st.button(
                        f"+ Add to {active_proc}",
                        key=f"pool_{item['id']}_{active_proc}",
                        use_container_width=True,
                    ):
                        _add_item_to_process(item["id"], active_proc)
                        st.rerun()
                else:
                    st.markdown(
                        '<div style="text-align:center;color:#22c55e;font-size:12px;margin-bottom:6px;">✓ Added</div>',
                        unsafe_allow_html=True,
                    )


def _render_process_tabs(items):
    tab_labels = [
        f"{t('ft1')} ({_count_items('FT1')})",
        f"{t('ft2')} ({_count_items('FT2')})",
        f"{t('oqc')} ({_count_items('OQC')})",
    ]
    tabs = st.tabs(tab_labels)
    proc_names = ["FT1", "FT2", "OQC"]

    for tab, proc_name in zip(tabs, proc_names):
        with tab:
            st.session_state["active_process"] = proc_name
            _render_process_items(proc_name, items)


def _render_process_items(proc_name, all_items):
    state = st.session_state["builder_state"]
    proc_data = state.get(proc_name, {"items": []})
    proc_items = proc_data.get("items", [])
    item_map = {item["id"]: item for item in all_items}

    short_label, full_label_key = PROC_LABELS.get(proc_name, (proc_name, proc_name))
    zone_class = ZONE_CLASSES.get(proc_name, "zone-ft1")

    # Zone header
    st.markdown(
        f'<span class="zone-badge {zone_class}">{short_label}</span>'
        f' <strong>{t(full_label_key)}</strong>'
        f' <span class="text-muted text-sm">({len(proc_items)} {t("items")})</span>',
        unsafe_allow_html=True,
    )

    if not proc_items:
        st.markdown(
            '<div style="border:2px dashed #e2e8f0;border-radius:8px;padding:32px;text-align:center;color:#94a3b8;">'
            f'{t("pool_hint")}'
            '</div>',
            unsafe_allow_html=True,
        )
        return

    for idx, entry in enumerate(proc_items):
        item_id = entry["item_id"]
        item = item_map.get(item_id)
        if not item:
            continue

        name = _esc(item["name"])

        # Item row
        st.markdown(
            '<div class="dropped-item-row">'
            f'<span class="order-num">{idx + 1}</span>'
            '<span class="grip">☰</span>'
            f'<span style="flex:1;">{name}</span>'
            '</div>',
            unsafe_allow_html=True,
        )

        # Action buttons
        btn_cols = st.columns([1, 1, 1, 1, 2])
        with btn_cols[0]:
            if idx > 0 and st.button("↑", key=f"up_{proc_name}_{item_id}_{idx}"):
                _move_item(proc_name, idx, idx - 1)
                st.rerun()
        with btn_cols[1]:
            if idx < len(proc_items) - 1 and st.button("↓", key=f"dn_{proc_name}_{item_id}_{idx}"):
                _move_item(proc_name, idx, idx + 1)
                st.rerun()
        with btn_cols[2]:
            if st.button("✕", key=f"del_{proc_name}_{item_id}_{idx}"):
                _remove_item(proc_name, idx)
                st.rerun()
        with btn_cols[3]:
            edit_open = st.checkbox("✏️", key=f"ed_{proc_name}_{item_id}_{idx}", value=False)

        if edit_open:
            _render_spec_editor(proc_name, idx, item, entry)


def _render_spec_editor(proc_name, idx, item, entry):
    specs = item.get("specs", {})
    overrides = entry.get("spec_overrides", {})

    st.markdown(
        '<div class="spec-edit-panel">'
        f'<h4>✏️ Edit Spec: {_esc(item["name"])}</h4>'
        '</div>',
        unsafe_allow_html=True,
    )

    channels = [ch for ch in specs.keys() if ch != "_global"]

    if "_global" in specs:
        gs = specs["_global"]
        gcols = st.columns(3)
        with gcols[0]:
            new_val = st.text_input("Value",
                value=overrides.get("_global", {}).get("value", gs.get("value", "")),
                key=f"gval_{proc_name}_{idx}")
        with gcols[1]:
            new_min = st.text_input("MIN",
                value=str(overrides.get("_global", {}).get("min", gs.get("min", ""))),
                key=f"gmin_{proc_name}_{idx}")
        with gcols[2]:
            new_max = st.text_input("MAX",
                value=str(overrides.get("_global", {}).get("max", gs.get("max", ""))),
                key=f"gmax_{proc_name}_{idx}")

        bcols = st.columns(2)
        with bcols[0]:
            if st.button(t("reset_default"), key=f"rst_g_{proc_name}_{idx}"):
                entry["spec_overrides"].pop("_global", None)
                st.rerun()
        with bcols[1]:
            if st.button(t("apply"), key=f"apl_g_{proc_name}_{idx}", type="primary"):
                _apply_global_override(proc_name, idx, new_val, new_min, new_max)
                st.rerun()

    for ch in channels:
        ch_spec = specs[ch]
        ch_override = overrides.get(ch, {})
        st.markdown(f"**{ch}:**")
        ccols = st.columns(3)
        with ccols[0]:
            new_min = st.text_input(f"MIN ({ch})",
                value=str(ch_override.get("min", ch_spec.get("min", ""))),
                key=f"cmin_{proc_name}_{idx}_{ch}")
        with ccols[1]:
            new_max = st.text_input(f"MAX ({ch})",
                value=str(ch_override.get("max", ch_spec.get("max", ""))),
                key=f"cmax_{proc_name}_{idx}_{ch}")
        with ccols[2]:
            st.text_input("Unit", value=ch_spec.get("unit", ""),
                key=f"cu_{proc_name}_{idx}_{ch}", disabled=True)

        bcols2 = st.columns(2)
        with bcols2[0]:
            if st.button(t("reset_default"), key=f"rst_c_{proc_name}_{idx}_{ch}"):
                entry["spec_overrides"].pop(ch, None)
                st.rerun()
        with bcols2[1]:
            if st.button(t("apply"), key=f"apl_c_{proc_name}_{idx}_{ch}", type="primary"):
                _apply_channel_override(proc_name, idx, ch, new_min, new_max)
                st.rerun()


# --- State helpers ---

def _item_in_process(item_id, proc_name):
    state = st.session_state.get("builder_state", {})
    proc = state.get(proc_name, {"items": []})
    return any(e["item_id"] == item_id for e in proc.get("items", []))


def _count_items(proc_name):
    state = st.session_state.get("builder_state", {})
    return len(state.get(proc_name, {}).get("items", []))


def _add_item_to_process(item_id, proc_name):
    state = st.session_state["builder_state"]
    if proc_name not in state:
        state[proc_name] = {"items": []}
    items = state[proc_name]["items"]
    items.append({"item_id": item_id, "order": len(items) + 1, "spec_overrides": {}})


def _remove_item(proc_name, idx):
    items = st.session_state["builder_state"][proc_name]["items"]
    if 0 <= idx < len(items):
        items.pop(idx)
        for i, entry in enumerate(items):
            entry["order"] = i + 1


def _move_item(proc_name, from_idx, to_idx):
    items = st.session_state["builder_state"][proc_name]["items"]
    if 0 <= from_idx < len(items) and 0 <= to_idx < len(items):
        items[from_idx], items[to_idx] = items[to_idx], items[from_idx]
        for i, entry in enumerate(items):
            entry["order"] = i + 1


def _apply_global_override(proc_name, idx, value, min_val, max_val):
    entry = st.session_state["builder_state"][proc_name]["items"][idx]
    override = {}
    if value:
        override["value"] = value
    try:
        if min_val:
            override["min"] = float(min_val)
    except ValueError:
        override["min"] = min_val
    try:
        if max_val:
            override["max"] = float(max_val)
    except ValueError:
        override["max"] = max_val
    if override:
        entry["spec_overrides"]["_global"] = override


def _apply_channel_override(proc_name, idx, channel, min_val, max_val):
    entry = st.session_state["builder_state"][proc_name]["items"][idx]
    override = {}
    try:
        if min_val:
            override["min"] = float(min_val)
    except ValueError:
        override["min"] = min_val
    try:
        if max_val:
            override["max"] = float(max_val)
    except ValueError:
        override["max"] = max_val
    if override:
        entry["spec_overrides"][channel] = override


def _save_draft(info):
    model = info.get("model_name", "unknown")
    pn = info.get("part_number", "unknown")
    rev = info.get("revision", "RA")
    plan = {
        "model_name": model,
        "part_number": pn,
        "revision": rev,
        "processes": st.session_state["builder_state"],
    }
    save_testplan(model, pn, rev, plan)
    st.success(f"Draft saved: {model} / {rev}")
