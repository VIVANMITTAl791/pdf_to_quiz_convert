# Install dependencies before running (VS Code terminal):
# python -m pip install streamlit PyPDF2 reportlab groq PyMuPDF pillow pytesseract python-docx

import streamlit as st
import PyPDF2
from groq import Groq
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.pagesizes import letter
from docx import Document
import io
import json

# Try importing OCR libraries gracefully
try:
    import pytesseract
    import fitz  # PyMuPDF
    from PIL import Image
    
    # 🔥 Tesseract Path Setup
    pytesseract.pytesseract.tesseract_cmd = r'C:\Users\vivan\AppData\Local\Temp\MicrosoftEdgeDownloads\7c67f062-31b4-4344-a8d8-8389ed7b9a41\5.5.2 source code.zip\tesseract-5.5.2\tesseract.exe' 
    
    OCR_AVAILABLE = True
except ImportError:
    OCR_AVAILABLE = False

# Streamlit UI setup
st.set_page_config(page_title="PDF to Quiz Converter", page_icon="📘", layout="wide")

# --- SESSION STATE SETUP ---
if 'quiz_data' not in st.session_state:
    st.session_state.quiz_data = None
if 'current_page' not in st.session_state:
    st.session_state.current_page = 'home'
if 'quiz_pdf_bytes' not in st.session_state:
    st.session_state.quiz_pdf_bytes = None
if 'answers_pdf_bytes' not in st.session_state:
    st.session_state.answers_pdf_bytes = None
if 'quiz_word_bytes' not in st.session_state:
    st.session_state.quiz_word_bytes = None
if 'answers_word_bytes' not in st.session_state:
    st.session_state.answers_word_bytes = None
if 'extracted_text' not in st.session_state:
    st.session_state.extracted_text = ""

# 🔐 API Key Setup
try:
    API_KEY = st.secrets["GROQ_API_KEY"]
    client = Groq(api_key=API_KEY)
except KeyError:
    st.error("🚨 API Key missing! Please add GROQ_API_KEY in .streamlit/secrets.toml file.")
    st.stop()

# 🌈 Sleek Dark Gradient Background
page_bg = """
<style>
[data-testid="stAppViewContainer"] {
    background: linear-gradient(135deg, #0f2027, #203a43, #2c5364); 
    color: #ffffff !important;
}
h1, h2, h3 {
    color: #ffffff !important;
    text-shadow: 2px 2px 4px #000000;
}
p, label, .stMarkdown {
    color: #ffffff !important;
}
div[data-testid="stForm"] {
    background-color: rgba(0, 0, 0, 0.2);
    border-radius: 10px;
    padding: 20px;
}
</style>
"""
st.markdown(page_bg, unsafe_allow_html=True)

# Function: Extract text from PDF
def extract_text(pdf_file, force_ocr):
    text = ""
    reader = PyPDF2.PdfReader(pdf_file)
    num_pages = len(reader.pages)
    
    if not force_ocr:
        for i in range(num_pages):
            extracted = reader.pages[i].extract_text()
            if extracted:
                text += extracted
            
    if force_ocr or not text.strip():
        if OCR_AVAILABLE:
            st.info("📸 Scanning PDF Images (OCR Mode)... Please wait ⏳")
            try:
                pdf_file.seek(0) 
                pdf_bytes = pdf_file.read()
                doc = fitz.open(stream=pdf_bytes, filetype="pdf")
                for page_num in range(num_pages):
                    page = doc.load_page(page_num)
                    pix = page.get_pixmap()
                    img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
                    text += pytesseract.image_to_string(img)
            except Exception as e:
                st.error(f"🚨 OCR Failed! Is Tesseract-OCR software installed? Error: {e}")
                st.stop()
        else:
            st.error("🚨 OCR libraries missing! Need to install PyMuPDF and pytesseract.")
            st.stop()
            
    return text

# Function: Generate quiz using Groq API (NOW WITH EXPLANATIONS)
def generate_quiz(text, num_questions, difficulty):
    prompt = f"""
    You are an expert educator. Your ONLY task is to generate {num_questions} multiple-choice questions STRICTLY based on the provided text below.
    DO NOT use your outside knowledge. 
    Difficulty level: {difficulty}.
    
    Provided Text:
    '''
    {text}
    '''
    
    You MUST return the output ONLY as a valid JSON array. Do not add any extra text outside the array.
    Format exactly like this:
    [
        {{
            "question": "Question text here?",
            "options": ["A) Option 1", "B) Option 2", "C) Option 3", "D) Option 4"],
            "answer": "A) Option 1",
            "explanation": "A brief 1-2 sentence explanation of why this is the correct answer based on the text."
        }}
    ]
    """
    
    chat_completion = client.chat.completions.create(
        messages=[{"role": "user", "content": prompt}],
        model="llama-3.1-8b-instant", 
        temperature=0.1 
    )
    
    raw_response = chat_completion.choices[0].message.content
    clean_json = raw_response.replace("```json", "").replace("```", "").strip()
    return json.loads(clean_json)

# Function: Generate PDF inside Memory (Now includes explanations for answer key)
def create_pdf_bytes(quiz_data, is_answer_key=False):
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter)
    styles = getSampleStyleSheet()
    story = []

    title_text = "Quiz Answers & Explanations" if is_answer_key else "Generated Quiz"
    story.append(Paragraph(f"<b>{title_text}</b>", styles['Title']))
    story.append(Spacer(1, 12))

    for i, q in enumerate(quiz_data):
        story.append(Paragraph(f"<b>Q{i+1}: {q['question']}</b>", styles['Normal']))
        if is_answer_key:
            story.append(Paragraph(f"<b>Answer:</b> {q['answer']}", styles['Normal']))
            story.append(Paragraph(f"<i>Explanation:</i> {q.get('explanation', 'No explanation provided.')}", styles['Normal']))
        else:
            for opt in q['options']:
                story.append(Paragraph(opt, styles['Normal']))
        story.append(Spacer(1, 12))

    doc.build(story)
    return buffer.getvalue()

# Function: Generate Word (.docx) inside Memory
def create_word_bytes(quiz_data, is_answer_key=False):
    doc = Document()
    title_text = "Quiz Answers & Explanations" if is_answer_key else "Generated Quiz"
    doc.add_heading(title_text, level=1)

    for i, q in enumerate(quiz_data):
        doc.add_paragraph(f"Q{i+1}: {q['question']}", style='Heading 2')
        if is_answer_key:
            p1 = doc.add_paragraph()
            p1.add_run("Answer: ").bold = True
            p1.add_run(q['answer'])
            
            p2 = doc.add_paragraph()
            p2.add_run("Explanation: ").italic = True
            p2.add_run(q.get('explanation', 'No explanation provided.'))
        else:
            for opt in q['options']:
                doc.add_paragraph(opt)
        doc.add_paragraph() # Add empty line between questions
        
    buffer = io.BytesIO()
    doc.save(buffer)
    return buffer.getvalue()


st.title("📘 Premium EdTech PDF → Quiz Converter")

# ==========================================
# PAGE 1: HOME
# ==========================================
if st.session_state.current_page == 'home':
    with st.sidebar:
        st.header("✨ Premium Features")
        st.write("✔️ Text & Scanned PDF Support")
        st.write("✔️ Unlimited Questions")
        st.write("✔️ Smart Explanations 💡")
        st.write("✔️ Export to PDF & Word (.docx) 📄")
        st.divider()
        force_ocr = st.checkbox("Force OCR (Tick if scanned PDF fails)", value=False)

    col1, col2 = st.columns(2)
    with col1:
        pdf_file = st.file_uploader("Upload PDF file", type=["pdf"])
    with col2:
        num_questions = st.number_input("Enter number of questions:", min_value=1, value=10, step=1)
        difficulty = st.selectbox("Select Difficulty Level:", ["Easy", "Medium", "Hard"])

    if st.button("🚀 Generate Quiz", use_container_width=True):
        if pdf_file:
            with st.spinner(f"Reading PDF & crafting {difficulty} questions with explanations..."):
                try:
                    text = extract_text(pdf_file, force_ocr)
                    
                    if not text.strip():
                        st.error("Could not extract any text. The document might be blank or Tesseract failed.")
                        st.stop()

                    st.session_state.extracted_text = text 
                    st.session_state.quiz_data = generate_quiz(text, num_questions, difficulty)
                    
                    # Store PDFs in memory
                    st.session_state.quiz_pdf_bytes = create_pdf_bytes(st.session_state.quiz_data, is_answer_key=False)
                    st.session_state.answers_pdf_bytes = create_pdf_bytes(st.session_state.quiz_data, is_answer_key=True)
                    
                    # Store Word Docs in memory
                    st.session_state.quiz_word_bytes = create_word_bytes(st.session_state.quiz_data, is_answer_key=False)
                    st.session_state.answers_word_bytes = create_word_bytes(st.session_state.quiz_data, is_answer_key=True)

                    st.session_state.current_page = 'quiz'
                    st.rerun() 
                    
                except json.JSONDecodeError:
                    st.error("⚠️ AI failed to format the questions properly. Please try clicking Generate again.")
                except Exception as e:
                    st.error(f"Error: {e}")
        else:
            st.error("Please upload a PDF file first.")

# ==========================================
# PAGE 2: QUIZ PLAY MODE
# ==========================================
elif st.session_state.current_page == 'quiz':
    
    st.success("✅ Quiz is Ready! Play below or Download.")
    
    with st.expander("🧐 Check Extracted Text"):
        st.write(st.session_state.extracted_text)
    
    with st.form("quiz_form"):
        st.markdown("### 📝 Interactive Quiz")
        
        user_answers = {}
        for i, q in enumerate(st.session_state.quiz_data):
            st.markdown(f"**Q{i+1}: {q['question']}**")
            user_answers[i] = st.radio("Select an option:", q['options'], key=f"q_{i}", index=None)
            st.divider()
            
        submitted = st.form_submit_button("Submit Quiz & Check Score")
        
    if submitted:
        score = 0
        st.markdown("### 📊 Your Results & Explanations")
        for i, q in enumerate(st.session_state.quiz_data):
            correct_ans = q['answer'].strip()
            user_ans = user_answers[i].strip() if user_answers[i] else "No Answer"
            
            if user_ans == correct_ans:
                score += 1
                st.success(f"**Q{i+1}: Correct!** You chose: {user_ans}")
            else:
                st.error(f"**Q{i+1}: Incorrect.** You chose: {user_ans}")
                st.info(f"💡 Correct Answer: {correct_ans}")
            
            # 🔥 FEATURE ADDED: Display Explanation
            st.write(f"📖 **Explanation:** {q.get('explanation', 'No explanation provided.')}")
            st.markdown("---")
                
        st.markdown(f"## 🏆 Final Score: {score} / {len(st.session_state.quiz_data)}")

    # Downloads Section
    st.markdown("### 📥 Download Options")
    
    # Row 1: PDF Downloads
    pdf_col1, pdf_col2 = st.columns(2)
    with pdf_col1:
        st.download_button("📥 Download Quiz (PDF)", data=st.session_state.quiz_pdf_bytes, file_name="Quiz.pdf", use_container_width=True)
    with pdf_col2:
        st.download_button("📥 Download Answer Key (PDF)", data=st.session_state.answers_pdf_bytes, file_name="Answers.pdf", use_container_width=True)
        
    # Row 2: Word (.docx) Downloads
    word_col1, word_col2 = st.columns(2)
    with word_col1:
        st.download_button("📝 Download Quiz (Word)", data=st.session_state.quiz_word_bytes, file_name="Quiz.docx", use_container_width=True)
    with word_col2:
        st.download_button("📝 Download Answer Key (Word)", data=st.session_state.answers_word_bytes, file_name="Answers.docx", use_container_width=True)

    st.markdown("---")
    if st.button("⬅️ Back to Home / Generate New", use_container_width=True):
        st.session_state.current_page = 'home'
        st.session_state.quiz_data = None
        st.session_state.extracted_text = ""
        st.rerun()