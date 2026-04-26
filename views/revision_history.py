"""
Page 4: Revision History
- List saved models in styled table
- Open saved data
- Compare two revisions with color-coded diff table
"""

import html as html_lib
import streamlit as st
from i18n.translations import t
from data.storage import (
    list_projects,
    load_parsed_data,
    load_testplan,
    delete_project,
    compare_revisions,
)


def _esc(val, fallback="-"):
    if val is None or val == "" or val == "None":
        return fallback
    return html_lib.escape(str(val))


def render():
    st.markdown(
        '<div class="page-header-custom">'
        f'<h2>📋 {t("nav_history")}</h2>'
        f'<span class="breadcrumb">Home &gt; {t("nav_history")}</span>'
        '</div>',
        unsafe_allow_html=True,
    )

    projects = list_projects()

    if not projects:
        st.info(t("error_no_items"))
        return

    _render_saved_models(projects)

    st.markdown('<div style="height:20px;"></div>', unsafe_allow_html=True)
    _render_comparison(projects)


def _render_saved_models(projects):
    rows_html = ""
    for proj in projects:
        model = proj["model_name"]
        pn = proj["part_number"]
        for rev_info in proj["revisions"]:
            rev = rev_info["revision"]
            ptype = rev_info.get("product_type", "-")
            pdate = rev_info.get("parse_date", "-")
            rows_html += (
                '<tr>'
                f'<td><strong>{_esc(model)}</strong></td>'
                f'<td>{_esc(pn)}</td>'
                f'<td>{_esc(ptype)}</td>'
                f'<td><span class="rev-badge">{_esc(rev)}</span></td>'
                f'<td>{_esc(pdate)}</td>'
                '</tr>'
            )

    html = (
        '<div class="custom-card">'
        f'<h3>📚 {t("saved_models")}</h3>'
        '<table class="history-table">'
        '<thead><tr>'
        f'<th>{t("model_name")}</th>'
        f'<th>{t("part_number")}</th>'
        f'<th>{t("product_type")}</th>'
        f'<th>{t("revision")}</th>'
        f'<th>{t("parse_date")}</th>'
        '</tr></thead>'
        f'<tbody>{rows_html}</tbody>'
        '</table>'
        '</div>'
    )
    st.markdown(html, unsafe_allow_html=True)

    # Action buttons (Streamlit widgets for interactivity)
    for proj in projects:
        model = proj["model_name"]
        pn = proj["part_number"]
        for rev_info in proj["revisions"]:
            rev = rev_info["revision"]
            cols = st.columns([3, 1, 1])
            with cols[0]:
                st.markdown(f"**{_esc(model)}** / {_esc(rev)}")
            with cols[1]:
                if st.button(t("open"), key=f"open_{proj['dir_name']}_{rev}"):
                    _open_revision(proj, rev_info)
            with cols[2]:
                if st.button("Delete", key=f"del_{proj['dir_name']}_{rev}"):
                    delete_project(model, pn, rev)
                    st.rerun()


def _open_revision(proj, rev_info):
    model = proj["model_name"]
    pn = proj["part_number"]
    revision = rev_info["revision"]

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


def _render_comparison(projects):
    st.markdown(
        f'<div class="custom-card"><h3>📋 {t("revision_comparison")}</h3></div>',
        unsafe_allow_html=True,
    )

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

    comp_cols = st.columns([2, 1, 2, 1])
    with comp_cols[0]:
        sel_a = st.selectbox("Revision A", labels, index=0, key="comp_rev_a")
    with comp_cols[1]:
        st.markdown('<div style="text-align:center;padding-top:28px;color:#64748b;">vs</div>', unsafe_allow_html=True)
    with comp_cols[2]:
        sel_b = st.selectbox("Revision B", labels, index=min(1, len(labels) - 1), key="comp_rev_b")
    with comp_cols[3]:
        st.markdown('<div style="padding-top:20px;"></div>', unsafe_allow_html=True)
        do_compare = st.button(t("compare"), type="primary", use_container_width=True)

    if do_compare:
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

        _display_comparison(diffs, opt_a, opt_b)


def _display_comparison(diffs, opt_a, opt_b):
    rev_a = _esc(opt_a["revision"])
    rev_b = _esc(opt_b["revision"])

    rows_html = ""
    for diff in diffs:
        status = diff["status"]
        name = _esc(diff["item_name"])

        if status == "added":
            rows_html += (
                '<tr class="diff-added">'
                f'<td><strong>{name}</strong></td>'
                '<td>-</td><td>-</td>'
                '<td style="color:#16a34a;font-weight:600;">NEW</td>'
                '<td style="color:#16a34a;">+ Added</td>'
                '</tr>'
            )
        elif status == "removed":
            rows_html += (
                '<tr class="diff-removed">'
                f'<td><strong>{name}</strong></td>'
                '<td>-</td><td>EXISTS</td><td>-</td>'
                '<td style="color:#dc2626;">- Removed</td>'
                '</tr>'
            )
        elif status == "changed":
            for detail in diff["details"]:
                old_val = _esc(str(detail.get("old", "")))
                new_val = _esc(str(detail.get("new", "")))
                rows_html += (
                    '<tr class="diff-changed">'
                    f'<td><strong>{name}</strong></td>'
                    f'<td>{_esc(detail["channel"])} / {_esc(detail["field"])}</td>'
                    f'<td>{old_val}</td>'
                    f'<td class="change-up">{new_val}</td>'
                    '<td class="change-up">Changed</td>'
                    '</tr>'
                )

    html = (
        '<div class="custom-card">'
        f'<h3>📋 Comparison: {_esc(opt_a["model"])}</h3>'
        '<div style="overflow-x:auto;">'
        '<table class="custom-table">'
        '<thead><tr>'
        f'<th>{t("test_item")}</th>'
        f'<th>{t("parameter")}</th>'
        f'<th>Rev {rev_a}</th>'
        f'<th>Rev {rev_b}</th>'
        f'<th>{t("change")}</th>'
        '</tr></thead>'
        f'<tbody>{rows_html}</tbody>'
        '</table>'
        '</div>'
        '</div>'
    )
    st.markdown(html, unsafe_allow_html=True)
