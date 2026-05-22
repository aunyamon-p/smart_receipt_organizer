"""
app.py  —  Smart Receipt & Tax Organizer
─────────────────────────────────────────
Entry point. Orchestrates all components.

Run:
    streamlit run app.py
"""

import streamlit as st
import pandas as pd

# ── Page config (must be the very first Streamlit call) ──────────────────────
st.set_page_config(
    page_title="Smart Receipt & Tax Organizer",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Internal imports ─────────────────────────────────────────────────────────
from components.theme      import inject_css, ICONS
from components.sidebar    import render_sidebar
from components.uploader   import render_uploader, run_processing
from components.previews   import render_metrics, render_previews
from components.data_table import render_data_table, render_export
from core.data             import empty_dataframe

# ── CSS ───────────────────────────────────────────────────────────────────────
inject_css()

# ── Session state init ────────────────────────────────────────────────────────
if "extracted_df"       not in st.session_state:
    st.session_state["extracted_df"]       = empty_dataframe()
if "preview_files"      not in st.session_state:
    st.session_state["preview_files"]      = []
if "uploaded_file_names" not in st.session_state:
    st.session_state["uploaded_file_names"] = []

# ── Sidebar ───────────────────────────────────────────────────────────────────
api_key, system_ready, sheet_name, spreadsheet_id = render_sidebar()

# ── Header ────────────────────────────────────────────────────────────────────
st.markdown(
    f'<div class="app-header">'
    f'  <div class="app-header-icon">{ICONS["receipt"]}</div>'
    f'  <div>'
    f'    <h1>Smart Receipt & Tax Organizer</h1>'
    f'    <p>Upload financial documents — Gemini AI extracts structured data automatically.</p>'
    f'  </div>'
    f'</div>',
    unsafe_allow_html=True,
)

# ── Upload + Process ──────────────────────────────────────────────────────────
uploaded_files = render_uploader()
run_processing(uploaded_files, api_key, system_ready)

# ── Preview: ใช้ preview_files (รอบล่าสุดที่ Analyze เสร็จ) ─────────────────
#    ถ้า user กากบาทรูปออก → preview_files ถูก reset → ไม่แสดง preview
#    แต่ตาราง extracted_df ยังอยู่ครบ
preview_files = st.session_state.get("preview_files", [])
df            = st.session_state["extracted_df"]

if preview_files and not df.empty:
    st.markdown("---")
    render_metrics(df)
    st.markdown("---")
    render_previews(preview_files, df.tail(len(preview_files)).reset_index(drop=True))

# ── Editable table + export ───────────────────────────────────────────────────
edited_df = render_data_table()

if not edited_df.empty:
    st.markdown("---")
    render_export(edited_df, sheet_name, spreadsheet_id)

# ── Empty state ───────────────────────────────────────────────────────────────
elif not uploaded_files:
    st.markdown(
        f'<div style="text-align:center;padding:72px 0;color:#2d3a52;">'
        f'  <div style="margin-bottom:16px;color:#2d3a52">{ICONS["inbox"]}</div>'
        f'  <div style="font-family:IBM Plex Mono,monospace;font-size:0.9rem;color:#3d4f6e;">'
        f'    No documents uploaded yet</div>'
        f'  <div style="margin-top:6px;font-size:0.82rem;color:#2d3a52;">'
        f'    Drag and drop JPG, PNG, or PDF files above.</div>'
        f'</div>',
        unsafe_allow_html=True,
    )