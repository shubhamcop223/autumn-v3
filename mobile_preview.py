"""Mobile-sized receptionist UI preview on localhost ONLY. NOT an Android APK."""
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import parse_qs
from datetime import date
from html import escape
import secrets
import store as db

HOST,PORT='127.0.0.1',8765
CSRF=secrets.token_urlsafe(20)

STYLE='''<style>
*{box-sizing:border-box}body{background:#f5f7fa;color:#26364b;font:15px system-ui,-apple-system,Segoe UI,sans-serif;margin:0}
header{background:#25394f;color:#fff;padding:25px 22px}header strong{font-size:26px;letter-spacing:.5px}
small{color:#718297}header small{color:#d2dce6}main{max-width:640px;margin:auto;padding:19px}
.banner{background:#fff0d8;color:#82551c;padding:10px 14px;border-radius:9px;margin:12px 0}
.card{background:white;border:1px solid #e1e8ef;border-radius:14px;padding:19px;margin-bottom:18px;box-shadow:0 2px 12px #172b4509}
label{display:block;font-weight:650;font-size:13px;margin-top:13px}input,select,textarea{margin-top:6px;width:100%;padding:12px;border-radius:8px;border:1px solid #c9d5e0;font:inherit;background:#fff;color:#26364b}
button{background:#315776;color:white;border:0;border-radius:8px;padding:13px 18px;width:100%;font-weight:700;font-size:15px;margin-top:18px}
h2{font-size:19px;margin:0 0 5px}article{border-top:1px solid #e1e8ef;padding:12px 0}article strong{font-size:14px}
.good{background:#e4f5eb;color:#226247;padding:12px;border-radius:8px}.bad{background:#fff0eb;color:#934333;padding:12px;border-radius:8px}
</style>'''

def page(message='',good=True):
    options=''.join(f'<option>{escape(scan)}</option>' for scan in db.SCAN_TYPES)
    recent=''.join(f'<article><strong>{escape(x["name"])} · {escape(x["scan"])}</strong><div><small>NM {escape(x["nm"])} · CR {escape(x["cr"])} · {escape(x["exam_date"])}</small></div></article>' for x in db.all_visits()[:8])
    status=f'<p class="{"good" if good else "bad"}">{escape(message)}</p>' if message else ''
    return f'''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
    <title>Autumn — Mobile registration demo</title>{STYLE}
    <header><strong>Autumn</strong><div><small>Receptionist registration · Local browser preview</small></div></header>
    <main><div class="banner"><b>FICTIONAL DATA ONLY.</b> Local preview — not a real Android app, not suitable for clinical records.</div>
    {status}<div class="card"><h2>Register a fictional visit</h2>
    <form method="post" action="/"><input type="hidden" name="token" value="{CSRF}">
    <label>NM number</label><input name="nm" required placeholder="DEMO-NM-200">
    <label>Current CR number</label><input name="cr" required placeholder="DEMO-CR-200">
    <label>Patient name</label><input name="name" required placeholder="Fictional Example">
    <label>Age</label><input name="age" type="number" min="0" max="120" value="45" required>
    <label>Sex</label><select name="sex"><option>Female</option><option>Male</option><option>Other</option><option>Not recorded</option></select>
    <label>Scan type</label><select name="scan">{options}</select>
    <label>Examination date</label><input name="exam_date" type="date" value="{date.today().isoformat()}" required>
    <label>Manual clinical history</label><textarea name="history" rows="4" placeholder="Fictional example only"></textarea>
    <button type="submit">Save fictional visit</button></form></div>
    <div class="card"><h2>Recent fictional visits</h2><small>Shared with the desktop Autumn demonstration database.</small>{recent}</div>
    <small>This server listens only on 127.0.0.1 (your own computer). It cannot be reached from a phone and does not implement authenticated access, document uploads or synchronization over a hospital network.</small>
    </main></html>'''

class Handler(BaseHTTPRequestHandler):
    def html(self,message='',good=True):
        body=page(message,good).encode('utf-8')
        self.send_response(200);self.send_header('Content-Type','text/html; charset=utf-8')
        self.send_header('Content-Length',str(len(body)));self.send_header('Cache-Control','no-store');self.end_headers();self.wfile.write(body)
    def do_GET(self):
        if self.path!='/':self.send_error(404);return
        self.html()
    def do_POST(self):
        if self.path!='/':self.send_error(404);return
        length=int(self.headers.get('Content-Length','0'))
        if length<=0 or length>16_000:self.send_error(413);return
        values=parse_qs(self.rfile.read(length).decode('utf-8','replace'))
        get=lambda key:values.get(key,[''])[0]
        if get('token')!=CSRF:self.send_error(403);return
        try:
            vid=db.register(get('nm'),get('cr'),get('name'),int(get('age')),get('sex'),get('exam_date'),get('scan'),get('history'))
            self.html('Fictional visit #'+str(vid)+' saved and visible in the Autumn desktop worklist.',True)
        except Exception as exc:self.html(str(exc),False)
    def log_message(self,*args):pass

if __name__=='__main__':
    db.init();db.seed_fictional()
    print(f'Autumn localhost mobile-sized preview: http://{HOST}:{PORT}')
    print('Press Ctrl+C to stop. Fictional data only. Not an Android app.')
    ThreadingHTTPServer((HOST,PORT),Handler).serve_forever()
