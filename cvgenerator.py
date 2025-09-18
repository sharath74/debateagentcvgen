import os
import io
from typing import Optional
import streamlit as st
from dotenv import load_dotenv, find_dotenv
from openai import OpenAI
from docx import Document
from PyPDF2 import PdfReader

# ---------- Setup ----------
load_dotenv(find_dotenv())
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
client = OpenAI(api_key=OPENAI_API_KEY)

st.set_page_config(page_title="Cover Letter Generator", layout="centered")
st.title("✉️ Cover Letter Generator")
st.caption("Upload your resume + paste the job description. Get a tailored cover letter as a DOCX.")

# ---------- Styles ----------
st.markdown("""
<style>
/* full-page animated aurora */
.stApp{
  background:
    radial-gradient(1200px 600px at 10% 20%, rgba(123,92,255,0.22), transparent 60%),
    radial-gradient(1000px 500px at 80% 10%, rgba(74,179,255,0.18), transparent 60%),
    radial-gradient(900px 700px at 30% 90%, rgba(0,219,170,0.14), transparent 60%),
    linear-gradient(135deg, #0b1020 0%, #1b2340 45%, #11162a 100%) fixed !important;
  background-size: 120% 120%;
  animation: floatBG 24s ease-in-out infinite alternate;
}
@keyframes floatBG{
  0%{background-position: 0% 0%;}
  100%{background-position: 100% 100%;}
}

/* glass card */
.block-container{
  background: rgba(255,255,255,0.08);
  backdrop-filter: blur(10px);
  -webkit-backdrop-filter: blur(10px);
  border: 1px solid rgba(255,255,255,0.14);
  border-radius: 16px; padding: 2rem 2.2rem !important;
}

/* readable UI */
h1,h2,h3,p,label,span{color:#fff !important;}
.stTextInput input, .stTextArea textarea{
  background: rgba(255,255,255,0.10) !important; color:#fff !important;
  border:1px solid rgba(255,255,255,0.25) !important; border-radius:12px !important;
}
.stButton>button{
  background: linear-gradient(135deg,#7b5cff,#4ab3ff) !important; color:#fff !important;
  border:none !important; border-radius:12px !important;
}
</style>
""", unsafe_allow_html=True)

# ---------- Helpers ----------
def read_txt(file_bytes: bytes) -> str:
    return file_bytes.decode("utf-8", errors="ignore")

def read_pdf(file_bytes: bytes) -> str:
    with io.BytesIO(file_bytes) as f:
        reader = PdfReader(f)
        parts = []
        for page in reader.pages:
            txt = page.extract_text() or ""
            parts.append(txt)
    return "\n".join(parts)

def read_docx(file_bytes: bytes) -> str:
    with io.BytesIO(file_bytes) as f:
        doc = Document(f)
        parts = [p.text for p in doc.paragraphs]
    return "\n".join(parts)

def extract_text(upload) -> Optional[str]:
    if not upload:
        return None
    name = (upload.name or "").lower()
    content = upload.read()
    if name.endswith(".pdf"):
        return read_pdf(content)
    elif name.endswith(".docx"):
        return read_docx(content)
    elif name.endswith(".txt"):
        return read_txt(content)
    else:
        # fallback: try decode as text
        try:
            return read_txt(content)
        except Exception:
            return None

def sanitize(text: str) -> str:
    return (text or "").strip()

def to_docx(text: str) -> bytes:
    doc = Document()
    for line in text.splitlines():
        doc.add_paragraph(line)
    out = io.BytesIO()
    doc.save(out)
    out.seek(0)
    return out.read()

def make_cover_letter(base_resume: str, jd_text: str):
    sys = (
        "You write concise, professional cover letters tailored to a given job description. "
        "You must stay truthful to the candidate's actual experience from the resume. "
        "Be specific to the role's needs, mirror key requirements, and keep tone confident yet humble."
    )
    user = f"""
Base Resume:
<<<RESUME
{base_resume}
RESUME>>>

Job Description:
<<<JD
{jd_text}
JD>>>

Write a one-page cover letter (3–5 short paragraphs). Structure:
1) Brief intro and interest in the role.
2) 1–2 paragraphs aligning the candidate's proven achievements/skills to the JD.
3) Close with enthusiasm and availability.
Keep it ATS-friendly, no fancy formatting, no tables. Do not invent experience.
Return plain text only (no markdown).
"""
    resp = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role":"system","content":sys},{"role":"user","content":user}],
        temperature=0.3,
    )
    return resp.choices[0].message.content.strip()

# ---------- UI ----------
st.subheader("1) Upload your resume")
resume_file = st.file_uploader("Upload PDF / DOCX / TXT", type=["pdf","docx","txt"], key="resume")
st.write("or paste resume text:")
resume_text_manual = st.text_area("Resume text (optional, used if no file)", height=180)

st.subheader("2) Paste the job description")
jd_text_input = st.text_area(
    "Job description (text only)",
    height=220,
    placeholder="Paste the full JD here (Responsibilities, Requirements, Nice-to-haves, etc.)"
)

# One button only
gen_cl = st.button("Generate Cover Letter", use_container_width=True)

# ---------- Process ----------
if gen_cl:
    if not OPENAI_API_KEY:
        st.error("Missing OPENAI_API_KEY in .env")
        st.stop()

    # Extract resume text (file takes priority; else manual text)
    base_resume_text = sanitize(extract_text(resume_file)) if resume_file else ""
    if not base_resume_text and resume_text_manual.strip():
        base_resume_text = sanitize(resume_text_manual)

    # JD is text-only
    jd_text = sanitize(jd_text_input)

    # Validate
    if not base_resume_text:
        st.error("Please upload or paste your resume text.")
        st.stop()
    if not jd_text:
        st.error("Please paste the job description text.")
        st.stop()

    with st.spinner("Generating cover letter..."):
        letter = make_cover_letter(base_resume_text, jd_text)

    st.success("Cover letter ready!")
    st.text_area("Preview", value=letter, height=300)
    doc_bytes = to_docx(letter)
    st.download_button("⬇️ Download Cover Letter (.docx)", data=doc_bytes, file_name="cover_letter.docx")
