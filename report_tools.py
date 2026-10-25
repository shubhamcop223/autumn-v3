"""Demo DOCX generation and cautious section-only re-import."""
from __future__ import annotations
from pathlib import Path
from difflib import unified_diff
from html import escape
import re

SECTIONS=['INDICATION','PROCEDURE','FINDINGS','IMPRESSION']
MEASURE_KEYS=['Right split function (%)','Left split function (%)','Right time to peak (min)',
              'Left time to peak (min)','Right T½ (min)','Left T½ (min)',
              'Right clearance (mL/min)','Left clearance (mL/min)']


def issues(study, fields):
    p=fields.get('params') or {}
    warnings=[]
    for k in SECTIONS:
        if not (fields.get(k.lower()) or '').strip():warnings.append(f'{k.capitalize()} is blank.')
    if not fields.get('indication_verified'):warnings.append('Indication has not been verified by the resident.')
    if not fields.get('findings_verified'):warnings.append('Findings have not been verified against imaging.')
    if '[' in fields.get('impression','') or ']' in fields.get('impression',''):
        warnings.append('Impression contains unresolved [placeholders].')
    if '[' in fields.get('findings','') or ']' in fields.get('findings',''):
        warnings.append('Findings contain unresolved [placeholders].')
    if not str(p.get('detectors','')).strip():warnings.append('Number of detectors not entered.')
    if not str(p.get('minutes','')).strip():warnings.append('Acquisition duration not entered.')
    for label in MEASURE_KEYS:
        s=str(p.get(label,'')).strip()
        if not s:continue
        try: n=float(s)
        except ValueError:
            warnings.append(f'{label} must contain a number or be left blank.'); continue
        if n<0:warnings.append(f'{label} cannot be negative.')
        if 'split' in label and n>100:warnings.append(f'{label} cannot exceed 100%.')
    a=str(p.get('Right split function (%)','')).strip()
    b=str(p.get('Left split function (%)','')).strip()
    if a and b:
        try:
            if abs(float(a)+float(b)-100)>1:
                warnings.append('Split renal functions do not sum to 100% (±1).')
        except ValueError: pass
    if study.get('scan')=='Tc-99m DMSA Scan' and str(p.get('furosemide','')) not in ('','Not applicable','Not specified'):
        warnings.append('DMSA scan: verify why a furosemide setting is recorded.')
    return warnings


def preview_html(study,fields,template_name=''):
    if not study: return '<h3>Select a patient visit from the worklist.</h3>'
    p=fields.get('params') or {}
    e=lambda s:escape(str(s or '—')).replace('\n','<br>')
    m=''.join(f'<tr><td>{e(k)}</td><td>{e(v)}</td></tr>' for k,v in p.items()
              if k in MEASURE_KEYS and str(v).strip()) or '<tr><td colspan="2">No measurements entered</td></tr>'
    return f'''<html><head><style>
    body{{font-family:'Segoe UI',Arial,sans-serif;color:#203047;background:#fff;padding:28px;line-height:1.52}}
    h1{{font-size:20px;margin-bottom:5px;letter-spacing:.4px}}h2{{font-size:13px;color:#946c38;letter-spacing:1.1px;margin-top:23px}}
    .sub{{color:#64748b;font-size:12px}}table{{border-collapse:collapse;width:100%;font-size:12px;margin:12px 0}}
    td{{border-bottom:1px solid #e2e8f0;padding:7px 8px}}.alert{{background:#fff6e6;padding:8px;color:#935d18}}
    </style></head><body>
    <div class="alert"><b>FICTIONAL DEMO ONLY — NOT A CLINICAL REPORT</b></div>
    <h1>NUCLEAR MEDICINE REPORT</h1><div class="sub">Autumn · {e(template_name)}</div>
    <table><tr><td><b>Patient</b></td><td>{e(study['name'])}</td><td><b>NM</b></td><td>{e(study['nm'])}</td></tr>
    <tr><td><b>Age / sex</b></td><td>{e(study['age'])} / {e(study['sex'])}</td><td><b>CR</b></td><td>{e(study['cr'])}</td></tr>
    <tr><td><b>Scan</b></td><td>{e(study['scan'])}</td><td><b>Date</b></td><td>{e(study['exam_date'])}</td></tr></table>
    <h2>INDICATION</h2><p>{e(fields.get('indication'))}</p>
    <h2>PROCEDURE</h2><p>{e(fields.get('procedure'))}</p>
    <div class="sub">Detectors: {e(p.get('detectors'))}; Duration: {e(p.get('minutes'))} min; Furosemide: {e(p.get('furosemide'))}</div>
    <h2>QUANTITATIVE MEASUREMENTS</h2><table>{m}</table>
    <h2>FINDINGS</h2><p>{e(fields.get('findings'))}</p>
    <h2>IMPRESSION</h2><p>{e(fields.get('impression'))}</p>
    <hr><div class="sub">Prototype only · verify every clinical statement and measurement.</div></body></html>'''


def make_placeholder_layout(path):
    from docx import Document
    from docx.shared import Inches,Pt,RGBColor
    doc=Document()
    sec=doc.sections[0]; sec.top_margin=Inches(.75);sec.bottom_margin=Inches(.72)
    h=sec.header.paragraphs[0];h.text='AUTUMN  |  LOCAL DEMONSTRATION LAYOUT';h.style='Caption'
    doc.add_heading('Nuclear Medicine Report',0)
    tbl=doc.add_table(rows=0,cols=2);tbl.style='Table Grid'
    for a,b in [('Patient','{{PATIENT_NAME}}'),('NM number','{{NM_NUMBER}}'),('CR number','{{CR_NUMBER}}'),
                ('Age / sex','{{AGE}} / {{SEX}}'),('Scan date','{{SCAN_DATE}}'),('Study','{{SCAN_TYPE}}')]:
        cell=tbl.add_row().cells;cell[0].text=a;cell[1].text=b
    for head,key in [('INDICATION','INDICATION'),('PROCEDURE','PROCEDURE'),('QUANTITATIVE MEASUREMENTS','MEASUREMENTS'),
                     ('FINDINGS','FINDINGS'),('IMPRESSION','IMPRESSION')]:
        doc.add_heading(head,2);doc.add_paragraph('{{'+key+'}}')
    doc.add_paragraph('FICTIONAL DEMONSTRATION — NOT FOR CLINICAL USE')
    doc.core_properties.title='Autumn demonstration Word layout'
    doc.styles['Normal'].font.size=Pt(10)
    doc.save(path)


def _replace_tokens(doc, mapping):
    count=0
    def replace(p):
        nonlocal count
        text=p.text
        for k,v in mapping.items():
            tok='{{'+k+'}}'
            if tok in text:
                text=text.replace(tok,str(v));count+=1
        if text!=p.text:
            if p.runs:
                p.runs[0].text=text
                for r in p.runs[1:]:r.text=''
            else:p.text=text
    for p in doc.paragraphs:replace(p)
    for t in doc.tables:
        for row in t.rows:
            for cell in row.cells:
                for p in cell.paragraphs:replace(p)
    for section in doc.sections:
        for p in section.header.paragraphs:replace(p)
        for p in section.footer.paragraphs:replace(p)
    return count


def build_word(path,study,fields,template_name='',layout_path=None,version=1):
    from docx import Document
    from docx.shared import Inches,Pt,RGBColor
    out=Path(path)
    params=fields.get('params') or {}
    measurements='\n'.join(f'{k}: {params[k]}' for k in MEASURE_KEYS if str(params.get(k,'')).strip()) or 'Not entered'
    acquisition=f"Detectors: {params.get('detectors','—')} | Duration: {params.get('minutes','—')} min | Furosemide: {params.get('furosemide','—')}"
    mapping={'PATIENT_NAME':study['name'],'NM_NUMBER':study['nm'],'CR_NUMBER':study['cr'],
             'AGE':study['age'],'SEX':study['sex'],'SCAN_DATE':study['exam_date'],
             'SCAN_TYPE':study['scan'],'TEMPLATE':template_name,'INDICATION':fields.get('indication',''),
             'PROCEDURE':fields.get('procedure','')+'\n'+acquisition,
             'MEASUREMENTS':measurements,'FINDINGS':fields.get('findings',''),'IMPRESSION':fields.get('impression','')}
    used_layout=False
    if layout_path and Path(layout_path).is_file():
        d=Document(layout_path)
        # Refuse unmapped departmental templates: they could contain other patient text!
        paragraphs=[p.text for p in d.paragraphs]
        paragraphs += [p.text for table in d.tables for row in table.rows for cell in row.cells for p in cell.paragraphs]
        source='\n'.join(paragraphs)
        required=('PATIENT_NAME','NM_NUMBER','CR_NUMBER','INDICATION','PROCEDURE','FINDINGS','IMPRESSION')
        missing=[k for k in required if '{{'+k+'}}' not in source]
        if missing:raise ValueError('Custom Word layout is missing placeholders: '+', '.join(missing)+'. See WORD_LAYOUT_GUIDE.md.')
        _replace_tokens(d,mapping)
        used_layout=True
    else:
        d=Document()
        sec=d.sections[0];sec.top_margin=Inches(.75);sec.bottom_margin=Inches(.7)
        d.add_heading('Nuclear Medicine Report',0)
        d.add_paragraph('Autumn • FICTIONAL DEMONSTRATION',style='Subtitle')
        table=d.add_table(rows=0,cols=2);table.style='Table Grid'
        for label,key in [('Patient','name'),('NM number','nm'),('CR number','cr'),('Age','age'),('Sex','sex'),
                          ('Scan date','exam_date'),('Study','scan')]:
            cells=table.add_row().cells;cells[0].text=label;cells[1].text=str(study[key])
        for label,text in [('INDICATION',mapping['INDICATION']),('PROCEDURE',mapping['PROCEDURE']),
                           ('QUANTITATIVE MEASUREMENTS',measurements),('FINDINGS',mapping['FINDINGS']),
                           ('IMPRESSION',mapping['IMPRESSION'])]:
            d.add_heading(label,2)
            for line in (text or '[Not entered]').split('\n'):d.add_paragraph(line)
        d.add_paragraph('FICTIONAL DEMO ONLY • NOT REVIEWED OR APPROVED FOR CLINICAL USE')
        d.styles['Normal'].font.size=Pt(10)
    # metadata, retained through usual Word direct editing (if not stripped)
    d.core_properties.keywords=f'AUTUMN-DEMO|VISIT={study["visit_id"]}|VERSION={version}'
    d.core_properties.comments='Fictional demonstration report. Not for clinical use.'
    if used_layout:
        d.add_paragraph('FICTIONAL DEMO ONLY — NOT FOR CLINICAL USE')
    from branding import decorate
    decorate(d)
    d.save(out)
    return out


def docx_sections(path):
    from docx import Document
    d=Document(path)
    out={s:[] for s in SECTIONS}
    current=None
    for p in d.paragraphs:
        txt=p.text.strip()
        heading=txt.upper().strip(':')
        if heading in SECTIONS:
            current=heading;continue
        if p.style.name.lower().startswith('heading') and current and heading not in SECTIONS:
            current=None
        if heading in ('QUANTITATIVE MEASUREMENTS','MEASUREMENTS','ACQUISITION'):
            current=None;continue
        if current is not None and txt and not txt.startswith('FICTIONAL DEMO'):
            out[current].append(txt)
    return {k:'\n'.join(v).strip() for k,v in out.items()},d.core_properties.keywords or ''


def compare_word(original_path,edited_path,expected_visit):
    orig,meta=docx_sections(original_path)
    edit,meta2=docx_sections(edited_path)
    tag=f'VISIT={expected_visit}'
    if tag not in meta or tag not in meta2:
        raise ValueError('One Word file is missing the matching Autumn visit identifier. Cannot safely re-import.')
    if not any(edit.values()):
        raise ValueError('Could not detect report headings in corrected document. Use manual reconciliation.')
    changes={}
    for key in SECTIONS:
        if not edit.get(key):
            raise ValueError(f'{key} section not recognized in edited Word file; please reconcile manually.')
        if orig.get(key)!=edit.get(key):
            changes[key]={'original':orig.get(key,''),'edited':edit.get(key,''),
                          'diff':'\n'.join(unified_diff(orig.get(key,'').splitlines(),edit.get(key,'').splitlines(),lineterm=''))}
    return changes


def extract_document_text(path,limit=9000):
    p=Path(path)
    s=p.suffix.lower()
    try:
        if s=='.docx':
            from docx import Document
            doc=Document(p)
            text='\n'.join(x.text for x in doc.paragraphs if x.text.strip())
            for t in doc.tables:
                for row in t.rows:text+='\n'+' | '.join(c.text for c in row.cells)
        elif s=='.pdf':
            from pypdf import PdfReader
            reader=PdfReader(p)
            text='\n'.join((pg.extract_text() or '') for pg in reader.pages[:25])
        elif s=='.txt':text=p.read_text(encoding='utf-8',errors='replace')
        else:return None
    except Exception as e:raise ValueError('Unable to extract text: '+str(e)) from e
    return text[:limit].strip()
