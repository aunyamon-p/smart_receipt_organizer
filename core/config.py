"""
core/config.py
──────────────
Central configuration: column schema, categories, model name.
"""

# ── Data table schema ────────────────────────────────────────────────────────
TABLE_COLUMNS = [
    "Date",
    "Store / Vendor",
    "Document Type",
    "Tax ID / Ref No.",
    "Total (THB)",
    "VAT (THB)",
    "Category",
]

# ── Expense categories ───────────────────────────────────────────────────────
# ค่าเหล่านี้ต้องตรงกับที่ Gemini ส่งมา (case-insensitive map อยู่ใน data.py)
CATEGORIES = [
    "Groceries",
    "Restaurant",
    "Transportation",
    "Travel",
    "Medical",
    "Technology",
    "Shipping",
    "Office Supplies",
    "Marketing",
    "Services",
    "Utilities",
    "Other",
]

# ── Document types ────────────────────────────────────────────────────────────
# ค่าเหล่านี้ต้องตรงกับที่ Gemini ส่งมา (normalize map อยู่ใน data.py)
DOCUMENT_TYPES = ["Receipt", "Tax Invoice", "Invoice", "Bill", "Shipping Note", "Other"]

DEFAULT_SHEET_NAME = "Receipts & Invoices"

# ── Gemini model ─────────────────────────────────────────────────────────────
GEMINI_MODEL = "models/gemini-3.1-flash-lite-preview"

# ── Google Sheets ─────────────────────────────────────────────────────────────
SERVICE_ACCOUNT_FILE = "service_account.json"
SPREADSHEET_ID       = "1geaD1ZGf8Nueq_-VxtTjRslOefPsanjG0rsqUmXoZVA"