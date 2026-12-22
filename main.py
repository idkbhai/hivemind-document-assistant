from io import BytesIO

from fastapi import FastAPI, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pypdf import PdfReader

from chat import chat
from rag import add_document, answer

app = FastAPI(title="Document Assistant")

# Lets the React page (port 5173) call this server (port 8000)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Temporary storage: it empties on restart. PostgreSQL replaces it later.
documents = {}


@app.get("/")
def home():
    return {"message": "Document Assistant is running"}


@app.post("/upload")
async def upload(file: UploadFile):
    name = file.filename or ""
    data = await file.read()

    if name.lower().endswith(".pdf"):
        reader = PdfReader(BytesIO(data))
        pages = [page.extract_text() or "" for page in reader.pages]
    elif name.lower().endswith((".txt", ".md")):
        pages = [data.decode("utf-8", errors="ignore")]
    else:
        raise HTTPException(400, "Upload a PDF, TXT or MD file")

    text = "\n".join(pages)
    if not text.strip():
        raise HTTPException(400, "No text found (is it a scanned PDF?)")

    add_document(name, pages)
    documents[name] = text
    return {"filename": name, "characters": len(text), "preview": text[:300]}


@app.get("/documents")
def list_documents():
    return list(documents)


@app.post("/ask")
def ask(question: str):
    if not documents:
        raise HTTPException(400, "Upload a document first")
    return answer(question)


@app.post("/chat")
def chat_endpoint(question: str, session_id: str = "demo"):
    if not documents:
        raise HTTPException(400, "Upload a document first")
    return chat(question, session_id)
