from contextlib import asynccontextmanager
from collections import Counter
from io import BytesIO
from pathlib import Path
from typing import Literal
from fastapi import FastAPI, Depends, HTTPException, UploadFile, File, Form, Query
from pydantic import BaseModel, Field, ConfigDict, field_validator
from sqlalchemy import select, func
from sqlalchemy.orm import Session, selectinload
from docx import Document as DocxDocument
from pypdf import PdfReader
from .database import engine, Base, get_db
from .models import Corpus, Document, Sentence, Token
from .nlp import segment, tokenize, normalize

MAX_BYTES = 5 * 1024 * 1024

@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    from .extensions import setup_fts
    setup_fts(engine)
    yield

app = FastAPI(title="UzCorpus Manager API", version="0.3.0", lifespan=lifespan)

class CorpusIn(BaseModel):
    name: str = Field(min_length=1, max_length=160)
    description: str = ""

    @field_validator('name')
    @classmethod
    def nonblank(cls, value):
        if not value.strip(): raise ValueError('Korpus nomini kiriting')
        return value.strip()

class CorpusOut(CorpusIn):
    model_config = ConfigDict(from_attributes=True)
    id: int

class DocumentIn(BaseModel):
    corpus_id: int
    title: str = Field(min_length=1, max_length=240)
    content: str = Field(min_length=1)
    author: str = ""
    year: int | None = Field(default=None, ge=0, le=2200)
    genre: str = ""

    @field_validator('title', 'content')
    @classmethod
    def nonblank(cls, value):
        if not value.strip(): raise ValueError('Bo‘sh matn qabul qilinmaydi')
        return value

class DocumentOut(DocumentIn):
    model_config = ConfigDict(from_attributes=True)
    id: int


def index_document(db: Session, doc: Document):
    for sentence_order, (text, position) in enumerate(segment(doc.content)):
        s = Sentence(document=doc, ordinal=sentence_order, text=text, start=position)
        db.add(s)
        for token_order, item in enumerate(tokenize(text)):
            db.add(Token(sentence=s, ordinal=token_order, **item))

def get_corpus(db: Session, corpus_id: int):
    corpus = db.get(Corpus, corpus_id)
    if not corpus:
        raise HTTPException(404, "Korpus topilmadi")
    return corpus

def get_document(db: Session, doc_id: int):
    doc = db.get(Document, doc_id)
    if not doc:
        raise HTTPException(404, "Hujjat topilmadi")
    return doc

@app.get("/api/health")
def health():
    return {"status": "ok"}

@app.post("/api/corpora", response_model=CorpusOut, status_code=201)
def create_corpus(payload: CorpusIn, db: Session = Depends(get_db)):
    if db.scalar(select(Corpus).where(Corpus.name == payload.name.strip())):
        raise HTTPException(409, "Bu nomli korpus mavjud")
    corpus = Corpus(name=payload.name.strip(), description=payload.description)
    db.add(corpus); db.commit(); db.refresh(corpus)
    return corpus

@app.get("/api/corpora", response_model=list[CorpusOut])
def list_corpora(db: Session = Depends(get_db)):
    return db.scalars(select(Corpus).order_by(Corpus.id)).all()

@app.delete("/api/corpora/{corpus_id}", status_code=204)
def delete_corpus(corpus_id: int, db: Session = Depends(get_db)):
    db.delete(get_corpus(db, corpus_id)); db.commit()

@app.post("/api/documents", response_model=DocumentOut, status_code=201)
def create_document(payload: DocumentIn, db: Session = Depends(get_db)):
    get_corpus(db, payload.corpus_id)
    doc = Document(**payload.model_dump())
    db.add(doc)
    index_document(db, doc)
    db.commit(); db.refresh(doc)
    return doc

@app.get("/api/documents", response_model=list[DocumentOut])
def list_documents(corpus_id: int | None = None, db: Session = Depends(get_db)):
    stmt = select(Document).order_by(Document.id)
    if corpus_id is not None:
        stmt = stmt.where(Document.corpus_id == corpus_id)
    return db.scalars(stmt).all()

@app.get("/api/documents/{doc_id}", response_model=DocumentOut)
def read_document(doc_id: int, db: Session = Depends(get_db)):
    return get_document(db, doc_id)

@app.delete("/api/documents/{doc_id}", status_code=204)
def delete_document(doc_id: int, db: Session = Depends(get_db)):
    db.delete(get_document(db, doc_id)); db.commit()

@app.post("/api/documents/upload", response_model=DocumentOut, status_code=201)
async def upload_document(corpus_id: int = Form(...), file: UploadFile = File(...), author: str = Form(""), year: int | None = Form(None), genre: str = Form(""), db: Session = Depends(get_db)):
    get_corpus(db, corpus_id)
    name = Path(file.filename or "").name
    suffix = Path(name).suffix.lower()
    if suffix not in {".txt", ".docx", ".pdf"}:
        raise HTTPException(415, "Faqat TXT, DOCX va PDF fayllar qabul qilinadi")
    data = await file.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise HTTPException(413, "Fayl hajmi 5 MB dan oshmasin")
    try:
        if suffix == ".txt":
            content = data.decode("utf-8-sig")
        elif suffix == ".docx":
            content = "\n".join(p.text for p in DocxDocument(BytesIO(data)).paragraphs)
        else:
            content = "\n".join(page.extract_text() or "" for page in PdfReader(BytesIO(data)).pages)
    except Exception:
        raise HTTPException(422, "Fayl matnini o‘qib bo‘lmadi")
    if not content.strip():
        raise HTTPException(422, "Matn mavjud emas; skanerlangan PDF uchun OCR talab qilinadi")
    try:
        payload = DocumentIn(corpus_id=corpus_id, title=name, content=content, author=author, year=year, genre=genre)
    except Exception:
        raise HTTPException(422, "Hujjat ma’lumotlari noto‘g‘ri")
    return create_document(payload, db)

def matched_tokens(tokens: list[Token], terms: list[str], mode: str):
    normalized = [t.normalized for t in tokens]
    found = set(normalized)
    if mode == "AND":
        valid = all(term in found for term in terms)
    elif mode == "OR":
        valid = any(term in found for term in terms)
    elif mode == "NOT":
        valid = terms[0] in found and not any(term in found for term in terms[1:]) if len(terms) > 1 else terms[0] not in found
    elif mode == "PHRASE":
        valid = any(normalized[i:i+len(terms)] == terms for i in range(len(normalized)-len(terms)+1))
    else:
        valid = terms[0] in found
    return valid

def find_results(db, query, mode, corpus_id, limit):
    terms = [t["normalized"] for t in tokenize(query)]
    if not terms:
        raise HTTPException(422, "Qidiruv so‘zini kiriting")
    stmt = select(Document).options(selectinload(Document.sentences).selectinload(Sentence.tokens)).order_by(Document.id)
    if corpus_id is not None:
        stmt = stmt.where(Document.corpus_id == corpus_id)
    docs = db.scalars(stmt).all()
    matches = []
    for doc in docs:
        sentences = sorted(doc.sentences, key=lambda s: s.ordinal)
        all_tokens = [t for s in sentences for t in sorted(s.tokens, key=lambda t: t.ordinal)]
        if mode in ("AND", "OR", "NOT"):
            valid = matched_tokens(all_tokens, terms, mode)
        else:
            valid = any(matched_tokens(sorted(s.tokens, key=lambda t:t.ordinal), terms, mode) for s in sentences)
        if not valid:
            continue
        relevant = []
        for s in sentences:
            st = sorted(s.tokens, key=lambda t:t.ordinal)
            if mode == "NOT" and len(terms) == 1:
                continue
            if mode == "PHRASE" and not matched_tokens(st, terms, mode):
                continue
            if mode != "PHRASE" and not any(t.normalized in terms for t in st):
                continue
            relevant.append({"sentence_id": s.id, "text": s.text, "position": s.start})
        matches.append({"document_id": doc.id, "title": doc.title, "sentences": relevant})
        if len(matches) >= limit:
            break
    return matches

@app.get("/api/search")
def search(q: str = Query(min_length=1), mode: Literal["WORD", "PHRASE", "AND", "OR", "NOT"] = "WORD", corpus_id: int | None = None, limit: int = Query(50, ge=1, le=200), db: Session = Depends(get_db)):
    result = find_results(db, q, mode, corpus_id, limit)
    return {"query": q, "mode": mode, "total_documents": len(result), "results": result}

@app.get("/api/concordance")
def concordance(q: str = Query(min_length=1), corpus_id: int | None = None, limit: int = Query(100, ge=1, le=500), db: Session = Depends(get_db)):
    terms = [t["normalized"] for t in tokenize(q)]
    if len(terms) != 1:
        raise HTTPException(422, "KWIC uchun bitta so‘z kiriting")
    stmt = select(Token, Sentence, Document).join(Sentence, Token.sentence_id == Sentence.id).join(Document, Sentence.document_id == Document.id).where(Token.normalized == terms[0]).order_by(Document.id, Sentence.ordinal, Token.ordinal).limit(limit)
    if corpus_id is not None:
        stmt = stmt.where(Document.corpus_id == corpus_id)
    rows = db.execute(stmt).all()
    return {"query": q, "total": len(rows), "results": [{"document_id": d.id, "title": d.title, "sentence_id": s.id, "position": s.start + t.start, "left": s.text[:t.start], "match": t.text, "right": s.text[t.end:]} for t, s, d in rows]}

@app.get("/api/statistics")
def statistics(corpus_id: int | None = None, db: Session = Depends(get_db)):
    stmt = select(Document)
    if corpus_id is not None:
        stmt = stmt.where(Document.corpus_id == corpus_id)
    docs = db.scalars(stmt).all()
    ids = [d.id for d in docs]
    if not ids:
        return {"documents": 0, "tokens": 0, "unique_words": 0, "top_words": []}
    rows = db.execute(select(Token.normalized, func.count(Token.id)).join(Sentence).where(Sentence.document_id.in_(ids)).group_by(Token.normalized).order_by(func.count(Token.id).desc(), Token.normalized)).all()
    return {"documents": len(docs), "tokens": sum(n for _, n in rows), "unique_words": len(rows), "top_words": [{"word": w, "count": n} for w,n in rows[:20]]}

from .extensions import router
app.include_router(router)
