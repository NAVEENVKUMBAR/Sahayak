import fitz  # type: ignore
import pytesseract  # type: ignore
from PIL import Image
import io
import os
from typing import BinaryIO

pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
os.environ["TESSDATA_PREFIX"] = r"C:\Program Files\Tesseract-OCR\tessdata"

# ---------------------------------------------------
# OCR + PDF Extraction
# ---------------------------------------------------
def extract_pdf_text(uploaded: BinaryIO) -> str:
    doc = fitz.open(stream=uploaded.read(), filetype="pdf")
    text = ""

    for page_num in range(len(doc)):
        page = doc[page_num]
        page_content = page.get_text()
        page_text = page_content.strip()
        
        if len(page_text) > 10:
            text += page_text + "\n"
        else:
            pix = page.get_pixmap()
            img = Image.open(io.BytesIO(pix.tobytes()))
            ocr_text = str(pytesseract.image_to_string(img))
            text += ocr_text.strip() + "\n"

    doc.close()
    return text


# ---------------------------------------------------
# Clean Gemini JSON
# ---------------------------------------------------
def clean_json(raw: str) -> str:
    try:
        start = raw.index('{')
        end = raw.rindex('}') + 1
        return raw[start:end]
    except:
        return "{}"


# ---------------------------------------------------
# GEMINI PROMPTS
# ---------------------------------------------------
GEMINI_PROMPT = """
You are an expert textbook analyzer.
Organize the content into a well-structured explanation format:
- Chapters with clear titles
- Subtopics explained in detail
- Q&A sections with questions and comprehensive answers
- Glossary of key terms with definitions
- Keywords highlighted and explained
- Summaries for each major section
- Learning Objectives clearly stated
- Character Descriptions (if applicable)
- Activities or exercises (if applicable)
- Tables and diagrams described in text
- Key paragraphs extracted and explained

Present the information in a clear, readable text format suitable for educational purposes.
"""

MCQ_PROMPT = """
Generate 20 MCQs chapter-wise.
Format:
Chapter Title:
1) Question?
a) opt1
b) opt2
c) opt3
d) opt4
Correct answer: a
"""

WORKSHEET_PROMPT = """
You are an expert educator creating comprehensive worksheets from textbook content.
Create a complete educational worksheet containing:

1. MULTIPLE CHOICE QUESTIONS (20 MCQs):
- Chapter-wise organization
- Each with 4 options and correct answer indicated

2. SHORT ANSWER QUESTIONS (15 questions):
- Based on key concepts from the text
- Require brief, focused responses (1-3 sentences)
- Include expected key points in sample answers

3. LONG ANSWER QUESTIONS (10 questions):
- Based on major themes and concepts
- Require detailed, comprehensive responses (1+ paragraphs)
- Include detailed sample answers with key points

Format the output clearly with these sections:
- MCQs Section
- Short Questions Section
- Long Questions Section

Provide only the worksheet content without additional formatting or markdown.
"""

FLASHCARD_PROMPT = """
You are an expert educational content creator specializing in flashcard design.
Create a set of flashcards from the provided textbook content based on the specified topic.

For the given topic, generate 10-15 flashcards with the following structure:
- Each flashcard should have a clear question/concept on the front and a detailed explanation on the back
- Focus on key terms, definitions, important facts, and essential concepts related to the topic
- Ensure each flashcard is concise but informative
- Include examples where appropriate to aid understanding

Format each flashcard as:
Front: [Question or Key Term]
Back: [Detailed explanation, definition, or answer]

Make sure the flashcards are educational and help with memorization and understanding of the topic.
"""
