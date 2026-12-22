from io import BytesIO
from docx import Document
from app.nlp import tokenize, segment

def seed(client):
    cid=client.post('/api/corpora',json={'name':'Ilmiy'}).json()['id']
    def add(title,content,**meta):
        r=client.post('/api/documents',json=dict(corpus_id=cid,title=title,content=content,**meta)); assert r.status_code==201,r.text
        return r.json()['id']
    did=add('Birinchi','Til va til resurslari. Ona til inson uchun muhim.',author='Ali',year=2024,genre='Ilmiy')
    add('Ikkinchi','Til taraqqiyot omili. Raqamli korpus.',author='Vali',year=2025,genre='Yangilik')
    return cid,did

def analyze(client,**params):
    r=client.get('/api/analysis',params=params);assert r.status_code==200,r.text
    return r.json()

def test_kwic_phrase_positions_pagination_filters(client):
    cid,did=seed(client)
    r=analyze(client,q='til',page_size=2)
    assert r['total']==4 and len(r['results'])==2
    assert len(analyze(client,q='til',page=2,page_size=2)['results'])==2
    original=client.get(f'/api/documents/{did}').json()['content']
    for row in analyze(client,q='til',author='Ali')['results']:
        assert original[row['position']:row['end']]==row['match']
    assert analyze(client,q='til',year=2024)['total']==3
    assert analyze(client,q='til',genre='Yangilik')['total']==1
    assert analyze(client,q='til',case_sensitive=True)['total']==2
    assert analyze(client,q='ona til',mode='PHRASE')['results'][0]['match']=='Ona til'
    assert analyze(client,q='til',corpus_id=999)['total']==0
    assert client.get('/api/analysis',params={'q':'ikki soz'}).status_code==422

def test_boolean_context_and_scripts(client):
    seed(client)
    assert analyze(client,q='til resurslari',mode='AND')['documents']==1
    assert analyze(client,q='til resurslari',mode='NOT')['documents']==1
    assert analyze(client,q='til avtomobil',mode='OR')['documents']==2
    r=analyze(client,q='til',kind='Kontekst',context=1,author='Ali')
    assert 'Ona til' in r['results'][0]['text']
    assert analyze(client,q='til',script='cyrillic')['total']==0
    assert analyze(client,q='til',script='latin')['total']==4

def test_collocations_frequency_ngrams_and_denominator(client):
    seed(client)
    r=analyze(client,q='til',kind='Kollokatsiya',window=1)
    assert any(x['word']=='ona' and x['count']==1 for x in r['results'])
    assert all(isinstance(x['score'],float) for x in r['results'])
    f=analyze(client,q='til',kind='Chastota')
    assert f['results']==[{'word':'til','count':4}]
    assert f['occurrences']==4 and f['documents']==2
    assert f['tokens']==client.get('/api/statistics').json()['tokens']
    assert f['relative_per_million']==round(4/f['tokens']*1e6,2)
    for n in range(1,6):
        g=analyze(client,q='',kind='N-gram',n=n)
        assert all(len(x['word'].split())==n for x in g['results'])
    assert any(x['word']=='ona til' for x in analyze(client,q='til',kind='N-gram',n=2)['results'])

def test_edit_reindexes_and_delete_updates_statistics(client):
    cid,did=seed(client)
    payload={'corpus_id':cid,'title':'Yangi','content':'Yangi so‘z.','author':'Ali'}
    assert client.put(f'/api/documents/{did}',json=payload).status_code==200
    assert analyze(client,q='til')['total']==1
    assert analyze(client,q='yangi')['total']==1
    assert client.get('/api/concordance',params={'q':'yangi'}).json()['total']==1
    assert client.delete('/api/corpora/'+str(cid)).status_code==204
    assert client.get('/api/dashboard').json()['tokens']==0
    assert analyze(client,q='yangi')['total']==0

def test_rename_empty_validation_and_popular_queries(client):
    cid,did=seed(client)
    assert client.put(f'/api/corpora/{cid}',json={'name':'Yangi nom'}).json()['name']=='Yangi nom'
    assert client.post('/api/corpora',json={'name':'  '}).status_code==422
    assert client.put(f'/api/documents/{did}',json={'corpus_id':cid,'title':'x','content':'  '}).status_code==422
    analyze(client,q='til');analyze(client,q='til')
    assert client.get('/api/dashboard').json()['popular_searches'][0]=={'word':'til','count':2}
    assert client.get('/api/capabilities').json()['lemma'] is False

def test_docx_pdf_and_tokenizer(client):
    cid,_=seed(client)
    document=Document();document.add_paragraph('O‘zbek til resurslari.');buf=BytesIO();document.save(buf)
    r=client.post('/api/documents/upload',data={'corpus_id':cid},files={'file':('a.docx',buf.getvalue())})
    assert r.status_code==201,r.text
    # Minimal one-page PDF with an extractable text stream.
    from pypdf import PdfWriter
    from pypdf.generic import DecodedStreamObject,DictionaryObject,NameObject
    writer=PdfWriter();page=writer.add_blank_page(width=300,height=300)
    font=DictionaryObject({NameObject('/Type'):NameObject('/Font'),NameObject('/Subtype'):NameObject('/Type1'),NameObject('/BaseFont'):NameObject('/Helvetica')})
    page[NameObject('/Resources')]=DictionaryObject({NameObject('/Font'):DictionaryObject({NameObject('/F1'):writer._add_object(font)})})
    stream=DecodedStreamObject();stream.set_data(b'BT /F1 12 Tf 20 200 Td (Til korpusi.) Tj ET')
    page[NameObject('/Contents')]=writer._add_object(stream);pdf=BytesIO();writer.write(pdf)
    r=client.post('/api/documents/upload',data={'corpus_id':cid},files={'file':('a.pdf',pdf.getvalue())})
    assert r.status_code==201 and 'Til korpusi' in r.json()['content']
    assert [t['normalized'] for t in tokenize('O‘zbek o\u02bbzbek O\u02bczbek')]==["o'zbek"]*3
    assert list(segment('Birinchi. Ikkinchi!'))==[('Birinchi.',0),('Ikkinchi!',10)]

def test_fts_triggers(client):
    from app.database import get_db
    from app.main import app
    from app.extensions import setup_fts
    with next(app.dependency_overrides[get_db]()) as db:
        setup_fts(db.bind)
    cid,did=seed(client)
    assert len(client.get('/api/fulltext',params={'q':'resurslari'}).json()['results'])==1
    client.put(f'/api/documents/{did}',json={'corpus_id':cid,'title':'x','content':'Yangi matn.'})
    assert client.get('/api/fulltext',params={'q':'resurslari'}).json()['results']==[]
    assert len(client.get('/api/fulltext',params={'q':'Yangi'}).json()['results'])==1
    client.delete(f'/api/corpora/{cid}')
    assert client.get('/api/fulltext',params={'q':'Yangi'}).json()['results']==[]
