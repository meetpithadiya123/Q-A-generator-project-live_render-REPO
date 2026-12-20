from fastapi import FastAPI, UploadFile, File, Request
from fastapi.responses import JSONResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
import os, threading, logging

from pypdf import PdfReader
from langchain_core.prompts import PromptTemplate
from langchain_groq import ChatGroq

logging.getLogger("uvicorn.access").disabled = True

# ---------------------------
# Helpers
# ---------------------------
def chunk_text(text, chunk_size=3000, max_chunks=5):
    chunks = []
    for i in range(0, len(text), chunk_size):
        chunks.append(text[i:i + chunk_size])
        if len(chunks) >= max_chunks:
            break
    return chunks

# ---------------------------
# App
# ---------------------------
app = FastAPI()

app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

UPLOAD_DIR = "uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

progress = {"percent": 0, "msg": "Idle"}
result_data = {}

def set_progress(p, msg):
    progress["percent"] = p
    progress["msg"] = msg
    print(f"[PROGRESS] {p}% - {msg}")

# ---------------------------
# LLM (GROQ)
# ---------------------------
llm = ChatGroq(
    api_key=os.getenv("GROQ_API_KEY"),
    model="openai/gpt-oss-20b",
    temperature=0.1
)

# ---------- Question Generator Prompt ----------
question_prompt = PromptTemplate.from_template("""
From the following PDF content, generate exactly 5 important university exam questions.
Only list questions. Do NOT include answers.

Content:
{context}
""")

# ---------- Answer Generator Prompt ----------
answer_prompt = PromptTemplate.from_template("""
You are an exam-answer generator.

RULES:
1. Use ONLY PDF context
2. Answer one question then its answer
3. Short exam answers (4–6 lines)
4. No extra explanation
5. Follow format EXACTLY

FORMAT:

Q1. <question>
Ans: <answer>

Q2. <question>
Ans: <answer>

PDF Context:
{context}

Questions:
{questions}
""")

# ---------------------------
# Background Worker
# ---------------------------
def process_pdf(path):
    try:
        set_progress(10, "Reading PDF...")
        reader = PdfReader(path)
        full_text = "\n".join(
            [p.extract_text() for p in reader.pages if p.extract_text()]
        )

        chunks = chunk_text(full_text)
        text = "\n".join(chunks)

        print("[SERVER] Page loaded")
        print(f"[PDF] Total pages: {len(reader.pages)}")
        print(f"[CHUNKS] Created: {len(chunks)}")
        print(f"[CHUNKS] Text length: {len(text)} characters")

        # ---------------------------
        # Generate questions (AI)
        # ---------------------------
        set_progress(30, "Generating questions...")
        q_result = llm.invoke(
            question_prompt.format(context=text[:6000])
        )

        questions = [
            q.strip() for q in q_result.content.split("\n") if q.strip()
        ][:5]

        questions_text = "\n".join(questions)

        # ---------------------------
        # Generate answers
        # ---------------------------
        set_progress(60, "AI thinking...")
        a_result = llm.invoke(
            answer_prompt.format(
                context=text[:12000],
                questions=questions_text
            )
        )

        answer_text = a_result.content

        set_progress(90, "Formatting answer...")
        answers = [a.strip() for a in answer_text.split("\n\n") if a.strip()]

        result_data["answers"] = answers
        set_progress(100, "Done")

    except Exception as e:
        result_data["answers"] = [str(e)]
        set_progress(100, "Error")

# ---------------------------
# Routes
# ---------------------------
@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={"request": request}
    )

@app.get("/progress")
def get_progress():
    return JSONResponse(progress)

@app.get("/result")
def get_result():
    return JSONResponse(result_data)

@app.post("/upload")
async def upload_pdf(file: UploadFile = File(...)):
    progress["percent"] = 0
    progress["msg"] = "Starting..."

    result_data.clear()   # 🔥 IMPORTANT FIX

    path = os.path.join(UPLOAD_DIR, file.filename)
    with open(path, "wb") as f:
        f.write(await file.read())

    threading.Thread(target=process_pdf, args=(path,)).start()
    return JSONResponse({"status": "processing"})
