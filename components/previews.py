"""
components/previews.py
───────────────────────
Summary metrics and per-document preview cards (image + extracted data).
"""

import streamlit as st
import pandas as pd
from PIL import Image

from components.theme import ICONS


def render_metrics(df: pd.DataFrame) -> None:
    """Three summary metric boxes: doc count, total amount, total VAT."""
    m1, m2, m3 = st.columns(3)
    with m1:
        st.metric("Documents processed", len(df))
    with m2:
        st.metric("Total amount (THB)", f"฿ {df['Total (THB)'].sum():,.2f}")
    with m3:
        st.metric("Total VAT (THB)", f"฿ {df['VAT (THB)'].sum():,.2f}")


def render_previews(uploaded_files: list, df: pd.DataFrame) -> None:
    if df.empty or not uploaded_files:
        return

    st.markdown('<div class="section-label">Document Previews</div>', unsafe_allow_html=True)

    # 🎯 ใช้ st.tabs โดยเอาชื่อไฟล์สั้นๆ มาทำเป็นชื่อแท็บ
    tab_labels = [f"📄 {file.name[:15]}..." if len(file.name) > 15 else f"📄 {file.name}" for file in uploaded_files]
    tabs = st.tabs(tab_labels)

    for idx, file in enumerate(uploaded_files):
        # รันโค้ดพรีวิวเฉพาะในแท็บของตัวเอง
        with tabs[idx]:
            file.seek(0)
            col_img, col_data = st.columns([1, 2], gap="medium")

            with col_img:
                mime_type = file.type.lower()
                if "image" in mime_type:
                    img = Image.open(file)
                    st.image(img, caption=file.name, use_container_width=True)
                else:
                    st.markdown(
                        f'<div class="preview-card" style="text-align:center; padding:20px; border:1px solid #ddd; border-radius:10px; margin-bottom:10px;">'
                        f'<div style="font-size:40px;">📄</div>'
                        f'<div class="filename" style="font-size:0.8rem; font-weight:bold;">{file.name}</div>'
                        f'</div>',
                        unsafe_allow_html=True,
                    )

            with col_data:
                if idx < len(df):
                    row = df.iloc[idx]
                    st.markdown(
                        f'<div style="background-color:#1e293b; padding:10px; border-radius:5px; margin-bottom:10px;">'
                        f'<span style="font-family:IBM Plex Mono,monospace; font-size:0.85rem; color:#7eb8ff;">{file.name}</span>'
                        f'</div>',
                        unsafe_allow_html=True,
                    )
                    a, b = st.columns(2)
                    date_val = str(row["Date"]) if pd.notnull(row["Date"]) else "—"
                    a.metric("Date", date_val)
                    b.metric("Store", row["Store / Vendor"] or "—")
                    a.metric("Document type", row["Document Type"] or "—")
                    b.metric("Tax ID / Ref No.", row["Tax ID / Ref No."] or "—")
                    a.metric("Total (THB)", f"฿ {float(row['Total (THB)'] or 0):,.2f}")
                    b.metric("VAT (THB)", f"฿ {float(row['VAT (THB)'] or 0):,.2f}")
                    
                    st.markdown(f"**Category:** :blue[{row['Category']}]")