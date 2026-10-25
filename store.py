"""Autumn local fictional-data prototype store. NOT approved for clinical use."""
from __future__ import annotations
import json
import os
import sqlite3
import shutil
from pathlib import Path
from datetime import datetime, date

BASE = Path(__file__).resolve().parent
DATA = Path(os.environ.get('AUTUMN_DATA_DIR') or (Path(os.environ.get('LOCALAPPDATA', str(Path.home()))) / 'Autumn' / 'desktop'))
DB = DATA / 'autumn_demo.sqlite3'
FILES = DATA / 'documents'

SCAN_TYPES = ['Tc-99m EC Renogram', 'Tc-99m DTPA Renogram', 'Tc-99m DMSA Scan',
              'Bone Scan', 'Thyroid Scan', 'Myocardial Perfusion Scan',
              'HIDA Scan', 'Lung V/Q Scan', 'MIBG Scan', 'Other']
STATUS = ['Pending', 'Draft', 'Ready for Review', 'Changes Requested', 'Approved (Demo)', 'Printed (Demo)', 'Dispatched (Demo)']

DEFAULT_TEMPLATES = [
 ('EC · F0','Tc-99m EC Renogram','F0','Enter verified local EC/F0 protocol: radiopharmaceutical, activity, patient position, views, detector configuration and time of diuretic administration.','[Enter patient-specific tracer uptake, transit and drainage findings.]', ['Describe differential function: [RIGHT]% right and [LEFT]% left.', 'Compare current study with previous renogram dated [DATE].']),
 ('EC · F+10','Tc-99m EC Renogram','F+10','Enter verified local EC/F+10 protocol: radiopharmaceutical, activity, views and actual acquisition/diuretic timing.','[Enter patient-specific findings and drainage assessment.]',['Describe right renal drainage: [FINDING].','Describe left renal drainage: [FINDING].']),
 ('EC · PCN','Tc-99m EC Renogram','Other','Document EC protocol, nephrostomy state (clamped/open), diuretic timing and actual acquisition settings.','[Describe tracer uptake, excretion and drainage; document PCN state.]',['Summarize renal functional contribution: [VALUES].']),
 ('DTPA · F0','Tc-99m DTPA Renogram','F0','Document DTPA protocol, administered activity, dynamic acquisition details and diuretic timing as performed.','[Enter verified renal tracer and drainage findings.]',['Summarize study findings: [TEXT].']),
 ('DTPA · F+10','Tc-99m DTPA Renogram','F+10','Document DTPA protocol, administered activity, dynamic acquisition and diuretic timing as performed.','[Enter verified renal tracer and drainage findings.]',['Summarize study findings: [TEXT].']),
 ('DMSA · Standard','Tc-99m DMSA Scan','Not applicable','Document Tc-99m DMSA administered activity, uptake period and obtained static views as actually performed.','[Describe renal cortical morphology, focal defects and relative uptake.]',['Summarize cortical scan findings: [TEXT].']),
 ('Bone · Standard','Bone Scan','Not applicable','Document administered radiopharmaceutical, uptake interval, views and any additional SPECT/CT acquisition.','[Describe skeletal distribution and relevant foci with anatomical localization.]',['Summarize verified bone scan findings: [TEXT].']),
 ('Thyroid · Standard','Thyroid Scan','Not applicable','Document tracer, administered activity, timing, projections and any uptake measurement obtained.','[Describe gland morphology, tracer distribution and relevant values.]',['Summarize verified thyroid study: [TEXT].']),
 ('MPI · Standard','Myocardial Perfusion Scan','Not applicable','Document tracer, rest/stress protocol, administration and ECG-gated acquisition as performed.','[Describe verified myocardial perfusion and functional findings.]',['Summarize verified perfusion study: [TEXT].']),
 ('HIDA · Standard','HIDA Scan','Not applicable','Document hepatobiliary tracer, administered activity, dynamic imaging duration and any intervention.','[Enter observed tracer dynamics and relevant timings.]',['Summarize hepatobiliary study: [TEXT].']),
 ('V/Q · Standard','Lung V/Q Scan','Not applicable','Document ventilation/perfusion agents, acquisition views and methodology as performed.','[Describe observed segmental distribution/mismatch as interpreted.]',['Summarize the study findings: [TEXT].']),
 ('MIBG · Standard','MIBG Scan','Not applicable','Document radioiodinated MIBG activity, acquisition timing and scan coverage.','[Describe verified uptake distribution and localization.]',['Summarize verified MIBG findings: [TEXT].']),
 ('Other · Blank','Other','Not specified','[Enter the verified procedure.]','[Enter findings based on the actual study.]',['[Enter the clinical impression.]'])]

class _Connection(sqlite3.Connection):
    """Commit/rollback as usual, then release the OS file handle deterministically."""
    def __exit__(self, exc_type, exc_value, traceback):
        try:
            return super().__exit__(exc_type, exc_value, traceback)
        finally:
            self.close()

def connect():
    DATA.mkdir(parents=True,exist_ok=True)
    FILES.mkdir(parents=True,exist_ok=True)
    c=sqlite3.connect(DB, factory=_Connection)
    c.row_factory=sqlite3.Row
    c.execute('PRAGMA foreign_keys=ON')
    c.execute('PRAGMA busy_timeout=3000')
    return c

def now(): return datetime.now().astimezone().isoformat(timespec='seconds')
def rows(q, args=()):
    with connect() as c:
        return [dict(x) for x in c.execute(q,args)]

def init():
    with connect() as c:
        c.executescript('''
        CREATE TABLE IF NOT EXISTS patients(
          id INTEGER PRIMARY KEY, nm TEXT NOT NULL UNIQUE, name TEXT NOT NULL, sex TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS visits(
          id INTEGER PRIMARY KEY, patient_id INTEGER NOT NULL REFERENCES patients(id),
          cr TEXT NOT NULL, exam_date TEXT NOT NULL, age INTEGER NOT NULL,
          scan TEXT NOT NULL, history TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL,
          UNIQUE(patient_id,cr,exam_date,scan));
        CREATE TABLE IF NOT EXISTS reports(
          visit_id INTEGER PRIMARY KEY REFERENCES visits(id),
          template_id INTEGER, indication TEXT NOT NULL DEFAULT '', procedure_text TEXT NOT NULL DEFAULT '',
          findings TEXT NOT NULL DEFAULT '', impression TEXT NOT NULL DEFAULT '',
          parameters TEXT NOT NULL DEFAULT '{}', status TEXT NOT NULL DEFAULT 'Draft',
          indication_verified INTEGER NOT NULL DEFAULT 0, findings_verified INTEGER NOT NULL DEFAULT 0,
          version INTEGER NOT NULL DEFAULT 0, updated_at TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS revisions(
          id INTEGER PRIMARY KEY, visit_id INTEGER NOT NULL REFERENCES visits(id),
          version INTEGER NOT NULL, actor TEXT NOT NULL, action TEXT NOT NULL,
          snapshot TEXT NOT NULL, created_at TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS templates(
          id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE, scan TEXT NOT NULL,
          furo TEXT NOT NULL, procedure_text TEXT NOT NULL,
          findings TEXT NOT NULL, phrases TEXT NOT NULL DEFAULT '[]', layout_path TEXT NOT NULL DEFAULT '');
        CREATE TABLE IF NOT EXISTS documents(
          id INTEGER PRIMARY KEY, visit_id INTEGER NOT NULL REFERENCES visits(id),
          label TEXT NOT NULL, filename TEXT NOT NULL, stored_filename TEXT NOT NULL,
          uploaded_at TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS reviews(
          id INTEGER PRIMARY KEY, visit_id INTEGER NOT NULL REFERENCES visits(id),
          actor TEXT NOT NULL, kind TEXT NOT NULL, note TEXT NOT NULL, created_at TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS exports(
          id INTEGER PRIMARY KEY, visit_id INTEGER NOT NULL REFERENCES visits(id),
          report_version INTEGER NOT NULL, file_path TEXT NOT NULL,
          created_at TEXT NOT NULL);
        ''')
        if not c.execute('SELECT count(*) FROM templates').fetchone()[0]:
            for name,scan,furo,proc,find,phrases in DEFAULT_TEMPLATES:
                c.execute('INSERT INTO templates(name,scan,furo,procedure_text,findings,phrases) VALUES (?,?,?,?,?,?)',
                          (name,scan,furo,proc,find,json.dumps(phrases)))

def register(nm,cr,name,age,sex,exam_date,scan,history=''):
    nm,cr,name = [str(s).strip() for s in (nm,cr,name)]
    if not all([nm,cr,name,sex,scan,exam_date]): raise ValueError('Complete NM, CR, name, sex, scan and date.')
    age=int(age)
    if not 0<=age<=120: raise ValueError('Age must be between 0 and 120.')
    if scan not in SCAN_TYPES: raise ValueError('Unrecognized scan type.')
    date.fromisoformat(exam_date)
    with connect() as c:
        p=c.execute('SELECT * FROM patients WHERE nm=?',(nm,)).fetchone()
        if p and (p['name'].casefold()!=name.casefold() or p['sex']!=sex):
            raise ValueError('NM number matches another name/sex. Identity must be verified; nothing was saved.')
        pid=p['id'] if p else c.execute('INSERT INTO patients(nm,name,sex) VALUES(?,?,?)',(nm,name,sex)).lastrowid
        try:
            return c.execute('INSERT INTO visits(patient_id,cr,exam_date,age,scan,history,created_at) VALUES(?,?,?,?,?,?,?)',
                             (pid,cr,exam_date,age,scan,history.strip(),now())).lastrowid
        except sqlite3.IntegrityError as e:
            raise ValueError('This patient / CR / date / scan is already registered.') from e

def all_visits(q='', scan='All scans', status='All statuses'):
    # Read-only, parameterized queries; filter by patient identifiers and state.
    term='%'+q.strip().lower()+'%'
    return rows('''SELECT v.id AS visit_id,p.nm,p.name,p.sex,v.cr,v.exam_date,v.age,v.scan,v.history,
        COALESCE(r.status,'Pending') AS status FROM visits v JOIN patients p ON p.id=v.patient_id
        LEFT JOIN reports r ON r.visit_id=v.id
        WHERE (lower(p.nm) LIKE ? OR lower(p.name) LIKE ? OR lower(v.cr) LIKE ?)
        AND (?='All scans' OR v.scan=?) AND (?='All statuses' OR COALESCE(r.status,'Pending')=?)
        ORDER BY v.exam_date DESC,v.id DESC''', (term,term,term,scan,scan,status,status))

def visit(vid):
    r=rows('''SELECT v.id AS visit_id,p.nm,p.name,p.sex,v.cr,v.exam_date,v.age,v.scan,v.history
      FROM visits v JOIN patients p ON p.id=v.patient_id WHERE v.id=?''',(vid,))
    return r[0] if r else None

def report(vid):
    r=rows('SELECT * FROM reports WHERE visit_id=?',(vid,))
    if not r:return None
    t=r[0]; t['parameters']=json.loads(t['parameters'] or '{}')
    return t

def templates(scan=None):
    return rows('SELECT * FROM templates'+(' WHERE scan=?' if scan else '')+' ORDER BY name', (scan,) if scan else ())

def template(tid):
    r=rows('SELECT * FROM templates WHERE id=?',(tid,))
    if not r:return None
    t=r[0];t['phrases']=json.loads(t['phrases'] or '[]');return t

def update_template(tid, name, procedure, findings, phrases, layout_path):
    with connect() as c:
        c.execute('''UPDATE templates SET name=?,procedure_text=?,findings=?,phrases=?,layout_path=? WHERE id=?''',
                  (name.strip(),procedure,findings,json.dumps(phrases),layout_path,tid))

def create_template(name,scan,source_id=None):
    t=template(source_id) if source_id else None
    with connect() as c:
        return c.execute('''INSERT INTO templates(name,scan,furo,procedure_text,findings,phrases,layout_path)
            VALUES(?,?,?,?,?,?,?)''',(name.strip(),scan,(t or {}).get('furo','Not specified'),
            (t or {}).get('procedure_text',''),(t or {}).get('findings',''),
            json.dumps((t or {}).get('phrases',[])), (t or {}).get('layout_path',''))).lastrowid

def save_report(vid, t, indication, procedure, findings, impression, params, ind_ok, findings_ok, actor='Resident (demo)', action='Draft saved'):
    with connect() as c:
        old=c.execute('SELECT * FROM reports WHERE visit_id=?',(vid,)).fetchone()
        if old and old['status'] in ('Approved (Demo)','Printed (Demo)','Dispatched (Demo)'):
            raise ValueError('This report is locked. Start an authorized amendment workflow (not implemented in demo).')
        if old and old['status']=='Ready for Review':
            raise ValueError('Report is awaiting review. Return it for correction before editing.')
        v=1 if not old else old['version']+1
        status='Draft' if not old or old['status']!='Changes Requested' else 'Changes Requested'
        payload={'template_id':t,'indication':indication,'procedure_text':procedure,'findings':findings,'impression':impression,
                 'parameters':params,'indication_verified':bool(ind_ok),'findings_verified':bool(findings_ok),'status':status}
        c.execute('''INSERT INTO reports(visit_id,template_id,indication,procedure_text,findings,impression,parameters,status,
              indication_verified,findings_verified,version,updated_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)
              ON CONFLICT(visit_id) DO UPDATE SET template_id=excluded.template_id,indication=excluded.indication,
              procedure_text=excluded.procedure_text,findings=excluded.findings,impression=excluded.impression,
              parameters=excluded.parameters,status=excluded.status,indication_verified=excluded.indication_verified,
              findings_verified=excluded.findings_verified,version=excluded.version,updated_at=excluded.updated_at''',
              (vid,t,indication,procedure,findings,impression,json.dumps(params),status,int(ind_ok),int(findings_ok),v,now()))
        c.execute('INSERT INTO revisions(visit_id,version,actor,action,snapshot,created_at) VALUES(?,?,?,?,?,?)',
                  (vid,v,actor,action,json.dumps(payload),now()))
        return v

def change_status(vid, new_status, actor, note=''):
    report_row=report(vid)
    if not report_row:raise ValueError('Please save a report before changing its status.')
    old=report_row['status']
    allowed={'Draft':['Ready for Review'],'Changes Requested':['Ready for Review'],
             'Ready for Review':['Changes Requested','Approved (Demo)'],
             'Approved (Demo)':['Printed (Demo)'],'Printed (Demo)':['Dispatched (Demo)']}
    if new_status not in allowed.get(old,[]):raise ValueError(f'Cannot change status from {old} to {new_status}.')
    if new_status=='Approved (Demo)' and actor!='Consultant (demo)':
        raise ValueError('Only the Consultant demonstration role can confirm approval.')
    if new_status=='Ready for Review' and not report_row['impression'].strip():
        raise ValueError('Impression cannot be blank when submitting for review.')
    with connect() as c:
        c.execute('UPDATE reports SET status=?,updated_at=? WHERE visit_id=?',(new_status,now(),vid))
        c.execute('INSERT INTO reviews(visit_id,actor,kind,note,created_at) VALUES(?,?,?,?,?)',
                  (vid,actor,new_status,note,now()))

def log_review(vid,actor,kind,note):
    with connect() as c:
        c.execute('INSERT INTO reviews(visit_id,actor,kind,note,created_at) VALUES(?,?,?,?,?)',(vid,actor,kind,note,now()))

def get_reviews(vid):return rows('SELECT * FROM reviews WHERE visit_id=? ORDER BY id DESC',(vid,))
def get_revisions(vid):return rows('SELECT * FROM revisions WHERE visit_id=? ORDER BY id DESC',(vid,))
def documents(vid):return rows('SELECT * FROM documents WHERE visit_id=? ORDER BY id DESC',(vid,))
def attach_document(vid,path,label):
    from uuid import uuid4
    p=Path(path)
    if not p.is_file():raise ValueError('Source file does not exist.')
    if p.suffix.lower() not in {'.pdf','.docx','.png','.jpg','.jpeg','.txt'}:
        raise ValueError('Supported types: PDF, DOCX, PNG, JPG, TXT.')
    if p.stat().st_size>20*1024*1024:raise ValueError('Demo limit is 20 MB per file.')
    filename=uuid4().hex+p.suffix.lower()
    with connect() as c:
        shutil.copy2(p,FILES/filename)
        return c.execute('INSERT INTO documents(visit_id,label,filename,stored_filename,uploaded_at) VALUES(?,?,?,?,?)',
                         (vid,label,p.name,filename,now())).lastrowid

def export_logged(vid,version,path):
    with connect() as c:
        c.execute('INSERT INTO exports(visit_id,report_version,file_path,created_at) VALUES(?,?,?,?)',(vid,version,str(path),now()))

def last_export(vid):
    r=rows('SELECT * FROM exports WHERE visit_id=? ORDER BY id DESC LIMIT 1',(vid,))
    return r[0] if r else None

def stats():
    d={}
    with connect() as c:
        d['patients']=c.execute('SELECT count(*) FROM patients').fetchone()[0]
        d['visits']=c.execute('SELECT count(*) FROM visits').fetchone()[0]
        for s in STATUS:
            d[s]=c.execute('''SELECT count(*) FROM visits v LEFT JOIN reports r ON v.id=r.visit_id
              WHERE COALESCE(r.status,'Pending')=?''',(s,)).fetchone()[0]
    return d

def backup(destination):
    dst=sqlite3.connect(destination)
    try:
        with connect() as src:src.backup(dst)
    finally:dst.close()

if __name__=='__main__':
    init()
    print('Autumn demonstration database initialized.')

def consultant_edit(vid, t, indication, procedure, findings, impression, params, ind_ok, findings_ok, actor='Consultant (demo)'):
    with connect() as c:
        old=c.execute('SELECT * FROM reports WHERE visit_id=?',(vid,)).fetchone()
        if not old or old['status']!='Ready for Review':
            raise ValueError('Consultant corrections require a Ready for Review draft.')
        ver=old['version']+1
        snapshot={'template_id':t,'indication':indication,'procedure_text':procedure,
                  'findings':findings,'impression':impression,'parameters':params,
                  'indication_verified':bool(ind_ok),'findings_verified':bool(findings_ok),'status':'Ready for Review'}
        c.execute('''UPDATE reports SET template_id=?, indication=?,procedure_text=?,findings=?,impression=?,parameters=?,
          indication_verified=?,findings_verified=?,version=?,updated_at=? WHERE visit_id=?''',
          (t,indication,procedure,findings,impression,json.dumps(params),int(ind_ok),int(findings_ok),ver,now(),vid))
        c.execute('INSERT INTO revisions(visit_id,version,actor,action,snapshot,created_at) VALUES(?,?,?,?,?,?)',
                  (vid,ver,actor,'Consultant corrected online',json.dumps(snapshot),now()))
        return ver

def seed_fictional():
    with connect() as c:
        if c.execute('SELECT count(*) FROM visits').fetchone()[0]:return
    for i,(nm,cr,name,age,sex,scan,history) in enumerate([
        ('DEMO-NM-001','DEMO-CR-101','Fictional Patient A',42,'Female',SCAN_TYPES[0],'Fictional follow-up after a renal procedure. Verify outside imaging reports.'),
        ('DEMO-NM-002','DEMO-CR-102','Fictional Patient B',36,'Male',SCAN_TYPES[2],'Fictional assessment of renal cortical morphology.'),
        ('DEMO-NM-003','DEMO-CR-103','Fictional Patient C',55,'Female',SCAN_TYPES[1],'Fictional evaluation of differential renal function.')]):
        register(nm,cr,name,age,sex,date.today().isoformat(),scan,history)

def stage_word_corrections(vid, template_id, indication, procedure, findings, impression, params, ind_ok, findings_ok, sections, actor='Resident (demo)'):
    """Save selected offline Word corrections as unapproved, requiring renewed consultant review."""
    with connect() as c:
        old=c.execute('SELECT * FROM reports WHERE visit_id=?',(vid,)).fetchone()
        if not old or old['status'] not in ('Ready for Review','Changes Requested','Draft'):
            raise ValueError('Cannot stage corrections for this report status.')
        version=old['version']+1
        payload={'template_id':template_id,'indication':indication,'procedure_text':procedure,
                 'findings':findings,'impression':impression,'parameters':params,
                 'indication_verified':bool(ind_ok),'findings_verified':bool(findings_ok),
                 'status':'Changes Requested'}
        c.execute('''UPDATE reports SET template_id=?,indication=?,procedure_text=?,findings=?,impression=?,parameters=?,
          indication_verified=?,findings_verified=?,status='Changes Requested',version=?,updated_at=? WHERE visit_id=?''',
          (template_id,indication,procedure,findings,impression,json.dumps(params),
           int(ind_ok),int(findings_ok),version,now(),vid))
        c.execute('INSERT INTO revisions(visit_id,version,actor,action,snapshot,created_at) VALUES(?,?,?,?,?,?)',
                  (vid,version,actor,'Offline Word changes staged (NOT approved)',json.dumps(payload),now()))
        c.execute('INSERT INTO reviews(visit_id,actor,kind,note,created_at) VALUES(?,?,?,?,?)',
                  (vid,actor,'Offline Word changes staged',', '.join(sections)+' — consultant must re-review.',now()))
        return version
