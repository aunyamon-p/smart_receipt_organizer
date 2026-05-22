import streamlit as st
from components.theme import ICONS
from core.config import DEFAULT_SHEET_NAME
from core.data import get_spreadsheet_title


def _extract_sheet_id(url_or_id: str) -> str:
    """รับ URL หรือ ID ของ Google Sheet แล้วคืน spreadsheet ID"""
    if "spreadsheets/d/" in url_or_id:
        try:
            return url_or_id.split("spreadsheets/d/")[1].split("/")[0]
        except IndexError:
            return url_or_id.strip()
    return url_or_id.strip()


def render_sidebar() -> tuple[str, bool, str, str]:
    """Render the sidebar and return user inputs."""
    with st.sidebar:
        # ── Brand ─────────────────────────────────────────────────────────
        st.markdown(
            f'<div style="display:flex;align-items:center;gap:10px;margin-bottom:4px;">'
            f'<span style="color:#7eb8ff">{ICONS["receipt"]}</span>'
            f'<span style="font-family:IBM Plex Mono,monospace;font-size:0.95rem;'
            f'color:#c8d8f4;font-weight:600;">Receipt Organizer</span></div>',
            unsafe_allow_html=True,
        )
        st.markdown("---")

        # ── API Key ────────────────────────────────────────────────────────
        st.markdown('<div class="section-label">Configuration</div>', unsafe_allow_html=True)
        api_key = st.text_input(
            "Google Gemini API Key",
            type="password",
            placeholder="AIza...",
            help="Get your key at https://aistudio.google.com/app/apikey",
        )

        # ── Status badge ──────────────────────────────────────────────────
        if api_key and len(api_key) > 10:
            st.markdown(
                f'<span class="badge-ready">{ICONS["check"]} System ready</span>',
                unsafe_allow_html=True,
            )
            system_ready = True
        else:
            st.markdown(
                f'<span class="badge-waiting">{ICONS["clock"]} Awaiting API key</span>',
                unsafe_allow_html=True,
            )
            system_ready = False

        st.markdown("---")

        # ── Usage guide ───────────────────────────────────────────────────
        st.markdown('<div class="section-label">How to use</div>', unsafe_allow_html=True)
        steps = [
            "Enter your Gemini API key above.",
            "Upload receipts, invoices, or shipping notes (JPG / PNG / PDF).",
            "Click **Analyze Documents** to extract data via AI.",
            "Review and edit the extracted data table.",
            "Export to Excel or save to Google Sheets.",
        ]
        for i, text in enumerate(steps, 1):
            st.markdown(
                f'<div class="sidebar-step">'
                f'<span class="step-dot">{i}</span><span>{text}</span>'
                f'</div>',
                unsafe_allow_html=True,
            )

        st.markdown("---")
        
        # ── Google Sheets Setup & Logic (คำนวณเบื้องหลังก่อนวาด UI) ───────────
        st.markdown('<div class="section-label">Google Sheets</div>', unsafe_allow_html=True)

        if "sheet_name_val" not in st.session_state:
            st.session_state["sheet_name_val"] = DEFAULT_SHEET_NAME

        # 🔑 สร้างคีย์สำหรับเปิด/ปิด สถานะกล่องแจ้งเตือนในหน้านี้
        if "show_autofill_alert" not in st.session_state:
            st.session_state["show_autofill_alert"] = False

        sheet_url_raw = st.session_state.get("sheet_url_input", "")
        spreadsheet_id = _extract_sheet_id(sheet_url_raw) if sheet_url_raw else ""

        # บล็อกเช็กและดึงชื่อไฟล์อัตโนมัติ
        if spreadsheet_id:
            if st.session_state.get("last_fetched_id") != spreadsheet_id:
                with st.spinner("Connecting to Google Sheet..."):
                    sheet_title = get_spreadsheet_title(spreadsheet_id)
                if sheet_title:
                    st.session_state["sheet_name_val"] = sheet_title
                    st.session_state["last_fetched_id"] = spreadsheet_id
                    # 🔔 เมื่อดึงค่าได้สำเร็จ ให้เปิดสถานะเปิดกล่องแจ้งเตือนค้างไว้จังหวะแรก
                    st.session_state["show_autofill_alert"] = True
                    st.rerun()
        else:
            st.session_state["show_autofill_alert"] = False

        # ── Google Sheets UI Components ───────────────────────────────────────

        # 1. แสดงช่องกรอกชื่อแท็บก่อน
        sheet_name = st.text_input(
            "Worksheet (tab) name",
            value=st.session_state["sheet_name_val"],
            help="ชื่อ tab ใน Google Sheet — ระบบจะดึงชื่อไฟล์มาใส่ให้อัตโนมัติเมื่อวางลิงก์",
        )
        st.session_state["sheet_name_val"] = sheet_name

        # 2. แสดงช่องรับลิงก์ตามมาด้านล่าง
        sheet_url = st.text_input(
            "Google Sheet URL or ID (Optional)",
            placeholder="https://docs.google.com/spreadsheets/d/...",
            help="วาง URL ของ Google Sheet ที่ต้องการบันทึก",
            key="sheet_url_input"
        )
        
        if st.session_state["show_autofill_alert"]:
            st.success("Auto-filled from Sheet Name!")
        
            st.session_state["show_autofill_alert"] = False

    return api_key, system_ready, sheet_name, spreadsheet_id