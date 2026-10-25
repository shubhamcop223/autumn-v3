import io
import re
from pathlib import Path
import numpy as np
import pytest
from docx import Document
from pydicom.dataset import FileDataset,FileMetaDataset
from pydicom.uid import ExplicitVRLittleEndian,SecondaryCaptureImageStorage,generate_uid
import store
import server

@pytest.fixture
def app(tmp_path,monkeypatch):
    monkeypatch.setattr(store,'DATA',tmp_path)
    monkeypatch.setattr(store,'FILES',tmp_path/'documents')
    monkeypatch.setattr(store,'DB',tmp_path/'test.sqlite3')
    a=server.create_app({'TESTING':True,'SESSION_COOKIE_SECURE':False})
    for role in ('receptionist','resident','consultant','admin'):
        server.set_user(role,'Unique-long-password-829!',role)
    return a

def token(client,path='/login'):
    html=client.get(path).get_data(as_text=True)
    return re.search(r'name="csrf_token" value="([^"]+)"',html).group(1)

def login(client,role):
    return client.post('/login',data={'username':role,'password':'Unique-long-password-829!','csrf_token':token(client)})

def test_accounts_csrf_and_revocation(app):
    c=app.test_client()
    assert c.get('/').status_code==302
    assert c.post('/login',data={'username':'resident'}).status_code==400
    assert login(c,'resident').status_code==302
    t=token(c,'/')
    assert c.post('/register',data={'csrf_token':t}).status_code==403
    server.set_user('resident','New-unique-password-234!','resident')
    assert c.get('/').status_code==302

def test_rate_limit(app):
    c=app.test_client();t=token(c)
    for _ in range(8):
        assert c.post('/login',data={'username':'resident','password':'wrong','csrf_token':t}).status_code==200
    assert c.post('/login',data={'username':'resident','password':'wrong','csrf_token':t}).status_code==429

def test_shared_workflow_and_stale_edit(app):
    rec=app.test_client();login(rec,'receptionist');t=token(rec,'/')
    r=rec.post('/register',data=dict(csrf_token=t,nm='DEMO-1',cr='CR1',name='Fictional',age='30',sex='Female',exam_date='2026-10-25',scan=store.SCAN_TYPES[0],history='Fictional follow-up'))
    assert r.status_code==302
    vid=store.all_visits()[0]['visit_id'];path=f'/visits/{vid}'
    assert rec.get(path+'/export').status_code==404
    res=app.test_client();login(res,'resident');t=token(res,path)
    data=dict(csrf_token=t,version='0',expected_status='Pending',template_id=store.templates(store.SCAN_TYPES[0])[0]['id'],indication='Fictional history',procedure='Fictional procedure',findings='Fictional findings',impression='Fictional conclusion',params='{"detectors":"2","minutes":"20"}',ind_ok='on',findings_ok='on')
    assert res.post(path+'/save',data=data).status_code==302
    assert res.post(path+'/save',data=data).status_code==409
    assert rec.get(path+'/export').status_code==403
    assert res.post(path+'/status',data=dict(csrf_token=t,version=1,expected_status='Draft',status='Approved (Demo)')).status_code==403
    assert res.post(path+'/status',data=dict(csrf_token=t,version=1,expected_status='Draft',status='Ready for Review')).status_code==302
    con=app.test_client();login(con,'consultant');ct=token(con,path)
    assert con.post(path+'/status',data=dict(csrf_token=ct,version=1,expected_status='Ready for Review',status='Approved (Demo)')).status_code==302
    r=rec.get(path+'/export');assert r.status_code==200
    d=Document(io.BytesIO(r.data));text='\n'.join(p.text for p in d.sections[0].header.paragraphs)
    assert 'Pipalia Pende Khan' in text
    assert any('court of law' in p.text for p in d.sections[0].footer.paragraphs)
    assert 'Dr. Suruchi Jain' in '\n'.join(cell.text for row in d.tables[-1].rows for cell in row.cells)
    assert store.rows("SELECT * FROM audit WHERE username='consultant'")

def make_dicom(path):
    meta=FileMetaDataset();meta.TransferSyntaxUID=ExplicitVRLittleEndian
    meta.MediaStorageSOPClassUID=SecondaryCaptureImageStorage;meta.MediaStorageSOPInstanceUID=generate_uid()
    ds=FileDataset(str(path),{},file_meta=meta,preamble=b'\0'*128)
    ds.SOPClassUID=meta.MediaStorageSOPClassUID;ds.SOPInstanceUID=meta.MediaStorageSOPInstanceUID
    ds.StudyInstanceUID=generate_uid();ds.SeriesInstanceUID=generate_uid();ds.PatientID='FICTIONAL'
    ds.Rows=4;ds.Columns=4;ds.NumberOfFrames=2;ds.SamplesPerPixel=1;ds.PhotometricInterpretation='MONOCHROME2'
    ds.BitsAllocated=16;ds.BitsStored=16;ds.HighBit=15;ds.PixelRepresentation=0
    ds.PixelData=np.arange(32,dtype=np.uint16).reshape(2,4,4).tobytes();ds.save_as(path,enforce_file_format=True)
    import pydicom
    return pydicom.dcmread(path)

def test_dicom_frames_and_owner(app,tmp_path):
    from dicom_tools import render_frame
    p=tmp_path/'image.dcm';make_dicom(p)
    a,n=render_frame(p,1,15,20);assert a.startswith(b'\x89PNG') and n==2
    with pytest.raises(ValueError):render_frame(p,2)
    c=app.test_client();login(c,'resident');t=token(c,'/dicom')
    r=c.post('/dicom',data={'csrf_token':t,'dicom':(io.BytesIO(p.read_bytes()),'image.dcm')})
    assert r.status_code==200
    image_url=re.search(r'src="([^"]+)"',r.get_data(as_text=True)).group(1)
    assert c.get(image_url).status_code==200
    con=app.test_client();login(con,'consultant');assert con.get(image_url).status_code==404

def test_ai_requires_config_and_validates_result(tmp_path,monkeypatch):
    import ai_tools
    p=tmp_path/'report.txt';p.write_text('Fictional USG report')
    monkeypatch.delenv('AUTUMN_AI_ENABLED',raising=False)
    with pytest.raises(ValueError):ai_tools.summarize(p)
    monkeypatch.setenv('AUTUMN_AI_ENABLED','1');monkeypatch.setenv('AUTUMN_AI_API_KEY','test-only-key')
    class Response:
        ok=True
        def json(self):return {'choices':[{'message':{'content':'{"extracted_text":"Fictional USG report","indication":"Fictional history"}'}}]}
    def post(url,**kwargs):
        assert url=='https://api.openai.com/v1/chat/completions'
        assert kwargs['json']['messages'][1]['content'][0]['text']=='Fictional USG report'
        return Response()
    monkeypatch.setattr(ai_tools.requests,'post',post)
    assert ai_tools.summarize(p)['indication']=='Fictional history'


def test_database_context_closes_and_preserves_transactions(app):
    import sqlite3
    committed=store.connect()
    with committed as c:
        c.execute('CREATE TABLE cleanup_test(value INTEGER)')
        c.execute('INSERT INTO cleanup_test VALUES(1)')
    with pytest.raises(sqlite3.ProgrammingError):
        committed.execute('SELECT 1')
    rolled_back=store.connect()
    with pytest.raises(ValueError):
        with rolled_back as c:
            c.execute('INSERT INTO cleanup_test VALUES(2)')
            raise ValueError('Force transaction rollback')
    with pytest.raises(sqlite3.ProgrammingError):
        rolled_back.execute('SELECT 1')
    assert store.rows('SELECT value FROM cleanup_test')==[{'value':1}]
