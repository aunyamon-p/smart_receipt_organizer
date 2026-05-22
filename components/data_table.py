"""
components/data_table.py
─────────────────────────
Editable data table (st.data_editor) and export controls (Excel + Google Sheets).
"""

import io
import re
import streamlit as st
import pandas as pd

from components.theme import ICONS
from core.config import CATEGORIES, DOCUMENT_TYPES
from core.data import save_to_google_sheets


def _safe_filename(name: str) -> str:
    """แปลง sheet_name ให้ใช้เป็นชื่อไฟล์ได้"""
    safe = re.sub(r'[^\w\s-]', '', name).strip()
    safe = re.sub(r'\s+', '_', safe)
    return safe or "receipts_export"


def _to_excel_bytes(df: pd.DataFrame) -> bytes:
    """
    แปลง DataFrame เป็น .xlsx พร้อม:
    - UTF-8 (รองรับภาษาไทย)
    - AutoFilter บน header row
    - freeze pane แถวแรก
    - column width อัตโนมัติ
    """
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="Receipts")
        ws = writer.sheets["Receipts"]

        # AutoFilter ทุก column → filter ตาม Document Type ได้ทันที
        ws.auto_filter.ref = ws.dimensions

        # Freeze แถว header
        ws.freeze_panes = "A2"

        # ปรับ column width ตามเนื้อหา
        for col_cells in ws.columns:
            max_len = max(
                len(str(cell.value)) if cell.value is not None else 0
                for cell in col_cells
            )
            ws.column_dimensions[col_cells[0].column_letter].width = min(max_len + 4, 40)

    return buf.getvalue()


def render_data_table() -> pd.DataFrame:
    """Render the editable data table and persist edits to session state."""
    df = st.session_state.get("extracted_df", pd.DataFrame())
    if df.empty:
        return df

    st.markdown('<div class="section-label">Verify and edit extracted data</div>', unsafe_allow_html=True)
    st.caption("Double-click any cell to edit. Changes are held in memory until you export.")

    edited_df = st.data_editor(
        df,
        use_container_width=True,
        num_rows="dynamic",
        column_config={
            "Date": st.column_config.TextColumn(  # 🔥 เปลี่ยนจาก DateColumn เป็น TextColumn
            "Date",
            help="วันที่บนใบเสร็จ (YYYY-MM-DD หรือ เครื่องหมาย - หากไม่พบข้อมูล)",
            max_chars=10,
            validate=r"^\d{4}-\d{2}-\d{2}$|^-$" # ตัวช่วยล็อกฟอร์แมตให้พิมพ์ได้แค่ปี-เดือน-วัน หรือเครื่องหมาย - เท่านั้น
        ),
            "Tax ID / Ref No.": st.column_config.TextColumn(
                "Tax ID / Ref No.",
                help="เลขผู้เสียภาษี 13 หลัก / เลขผู้ใช้ไฟฟ้า / เลข Tracking พัสดุ",
            ),
            "Total (THB)": st.column_config.NumberColumn(
                "Total (THB)",
                format="฿ %.2f",
                min_value=0,
            ),
            "VAT (THB)": st.column_config.NumberColumn(
                "VAT (THB)",
                format="฿ %.2f",
                min_value=0,
            ),
            "Document Type": st.column_config.SelectboxColumn(
                "Document type",
                options=DOCUMENT_TYPES,
            ),
            "Category": st.column_config.SelectboxColumn(
                "Category",
                options=CATEGORIES,
            ),
        },
        hide_index=True,
        key="data_editor",
    )

    st.session_state["extracted_df"] = edited_df
    return edited_df


def render_export(edited_df: pd.DataFrame, sheet_name: str, spreadsheet_id: str) -> None:
    """
    Export controls:
    - หน้าจอปกติแสดงปุ่ม Download Excel และ Save to Google Sheets คู่กัน
    - หากกดเซฟแล้วยังไม่เคยดาวน์โหลด Excel => แสดงปุ่มถามใน st.dialog (Popup Modal)
    - หากเคยดาวน์โหลดไปแล้ว => สั่งเซฟเสร็จ ล้างหน้าจอทันที ไม่ขึ้นป๊อปอัปถามซ้ำ
    """
    if edited_df.empty:
        return

    st.markdown('<div class="section-label">Export</div>', unsafe_allow_html=True)
    xlsx_filename = f"{_safe_filename(sheet_name)}.xlsx"
    
    # 🔑 สร้างสถานะจำว่าเคยกดดาวน์โหลดปุ่มแรกไปหรือยัง
    if "excel_downloaded" not in st.session_state:
        st.session_state["excel_downloaded"] = False

    col_excel, col_sheets, _ = st.columns([2, 2, 4])

    # เตรียมข้อมูลไฟล์ไบต์ Excel ไว้ล่วงหน้า
    try:
        xlsx_bytes = _to_excel_bytes(edited_df)
    except Exception as e:
        st.error(f"Error preparing Excel: {e}")
        return

    # 📥 1. ปุ่มดาวน์โหลดปกติบนหน้าเว็บ
    with col_excel:
        if st.download_button(
            label="Download Excel",
            data=xlsx_bytes,
            file_name=xlsx_filename,
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            use_container_width=True
        ):
            # 🎯 ถ้าผู้ใช้กดดาวน์โหลดปุ่มนี้ ให้บันทึกจำสถานะไว้ทันที
            st.session_state["excel_downloaded"] = True

    # 🚀 2. ปุ่มเซฟลง Google Sheets
    with col_sheets:
        if st.button("Save to Google Sheets", type="primary", use_container_width=True):
            if not spreadsheet_id:
                st.error("กรุณาใส่ลิงก์ Google Sheet ที่แถบเมนูด้านซ้ายก่อนครับ")
            else:
                with st.spinner("Saving to Google Sheets…"):
                    ok = save_to_google_sheets(edited_df, sheet_name=sheet_name, spreadsheet_id=spreadsheet_id)
                
                if ok:
                    # 🧠 ลอจิกการตัดสินใจ Flow ของคุณ
                    if st.session_state["excel_downloaded"]:
                        # เคส A: เคยดาวน์โหลดแล้ว => สั่งล้างหน้าจอรีเซ็ตไปรอบใหม่ได้เลยทันที!
                        _clear_system_state()
                        st.toast("Saved and Screen Reset Successfully!")
                        st.rerun()
                    else:
                        # เคส B: ยังไม่เคยดาวน์โหลด => สั่งเปิดป๊อปอัป Modal ล็อกหน้าจอถามทันที
                        show_backup_prompt_dialog(xlsx_bytes, xlsx_filename)


# ── 🎭 3. โซนฟังก์ชันสร้างป๊อปอัปอัจฉริยะ (Modal Alert Dialog) ───────────────────
@st.dialog("Backup Reminder", width="small")
def show_backup_prompt_dialog(xlsx_bytes: bytes, xlsx_filename: str):
    """
    ป๊อปอัป Modal ล็อกหน้าเว็บเบื้องหลัง บังคับให้ผู้ใช้เลือกตอบคำถามก่อนไปต่อ
    """
    
    st.markdown(
        """
        <style>
        /* จัดข้อความและ Element ทั้งหมดใน Dialog ให้อยู่กึ่งกลาง */
        div[data-testid="stDialog"] .stMarkdown, 
        div[data-testid="stDialog"] div.element-container {
            text-align: center !important;
            justify-content: center !important;
        }
        /* ปรับให้กลุ่มปุ่ม (Columns) วิ่งมาบาลานซ์ตรงกลาง */
        div[data-testid="stDialog"] div[data-testid="stHorizontalBlock"] {
            justify-content: center !important;
            gap: 15px !important;
        }
        </style>
        """,
        unsafe_allow_html=True
    )
    
    st.write("**Saved to Google Sheets Successfully!**")
    st.write("Would you also like to download a local copy of this batch as an Excel file (.xlsx) before the screen is reset?")
    st.markdown("---")
    
    col_yes, col_no = st.columns(2)
    
    with col_yes:
        # ถ้ากด Yes: จะดาวน์โหลดไฟล์เข้าเครื่อง และเปิดแฟล็กเตรียมล้างระบบ
        if st.download_button(
            label="Yes, Download & Clear",
            data=xlsx_bytes,
            file_name=xlsx_filename,
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            use_container_width=True,
            key="dialog_download_btn"
        ):
            st.session_state["trigger_auto_reset"] = True

    with col_no:
        # ถ้ากด No: ไม่ดาวน์โหลด ปิดป๊อปอัป ล้างตาราง เริ่มรอบใหม่ทันที
        if st.button("No, Just Clear Everything", use_container_width=True):
            _clear_system_state()
            st.rerun()

    # 🔄 ตัวตรวจจับสเตตัสเบื้องหลัง: หากดาวน์โหลดจากปุ่มในป๊อปอัปเสร็จแล้ว ให้สั่งล้างทันที
    if st.session_state.get("trigger_auto_reset", False):
        st.session_state["trigger_auto_reset"] = False
        _clear_system_state()
        st.rerun()


def _clear_system_state() -> None:
    """ฟังก์ชันย่อยสำหรับล้างตารางข้อมูล ดีดรูปภาพออก และรีเซ็ตสถานะปุ่มดาวน์โหลด"""
    st.session_state["extracted_df"] = pd.DataFrame()
    st.session_state["preview_files"] = []
    st.session_state["uploaded_file_names"] = []
    st.session_state["excel_downloaded"] = False # คืนค่าสถานะดาวน์โหลดเป็นเท็จเพื่อเริ่มรอบใหม่
    
    if "uploader_key" in st.session_state:
        st.session_state["uploader_key"] += 1
    else:
        st.session_state["uploader_key"] = 1