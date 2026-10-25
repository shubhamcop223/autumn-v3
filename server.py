"""Authenticated shared Autumn workflow. Start with server_cli.py."""
import functools
import io
import json
import os
import secrets
import sqlite3
import tempfile
import threading
import time
from datetime import timedelta
from pathlib import Path

from flask import Flask, abort, flash, g, redirect, render_template, request, send_file, session, url_for
from flask_wtf.csrf import CSRFProtect
from werkzeug.security import generate_password_hash, check_password_hash
import store as db
import report_tools as reports

WRITE_LOCK = threading.RLock()  # Run ONE server process; waitress threads share this lock.
ROLES = ('admin','receptionist','resident','consultant')

def init_auth():
    db.init()
    with db.connect() as c:
        c.executescript('''
        CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, username TEXT UNIQUE NOT NULL,
          password_hash TEXT NOT NULL, role TEXT NOT NULL, active INTEGER NOT NULL DEFAULT 1, generation INTEGER NOT NULL DEFAULT 1);
        CREATE TABLE IF NOT EXISTS audit(id INTEGER PRIMARY KEY, at TEXT NOT NULL, username TEXT NOT NULL, action TEXT NOT NULL, visit_id INTEGER);
        CREATE TABLE IF NOT EXISTS login_limits(key TEXT PRIMARY KEY, failures INTEGER NOT NULL, until REAL NOT NULL);
        ''')

def set_user(username, password, role):
    if role not in ROLES: raise ValueError('Invalid role')
    if not username or len(username)>80: raise ValueError('Username must be 1–80 characters')
    if len(password)<14 or len(password)>256: raise ValueError('Use a unique password of 14–256 characters')
    init_auth()
    with db.connect() as c:
        c.execute('''INSERT INTO users(username,password_hash,role) VALUES(?,?,?)
          ON CONFLICT(username) DO UPDATE SET password_hash=excluded.password_hash,
          role=excluded.role,active=1,generation=users.generation+1''',
          (username,generate_password_hash(password),role))

def audit(action, vid=None):
    with db.connect() as c:
        c.execute('INSERT INTO audit(at,username,action,visit_id) VALUES(?,?,?,?)',
                  (db.now(),g.user['username'],action,vid))

def require(*roles):
    def wrapper(fn):
        @functools.wraps(fn)
        def call(*a,**kw):
            if not g.user: return redirect(url_for('login'))
            if roles and g.user['role'] not in roles: abort(403)
            return fn(*a,**kw)
        return call
    return wrapper

def create_app(test_config=None):
    app = Flask(__name__)
    secret_file = db.DATA/'session.key'
    db.DATA.mkdir(parents=True,exist_ok=True)
    if not secret_file.exists():
        try:
            with secret_file.open('x') as f: f.write(secrets.token_hex(32))
            secret_file.chmod(0o600)
        except FileExistsError: pass
    app.config.update(SECRET_KEY=secret_file.read_text().strip(), MAX_CONTENT_LENGTH=21*1024*1024,
                      SESSION_COOKIE_HTTPONLY=True,SESSION_COOKIE_SAMESITE='Lax',
                      SESSION_COOKIE_SECURE=os.getenv('AUTUMN_LOCAL_HTTP')!='1',
                      PERMANENT_SESSION_LIFETIME=timedelta(minutes=30))
    if test_config: app.config.update(test_config)
    CSRFProtect(app)
    init_auth()

    @app.before_request
    def identity():
        g.user=None
        if session.get('uid'):
            users=db.rows('SELECT * FROM users WHERE id=? AND active=1',(session['uid'],))
            if users and users[0]['generation']==session.get('generation'): g.user=users[0]
            else: session.clear()

    @app.after_request
    def headers(response):
        response.headers['Cache-Control']='no-store'
        response.headers['X-Content-Type-Options']='nosniff'
        response.headers['X-Frame-Options']='DENY'
        response.headers['Content-Security-Policy']="default-src 'self'; style-src 'self' 'unsafe-inline'; form-action 'self'; frame-ancestors 'none'; base-uri 'none'"
        return response

    @app.errorhandler(ValueError)
    def bad_input(e): return render_template('message.html',message=str(e)),400

    @app.get('/health')
    def health(): return {'status':'ok'}

    @app.route('/login',methods=['GET','POST'])
    def login():
        if request.method=='POST':
            username=request.form.get('username','')[:80]
            # Persisted account limit and source limit, including across server restarts.
            keys=['u:'+username, 'ip:'+str(request.remote_addr)]
            with WRITE_LOCK, db.connect() as c:
                for key in keys:
                    row=c.execute('SELECT * FROM login_limits WHERE key=?',(key,)).fetchone()
                    if row and row['until']>time.time() and row['failures']>=8: abort(429)
                user=c.execute('SELECT * FROM users WHERE username=? AND active=1',(username,)).fetchone()
                valid=check_password_hash(user['password_hash'] if user else app.config['DUMMY_HASH'],request.form.get('password',''))
                if not user or not valid:
                    for key in keys:
                        c.execute('''INSERT INTO login_limits VALUES(?,1,?) ON CONFLICT(key) DO UPDATE SET
                          failures=CASE WHEN until<? THEN 1 ELSE failures+1 END,until=excluded.until''',
                          (key,time.time()+900,time.time()))
                    flash('Invalid username or password.')
                else:
                    c.execute('DELETE FROM login_limits WHERE key=?',(keys[0],))
                    session.clear(); session['uid']=user['id']; session['generation']=user['generation'];session.permanent=True
                    return redirect(url_for('index'))
        return render_template('login.html')
    app.config['DUMMY_HASH']=generate_password_hash(secrets.token_hex(20))

    @app.post('/logout')
    @require()
    def logout(): session.clear(); return redirect(url_for('login'))

    @app.get('/')
    @require()
    def index():
        return render_template('index.html',visits=db.all_visits(request.args.get('q','')),scans=db.SCAN_TYPES)

    @app.post('/register')
    @require('admin','receptionist')
    def register():
        with WRITE_LOCK:
            vid=db.register(*(request.form.get(k,'') for k in ('nm','cr','name','age','sex','exam_date','scan','history')))
            audit('registered',vid)
        return redirect(url_for('visit',vid=vid))

    @app.get('/visits/<int:vid>')
    @require()
    def visit(vid):
        study=db.visit(vid)
        if not study: abort(404)
        r=db.report(vid) or {'version':0,'indication':study['history'],'status':'Pending'}
        audit('viewed',vid)
        return render_template('visit.html',study=study,r=r,templates=db.templates(study['scan']),docs=db.documents(vid))

    def current(vid):
        if not db.visit(vid): abort(404)
        r=db.report(vid)
        if int(request.form.get('version',-1)) != (r['version'] if r else 0):
            abort(409,description='Another user saved changes. Reload before editing.')
        if request.form.get('expected_status') != (r['status'] if r else 'Pending'):
            abort(409,description='Report status changed. Reload before editing.')
        return r

    @app.post('/visits/<int:vid>/save')
    @require('resident','consultant')
    def save(vid):
        with WRITE_LOCK:
            old=current(vid)
            tid=int(request.form['template_id']); t=db.template(tid)
            if not t or t['scan']!=db.visit(vid)['scan']: raise ValueError('Choose a matching template')
            args=[vid,tid]+[request.form.get(k,'') for k in ('indication','procedure','findings','impression')]
            try: params=json.loads(request.form.get('params','{}'))
            except json.JSONDecodeError: raise ValueError('Invalid measurement JSON')
            args += [params, 'ind_ok' in request.form,'findings_ok' in request.form]
            if not isinstance(args[-3],dict): raise ValueError('Parameters must be a JSON object')
            if old and old['status']=='Ready for Review' and g.user['role']=='consultant':
                db.consultant_edit(*args,actor=g.user['username'])
            else: db.save_report(*args,actor=g.user['username'])
            audit('saved',vid)
        return redirect(url_for('visit',vid=vid))

    @app.post('/visits/<int:vid>/status')
    @require('resident','consultant','receptionist')
    def status(vid):
        target=request.form['status']
        permissions={'Ready for Review':('resident','consultant'), 'Changes Requested':('consultant',),
                     'Approved (Demo)':('consultant',),'Printed (Demo)':('receptionist',), 'Dispatched (Demo)':('receptionist',)}
        if g.user['role'] not in permissions.get(target,()): abort(403)
        with WRITE_LOCK:
            r=current(vid)
            if target=='Approved (Demo)':
                f=dict(r,procedure=r['procedure_text'],params=r['parameters'])
                errors=reports.issues(db.visit(vid),f)
                if errors: raise ValueError('; '.join(errors))
            db.change_status(vid,target,'Consultant (demo)' if g.user['role']=='consultant' else g.user['username'])
            audit('status: '+target,vid)
        return redirect(url_for('visit',vid=vid))

    @app.get('/visits/<int:vid>/export')
    @require('resident','consultant','receptionist')
    def export(vid):
        r=db.report(vid); study=db.visit(vid)
        if not r or not study: abort(404)
        if g.user['role']=='receptionist' and r['status'] not in ('Approved (Demo)','Printed (Demo)','Dispatched (Demo)'): abort(403)
        with tempfile.TemporaryDirectory() as work:
            path=Path(work)/'report.docx'
            reports.build_word(path,study,dict(r,procedure=r['procedure_text'],params=r['parameters']),version=r['version'])
            data=path.read_bytes()
        audit('exported',vid)
        return send_file(io.BytesIO(data),download_name=f'Autumn-visit-{vid}-v{r["version"]}.docx',as_attachment=True)

    @app.post('/visits/<int:vid>/upload')
    @require('receptionist','resident','consultant')
    def upload(vid):
        if not db.visit(vid): abort(404)
        f=request.files['document']; ext=Path(f.filename or '').suffix.lower()
        if ext not in ('.jpg','.jpeg','.png','.pdf','.docx','.txt'): raise ValueError('Unsupported attachment')
        with tempfile.TemporaryDirectory() as work:
            p=Path(work)/('upload'+ext); f.save(p)
            with WRITE_LOCK: db.attach_document(vid,p,request.form.get('label','Prior report')[:150])
        audit('attached document',vid)
        return redirect(url_for('visit',vid=vid))

    @app.get('/visits/<int:vid>/documents/<int:docid>')
    @require('receptionist','resident','consultant')
    def document(vid,docid):
        doc=next((d for d in db.documents(vid) if d['id']==docid),None)
        if not doc: abort(404)
        audit('downloaded source document',vid)
        return send_file(db.FILES/doc['stored_filename'],as_attachment=True,download_name=doc['filename'])

    @app.post('/visits/<int:vid>/ai')
    @require('receptionist','resident','consultant')
    def ai(vid):
        if request.form.get('consent')!='yes': raise ValueError('Confirm approved external processing first')
        doc=next((d for d in db.documents(vid) if d['id']==int(request.form['document_id'])),None)
        if not doc: abort(404)
        from ai_tools import summarize
        draft=summarize(db.FILES/doc['stored_filename'])
        audit('AI draft generated; not saved to report',vid)
        return render_template('ai.html',draft=draft,vid=vid)

    @app.route('/dicom',methods=['GET','POST'])
    @require('resident','consultant')
    def dicom():
        if request.method=='POST':
            f=request.files['dicom']; folder=db.DATA/'dicom_previews'; folder.mkdir(exist_ok=True)
            token=secrets.token_hex(16); path=folder/(token+'.dcm'); f.save(path)
            try:
                from dicom_tools import inspect_dicom,render_frame
                meta, candidates=inspect_dicom(path)
                try: _,frames=render_frame(path)
                except AttributeError: frames=0  # SR without pixel data
                with db.connect() as c:
                    c.execute('INSERT INTO preview_owners VALUES(?,?,?)',(token,g.user['id'],time.time()))
                audit('DICOM uploaded for preview')
                return render_template('dicom.html',token=token,meta=meta,candidates=candidates,frames=frames)
            except Exception:
                path.unlink(missing_ok=True); raise
        return render_template('dicom.html')

    @app.get('/dicom/<token>/frame')
    @require('resident','consultant')
    def frame(token):
        if not db.rows('SELECT token FROM preview_owners WHERE token=? AND owner=?',(token,g.user['id'])): abort(404)
        from dicom_tools import render_frame
        png,_=render_frame(db.DATA/'dicom_previews'/(token+'.dcm'),int(request.args.get('frame',0)),
                           request.args.get('center',type=float),request.args.get('width',type=float))
        return send_file(io.BytesIO(png),mimetype='image/png')

    with db.connect() as c:
        c.execute('CREATE TABLE IF NOT EXISTS preview_owners(token TEXT PRIMARY KEY,owner INTEGER,created REAL)')
    return app
