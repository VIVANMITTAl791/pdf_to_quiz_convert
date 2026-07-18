# PDF to Quiz Converter (Groq Powered) 📘

This is a powerful EdTech tool that converts both text-based and scanned PDFs into interactive Quizzes with Smart Explanations. It also supports exporting quizzes to PDF and MS Word (.docx) formats.

## ⚙️ Setup & Installation

**Step 1: Install Python Dependencies**
Run the following command in your terminal:
`pip install -r requirements.txt`

**Step 2: Install Tesseract-OCR (Required for Scanned PDFs)**
This app uses Tesseract to read text from images. 
- Download Tesseract for Windows: [UB-Mannheim Tesseract Wiki](https://github.com/UB-Mannheim/tesseract/wiki)
- Install it on your system.
- Ensure the path in `app.py` matches your installation path (e.g., `C:\Program Files\Tesseract-OCR\tesseract.exe`).

**Step 3: Add API Key**
Create a `.streamlit/secrets.toml` file in the root directory and add your Groq API key:
`GROQ_API_KEY = "your_api_key_here"`

**Step 4: Run the App**
`streamlit run app.py`

# PDF to Quiz Converter

An AI-powered web application that converts PDF documents into interactive quizzes, making learning and revision easier.

## 🚀 Live Demo
https://pdftoquizconvert-qbloplqniugjghjfw2sjgx.streamlit.app/