from io import BytesIO

def corpus(client):
    r = client.post('/api/corpora', json={'name':'Sinov','description':'Test'})
    assert r.status_code == 201, r.text
    return r.json()['id']

def doc(client, corpus_id):
    r = client.post('/api/documents', json={'corpus_id':corpus_id,'title':'Namuna','content':'Talabalar yangi kitoblarni o‘qiyapti. O‘qituvchi qiziqarli dars o‘tdi. Aqlli talabalar yangi bilimlarni tez o‘zlashtiradi.'})
    assert r.status_code == 201, r.text
    return r.json()['id']

def test_health_and_corpus_crud(client):
    assert client.get('/api/health').json() == {'status':'ok'}
    cid = corpus(client)
    assert len(client.get('/api/corpora').json()) == 1
    assert client.post('/api/corpora', json={'name':'Sinov'}).status_code == 409
    assert client.delete(f'/api/corpora/{cid}').status_code == 204
    assert client.get('/api/corpora').json() == []

def test_search_kwic_statistics(client):
    cid = corpus(client); did = doc(client,cid)
    for mode, q, expected in [('WORD','talabalar',1),('PHRASE','yangi bilimlarni',1),('AND','talabalar bilimlarni',1),('OR','talabalar avtomobil',1),('NOT','talabalar avtomobil',1),('NOT','avtomobil',1)]:
        r=client.get('/api/search', params={'mode':mode,'q':q})
        assert r.status_code == 200, r.text
        assert r.json()['total_documents'] == expected
    assert client.get('/api/search', params={'mode':'AND','q':'talabalar avtomobil'}).json()['total_documents'] == 0
    kwic=client.get('/api/concordance', params={'q':'talabalar'}).json()
    assert kwic['total'] == 2
    assert all(row['match'].casefold()=='talabalar' for row in kwic['results'])
    stat=client.get('/api/statistics', params={'corpus_id':cid}).json()
    assert stat['documents']==1 and stat['tokens']>10 and stat['unique_words']>5
    assert client.delete(f'/api/documents/{did}').status_code==204
    assert client.get('/api/statistics').json()['tokens']==0

def test_upload_txt_and_validation(client):
    cid=corpus(client)
    r=client.post('/api/documents/upload', data={'corpus_id':cid}, files={'file':('namuna.txt', 'O‘zbek tili korpusi.'.encode('utf-8'), 'text/plain')})
    assert r.status_code==201, r.text
    assert 'O‘zbek' in r.json()['content']
    bad=client.post('/api/documents/upload', data={'corpus_id':cid}, files={'file':('evil.exe', b'test','application/octet-stream')})
    assert bad.status_code==415
    blank=client.post('/api/documents/upload', data={'corpus_id':cid}, files={'file':('blank.txt', b'', 'text/plain')})
    assert blank.status_code==422

def test_missing_corpus_and_bad_queries(client):
    assert client.post('/api/documents', json={'corpus_id':999,'title':'x','content':'abc'}).status_code==404
    assert client.get('/api/concordance',params={'q':'ikki soz'}).status_code==422
    assert client.get('/api/search',params={'q':'...'}).status_code==422

def test_corpus_isolation_and_cascade(client):
    a=corpus(client)
    b=client.post('/api/corpora',json={'name':'B'}).json()['id']
    doc(client,a)
    assert client.get('/api/search',params={'q':'talabalar','corpus_id':b}).json()['total_documents']==0
    client.delete(f'/api/corpora/{a}')
    assert client.get('/api/documents').json()==[]
