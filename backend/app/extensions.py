"""Additive API: existing 0.2 endpoints and database tables remain compatible."""
import math
from collections import Counter
from typing import Literal
from fastapi import APIRouter, Depends, Query, HTTPException
from pydantic import field_validator
from sqlalchemy import select, text, func
from sqlalchemy.orm import Session, selectinload
from .database import get_db
from .models import Corpus, Document, Sentence, Token
from .nlp import tokenize, normalize
from .main import CorpusIn, CorpusOut, DocumentIn, DocumentOut, get_corpus, get_document, index_document
router = APIRouter()

# External-content FTS5 index: SQLite triggers keep inserts, edits and cascade deletes in sync.
def setup_fts(engine):
    with engine.begin() as c:
        c.exec_driver_sql("CREATE VIRTUAL TABLE IF NOT EXISTS sentence_fts USING fts5(text, content='sentences', content_rowid='id', tokenize='unicode61')")
        for op, body in [
            ('ai', "AFTER INSERT ON sentences BEGIN INSERT INTO sentence_fts(rowid,text) VALUES(new.id,new.text); END"),
            ('ad', "AFTER DELETE ON sentences BEGIN INSERT INTO sentence_fts(sentence_fts,rowid,text) VALUES('delete',old.id,old.text); END"),
            ('au', "AFTER UPDATE ON sentences BEGIN INSERT INTO sentence_fts(sentence_fts,rowid,text) VALUES('delete',old.id,old.text); INSERT INTO sentence_fts(rowid,text) VALUES(new.id,new.text); END")]:
            c.exec_driver_sql(f"CREATE TRIGGER IF NOT EXISTS sentences_{op} {body}")
        c.exec_driver_sql("INSERT INTO sentence_fts(sentence_fts) VALUES('rebuild')")

@router.put('/api/corpora/{corpus_id}', response_model=CorpusOut)
def rename(corpus_id: int, payload: CorpusIn, db: Session=Depends(get_db)):
    name=payload.name.strip()
    if not name: raise HTTPException(422,'Korpus nomini kiriting')
    duplicate=db.scalar(select(Corpus).where(Corpus.name==name, Corpus.id!=corpus_id))
    if duplicate: raise HTTPException(409,'Bu nomli korpus mavjud')
    c=get_corpus(db,corpus_id); c.name=name; c.description=payload.description
    db.commit(); return c

@router.put('/api/documents/{doc_id}', response_model=DocumentOut)
def edit(doc_id:int, payload:DocumentIn, db:Session=Depends(get_db)):
    d=get_document(db,doc_id); get_corpus(db,payload.corpus_id)
    for sentence in list(d.sentences): db.delete(sentence)
    db.flush(); d.sentences.clear()
    for k,v in payload.model_dump().items(): setattr(d,k,v)
    index_document(db,d); db.commit(); return d

@router.get('/api/capabilities')
def capabilities():
    return {'lemma':False,'grammar':False,'transliteration':False,'fts5':True,'max_upload_mb':5}

@router.get('/api/analysis')
def analysis(q:str=Query('',max_length=500), kind:Literal['KWIC','Kontekst','Kollokatsiya','Chastota','N-gram']='KWIC',
    mode:Literal['WORD','PHRASE','AND','OR','NOT']='WORD', corpus_id:int|None=None,
    author:str='', year:int|None=None, genre:str='', topic:str='', script:Literal['all','latin','cyrillic']='all',
    case_sensitive:bool=False, window:int=Query(5,ge=1,le=30), n:int=Query(2,ge=1,le=5),
    context:int=Query(0,ge=0,le=3), page:int=Query(1,ge=1), page_size:int=Query(20,ge=1,le=100),
    sort:Literal['position','left','right','title']='position', db:Session=Depends(get_db)):
    terms=[t['text'] if case_sensitive else t['normalized'] for t in tokenize(q)]
    if not terms and kind not in ('N-gram','Chastota'): raise HTTPException(422,'Qidiruv so‘zini kiriting')
    if mode=='WORD' and len(terms)>1: raise HTTPException(422,'Bir nechta so‘z uchun ibora yoki mantiqiy amalni tanlang')
    stmt=select(Document).options(selectinload(Document.sentences).selectinload(Sentence.tokens)).order_by(Document.id)
    if corpus_id is not None: stmt=stmt.where(Document.corpus_id==corpus_id)
    if author: stmt=stmt.where(Document.author.contains(author,autoescape=True))
    if year is not None: stmt=stmt.where(Document.year==year)
    if genre: stmt=stmt.where(Document.genre==genre)
    # Genre serves as topic metadata in the original schema; do not invent morphological fields.
    if topic: stmt=stmt.where(Document.content.contains(topic,autoescape=True))
    scope_ids=stmt.with_only_columns(Document.id).options()
    total_tokens=db.scalar(select(func.count(Token.id)).join(Sentence).where(Sentence.document_id.in_(scope_ids))) or 0
    global_freq=dict(db.execute(select(Token.text if case_sensitive else Token.normalized,func.count(Token.id)).join(Sentence).where(Sentence.document_id.in_(scope_ids)).group_by(Token.text if case_sensitive else Token.normalized)).all())
    if terms and not (mode=='NOT' and len(terms)==1):
        norms=[t['normalized'] for t in tokenize(q)]
        candidates=select(Sentence.document_id).join(Token).where(Token.normalized.in_(norms))
        stmt=stmt.where(Document.id.in_(candidates))
    rows=[]; frequency=Counter(); grams=Counter(); co=Counter(); matched_docs=set(); hits=0
    for d in db.scalars(stmt).yield_per(50):
        ss=sorted(d.sentences,key=lambda s:s.ordinal)
        all_values=[t.text if case_sensitive else t.normalized for s in ss for t in s.tokens]
        if mode in ('AND','OR','NOT') and terms:
            found=set(all_values)
            valid=all(x in found for x in terms) if mode=='AND' else any(x in found for x in terms) if mode=='OR' else (terms[0] in found and not any(x in found for x in terms[1:]) if len(terms)>1 else terms[0] not in found)
            if not valid: continue
        for si,s in enumerate(ss):
            ts=sorted(s.tokens,key=lambda t:t.ordinal); vals=[t.text if case_sensitive else t.normalized for t in ts]
            frequency.update(vals)
            if script=='latin' and any('\u0400'<=c<='\u04ff' for c in s.text): continue
            if script=='cyrillic' and not any('\u0400'<=c<='\u04ff' for c in s.text): continue
            width=len(terms) if mode=='PHRASE' else 1
            positions=[i for i,v in enumerate(vals) if (vals[i:i+width]==terms if mode=='PHRASE' else v in (terms[:1] if mode=='NOT' else terms))]
            for i in range(len(vals)-n+1):
                gram=vals[i:i+n]
                if not terms or any(x in gram for x in terms): grams[' '.join(gram)]+=1
            for i in positions:
                hits+=1; matched_docs.add(d.id)
                a=ts[i]; b=ts[i+width-1]
                for j in range(max(0,i-window),min(len(ts),i+width+window)):
                    if not i<=j<i+width: co[vals[j]]+=1
                rows.append({'document_id':d.id,'title':d.title,'position':s.start+a.start,'end':s.start+b.end,'left':s.text[max(0,ts[max(0,i-window)].start):a.start], 'match':s.text[a.start:b.end], 'right':s.text[b.end:ts[min(len(ts)-1,i+width+window-1)].end], 'text':' '.join(x.text for x in ss[max(0,si-context):si+context+1])})
    if kind=='Kollokatsiya':
        result=[{'word':w,'count':c,'score':round(math.log2(c*max(total_tokens,1)/(max(hits,1)*max(global_freq.get(w,0),1))),3)} for w,c in co.most_common()]
    elif kind=='N-gram': result=[{'word':w,'count':c} for w,c in grams.most_common()]
    elif kind=='Chastota': result=[{'word':w,'count':c} for w,c in frequency.most_common() if not terms or w in terms]
    else:
        if sort!='position': rows.sort(key=lambda r:r[sort].casefold())
        result=rows
    if q and page==1:
        from .models import SearchLog
        db.add(SearchLog(query=q.strip(),kind=kind)); db.commit()
    if not terms and kind=='Chastota':
        hits=sum(frequency.values()); matched_docs={d.id for d in db.scalars(select(Document).where(Document.id.in_(scope_ids)))}
    start=(page-1)*page_size
    return {'results':result[start:start+page_size],'total':len(result),'page':page,'page_size':page_size,'occurrences':hits,'documents':len(matched_docs),'tokens':total_tokens,'relative_per_million':round(hits/max(total_tokens,1)*1e6,2),'statistic':'PMI (kontekst oynasidagi birga uchrashlar)' if kind=='Kollokatsiya' else None}

@router.get('/api/dashboard')
def dashboard(db:Session=Depends(get_db)):
    from .main import statistics
    stat=statistics(None,db); docs=db.scalars(select(Document)).all(); corpora=db.scalars(select(Corpus)).all()
    from .models import SearchLog
    stat['popular_searches']=[{'word':w,'count':c} for w,c in db.execute(select(SearchLog.query,func.count(SearchLog.id)).group_by(SearchLog.query).order_by(func.count(SearchLog.id).desc()).limit(10))]
    stat.update(corpora=len(corpora),genres=[{'name':k or 'Belgilanmagan','count':v} for k,v in Counter(d.genre for d in docs).items()],timeline=[{'name':k,'count':v} for k,v in sorted(Counter(str(d.created_at.date()) for d in docs).items())],sizes=[{'name':c.name,'count':sum(len(list(tokenize(d.content))) for d in docs if d.corpus_id==c.id)} for c in corpora])
    return stat

@router.get('/api/fulltext')
def fulltext(q:str=Query(min_length=1,max_length=200),db:Session=Depends(get_db)):
    # Quote user text so FTS operators cannot introduce invalid syntax.
    escaped='"'+q.replace('"','""')+'"'
    return {'results':[dict(r) for r in db.execute(text('SELECT rowid, text FROM sentence_fts WHERE sentence_fts MATCH :q LIMIT 100'),{'q':escaped}).mappings()]}
