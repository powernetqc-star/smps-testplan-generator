"""
Page 4: Revision History
- List saved models and revisions
- Open saved data
- Compare two revisions side by side
"""

import streamlit as st
import pandas as pd
from i18n.translations import t
from data.storage import (
    list_projects,
    load_parsed_data,
    load_testplan,
    delete_project,
    compare_revisions,
)


def render():
    """Render the Revision History page."""
    st.header(t("nav_history"))

    projects = list_projects()

    if not projects:
        st.info(t("error_no_items"))
        return

    # Saved models table
    st.subheader(t("saved_models"))

    for proj in projects:
        with st.expander(
            f"{proj['model_name']} ({proj['part_number']})", expanded=False
        ):
            _render_project(proj)

    # Revision comparison section
    st.divider()
    st.subheader(t("revision_comparison"))
    _render_comparison(projects)


def _render_project(proj: dict):
    """Render a single project with its revisions."""
    revisions = proj["revisions"]

    for rev in revisions:
        cols = st.columns([2, 2, 2, 1, 1])

        with cols[0]:
            st.write(f"**{rev['revision']}**")
        with cols[1]:
            st.write(rev.get("parse_date", ""))
        with cols[2]:
            st.write(rev.get("product_type", ""))
        with cols[3]:
            if st.button(
                t("open"),
                key=f"open_{proj['dir_name']}_{rev['revision']}",
            ):
                _open_revision(proj, rev)
        with cols[4]:
            if st.button(
                "Delete",
                key=f"del_{proj['dir_name']}_{rev['revision']}",
            ):
                delete_project(
                    proj["model_name"],
                    proj["part_number"],
                    rev["revision"],
                )
                st.rerun()


def _open_revision(proj: dict, rev: dict):
    """Load a saved revision into session state."""
    model = proj["model_name"]
    pn = proj["part_number"]
    revision = rev["revision"]

    parsed = load_parsed_data(model, pn, revision)
    if parsed:
        st.session_state["parsed_result"] = parsed
        st.session_state["output_channels"] = parsed.get("output_channels", [])

        plan = load_testplan(model, pn, revision)
        if plan:
            st.session_state["builder_state"] = plan.get("processes", {})

        st.session_state["current_page"] = "upload"
        st.success(f"Loaded: {model} / {revision}")
        st.rerun()
    else:
        st.error(f"Could not load data for {model} / {revision}")


def _render_comparison(projects: list[dict]):
    """Render revision comparison UI."""
    # Build list of all model+revision combos
    options = []
    for proj in projects:
        for rev in proj["revisions"]:
            label = f"{proj['model_name']} / {rev['revision']}"
            options.append({
                "label": label,
                "model": proj["model_name"],
                "part_number": proj["part_number"],
                "revision": rev["revision"],
            })

    if len(options) < 2:
        st.info("Need at least 2 saved revisions to compare.")
        return

    labels = [o["label"] for o in options]

    comp_cols = st.columns(2)
    with comp_cols[0]:
        sel_a = st.selectbox("Revision A", labels, index=0, key="comp_rev_a")
    with comp_cols[1]:
        sel_b = st.selectbox("Revision B", labels, index=min(1, len(labels) - 1), key="comp_rev_b")

    if st.button(t("compare"), use_container_width=True):
        opt_a = options[labels.index(sel_a)]
        opt_b = options[labels.index(sel_b)]

        if opt_a["model"] != opt_b["model"]:
            st.warning("Select two revisions of the same model for comparison.")
            return

        diffs = compare_revisions(
            opt_a["model"], opt_a["part_number"],
            opt_a["revision"], opt_b["revision"],
        )

        if not diffs:
            st.success(t("no_change"))
            return

        _display_comparison(diffs, opt_a["revision"], opt_b["revision"])


def _display_comparison(diffs: list[dict], rev_a: str, rev_b: str):
    """Display comparison results in a table."""
    rows = []
    for diff in diffs:
        status = diff["status"]
        name = diff["item_name"]

        if status == "added":
            rows.append({
                "Test Item": name,
                "Parameter": "-",
                f"Rev {rev_a}": "-",
                f"Rev {rev_b}": "NEW",
                "Change": "Added",
            })
        elif status == "removed":
            rows.append({
                "Test Item": name,
                "Parameter": "-",
                f"Rev {rev_a}": "EXISTS",
                f"Rev {rev_b}": "-",
                "Change": "Removed",
            })
        elif status == "changed":
            for detail in diff["details"]:
                rows.append({
                    "Test Item": name,
                    "Parameter": f"{detail['channel']} / {detail['field']}",
                    f"Rev {rev_a}": str(detail.get("old", "")),
                    f"Rev {rev_b}": str(detail.get("new", "")),
                    "Change": "Changed",
                })

    if rows:
        df = pd.DataFrame(rows)

        # Style the dataframe
        def _highlight_changes(row):
            change = row.get("Change", "")
            if change == "Added":
                return ["background-color: #d4edda"] * len(row)
            elif change == "Removed":
                return ["background-color: #f8d7da"] * len(row)
            elif change == "Changed":
                return ["background-color: #fff3cd"] * len(row)
            return [""] * len(row)

        styled = df.style.apply(_highlight_changes, axis=1)
        st.dataframe(styled, use_container_width=True, hide_index=True)
