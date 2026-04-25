"""
Page 2: Test Plan Builder
- Left panel: test items pool
- Right panel: process tabs (FT#1, FT#2, OQC)
- Drag & drop items from pool to process
- Per-process spec editing
"""

import copy
import streamlit as st
from i18n.translations import t
from parser.type_detector import get_default_process_items
from data.storage import save_testplan


def render():
    """Render the Test Plan Builder page."""
    if "parsed_result" not in st.session_state:
        st.warning(t("error_no_file"))
        return

    result = st.session_state["parsed_result"]
    items = result["test_items"]
    info = result["product_info"]

    # Initialize builder state if needed
    if "builder_state" not in st.session_state:
        _init_builder_state(items, info.get("product_type", "SMPS"))

    st.header(t("nav_builder"))

    # Two-column layout: pool (left) | process (right)
    pool_col, proc_col = st.columns([1, 2])

    with pool_col:
        _render_item_pool(items)

    with proc_col:
        _render_process_tabs(items)

    # Bottom actions
    st.divider()
    action_cols = st.columns(3)
    with action_cols[0]:
        if st.button(t("save_draft"), use_container_width=True):
            _save_draft(info)
    with action_cols[1]:
        if st.button(t("reset_default"), use_container_width=True):
            _init_builder_state(items, info.get("product_type", "SMPS"), force=True)
            st.rerun()
    with action_cols[2]:
        if st.button(t("generate"), type="primary", use_container_width=True):
            st.session_state["current_page"] = "output"
            st.rerun()


def _init_builder_state(items: list[dict], product_type: str, force: bool = False):
    """Initialize or reset builder state with default process assignments."""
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
                proc_items.append({
                    "item_id": iid,
                    "order": order,
                    "spec_overrides": {},
                })
                order += 1
        state[proc_name] = {"items": proc_items}

    st.session_state["builder_state"] = state


def _render_item_pool(items: list[dict]):
    """Render the test items pool on the left side."""
    st.subheader(t("test_items_pool"))
    st.caption(t("pool_hint"))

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

    active_proc = st.session_state.get("active_process", "FT1")

    for cat, cat_items in categories.items():
        label = category_labels.get(cat, cat.title())
        with st.expander(f"{label}", expanded=True):
            for item in cat_items:
                # Check if item already in active process
                already_in = _item_in_process(item["id"], active_proc)
                btn_label = f"{'[+] ' if not already_in else '[v] '}{item['name']}"

                if st.button(
                    btn_label,
                    key=f"pool_{item['id']}_{active_proc}",
                    use_container_width=True,
                    disabled=already_in,
                ):
                    _add_item_to_process(item["id"], active_proc)
                    st.rerun()


def _render_process_tabs(items: list[dict]):
    """Render process tabs (FT#1, FT#2, OQC) on the right side."""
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


def _render_process_items(proc_name: str, all_items: list[dict]):
    """Render items assigned to a specific process with controls."""
    state = st.session_state["builder_state"]
    proc_data = state.get(proc_name, {"items": []})
    proc_items = proc_data.get("items", [])
    item_map = {item["id"]: item for item in all_items}

    if not proc_items:
        st.info(t("pool_hint"))
        return

    for idx, entry in enumerate(proc_items):
        item_id = entry["item_id"]
        item = item_map.get(item_id)
        if not item:
            continue

        with st.container():
            cols = st.columns([1, 5, 1, 1, 1])

            with cols[0]:
                st.write(f"**{idx + 1}**")

            with cols[1]:
                st.write(f"**{item['name']}**")
                specs = item.get("specs", {})
                overrides = entry.get("spec_overrides", {})
                spec_preview = _format_spec_preview(specs, overrides)
                if spec_preview:
                    st.caption(spec_preview)

            with cols[2]:
                # Move up
                if idx > 0:
                    if st.button("↑", key=f"up_{proc_name}_{item_id}_{idx}"):
                        _move_item(proc_name, idx, idx - 1)
                        st.rerun()

            with cols[3]:
                # Move down
                if idx < len(proc_items) - 1:
                    if st.button("↓", key=f"down_{proc_name}_{item_id}_{idx}"):
                        _move_item(proc_name, idx, idx + 1)
                        st.rerun()

            with cols[4]:
                # Remove
                if st.button("✕", key=f"del_{proc_name}_{item_id}_{idx}"):
                    _remove_item(proc_name, idx)
                    st.rerun()

            # Spec editing (expandable)
            edit_key = f"edit_{proc_name}_{item_id}_{idx}"
            if st.checkbox(t("edit_spec"), key=f"cb_{edit_key}", value=False):
                _render_spec_editor(proc_name, idx, item, entry)

            st.divider()


def _render_spec_editor(proc_name: str, idx: int, item: dict, entry: dict):
    """Render inline spec editor for an item in a process."""
    specs = item.get("specs", {})
    overrides = entry.get("spec_overrides", {})

    channels = [ch for ch in specs.keys() if ch != "_global"]

    if "_global" in specs:
        gs = specs["_global"]
        st.write("**Global Spec:**")
        gcols = st.columns(3)
        with gcols[0]:
            new_val = st.text_input(
                "Value",
                value=overrides.get("_global", {}).get("value", gs.get("value", "")),
                key=f"gval_{proc_name}_{idx}",
            )
        with gcols[1]:
            new_min = st.text_input(
                "MIN",
                value=str(overrides.get("_global", {}).get("min", gs.get("min", ""))),
                key=f"gmin_{proc_name}_{idx}",
            )
        with gcols[2]:
            new_max = st.text_input(
                "MAX",
                value=str(overrides.get("_global", {}).get("max", gs.get("max", ""))),
                key=f"gmax_{proc_name}_{idx}",
            )

        if st.button(t("apply"), key=f"apply_g_{proc_name}_{idx}"):
            _apply_global_override(proc_name, idx, new_val, new_min, new_max)
            st.rerun()

    for ch in channels:
        ch_spec = specs[ch]
        st.write(f"**{ch}:**")
        ccols = st.columns(3)
        ch_override = overrides.get(ch, {})
        with ccols[0]:
            new_min = st.text_input(
                f"MIN ({ch})",
                value=str(ch_override.get("min", ch_spec.get("min", ""))),
                key=f"cmin_{proc_name}_{idx}_{ch}",
            )
        with ccols[1]:
            new_max = st.text_input(
                f"MAX ({ch})",
                value=str(ch_override.get("max", ch_spec.get("max", ""))),
                key=f"cmax_{proc_name}_{idx}_{ch}",
            )
        with ccols[2]:
            unit = ch_spec.get("unit", "")
            st.text_input("Unit", value=unit, key=f"cunit_{proc_name}_{idx}_{ch}", disabled=True)

        if st.button(t("apply"), key=f"apply_c_{proc_name}_{idx}_{ch}"):
            _apply_channel_override(proc_name, idx, ch, new_min, new_max)
            st.rerun()

    if overrides:
        if st.button(t("reset_default"), key=f"reset_{proc_name}_{idx}"):
            st.session_state["builder_state"][proc_name]["items"][idx]["spec_overrides"] = {}
            st.rerun()


def _format_spec_preview(specs: dict, overrides: dict) -> str:
    """Format a brief spec preview string."""
    parts = []
    for ch, spec in specs.items():
        if ch == "_global":
            val = overrides.get("_global", {}).get("value", spec.get("value", ""))
            if val:
                parts.append(str(val))
            else:
                mn = overrides.get("_global", {}).get("min", spec.get("min", ""))
                mx = overrides.get("_global", {}).get("max", spec.get("max", ""))
                if mn or mx:
                    parts.append(f"{mn}~{mx}{spec.get('unit', '')}")
        else:
            o = overrides.get(ch, {})
            mn = o.get("min", spec.get("min", ""))
            mx = o.get("max", spec.get("max", ""))
            parts.append(f"{ch}: {mn}~{mx}{spec.get('unit', '')}")
    return " | ".join(parts[:3]) + ("..." if len(parts) > 3 else "")


# --- State manipulation helpers ---

def _item_in_process(item_id: str, proc_name: str) -> bool:
    state = st.session_state.get("builder_state", {})
    proc = state.get(proc_name, {"items": []})
    return any(e["item_id"] == item_id for e in proc.get("items", []))


def _count_items(proc_name: str) -> int:
    state = st.session_state.get("builder_state", {})
    return len(state.get(proc_name, {}).get("items", []))


def _add_item_to_process(item_id: str, proc_name: str):
    state = st.session_state["builder_state"]
    if proc_name not in state:
        state[proc_name] = {"items": []}
    items = state[proc_name]["items"]
    order = len(items) + 1
    items.append({"item_id": item_id, "order": order, "spec_overrides": {}})


def _remove_item(proc_name: str, idx: int):
    items = st.session_state["builder_state"][proc_name]["items"]
    if 0 <= idx < len(items):
        items.pop(idx)
        # Re-order
        for i, entry in enumerate(items):
            entry["order"] = i + 1


def _move_item(proc_name: str, from_idx: int, to_idx: int):
    items = st.session_state["builder_state"][proc_name]["items"]
    if 0 <= from_idx < len(items) and 0 <= to_idx < len(items):
        items[from_idx], items[to_idx] = items[to_idx], items[from_idx]
        for i, entry in enumerate(items):
            entry["order"] = i + 1


def _apply_global_override(proc_name: str, idx: int, value: str, min_val: str, max_val: str):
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


def _apply_channel_override(proc_name: str, idx: int, channel: str, min_val: str, max_val: str):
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


def _save_draft(info: dict):
    """Save current builder state as a draft."""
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
