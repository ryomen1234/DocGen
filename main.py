from fastapi import FastAPI, Form
from fastapi.responses import HTMLResponse, FileResponse

from google import genai
from dotenv import load_dotenv
import os
import uuid

from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Frame, PageTemplate
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.pagesizes import letter

# =========================
# CONFIG
# =========================
load_dotenv()

client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

app = FastAPI()

# =========================
# AI GENERATION
# =========================
def generate_content(prompt):
    response = client.models.generate_content(
        model="gemini-1.5-flash",
        contents=f"""
Write an IEEE format research paper.

Topic: {prompt}

Sections:
Title
Abstract
Introduction
Methodology
Results
Conclusion
References

Use numbered citations like [1], [2].
Keep academic tone.
"""
    )

    # safe extraction
    try:
        return response.text
    except:
        return response.candidates[0].content.parts[0].text


# =========================
# PDF GENERATION
# =========================
def create_pdf(content):
    filename = f"{uuid.uuid4()}.pdf"

    doc = SimpleDocTemplate(filename, pagesize=letter)
    styles = getSampleStyleSheet()

    normal = ParagraphStyle('normal', parent=styles['Normal'], fontSize=10, leading=12)
    heading = ParagraphStyle('heading', parent=styles['Heading2'], fontSize=12)

    elements = []

    for line in content.split("\n"):
        line = line.strip()

        if not line:
            elements.append(Spacer(1, 10))
        elif line.lower() in [
            "abstract", "introduction", "methodology",
            "results", "conclusion", "references"
        ]:
            elements.append(Paragraph(f"<b>{line}</b>", heading))
        else:
            elements.append(Paragraph(line, normal))

    # IEEE 2-column layout
    frame1 = Frame(doc.leftMargin, doc.bottomMargin,
                   doc.width/2 - 6, doc.height, id='col1')

    frame2 = Frame(doc.leftMargin + doc.width/2 + 6,
                   doc.bottomMargin,
                   doc.width/2 - 6, doc.height, id='col2')

    template = PageTemplate(frames=[frame1, frame2])
    doc.addPageTemplates([template])

    doc.build(elements)

    return filename


# =========================
# ROUTES
# =========================
@app.get("/", response_class=HTMLResponse)
def home():
    return """
    <!DOCTYPE html>
    <html>
    <head>
        <title>IEEE Generator</title>
        <style>
            body {
                font-family: Arial;
                background: #f4f4f4;
                display: flex;
                justify-content: center;
                margin-top: 50px;
            }
            .box {
                background: white;
                padding: 20px;
                border-radius: 10px;
                width: 400px;
                box-shadow: 0 0 10px rgba(0,0,0,0.1);
            }
            textarea {
                width: 100%;
                height: 120px;
                margin-bottom: 15px;
            }
            button {
                width: 100%;
                padding: 10px;
                background: #007bff;
                color: white;
                border: none;
                cursor: pointer;
            }
        </style>
    </head>
    <body>

    <div class="box">
        <h2>IEEE Document Generator</h2>

        <form action="/generate" method="post">
            <textarea name="prompt" placeholder="Enter topic..."></textarea>
            <button type="submit">Generate PDF</button>
        </form>
    </div>

    </body>
    </html>
    """


@app.post("/generate")
def generate(prompt: str = Form(...)):
    content = generate_content(prompt)
    pdf_file = create_pdf(content)

    return FileResponse(pdf_file, filename="ieee_document.pdf", media_type="application/pdf")