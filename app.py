"""
SMPS Test Plan Generator - Main Streamlit Application
Powernet Technologies Corp.
"""

import streamlit as st
from i18n.translations import init_translations, load_language, t, get_current_lang
from data.storage import load_config, save_config
from views.styles import get_custom_css


def main():
    st.set_page_config(
        page_title="SMPS Test Plan Generator",
        page_icon="⚡",
        layout="wide",
        initial_sidebar_state="expanded",
    )

    # Inject custom CSS
    st.markdown(get_custom_css(), unsafe_allow_html=True)

    # Initialize translations
    init_translations()

    # Load saved config
    config = load_config()
    saved_lang = config.get("language", "en")

    # Initialize session state
    if "current_page" not in st.session_state:
        st.session_state["current_page"] = "upload"

    # Sidebar
    with st.sidebar:
        st.markdown('<div class="sidebar-title">SMPS Test Plan Generator</div>', unsafe_allow_html=True)
        st.markdown('<div class="sidebar-subtitle">Powernet Technologies Corp.</div>', unsafe_allow_html=True)

        st.divider()

        # Navigation - Main
        st.markdown('<div class="nav-label">MAIN</div>', unsafe_allow_html=True)

        nav_items = [
            ("upload", "nav_upload", "📄"),
            ("builder", "nav_builder", "🔧"),
            ("output", "nav_output", "📊"),
        ]

        for page_key, label_key, icon in nav_items:
            if st.button(
                f"{icon} {t(label_key)}",
                key=f"nav_{page_key}",
                use_container_width=True,
                type="primary" if st.session_state["current_page"] == page_key else "secondary",
            ):
                st.session_state["current_page"] = page_key
                st.rerun()

        st.markdown('<div class="nav-label" style="margin-top:20px;">MANAGEMENT</div>', unsafe_allow_html=True)

        if st.button(
            f"📋 {t('nav_history')}",
            key="nav_history",
            use_container_width=True,
            type="primary" if st.session_state["current_page"] == "history" else "secondary",
        ):
            st.session_state["current_page"] = "history"
            st.rerun()

        # Language selector at bottom
        st.divider()
        st.markdown('<div class="nav-label">LANGUAGE</div>', unsafe_allow_html=True)

        languages = {"en": "English", "ko": "한국어", "zh": "中文", "vi": "Tiếng Việt"}
        lang_options = list(languages.keys())
        lang_labels = list(languages.values())

        current_idx = lang_options.index(saved_lang) if saved_lang in lang_options else 0
        selected_label = st.selectbox(
            t("language"),
            lang_labels,
            index=current_idx,
            label_visibility="collapsed",
        )
        selected_lang = lang_options[lang_labels.index(selected_label)]

        if selected_lang != get_current_lang():
            load_language(selected_lang)
            config["language"] = selected_lang
            save_config(config)
            st.rerun()
        else:
            load_language(selected_lang)

    # Page routing
    page = st.session_state["current_page"]

    if page == "upload":
        from views.upload_parse import render
        render()
    elif page == "builder":
        from views.testplan_builder import render
        render()
    elif page == "output":
        from views.output_preview import render
        render()
    elif page == "history":
        from views.revision_history import render
        render()


if __name__ == "__main__":
    main()
