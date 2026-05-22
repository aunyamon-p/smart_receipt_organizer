# components/uploader.py
# ──────────────────────────────────────────────────────────────────────────────
"""
File uploader widget and processing loop (Single Action/Stop Button).
"""

import streamlit as st
import pandas as pd

from components.theme import ICONS
from core.gemini import process_image_with_gemini
from core.data import gemini_result_to_row, results_to_dataframe
from core.config import TABLE_COLUMNS


def render_uploader() -> list:
    """
    Render the file uploader with a 10-file maximum constraint.
    """
    st.markdown('<div class="section-label">Upload Documents</div>', unsafe_allow_html=True)

    if "uploader_key" not in st.session_state:
        st.session_state["uploader_key"] = 0
        
    uploaded_files = st.file_uploader(
        "Drop receipts, tax invoices, or shipping notes here",
        type=["jpg", "jpeg", "png", "pdf"],
        accept_multiple_files=True,
        label_visibility="collapsed",
        key=f"file_uploader_{st.session_state['uploader_key']}"
    )

    current_files  = uploaded_files or []
    if len(current_files) > 10:
        st.error("⚠️ Limit of 10 uploads per batch. Only the first 10 files will be processed.")
        current_files = current_files[:10]
    
    previous_names = st.session_state.get("uploaded_file_names", [])
    current_names  = [f.name for f in current_files]

    if previous_names and set(current_names) < set(previous_names):
        st.session_state["preview_files"] = []

    st.session_state["uploaded_file_names"] = current_names

    return current_files


def run_processing(uploaded_files: list, api_key: str, system_ready: bool) -> None:
    """
    Run Gemini extraction using a single multi-purpose button (Analyze / Stop).
    """
    if not uploaded_files:
        return

    st.markdown(
        f'<span style="font-size:0.85rem;color:#6b7fa3;">'
        f'{len(uploaded_files)} file(s) selected</span>',
        unsafe_allow_html=True,
    )

    # 🔑 สร้างสถานะการทำงานเปิด/ปิดระบบในคิวหน่วยความจำ
    if "is_processing" not in st.session_state:
        st.session_state["is_processing"] = False

    col_btn, _ = st.columns([3, 7])
    
    with col_btn:
        # 🎯 ลอจิกสลับร่างหน้าตาและข้อความของปุ่มตามสถานะการทำงานปัจจุบัน
        if not st.session_state["is_processing"]:
            # 🔄 สถานะปกติ: รอกดเริ่มอ่านภาพ
            action_clicked = st.button(
                "Analyze Documents",
                disabled=not system_ready,
                help="Enter your API key in the sidebar first." if not system_ready else "",
                key="action_btn"
            )
            if action_clicked and system_ready:
                st.session_state["is_processing"] = True
                st.rerun()
        else:
            # 🔄 สถานะกำลังรันลูป: แปลงร่างเป็นปุ่ม Stop สีแดงทันที
            action_clicked = st.button(
                "🛑 Stop Analysis",
                disabled=False,
                key="action_btn"  # ใช้คีย์เดียวกันเพื่อให้ปุ่มทับตำแหน่งเดิมเป๊ะๆ
            )
            if action_clicked:
                st.session_state["is_processing"] = False
                st.warning("Stopping... Bailing out after the current file finishes.")

    if not system_ready:
        st.info(
            f"{ICONS['key']} Enter your Gemini API key in the sidebar to enable analysis.",
            icon=None,
        )

    # ── เริ่มต้นรันลูปประมวลผลข้อมูลภาพถ่าย ──────────────────────────────────────────
    if st.session_state["is_processing"] and system_ready:
        new_rows = []
        total = len(uploaded_files)
        progress_bar = st.progress(0, text="Preparing…")

        for idx, file in enumerate(uploaded_files):
            # 🚨 ถ้ารอบการวนลูปถัดไปตรวจเจอว่าคนกดสลับร่างปุ่มเป็น Stop ให้เบรกตัดจบงานทันที
            if not st.session_state["is_processing"]:
                st.error("Interrupted! Saved partially completed results.")
                break

            progress_bar.progress(
                idx / total,
                text=f"Analyzing {idx + 1} / {total}: {file.name}",
            )
            
            with st.spinner(f"Processing {file.name}…"):
                result = process_image_with_gemini(file, api_key)
                if result:
                    new_rows.append(gemini_result_to_row(result, file.name))
                else:
                    new_rows.append({col: "" for col in TABLE_COLUMNS})
            file.seek(0)

        # เมื่อประมวลผลเสร็จครบทุกไฟล์ (หรือโดนกดยกเลิก) ให้สั่งคืนร่างปุ่มกลับมาเป็น Analyze เหมือนเดิม
        st.session_state["is_processing"] = False

        if new_rows:
            progress_bar.progress(1.0, text="Extraction completed/stopped")
            new_df = results_to_dataframe(new_rows)

            existing_df = st.session_state.get("extracted_df", pd.DataFrame())
            if existing_df.empty:
                st.session_state["extracted_df"] = new_df
            else:
                st.session_state["extracted_df"] = pd.concat(
                    [existing_df, new_df], ignore_index=True
                )

            st.session_state["preview_files"] = uploaded_files[:len(new_rows)]
            st.rerun()