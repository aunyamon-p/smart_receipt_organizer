"""
components/theme.py
────────────────────
Injects the app-wide CSS. All visual styling lives here.
"""

import streamlit as st

# Lucide-style SVG icons (inline, no external dependency)
# Used via st.markdown() throughout the app.
ICONS = {
    "receipt":  '<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><path d="M4 2v20l2-1 2 1 2-1 2 1 2-1 2 1 2-1 2 1V2l-2 1-2-1-2 1-2-1-2 1-2-1-2 1Z"/><path d="M14 8H8"/><path d="M16 12H8"/><path d="M13 16H8"/></svg>',
    "upload":   '<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="17 8 12 3 7 8"/><line x1="12" x2="12" y1="3" y2="15"/></svg>',
    "check":    '<svg xmlns="http://www.w3.org/2000/svg" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M20 6 9 17l-5-5"/></svg>',
    "clock":    '<svg xmlns="http://www.w3.org/2000/svg" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/></svg>',
    "key":      '<svg xmlns="http://www.w3.org/2000/svg" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="7.5" cy="15.5" r="5.5"/><path d="m21 2-9.6 9.6"/><path d="m15.5 7.5 3 3L22 7l-3-3"/></svg>',
    "table":    '<svg xmlns="http://www.w3.org/2000/svg" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3v18"/><rect width="18" height="18" x="3" y="3" rx="2"/><path d="M3 9h18"/><path d="M3 15h18"/></svg>',
    "download": '<svg xmlns="http://www.w3.org/2000/svg" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" x2="12" y1="15" y2="3"/></svg>',
    "sheets":   '<svg xmlns="http://www.w3.org/2000/svg" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect width="18" height="18" x="3" y="3" rx="2"/><path d="M3 9h18"/><path d="M3 15h18"/><path d="M9 3v18"/></svg>',
    "scan":     '<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><path d="M3 7V5a2 2 0 0 1 2-2h2"/><path d="M17 3h2a2 2 0 0 1 2 2v2"/><path d="M21 17v2a2 2 0 0 1-2 2h-2"/><path d="M7 21H5a2 2 0 0 1-2-2v-2"/><line x1="7" x2="17" y1="12" y2="12"/></svg>',
    "file":     '<svg xmlns="http://www.w3.org/2000/svg" width="36" height="36" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><path d="M15 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7Z"/><path d="M14 2v4a2 2 0 0 0 2 2h4"/></svg>',
    "inbox":    '<svg xmlns="http://www.w3.org/2000/svg" width="48" height="48" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.25" stroke-linecap="round" stroke-linejoin="round"><polyline points="22 12 16 12 14 15 10 15 8 12 2 12"/><path d="M5.45 5.11 2 12v6a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2v-6l-3.45-6.89A2 2 0 0 0 16.76 4H7.24a2 2 0 0 0-1.79 1.11z"/></svg>',
}


def inject_css() -> None:
    """Inject global CSS into the Streamlit app."""
    st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;600&family=IBM+Plex+Sans:wght@300;400;600;700&display=swap');

html, body, [class*="css"] { font-family: 'IBM Plex Sans', sans-serif; }

/* ── Layout ─────────────────────────────────────────────── */
.stApp { background-color: #0f1117; color: #e8eaf0; }

[data-testid="stSidebar"] {
    background-color: #161b27;
    border-right: 1px solid #1e2538;
}

/* ── Header ─────────────────────────────────────────────── */
.app-header {
    background: #111827;
    border: 1px solid #1e2d4d;
    border-radius: 12px;
    padding: 28px 32px;
    margin-bottom: 28px;
    display: flex;
    align-items: center;
    gap: 20px;
}
.app-header-icon {
    width: 48px; height: 48px;
    background: #1a2744;
    border: 1px solid #2e4070;
    border-radius: 12px;
    display: flex; align-items: center; justify-content: center;
    flex-shrink: 0;
    color: #7eb8ff;
}
.app-header h1 {
    font-family: 'IBM Plex Mono', monospace;
    font-size: 1.5rem;
    font-weight: 600;
    color: #e8eaf0;
    margin: 0 0 4px 0;
    letter-spacing: -0.3px;
}
.app-header p { color: #6b7fa3; margin: 0; font-size: 0.88rem; }

/* ── Status badges ──────────────────────────────────────── */
.badge-ready {
    background: #0a1f14;
    border: 1px solid #14532d;
    color: #4ade80;
    padding: 5px 12px 5px 10px;
    border-radius: 6px;
    font-size: 0.78rem;
    font-family: 'IBM Plex Mono', monospace;
    display: inline-flex; align-items: center; gap: 6px;
}
.badge-waiting {
    background: #1a1408;
    border: 1px solid #78350f;
    color: #fb923c;
    padding: 5px 12px 5px 10px;
    border-radius: 6px;
    font-size: 0.78rem;
    font-family: 'IBM Plex Mono', monospace;
    display: inline-flex; align-items: center; gap: 6px;
}

/* ── Section label ──────────────────────────────────────── */
.section-label {
    font-family: 'IBM Plex Mono', monospace;
    font-size: 0.7rem;
    text-transform: uppercase;
    letter-spacing: 2px;
    color: #4b5a75;
    margin-bottom: 12px;
    padding-bottom: 8px;
    border-bottom: 1px solid #1e2538;
}

/* ── Sidebar steps ──────────────────────────────────────── */
.sidebar-step {
    display: flex; align-items: flex-start; gap: 10px;
    margin-bottom: 10px; font-size: 0.85rem; color: #9aabcc;
    line-height: 1.5;
}
.step-dot {
    width: 20px; height: 20px;
    background: #1a2744;
    border: 1px solid #2e4070;
    border-radius: 50%;
    display: flex; align-items: center; justify-content: center;
    font-size: 0.7rem;
    font-family: 'IBM Plex Mono', monospace;
    color: #7eb8ff;
    flex-shrink: 0;
    margin-top: 2px;
}

/* ── Preview card ───────────────────────────────────────── */
.preview-card {
    background: #111827;
    border: 1px solid #1e2538;
    border-radius: 10px;
    padding: 16px;
    text-align: center;
    color: #4b5a75;
}
.preview-card .filename {
    font-family: 'IBM Plex Mono', monospace;
    font-size: 0.72rem;
    color: #6b7fa3;
    margin-top: 8px;
    word-break: break-all;
}

/* ── Buttons ─────────────────────────────────────────────── */
.stButton > button {
    background: #1a2744;
    color: #c8d8f4;
    border: 1px solid #2e4070;
    border-radius: 8px;
    font-family: 'IBM Plex Mono', monospace;
    font-size: 0.84rem;
    padding: 9px 20px;
    transition: all 0.15s ease;
}
.stButton > button:hover {
    background: #1e3055;
    border-color: #4a6fa8;
    color: #e8eaf0;
}

/* ── Data editor ─────────────────────────────────────────── */
[data-testid="stDataEditor"] {
    border: 1px solid #1e2538 !important;
    border-radius: 10px;
    overflow: hidden;
}

/* ── Misc ────────────────────────────────────────────────── */
hr { border-color: #1e2538; }
#MainMenu, footer { visibility: hidden; }
header[data-testid="stHeader"] { background: transparent; }
</style>
""", unsafe_allow_html=True)