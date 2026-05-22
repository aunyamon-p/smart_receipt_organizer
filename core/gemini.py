import google.generativeai as genai
import streamlit as st
import json
import re
from core.config import GEMINI_MODEL
from PIL import Image
import io

# ── Image Normalization Helpers ──────────────────────────────────────────────

def _normalize_image(file_bytes: bytes, mime: str) -> tuple[bytes, str]:
    """
    แปลง image mode ที่ JPEG ไม่รองรับให้เป็น RGB ก่อนส่งให้ Gemini
    (รองรับไฟล์ PDF, ไฟล์ PNG โปร่งแสง RGBA, และโหมดสีแปลกๆ)
    """
    if mime == "application/pdf":
        return file_bytes, mime

    try:
        img = Image.open(io.BytesIO(file_bytes))

        # จัดการลดขนาดภาพเพื่อประหยัด Token และลดความเสี่ยง Error 429 ไปในตัว
        img.thumbnail((1024, 1024))

        if img.mode not in ("RGB", "L"):
            # RGBA / PA → แปะบนพื้นหลังสีขาวเพื่อไม่ให้ภาพเพี้ยน
            if img.mode in ("RGBA", "PA"):
                background = Image.new("RGB", img.size, (255, 255, 255))
                mask = img.split()[-1]  # ดึง alpha channel
                background.paste(img.convert("RGB"), mask=mask)
                img = background
            else:
                img = img.convert("RGB")  # P, LA, CMYK → RGB

        buf = io.BytesIO()
        img.save(buf, format="JPEG", quality=80)
        return buf.getvalue(), "image/jpeg"
        
    except Exception as e:
        st.warning(f"ไม่สามารถทำการแปลงโหมดรูปภาพได้ (จะส่งไฟล์ดิบแทน): {e}")
        return file_bytes, mime


# ── Main Extraction Function ──────────────────────────────────────────────────

def process_image_with_gemini(image_file, api_key):
    """
    ฟังก์ชันส่งรูปไปให้ Gemini วิเคราะห์ 
    (เวอร์ชันผนวกระบบผ่อนแรงภาพ _normalize_image และ System Instruction จาก AI Studio)
    """
    # 1. ตั้งค่า API Key
    try:
        target_api_key = api_key if api_key else st.secrets.get("GEMINI_API_KEY")
        if not target_api_key:
            st.error("ไม่พบ API Key")
            return None
        genai.configure(api_key=target_api_key)
    except Exception as e:
        st.error(f"การตั้งค่า API ล้มเหลว: {e}")
        return None

    # 2. เตรียมโมเดล และติดตั้ง System Instruction กับ Config จาก AI Studio
    try:
        generation_config = genai.GenerationConfig(
            temperature=0.1,              # ปรับให้อ่านข้อมูลตามจริง ไม่มโนค่านอกเหนือเอกสาร
            response_mime_type="application/json"  # บังคับตอบเป็น JSON หลีกเลี่ยง text บรรยาย
        )
        
        # กฎเหล็กที่สอนมาจาก AI Studio เพื่อใช้ล็อกเป้าพฤติกรรมโมเดล
        system_instruction = (
            "คุณคือผู้เชี่ยวชาญด้านบัญชีไทย หน้าที่ของคุณคือดึงข้อมูลจากรูปภาพเอกสารการเงินเป็น JSON เท่านั้น\n"
            "กฎเหล็ก:\n"
            "หากเป็น 'ใบแจ้งหนี้' (Invoice) ให้ระบุ document_type เป็น 'Invoice' และตรวจสอบวันกำหนดชำระ\n"
            "หากเป็น 'บิลเงินสด/เขียนมือ' ให้พยายามอ่านชื่อร้านจาก 'ตราประทับ'\n"
            "เลขประจำตัวผู้เสียภาษีต้องมี 13 หลักเสมอ\n"
            "หากเป็นบิลค่าน้ำ/ค่าไฟ ให้ใส่หมายเลขผู้ใช้ไฟฟ้า/ผู้ใช้น้ำ\n"
            "หากเป็นใบส่งพัสดุ ให้ใส่เลข Tracking Number\n"
            "ตอบกลับเฉพาะ JSON ห้ามมีคำบรรยาย\n"
            "สำหรับช่อง store ให้ดึงข้อมูลชื่อร้านค้าหรือชื่อผู้ให้บริการอย่างเป็นทางการ (เช่น 7-Eleven, การไฟฟ้าส่วนภูมิภาค, Starbucks) ห้ามปล่อยว่างหากมีโลโก้หรือชื่อร้านปรากฏอยู่บนใบเสร็จอย่างชัดเจน\n"
            "หากใบเสร็จมาจากร้านสะดวกซื้อ เช่น เซเว่น ให้ระบุชื่อในช่อง store ว่า 7-Eleven เสมอ"
        )

        model = genai.GenerativeModel(
            model_name=GEMINI_MODEL,
            generation_config=generation_config,
            system_instruction=system_instruction
        )
    except Exception as e:
        st.error(f"เตรียมโมเดลล้มเหลว: {e}")
        return None

    # 3. เตรียม Prompt โครงสร้างข้อมูลที่ต้องการจับคู่ลงตารางหน้าเว็บ
    prompt = """
    ดึงข้อมูลจากรูปภาพเอกสารการเงินตามโครงสร้าง JSON นี้เท่านั้น:
    {
      "date": "วว/ดด/ปปปป",
      "store": "ชื่อร้าน",
      "document_type": "Receipt หรือ Tax Invoice หรือ Shipping Note",
      "tax_id": "เลขประจำตัวผู้เสียภาษี",
      "total": 0.0,
      "vat": 0.0,
      "category": "ประเภทค่าใช้จ่าย"
    }
    หากไม่พบข้อมูลส่วนใดให้ใส่ค่าเป็น null
    """
    
    # 4. เรียกใช้ฟังก์ชัน Normalize รูปภาพและแปลงเป็นไอเท็มปลอดภัยก่อนส่ง
    try:
        image_file.seek(0)  # รีเซ็ตตำแหน่งการอ่านไฟล์ให้เริ่มต้นใหม่
        file_bytes = image_file.read()
        mime = image_file.type

        # แปลงโหมดสีและบีบอัดผ่านฟังก์ชันใหม่
        safe_bytes, safe_mime = _normalize_image(file_bytes, mime)

        image_data = {
            "mime_type": safe_mime,
            "data": safe_bytes
        }

        # 5. ส่งให้ AI ประมวลผล
        response = model.generate_content([prompt, image_data])
        
        # 6. รับคำตอบและทำความสะอาดโครงสร้าง JSON ก่อนส่งคืนกลับไปทำ DataFrame
        text_response = response.text
        clean_json = re.search(r'\{.*\}', text_response, re.DOTALL)
        
        if clean_json:
            return json.loads(clean_json.group())
        return None
            
    except Exception as e:
        if "429" in str(e):
            st.warning("Quota (429) เต็มชั่วคราว! ระบบกำลังรอคิว โปรดลองใหม่ในอีก 30-60 วินาที")
        else:
            st.error(f"เกิดข้อผิดพลาดในการประมวลผลสำหรับไฟล์ {image_file.name}: {e}")
        return None