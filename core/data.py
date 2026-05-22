# core/data.py
# ──────────────────────────────────────────────────────────────────────────────
"""
DataFrame helpers: JSON-to-row mapping, type coercion, Google Sheets export.
"""

import streamlit as st
import pandas as pd
import re
import gspread 
from core.config import TABLE_COLUMNS, CATEGORIES, DOCUMENT_TYPES, SERVICE_ACCOUNT_FILE, SPREADSHEET_ID


# ── Normalize helpers ────────────────────────────────────────────────────────

_DOC_TYPE_MAP = {
    "receipt":        "Receipt",
    "tax invoice":    "Tax Invoice",
    "taxinvoice":     "Tax Invoice",
    "invoice":        "Invoice",
    "bill":           "Bill",
    "utility bill":   "Bill",
    "electric bill":  "Bill",
    "water bill":     "Bill",
    "shipping note":  "Shipping Note",
    "delivery note":  "Shipping Note",
    "other":          "Other",
}

_CATEGORY_MAP = {c.lower(): c for c in CATEGORIES}


def _normalize_doc_type(raw: str | None, store_name: str = "", tax_id: str = "") -> str:
    """แปลงค่า document_type จาก Gemini และดักจับเคสพิเศษอย่างเซเว่น"""
    if not raw:
        return "Receipt"
        
    key = raw.strip().lower()
    detected_type = _DOC_TYPE_MAP.get(key, "Other")
    
    # 🚨 ดักจับเคสพิเศษ: ใบเสร็จเซเว่น หรือร้านค้าทั่วไปที่ไม่มี Tax ID 
    # ให้ปรับจาก Tax Invoice ลงมาเป็น Receipt ปกติ
    store_lower = store_name.lower()
    if "7-eleven" in store_lower or "เซเว่น" in store_lower or "7 eleven" in store_lower:
        return "Receipt"
        
    if detected_type == "Tax Invoice" and (not tax_id or tax_id == "-"):
        return "Receipt"
        
    return detected_type


def _normalize_category(raw: str | None) -> str:
    """แปลงค่า category ให้แม่นยำขึ้น ป้องกันการหลุดเป็น Other"""
    if not raw:
        return "Other"
        
    key = raw.strip().lower()
    
    # 1. Exact Match ตรง ๆ
    if key in _CATEGORY_MAP:
        return _CATEGORY_MAP[key]
        
    # 2. ค้นหาคำสำคัญ (Keywords Mapping)
    keywords = {
        "food": "Restaurant", 
        "beverage": "Restaurant", 
        "ข้าว": "Restaurant", 
        "อาหาร": "Restaurant", 
        "cafe": "Restaurant",
        
        "utility": "Utilities", "electric": "Utilities", "water": "Utilities", "ไฟ": "Utilities", "ประปา": "Utilities",
        "office": "Office Supplies", "stationery": "Office Supplies", "เครื่องเขียน": "Office Supplies",
        "travel": "Travel", "hotel": "Travel", "flight": "Travel", "โรงแรม": "Travel",
        "marketing": "Marketing", "ads": "Marketing", "โฆษณา": "Marketing"
    }
    
    for kw, category_name in keywords.items():
        if kw in key:
            return category_name
            
    # 3. ลอง Partial Match จาก Config
    for k, v in _CATEGORY_MAP.items():
        if k in key:
            return v
            
    return "Other"


# ── Transformation ───────────────────────────────────────────────────────────

def gemini_result_to_row(result: dict, filename: str) -> dict:
    """Map a Gemini extraction dict to a flat row matching TABLE_COLUMNS."""
    
    # 1. ดึงชื่อร้านค้า และทำความสะอาดข้อมูลเบื้องต้น
    store = result.get("store") or result.get("store_name") or ""
    store = store.strip()
    
    # 2. ตรวจสอบเคสพิเศษ (ถ้า AI ไม่ส่งชื่อร้านมา ให้เช็กจากชื่อไฟล์)
    if not store or store.lower() == "none" or store == "-":
        fn_lower = filename.lower()
        if "7-eleven" in fn_lower or "เซเว่น" in fn_lower or "7eleven" in fn_lower:
            store = "7-Eleven"
        else:
            store = filename  # ใช้ชื่อไฟล์หากไม่มีคำสำคัญของเซเว่น
            
    # 3. ตรวจสอบและทำความสะอาด Tax ID
    tax_id = result.get("tax_id / ref no.") or result.get("tax_id") or ""
    tax_id = tax_id.strip()
    if not tax_id or tax_id.lower() == "none":
        tax_id = "-"

    # 4. ตรวจสอบและทำความสะอาดวันที่
    raw_date = result.get("date") or "-"
    raw_date = raw_date.strip()
    if not raw_date or raw_date.lower() == "none":
        raw_date = "-"

    # 5. แปลงประเภทเอกสารและหมวดหมู่ให้เข้ากับมาตรฐานของระบบ
    doc_type = _normalize_doc_type(result.get("document_type"), store_name=store, tax_id=tax_id)
    category = _normalize_category(result.get("category"))

    return {
        "Date":           raw_date,
        "Store / Vendor": store,
        "Document Type":  doc_type,
        "Tax ID / Ref No.": tax_id,
        "Total (THB)":    float(result.get("total") or 0),
        "VAT (THB)":      float(result.get("vat") or 0),
        "Category":       category,
    }

def results_to_dataframe(rows: list[dict]) -> pd.DataFrame:
    """Convert a list of row dicts into a typed Pandas DataFrame."""
    if not rows:
        return pd.DataFrame(columns=TABLE_COLUMNS)
    df = pd.DataFrame(rows, columns=TABLE_COLUMNS)

    # จัดการแปลงวันที่ให้อยู่ในฟอร์แมตที่อ่านง่าย หากไม่มีข้อมูลให้ใส่ "-"
    def clean_date(val):
        if not val or val == "-" or str(val).lower() == "none":
            return "-"
        try:
            # รองรับทั้งปี พ.ศ. และ ค.ศ.
            parsed_dt = pd.to_datetime(val, errors="coerce")
            if pd.isna(parsed_dt):
                return "-"
            return str(parsed_dt.date()) # 🔥 บังคับแปลงเป็น string ของวันที่ (เช่น "2026-05-16") 
        except:
            return "-"

    df["Date"] = df["Date"].apply(clean_date)
    
    # 🔥 บังคับโครงสร้างข้อมูล (Data Type) ของคอลัมน์ Date ในตัว DataFrame ให้เป็น string ทั้งหมด
    df["Date"] = df["Date"].astype(str)

    # จัดการตัวเลขหลักส่วนของเงินและ VAT ให้สะอาดตา
    df["Total (THB)"] = pd.to_numeric(df["Total (THB)"], errors="coerce").fillna(0.0)
    df["VAT (THB)"]   = pd.to_numeric(df["VAT (THB)"],   errors="coerce").fillna(0.0)
    
    return df


def empty_dataframe() -> pd.DataFrame:
    """Return an empty DataFrame with the correct schema and dtypes."""
    df = pd.DataFrame(columns=TABLE_COLUMNS)
    df["Date"]        = pd.Series(dtype="object")
    df["Total (THB)"] = pd.Series(dtype="float64")
    df["VAT (THB)"]   = pd.Series(dtype="float64")
    return df


# ── Google Sheets export ─────────────────────────────────────────────────────
def save_to_google_sheets(df: pd.DataFrame, sheet_name: str, spreadsheet_id: str) -> bool:
    """
    บันทึกข้อมูลลง Google Sheets: 
    - เปิดไฟล์สิทธิ์การเข้าถึงผ่าน Service Account
    - ตรวจสอบคอลัมน์หัวตาราง หากยังไม่มีจะสร้างให้อัตโนมัติ (Auto-Header)
    - สั่งเปิด AutoFilter บนหน้า Google Sheets ทันทีในครั้งแรกที่สร้างหัวคอลัมน์
    - ทำการ Append ข้อมูลต่อท้ายอย่างปลอดภัย (ไม่ทับข้อมูลเก่า)
    """
    if df.empty:
        return False
        
    try:
        client = gspread.service_account(filename=SERVICE_ACCOUNT_FILE)
        spreadsheet = client.open_by_key(spreadsheet_id)
        
        try:
            worksheet = spreadsheet.worksheet(sheet_name)
        except gspread.exceptions.WorksheetNotFound:
            worksheet = spreadsheet.add_worksheet(title=sheet_name, rows="100", cols="20")
            
        first_row = worksheet.row_values(1)
        
        if not first_row or len(first_row) == 0:
            worksheet.append_row(TABLE_COLUMNS)
            
            try:
                worksheet.set_basic_filter(name="A1:G")
            except Exception as filter_err:
                pass
            
        df_ordered = df[TABLE_COLUMNS]
        
        values_to_append = df_ordered.astype(str).replace("nan", "").values.tolist()
        
        worksheet.append_rows(values_to_append)
        
        return True
        
    except Exception as e:
        st.error(f"เกิดข้อผิดพลาดในการเชื่อมต่อ Google Sheets: {e}")
        return False

def get_spreadsheet_title(spreadsheet_id: str) -> str | None:
    """ดึงชื่อของ Google Spreadsheet จาก ID"""
    if not spreadsheet_id:
        return None
    try:
        import gspread
        from google.oauth2.service_account import Credentials

        scopes = [
            "https://www.googleapis.com/auth/spreadsheets",
            "https://www.googleapis.com/auth/drive",
        ]
        creds = Credentials.from_service_account_file(SERVICE_ACCOUNT_FILE, scopes=scopes)
        client = gspread.authorize(creds)
        
        spreadsheet = client.open_by_key(spreadsheet_id)
        return spreadsheet.title
    except Exception:
        return None