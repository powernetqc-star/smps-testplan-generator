"""Custom CSS styles matching the HTML mockup design."""


def get_custom_css() -> str:
    """Return all custom CSS for the application."""
    return """
<style>
/* ===== FORCE LIGHT THEME on main content ===== */
.stApp {
    background-color: #f0f2f6 !important;
}
.stApp [data-testid="stMain"] {
    background-color: #f0f2f6 !important;
}
/* Force all main-area text to dark */
.stApp [data-testid="stMain"] [data-testid="stMarkdown"] p,
.stApp [data-testid="stMain"] [data-testid="stMarkdown"] span,
.stApp [data-testid="stMain"] [data-testid="stMarkdown"] div,
.stApp [data-testid="stMain"] [data-testid="stMarkdown"] h1,
.stApp [data-testid="stMain"] [data-testid="stMarkdown"] h2,
.stApp [data-testid="stMain"] [data-testid="stMarkdown"] h3,
.stApp [data-testid="stMain"] [data-testid="stMarkdown"] h4,
.stApp [data-testid="stMain"] [data-testid="stMarkdown"] td,
.stApp [data-testid="stMain"] [data-testid="stMarkdown"] th,
.stApp [data-testid="stMain"] [data-testid="stMarkdown"] strong,
.stApp [data-testid="stMain"] [data-testid="stMarkdown"] label {
    color: #1e293b !important;
}

/* ===== Sidebar Dark Theme ===== */
[data-testid="stSidebar"] {
    background-color: #1e293b !important;
}
[data-testid="stSidebar"] [data-testid="stMarkdown"] p,
[data-testid="stSidebar"] [data-testid="stMarkdown"] h1,
[data-testid="stSidebar"] [data-testid="stMarkdown"] h2,
[data-testid="stSidebar"] [data-testid="stMarkdown"] h3,
[data-testid="stSidebar"] [data-testid="stMarkdown"] span,
[data-testid="stSidebar"] [data-testid="stMarkdown"] div,
[data-testid="stSidebar"] label {
    color: #e2e8f0 !important;
}
[data-testid="stSidebar"] hr {
    border-color: #334155 !important;
}
[data-testid="stSidebar"] .sidebar-title {
    color: #60a5fa !important;
    font-size: 20px !important;
    font-weight: 700 !important;
    margin-bottom: 4px !important;
}
[data-testid="stSidebar"] .sidebar-subtitle {
    color: #94a3b8 !important;
    font-size: 12px !important;
}
[data-testid="stSidebar"] .nav-label {
    color: #64748b !important;
    font-size: 11px !important;
    text-transform: uppercase !important;
    letter-spacing: 1px !important;
}
[data-testid="stSidebar"] button[kind="primary"] {
    background-color: #2563eb !important;
    border: none !important;
    border-radius: 8px !important;
}
[data-testid="stSidebar"] button[kind="secondary"] {
    background-color: transparent !important;
    border: none !important;
    border-radius: 8px !important;
    color: #e2e8f0 !important;
}
[data-testid="stSidebar"] button[kind="secondary"]:hover {
    background-color: #334155 !important;
}
[data-testid="stSidebar"] [data-testid="stSelectbox"] > div > div {
    background: #334155 !important;
    border: none !important;
    color: white !important;
}
[data-testid="stSidebar"] [data-baseweb="select"] span {
    color: white !important;
}

/* ===== Main Content Area ===== */
.main .block-container {
    padding-top: 20px !important;
}
header[data-testid="stHeader"] {
    background: transparent !important;
}

/* ===== Page Header ===== */
.page-header-custom {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 24px;
}
.page-header-custom h2 {
    font-size: 24px !important;
    color: #1e293b !important;
    margin: 0;
}
.page-header-custom .breadcrumb {
    font-size: 13px;
    color: #64748b !important;
}

/* ===== Cards ===== */
.custom-card {
    background: white !important;
    border-radius: 12px;
    padding: 24px;
    margin-bottom: 20px;
    box-shadow: 0 1px 3px rgba(0,0,0,0.1);
    color: #1e293b !important;
}
.custom-card h3 {
    font-size: 16px;
    margin-bottom: 16px;
    color: #1e293b !important;
    display: flex;
    align-items: center;
    gap: 8px;
}
.custom-card td,
.custom-card th,
.custom-card span,
.custom-card strong,
.custom-card p,
.custom-card div {
    color: inherit !important;
}

/* ===== Info Grid ===== */
.model-info-grid {
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 16px;
    margin-bottom: 0;
}
.info-item {
    background: #f8fafc !important;
    border-radius: 8px;
    padding: 16px;
    border-left: 4px solid #2563eb;
}
.info-item .label {
    font-size: 11px;
    color: #64748b !important;
    text-transform: uppercase;
    letter-spacing: 0.5px;
    margin-bottom: 4px;
}
.info-item .value {
    font-size: 16px;
    font-weight: 600;
    color: #1e293b !important;
}

/* ===== Status Bar ===== */
.status-bar {
    display: flex;
    align-items: center;
    gap: 12px;
    padding: 12px 16px;
    background: #f0fdf4 !important;
    border-radius: 8px;
    border: 1px solid #bbf7d0;
    margin-bottom: 20px;
}
.status-bar .dot {
    width: 10px;
    height: 10px;
    border-radius: 50%;
    background: #22c55e;
    flex-shrink: 0;
}
.status-bar span {
    font-size: 14px;
    color: #166534 !important;
}

/* ===== Category Badges ===== */
.badge {
    font-size: 10px;
    padding: 2px 8px;
    border-radius: 4px;
    font-weight: 600;
    display: inline-block;
}
.badge-voltage { background: #dbeafe !important; color: #1d4ed8 !important; }
.badge-current { background: #fce7f3 !important; color: #be185d !important; }
.badge-power { background: #dcfce7 !important; color: #166534 !important; }
.badge-safety, .badge-protect { background: #fef3c7 !important; color: #92400e !important; }

/* ===== Custom Tables ===== */
.custom-table {
    width: 100%;
    border-collapse: collapse;
    font-size: 13px;
}
.custom-table thead th {
    background: #f1f5f9 !important;
    padding: 10px 12px;
    text-align: left;
    font-weight: 600;
    color: #475569 !important;
    border-bottom: 2px solid #e2e8f0;
}
.custom-table tbody td {
    padding: 10px 12px;
    border-bottom: 1px solid #f1f5f9;
    vertical-align: middle;
    font-size: 13px;
    color: #1e293b !important;
}
.custom-table tbody tr:hover {
    background: #f8fafc !important;
}
.spec-value {
    font-family: 'Courier New', monospace;
    font-size: 12px;
    color: #1e293b !important;
}

/* ===== Output Table ===== */
.output-table {
    width: 100%;
    border-collapse: collapse;
    font-size: 12px;
    min-width: 900px;
}
.output-table th {
    background: #1e293b !important;
    color: white !important;
    padding: 8px 10px;
    text-align: center;
    font-size: 11px;
    border: 1px solid #334155;
}
.output-table th.group-header {
    background: #334155 !important;
    color: white !important;
}
.output-table td {
    padding: 8px 10px;
    border: 1px solid #e2e8f0;
    text-align: center;
    font-size: 12px;
    color: #1e293b !important;
    background: white !important;
}
.output-table tbody tr:nth-child(even) td {
    background: #f8fafc !important;
}
.output-table tbody tr:hover td {
    background: #eff6ff !important;
}

/* ===== Builder: Item Pool ===== */
.pool-item {
    display: flex;
    align-items: center;
    gap: 10px;
    padding: 10px 12px;
    background: #f8fafc !important;
    border: 1px solid #e2e8f0;
    border-radius: 8px;
    margin-bottom: 6px;
    font-size: 13px;
    transition: all 0.2s;
}
.pool-item:hover {
    border-color: #2563eb;
    background: #eff6ff !important;
}
.pool-item .grip { color: #94a3b8 !important; font-size: 16px; }
.pool-item .item-name { flex: 1; color: #1e293b !important; }

/* ===== Builder: Process Zone ===== */
.zone-badge {
    padding: 3px 10px;
    border-radius: 6px;
    font-size: 13px;
    font-weight: 700;
    display: inline-block;
    margin-right: 8px;
}
.zone-ft1 { background: #dbeafe !important; color: #1d4ed8 !important; }
.zone-ft2 { background: #f3e8ff !important; color: #7c3aed !important; }
.zone-oqc { background: #fef3c7 !important; color: #92400e !important; }

.dropped-item-row {
    display: flex;
    align-items: center;
    gap: 10px;
    padding: 8px 12px;
    background: #f8fafc !important;
    border: 1px solid #e2e8f0;
    border-radius: 6px;
    margin-bottom: 4px;
    font-size: 13px;
    color: #1e293b !important;
}
.dropped-item-row:hover {
    border-color: #2563eb;
    background: #eff6ff !important;
}
.dropped-item-row span {
    color: #1e293b !important;
}
.dropped-item-row .grip {
    color: #94a3b8 !important;
}
.order-num {
    width: 24px;
    height: 24px;
    border-radius: 50%;
    background: #2563eb !important;
    color: white !important;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 11px;
    font-weight: 700;
    flex-shrink: 0;
}

/* ===== Spec Edit Panel ===== */
.spec-edit-panel {
    background: #fefce8 !important;
    border: 1px solid #fde68a;
    border-radius: 8px;
    padding: 16px;
    margin-bottom: 8px;
    margin-top: 4px;
}
.spec-edit-panel h4 {
    font-size: 13px;
    color: #92400e !important;
    margin-bottom: 12px;
}

/* ===== Pool Hint ===== */
.pool-hint {
    font-size: 11px;
    color: #94a3b8 !important;
    margin-bottom: 12px;
    padding: 6px 10px;
    background: #f8fafc !important;
    border-radius: 6px;
    border: 1px solid #e2e8f0;
}

/* ===== History Table ===== */
.history-table {
    width: 100%;
    border-collapse: collapse;
    font-size: 13px;
}
.history-table th {
    background: #f1f5f9 !important;
    padding: 10px 12px;
    text-align: left;
    font-weight: 600;
    color: #475569 !important;
    border-bottom: 2px solid #e2e8f0;
}
.history-table td {
    padding: 10px 12px;
    border-bottom: 1px solid #f1f5f9;
    color: #1e293b !important;
}
.rev-badge {
    padding: 2px 8px;
    border-radius: 4px;
    font-size: 11px;
    font-weight: 600;
    background: #dbeafe !important;
    color: #1d4ed8 !important;
}

/* ===== Comparison Diff ===== */
.diff-changed { background: #fef2f2 !important; }
.diff-changed td { color: #1e293b !important; }
.diff-added { background: #f0fdf4 !important; }
.diff-added td { color: #1e293b !important; }
.diff-removed { background: #fef2f2 !important; }
.diff-removed td { color: #1e293b !important; }
.change-up { color: #dc2626 !important; font-weight: 600; }
.change-down { color: #16a34a !important; font-weight: 600; }

/* ===== Utility ===== */
.text-muted { color: #64748b !important; font-size: 13px; }
.text-sm { font-size: 12px; }

/* ===== Tab styling (pill) ===== */
.stTabs [data-baseweb="tab-list"] {
    gap: 4px;
    background: #f1f5f9 !important;
    padding: 4px;
    border-radius: 10px;
    width: fit-content;
}
.stTabs [data-baseweb="tab"] {
    padding: 8px 20px;
    border-radius: 8px;
    font-size: 13px;
    font-weight: 500;
    color: #64748b !important;
    background: transparent !important;
    border: none !important;
}
.stTabs [data-baseweb="tab"][aria-selected="true"] {
    background: white !important;
    color: #1e293b !important;
    font-weight: 600;
    box-shadow: 0 1px 2px rgba(0,0,0,0.1);
}
.stTabs [data-baseweb="tab-highlight"],
.stTabs [data-baseweb="tab-border"] {
    display: none !important;
}
/* Tab panel text */
.stTabs [data-baseweb="tab-panel"] {
    color: #1e293b !important;
}

/* ===== File Uploader ===== */
[data-testid="stFileUploader"] {
    border: 2px dashed #cbd5e1 !important;
    border-radius: 12px !important;
    padding: 20px !important;
    background: #f8fafc !important;
}
[data-testid="stFileUploader"]:hover {
    border-color: #2563eb !important;
    background: #eff6ff !important;
}
[data-testid="stFileUploader"] label,
[data-testid="stFileUploader"] p,
[data-testid="stFileUploader"] span,
[data-testid="stFileUploader"] div,
[data-testid="stFileUploader"] small {
    color: #475569 !important;
}

/* ===== Streamlit Expander ===== */
.streamlit-expanderHeader {
    font-weight: 600 !important;
    color: #1e293b !important;
}
[data-testid="stExpander"] {
    background: white !important;
    border: 1px solid #e2e8f0 !important;
    border-radius: 8px !important;
}
[data-testid="stExpander"] p,
[data-testid="stExpander"] span,
[data-testid="stExpander"] div {
    color: #1e293b !important;
}

/* ===== Streamlit Inputs in main area ===== */
[data-testid="stMain"] [data-testid="stTextInput"] input {
    background: white !important;
    color: #1e293b !important;
    border: 1px solid #e2e8f0 !important;
}
[data-testid="stMain"] [data-testid="stTextInput"] label {
    color: #475569 !important;
}
[data-testid="stMain"] [data-testid="stCheckbox"] label span {
    color: #1e293b !important;
}

/* ===== Main area buttons ===== */
[data-testid="stMain"] button[kind="secondary"] {
    background: #f1f5f9 !important;
    color: #475569 !important;
    border: 1px solid #e2e8f0 !important;
}
[data-testid="stMain"] button[kind="secondary"]:hover {
    background: #e2e8f0 !important;
}

/* ===== Alert boxes ===== */
[data-testid="stMain"] [data-testid="stAlert"] p {
    color: inherit !important;
}

/* ===== Responsive ===== */
@media (max-width: 768px) {
    .model-info-grid {
        grid-template-columns: repeat(2, 1fr);
    }
}
</style>
"""
