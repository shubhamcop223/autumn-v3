"""Autumn — integrated LOCAL fictional-data preview, not clinical software."""
from __future__ import annotations
import sys
import json
import traceback
from pathlib import Path
from datetime import date
from html import escape

from PySide6.QtCore import Qt, QDate, QUrl
from PySide6.QtGui import QFont, QDesktopServices, QPixmap
from PySide6.QtWidgets import (
    QApplication,QMainWindow,QWidget,QFrame,QLabel,QLineEdit,QTextEdit,QTextBrowser,QComboBox,
    QPushButton,QListWidget,QStackedWidget,QVBoxLayout,QHBoxLayout,QGridLayout,QFormLayout,
    QGroupBox,QTableWidget,QTableWidgetItem,QHeaderView,QSplitter,QScrollArea,QDateEdit,
    QSpinBox,QCheckBox,QMessageBox,QFileDialog,QInputDialog,QDialog,QDialogButtonBox,
    QTabWidget,QStatusBar,QAbstractItemView)

import store as db
import report_tools as rep
from theme import STYLE

ROOT=Path(__file__).resolve().parent
ROLES=['Resident (demo)','Consultant (demo)','Receptionist (demo)']
MEAS=rep.MEASURE_KEYS


def label(text,kind=None):
    l=QLabel(text);l.setWordWrap(True)
    if kind:l.setObjectName(kind)
    return l

def btn(text,callback=None,secondary=False):
    b=QPushButton(text)
    if secondary:b.setProperty('secondary',True)
    if callback:b.clicked.connect(callback)
    return b

def line(placeholder=''):
    w=QLineEdit();w.setPlaceholderText(placeholder);w.setMinimumHeight(36);return w

def area(placeholder='',height=100):
    w=QTextEdit();w.setPlaceholderText(placeholder);w.setMinimumHeight(height);return w

def field(form,text,widget):
    lbl=label(text);lbl.setMinimumWidth(158);form.addRow(lbl,widget)

def card_box():
    f=QFrame();f.setObjectName('Card');return f

class Autumn(QMainWindow):
    def __init__(self):
        super().__init__()
        db.init();db.seed_fictional()
        self.active=None;self.loading=False;self.active_template=None
        self.setWindowTitle('Autumn | Nuclear Medicine Reporting · FICTIONAL DATA DEMO')
        self.resize(1480,875);self.setMinimumSize(1000,680)
        self.setStyleSheet(STYLE)
        container=QWidget();main=QHBoxLayout(container);main.setContentsMargins(0,0,0,0);main.setSpacing(0)
        self.nav=QListWidget();self.nav.setObjectName('Sidebar');self.nav.setFixedWidth(218)
        self.nav.addItems(['Overview','Patient registration','Patient worklist','Reporting studio','Template library',
                           'Clinical documents','DICOM explorer','Consultant review','User guide'])
        main.addWidget(self.nav)
        content=QWidget();col=QVBoxLayout(content);col.setContentsMargins(22,17,22,12);col.setSpacing(15)
        bar=QHBoxLayout();brand=label('Autumn','Brand');bar.addWidget(brand)
        sub=label('  /  Nuclear Medicine Reporting  ·  Local demo','Muted');bar.addWidget(sub)
        bar.addStretch()
        bar.addWidget(label('Preview role:','Muted'))
        self.role=QComboBox();self.role.addItems(ROLES);self.role.setMinimumWidth(185);bar.addWidget(self.role)
        col.addLayout(bar)
        note=label('FICTIONAL DATA ONLY · Prototype role selection is NOT authentication · Never enter real patient data.','Muted')
        note.setStyleSheet('background:#fff1db;color:#805823;padding:10px;border-radius:8px;')
        col.addWidget(note)
        self.stack=QStackedWidget()
        col.addWidget(self.stack,1)
        main.addWidget(content,1)
        self.setCentralWidget(container)
        self.setStatusBar(QStatusBar(self));self.statusBar().showMessage('Autumn v3 · Local fictional-data preview')
        self.stack.addWidget(self.overview_page())
        self.stack.addWidget(self.registration_page())
        self.stack.addWidget(self.worklist_page())
        self.stack.addWidget(self.reporting_page())
        self.stack.addWidget(self.templates_page())
        self.stack.addWidget(self.documents_page())
        self.stack.addWidget(self.dicom_page())
        self.stack.addWidget(self.review_page())
        self.stack.addWidget(self.guide_page())
        self.nav.currentRowChanged.connect(self.navigate)
        self.nav.setCurrentRow(0)
        self.refresh_all()

    def alert(self,title,err):QMessageBox.warning(self,title,str(err))
    def ok(self,title,message):QMessageBox.information(self,title,str(message))
    def role_name(self):return self.role.currentText()
    def navigate(self,index):
        if index<0:return
        self.stack.setCurrentIndex(index)
        if index==0:self.refresh_overview()
        if index==2:self.refresh_worklist()
        if index==4:self.refresh_template_list()
        if index==5:self.refresh_documents()
        if index==7:self.refresh_reviews()

    def overview_page(self):
        page=QWidget();v=QVBoxLayout(page);v.setSpacing(17)
        v.addWidget(label('Your reporting workspace','Title'))
        v.addWidget(label('A single place for registration, scan-specific reports, revisions and Word exports. All records below are fictional.','Muted'))
        stats=QHBoxLayout();self.count_labels={}
        for key,caption in [('patients','Patients'),('visits','Visits'),('Draft','Drafts'),('Ready for Review','Awaiting review')]:
            c=card_box();cl=QVBoxLayout(c);cl.setContentsMargins(18,16,18,17)
            count=label('0','Count');cl.addWidget(count);cl.addWidget(label(caption,'Muted'))
            stats.addWidget(c);self.count_labels[key]=count
        v.addLayout(stats)
        v.addWidget(label('Recent visits','Section'))
        self.recent=QTableWidget(0,5);self.recent.setHorizontalHeaderLabels(['NM number','Patient','Scan','Date','Status'])
        self.setup_table(self.recent)
        v.addWidget(self.recent,1)
        row=QHBoxLayout();row.addWidget(btn('Register fictional visit',lambda:self.nav.setCurrentRow(1)))
        row.addWidget(btn('Open patient worklist',lambda:self.nav.setCurrentRow(2),True));row.addStretch()
        v.addLayout(row)
        return page

    def refresh_overview(self):
        s=db.stats()
        for key,w in self.count_labels.items():w.setText(str(s.get(key,0)))
        recent=db.all_visits()[:12];self.recent.setRowCount(len(recent))
        for i,r in enumerate(recent):
            for j,k in enumerate(('nm','name','scan','exam_date','status')):
                self.recent.setItem(i,j,QTableWidgetItem(str(r[k])))

    def registration_page(self):
        page=QWidget();v=QVBoxLayout(page);v.setSpacing(13)
        v.addWidget(label('Patient registration','Title'))
        v.addWidget(label('Enter a visit and its manual clinical history. NM remains associated with the patient; CR may differ per visit.','Muted'))
        scroll=QScrollArea();scroll.setWidgetResizable(True);inside=QWidget();iv=QVBoxLayout(inside)
        g=QGroupBox('Patient and examination');form=QFormLayout(g);form.setSpacing(11)
        self.reg_nm=line('NM number — stable per patient');self.reg_cr=line('Current CR number')
        self.reg_name=line('Fictional patient name');self.reg_age=QSpinBox();self.reg_age.setRange(0,120);self.reg_age.setValue(40)
        self.reg_sex=QComboBox();self.reg_sex.addItems(['Female','Male','Other','Not recorded'])
        self.reg_date=QDateEdit();self.reg_date.setCalendarPopup(True);self.reg_date.setDate(QDate.currentDate());self.reg_date.setDisplayFormat('dd MMM yyyy')
        self.reg_scan=QComboBox();self.reg_scan.addItems(db.SCAN_TYPES)
        for k,w in [('NM number',self.reg_nm),('CR number',self.reg_cr),('Patient name',self.reg_name),('Age (years)',self.reg_age),
                    ('Sex',self.reg_sex),('Examination date',self.reg_date),('Scan type',self.reg_scan)]:field(form,k,w)
        iv.addWidget(g)
        g2=QGroupBox('History entered from the paper case sheet');p=QVBoxLayout(g2)
        self.reg_history=area('Manually transcribe relevant clinical history (demo text only).',135)
        p.addWidget(self.reg_history);iv.addWidget(g2)
        iv.addWidget(label('Upload prior CT, MRI, USG or other reports from Clinical documents after saving this visit. Do not upload handwritten case sheets.','Muted'))
        iv.addStretch();scroll.setWidget(inside);v.addWidget(scroll,1)
        row=QHBoxLayout();row.addWidget(btn('Save fictional visit',self.register));row.addWidget(btn('View worklist',lambda:self.nav.setCurrentRow(2),True));row.addStretch();v.addLayout(row)
        return page

    def register(self):
        try:
            vid=db.register(self.reg_nm.text(),self.reg_cr.text(),self.reg_name.text(),self.reg_age.value(),
                            self.reg_sex.currentText(),self.reg_date.date().toString('yyyy-MM-dd'),
                            self.reg_scan.currentText(),self.reg_history.toPlainText())
            self.ok('Visit registered',f'Saved fictional visit #{vid}. Open it from the worklist to begin reporting.')
            self.refresh_all();self.nav.setCurrentRow(2)
        except Exception as e:self.alert('Registration not saved',e)

    def setup_table(self,table):
        table.setAlternatingRowColors(True)
        table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        table.verticalHeader().setVisible(False);table.verticalHeader().setDefaultSectionSize(38)
        table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        table.horizontalHeader().setStretchLastSection(True)

    def worklist_page(self):
        page=QWidget();v=QVBoxLayout(page);v.setSpacing(13)
        v.addWidget(label('Patient worklist','Title'))
        v.addWidget(label('Find patient visits by NM / CR / name; filter by scan or status. Double-click to open a report.','Muted'))
        row=QHBoxLayout();self.search=line('Search NM number, CR number or patient')
        self.scan_filter=QComboBox();self.scan_filter.addItems(['All scans']+db.SCAN_TYPES)
        self.status_filter=QComboBox();self.status_filter.addItems(['All statuses']+db.STATUS)
        row.addWidget(self.search,5);row.addWidget(self.scan_filter,3);row.addWidget(self.status_filter,2)
        row.addWidget(btn('Refresh',self.refresh_worklist,True));v.addLayout(row)
        self.worklist=QTableWidget(0,9)
        self.worklist.setHorizontalHeaderLabels(['ID','NM number','Patient','CR number','Age','Sex','Date','Scan type','Status'])
        self.setup_table(self.worklist);self.worklist.setColumnHidden(0,True)
        for col,width in {1:135,2:175,3:140,4:55,5:90,6:115,7:230}.items():self.worklist.setColumnWidth(col,width)
        self.worklist.cellDoubleClicked.connect(lambda *_:self.open_selected())
        v.addWidget(self.worklist,1)
        row=QHBoxLayout();row.addWidget(btn('Open selected visit →',self.open_selected))
        row.addWidget(btn('Documents for this visit',self.open_selected_documents,True));row.addStretch();v.addLayout(row)
        self.search.textChanged.connect(self.refresh_worklist)
        self.scan_filter.currentTextChanged.connect(self.refresh_worklist)
        self.status_filter.currentTextChanged.connect(self.refresh_worklist)
        return page

    def refresh_worklist(self,*_):
        if not hasattr(self,'worklist'):return
        records=db.all_visits(self.search.text(),self.scan_filter.currentText(),self.status_filter.currentText())
        self.worklist.setRowCount(len(records))
        for i,r in enumerate(records):
            for j,k in enumerate(('visit_id','nm','name','cr','age','sex','exam_date','scan','status')):
                self.worklist.setItem(i,j,QTableWidgetItem(str(r[k])))

    def selected_visit_id(self):
        i=self.worklist.currentRow()
        if i<0:return None
        cell=self.worklist.item(i,0)
        return int(cell.text()) if cell else None

    def open_selected(self):
        vid=self.selected_visit_id()
        if not vid:self.alert('Select patient','Select a row in the worklist first.');return
        self.load_visit(vid);self.nav.setCurrentRow(3)

    def open_selected_documents(self):
        vid=self.selected_visit_id()
        if not vid:self.alert('Select patient','Select a row in the worklist first.');return
        self.load_visit(vid);self.nav.setCurrentRow(5)

    def reporting_page(self):
        page=QWidget();outer=QVBoxLayout(page);outer.setSpacing(10)
        row=QHBoxLayout();row.addWidget(label('Reporting studio','Title'))
        row.addStretch();row.addWidget(btn('Back to worklist',lambda:self.nav.setCurrentRow(2),True));outer.addLayout(row)
        self.patient_banner=label('Open a visit from the worklist to start.','Muted');outer.addWidget(self.patient_banner)
        history_row=QHBoxLayout();self.history_note=label('Registration history: —','Muted');self.history_note.setMinimumWidth(260)
        history_row.addWidget(self.history_note,1);history_row.addWidget(btn('Copy history to indication',self.copy_history,True));outer.addLayout(history_row)
        split=QSplitter(Qt.Orientation.Horizontal)
        scroll=QScrollArea();scroll.setWidgetResizable(True)
        left=QWidget();lv=QVBoxLayout(left);lv.setContentsMargins(3,6,8,18);lv.setSpacing(12)
        settings=QGroupBox('Template & actual acquisition');form=QFormLayout(settings)
        self.tpl_select=QComboBox();self.tpl_select.currentIndexChanged.connect(self.on_template_selected)
        self.detectors=QComboBox();self.detectors.addItems(['1','2','Other / not recorded'])
        self.duration=QSpinBox();self.duration.setRange(0,480);self.duration.setValue(20);self.duration.setSuffix(' min')
        self.furo=QComboBox();self.furo.addItems(['Not specified','F0','F+10','F+20','Other','Not applicable'])
        for k,w in [('Departmental template',self.tpl_select),('Detector count',self.detectors),
                    ('Acquisition duration',self.duration),('Furosemide protocol',self.furo)]:field(form,k,w)
        lv.addWidget(settings)
        self.indication=area('Clinical indication — enter and verify before report submission',110)
        self.procedure=area('Document procedure as actually performed',130)
        self.findings=area('Edit template text. Verify statements against the actual images.',175)
        self.impression=area('Start blank. Write a patient-specific clinical conclusion.',115)
        for title,w in [('Clinical indication',self.indication),('Procedure · editable',self.procedure)]:
            group=QGroupBox(title);x=QVBoxLayout(group);x.addWidget(w);lv.addWidget(group)
        meas=QGroupBox('Renal quantitative measurements · independently verified');mf=QFormLayout(meas)
        self.inputs={};self.meas_labels={}
        for key in MEAS:
            w=line('Blank if unavailable');self.inputs[key]=w
            title=QLabel(key);self.meas_labels[key]=title;title.setMinimumWidth(200)
            mf.addRow(title,w)
        lv.addWidget(meas)
        lv.addWidget(label('For non-renal scans, quantitative fields are hidden. Never enter zero to represent a missing measurement.','Muted'))
        found=QGroupBox('Findings · editable template text');fv=QVBoxLayout(found);fv.addWidget(self.findings)
        frow=QHBoxLayout();frow.addWidget(btn('Clear findings',self.findings.clear,True))
        frow.addWidget(btn('Restore template findings',self.restore_findings,True));fv.addLayout(frow)
        lv.addWidget(found)
        imp=QGroupBox('Impression · always blank on a new report');iv=QVBoxLayout(imp);iv.addWidget(self.impression)
        prow=QHBoxLayout();self.phrase=QComboBox();self.phrase.setMinimumWidth(160)
        prow.addWidget(self.phrase,1);prow.addWidget(btn('Insert editable phrase',self.insert_phrase,True));iv.addLayout(prow)
        lv.addWidget(imp)
        checks=QGroupBox('Resident verification');cv=QVBoxLayout(checks)
        self.ind_ok=QCheckBox('I reviewed the indication against the supplied clinical history/documents')
        self.find_ok=QCheckBox('I reviewed the findings against the processed scan')
        cv.addWidget(self.ind_ok);cv.addWidget(self.find_ok)
        self.check_note=label('Open a visit to see readiness checks.','Muted');cv.addWidget(self.check_note)
        lv.addWidget(checks)
        tools=QHBoxLayout();tools.addWidget(btn('Save draft',self.save_draft))
        tools.addWidget(btn('Check report',self.check_report,True));lv.addLayout(tools)
        actions=QHBoxLayout();actions.addWidget(btn('Export Word (.docx)',self.export_word))
        actions.addWidget(btn('Import consultant edits',self.import_word,True));lv.addLayout(actions)
        lv.addWidget(btn('Submit for consultant review →',self.submit_review,True))
        lv.addWidget(label('No real approval is possible: role switching is for demonstration only.','Muted'))
        lv.addStretch();scroll.setWidget(left);split.addWidget(scroll)
        pane=QWidget();pv=QVBoxLayout(pane);pv.setContentsMargins(8,8,2,8)
        pv.addWidget(label('Live report preview','Section'))
        pv.addWidget(label('Readable preview; Word export can use a separately configured placeholder layout.','Muted'))
        self.preview=QTextBrowser();self.preview.setOpenExternalLinks(False)
        self.preview.setStyleSheet('QTextBrowser{background:white;border:1px solid #dbe4ed;border-radius:11px;padding:6px;color:#213149;}')
        pv.addWidget(self.preview,1);split.addWidget(pane);split.setSizes([690,690]);split.setChildrenCollapsible(False)
        outer.addWidget(split,1)
        # Form events update live preview immediately; saves remain explicit.
        for w in (self.indication,self.procedure,self.findings,self.impression):w.textChanged.connect(self.update_preview)
        for w in self.inputs.values():w.textChanged.connect(self.update_preview)
        for w in (self.detectors,self.furo):w.currentTextChanged.connect(self.update_preview)
        self.duration.valueChanged.connect(self.update_preview)
        for w in (self.ind_ok,self.find_ok):w.stateChanged.connect(self.update_preview)
        return page

    def load_visit(self,vid):
        item=db.visit(vid)
        if not item:return
        self.active=item
        self.loading=True
        self.patient_banner.setText(f"{item['name']}  ·  NM {item['nm']}  ·  CR {item['cr']}  ·  {item['scan']}  ·  {item['exam_date']}")
        h=item.get('history') or 'No history entered.'
        self.history_note.setText('Registration history: '+h[:450])
        self.tpl_select.blockSignals(True);self.tpl_select.clear()
        for t in db.templates(item['scan']):self.tpl_select.addItem(t['name'],t['id'])
        self.tpl_select.blockSignals(False)
        existing=db.report(vid)
        if existing and existing.get('template_id'):
            idx=self.tpl_select.findData(existing['template_id'])
            if idx>=0:self.tpl_select.setCurrentIndex(idx)
        self.active_template=db.template(self.tpl_select.currentData()) if self.tpl_select.currentData() else None
        t=self.active_template or {}
        for w in (self.indication,self.procedure,self.findings,self.impression):w.clear()
        self.procedure.setPlainText(t.get('procedure_text',''))
        self.findings.setPlainText(t.get('findings',''))
        self.duration.setValue(20);self.detectors.setCurrentIndex(0)
        self.furo.setCurrentText(t.get('furo','Not specified'))
        self.ind_ok.setChecked(False);self.find_ok.setChecked(False)
        for w in self.inputs.values():w.clear()
        if existing:
            self.indication.setPlainText(existing['indication'])
            self.procedure.setPlainText(existing['procedure_text'])
            self.findings.setPlainText(existing['findings'])
            self.impression.setPlainText(existing['impression'])
            p=existing.get('parameters',{})
            self.detectors.setCurrentText(str(p.get('detectors','1')))
            self.duration.setValue(int(p.get('minutes',20) or 0))
            self.furo.setCurrentText(str(p.get('furosemide','Not specified')))
            for k,w in self.inputs.items():w.setText(str(p.get(k,'') or ''))
            self.ind_ok.setChecked(bool(existing['indication_verified']))
            self.find_ok.setChecked(bool(existing['findings_verified']))
        self.configure_meas()
        self.configure_phrases()
        locked=bool(existing and existing['status'] in ('Approved (Demo)','Printed (Demo)','Dispatched (Demo)'))
        self.lock_editor(locked)
        self.loading=False
        self.update_preview()
        self.refresh_documents()
        self.refresh_reviews()
        self.statusBar().showMessage(f'Visit #{vid} opened · status: {existing["status"] if existing else "Pending"}')

    def lock_editor(self,locked):
        for w in (self.indication,self.procedure,self.findings,self.impression):w.setReadOnly(locked)
        for w in self.inputs.values():w.setReadOnly(locked)
        for w in (self.tpl_select,self.detectors,self.duration,self.furo,self.ind_ok,self.find_ok):w.setEnabled(not locked)

    def configure_meas(self):
        if not self.active:return
        scan=self.active['scan'];renal=('EC Renogram' in scan or 'DTPA Renogram' in scan or 'DMSA Scan' in scan)
        static='DMSA' in scan
        for k,w in self.inputs.items():
            show=renal and (not static or 'split function' in k)
            w.setVisible(show);self.meas_labels[k].setVisible(show)
            if 'clearance' in k:
                side='Right' if k.startswith('Right') else 'Left'
                self.meas_labels[k].setText(side+' '+('ERPF' if 'EC' in scan else 'GFR')+' (mL/min)')

    def configure_phrases(self):
        self.phrase.clear();self.phrase.addItem('Choose phrase — insert editable text','')
        for text in (self.active_template or {}).get('phrases',[]):self.phrase.addItem(text[:95],text)

    def on_template_selected(self,*_):
        if self.loading or not self.active:return
        t=db.template(self.tpl_select.currentData())
        if not t:return
        self.active_template=t
        self.procedure.setPlainText(t['procedure_text'])
        self.findings.setPlainText(t['findings'])
        self.furo.setCurrentText(t['furo'])
        self.find_ok.setChecked(False)
        self.configure_phrases();self.update_preview()
        self.statusBar().showMessage('Template changed. Verify all text and save before leaving the report.')

    def restore_findings(self):
        if self.active_template:
            self.findings.setPlainText(self.active_template.get('findings',''))
            self.find_ok.setChecked(False)

    def insert_phrase(self):
        text=self.phrase.currentData()
        if text:
            current=self.impression.toPlainText().strip()
            self.impression.setPlainText((current+'\n' if current else '')+text)

    def copy_history(self):
        if not self.active:return self.alert('Select patient','Select a patient visit first.')
        text=self.active.get('history','').strip()
        if not text:return self.alert('No history','No manual history entered at registration.')
        if self.indication.toPlainText().strip():
            ans=QMessageBox.question(self,'Replace indication?','Replace current indication with manually entered clinical history?')
            if ans!=QMessageBox.StandardButton.Yes:return
        self.indication.setPlainText(text);self.ind_ok.setChecked(False)

    def parameters(self):
        out={k:w.text().strip() for k,w in self.inputs.items()}
        out.update(detectors=self.detectors.currentText(),minutes=self.duration.value(),furosemide=self.furo.currentText())
        return out

    def fields_data(self):
        return {'indication':self.indication.toPlainText(),'procedure':self.procedure.toPlainText(),
                'findings':self.findings.toPlainText(),'impression':self.impression.toPlainText(),
                'params':self.parameters(),'indication_verified':self.ind_ok.isChecked(),
                'findings_verified':self.find_ok.isChecked()}

    def update_preview(self,*_):
        if self.loading or not hasattr(self,'preview'):return
        fields=self.fields_data()
        self.preview.setHtml(rep.preview_html(self.active,fields,(self.active_template or {}).get('name','')))
        if self.active:
            issues=rep.issues(self.active,fields)
            self.check_note.setText(f'{len(issues)} pre-review warning(s). Click Check report for details.' if issues else
                                    'All automated checks passed; clinical review still required.')

    def ensure_visit(self):
        if not self.active:
            self.alert('No patient selected','Open a visit from the patient worklist first.')
            return False
        return True

    def write_draft(self,notice=True):
        if not self.ensure_visit():return None
        f=self.fields_data()
        try:
            if self.role_name()=='Consultant (demo)' and (db.report(self.active['visit_id']) or {}).get('status')=='Ready for Review':
                version=db.consultant_edit(self.active['visit_id'],self.tpl_select.currentData(),f['indication'],
                                            f['procedure'],f['findings'],f['impression'],f['params'],
                                            f['indication_verified'],f['findings_verified'])
            else:
                version=db.save_report(self.active['visit_id'],self.tpl_select.currentData(),f['indication'],
                                       f['procedure'],f['findings'],f['impression'],f['params'],
                                       f['indication_verified'],f['findings_verified'],actor=self.role_name())
            self.refresh_worklist();self.refresh_reviews();self.refresh_overview()
            if notice:self.ok('Draft saved',f'Report version {version} saved with revision history.')
            return version
        except Exception as e:
            self.alert('Unable to save',e);return None

    def save_draft(self):self.write_draft()

    def check_report(self):
        if not self.ensure_visit():return
        checks=rep.issues(self.active,self.fields_data())
        self.ok('Report readiness',('Check the following:\n\n• '+'\n• '.join(checks)) if checks else
                'No automated checklist issues found. Interpretation and consultant clinical review still required.')

    def submit_review(self):
        if not self.ensure_visit():return
        issues=rep.issues(self.active,self.fields_data())
        if issues:
            self.alert('Not ready for review','Resolve these items first:\n\n• '+'\n• '.join(issues));return
        if self.role_name()!='Resident (demo)':
            return self.alert('Role demo','Switch to Resident (demo) to submit a report.')
        version=self.write_draft(notice=False)
        if version is None:return
        try:
            db.change_status(self.active['visit_id'],'Ready for Review',self.role_name(),'Submitted by resident (demo).')
            self.ok('Submitted','Report added to consultant review queue.');self.refresh_all()
        except Exception as e:self.alert('Submission failed',e)

    def export_word(self):
        if not self.ensure_visit():return
        fields=self.fields_data();checks=rep.issues(self.active,fields)
        if checks:
            decision=QMessageBox.question(self,'Incomplete demonstration report',
               'There are '+str(len(checks))+' checklist warnings. Export a clearly marked fictional demo draft anyway?')
            if decision!=QMessageBox.StandardButton.Yes:return
        # If report is approved, do not rewrite it; export currently loaded approved snapshot.
        stored=db.report(self.active['visit_id'])
        if not stored or stored['status'] not in ('Approved (Demo)','Printed (Demo)','Dispatched (Demo)'):
            ver=self.write_draft(notice=False)
            if ver is None:return
        else:ver=stored['version']
        filename=f"DEMO_Autumn_{self.active['nm']}_Visit{self.active['visit_id']}.docx"
        path,_=QFileDialog.getSaveFileName(self,'Export fictional Word report',str(Path.home()/filename),'Word (*.docx)')
        if not path:return
        try:
            rep.build_word(path,self.active,fields,(self.active_template or {}).get('name',''),
                           (self.active_template or {}).get('layout_path'),ver)
            db.export_logged(self.active['visit_id'],ver,path)
            self.ok('Word exported','Editable fictional Word report saved. It is watermarked DEMO, not a clinical report.\n\n'+path)
        except Exception as e:self.alert('Word export failed',e)

    def import_word(self):
        if not self.ensure_visit():return
        previous=db.last_export(self.active['visit_id'])
        if not previous or not Path(previous['file_path']).is_file():
            self.alert('Missing original','First export a Word document from Autumn and keep the original file.');return
        current_saved=db.report(self.active['visit_id'])
        if current_saved and current_saved['version']!=previous['report_version']:
            self.alert('Export is outdated','The report has changed since that Word file was exported. Export the current version again before importing corrections.');return
        path,_=QFileDialog.getOpenFileName(self,'Select consultant-edited Word document',str(Path.home()),'Word (*.docx)')
        if not path:return
        if Path(path).resolve()==Path(previous['file_path']).resolve():
            self.alert('Select corrected copy','Save the consultant-edited document under a different filename first.');return
        try:changes=rep.compare_word(previous['file_path'],path,self.active['visit_id'])
        except Exception as e:self.alert('Cannot automatically reconcile edits',e);return
        if not changes:return self.ok('No differences','No editable report section changes detected.')
        report=db.report(self.active['visit_id'])
        if report and report['status'] in ('Approved (Demo)','Printed (Demo)','Dispatched (Demo)'):
            return self.alert('Report locked','Imported corrections cannot change an already approved report.')
        dialog=QDialog(self);dialog.setWindowTitle('Compare Word corrections (section-by-section)');dialog.resize(850,660)
        dv=QVBoxLayout(dialog);dv.addWidget(label('Review each changed section. Checked sections will replace current editable text; quantitative values remain untouched.','Muted'))
        sc=QScrollArea();sc.setWidgetResizable(True);inside=QWidget();sv=QVBoxLayout(inside);accepted={}
        for k,d in changes.items():
            group=QGroupBox(k);gv=QVBoxLayout(group)
            cb=QCheckBox('Accept this corrected section');accepted[k]=cb;gv.addWidget(cb)
            text=QTextEdit();text.setPlainText('BEFORE:\n'+d['original']+'\n\nAFTER:\n'+d['edited']);text.setReadOnly(True)
            text.setMinimumHeight(140);gv.addWidget(text)
            sv.addWidget(group)
        sv.addStretch();sc.setWidget(inside);dv.addWidget(sc)
        buttons=QDialogButtonBox(QDialogButtonBox.StandardButton.Ok|QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(dialog.accept);buttons.rejected.connect(dialog.reject);dv.addWidget(buttons)
        if dialog.exec()!=QDialog.DialogCode.Accepted:return
        selected=[k for k,box in accepted.items() if box.isChecked()]
        if not selected:return
        target={'INDICATION':self.indication,'PROCEDURE':self.procedure,'FINDINGS':self.findings,'IMPRESSION':self.impression}
        for k in selected:target[k].setPlainText(changes[k]['edited'])
        if 'INDICATION' in selected:self.ind_ok.setChecked(False)
        if 'FINDINGS' in selected:self.find_ok.setChecked(False)
        f=self.fields_data()
        try:
            version=db.stage_word_corrections(self.active['visit_id'],self.tpl_select.currentData(),
                f['indication'],f['procedure'],f['findings'],f['impression'],f['params'],
                f['indication_verified'],f['findings_verified'],selected,self.role_name())
            self.refresh_all()
            self.ok('Corrections staged',f'Saved unapproved version {version}. Status: Changes Requested.\n'
                'Measurements were not modified. The corrected draft requires renewed consultant review.')
        except Exception as e:self.alert('Could not stage corrections',e)

    def templates_page(self):
        page=QWidget();v=QVBoxLayout(page);v.setSpacing(10)
        v.addWidget(label('Template library','Title'))
        v.addWidget(label('Edit departmental wording locally. Built-in texts are non-clinical placeholders — replace with your verified procedures.','Muted'))
        top=QHBoxLayout();self.library_combo=QComboBox();self.library_combo.currentIndexChanged.connect(self.select_template_library)
        top.addWidget(self.library_combo,1)
        top.addWidget(btn('Duplicate template',self.duplicate_template,True));v.addLayout(top)
        scroll=QScrollArea();scroll.setWidgetResizable(True);inside=QWidget();iv=QVBoxLayout(inside)
        group=QGroupBox('Template details');form=QFormLayout(group)
        self.lib_name=line();self.lib_scan=line();self.lib_scan.setReadOnly(True)
        self.lib_procedure=area('Standard procedure text for this scan',150)
        self.lib_findings=area('Editable template findings',150)
        self.lib_phrases=area('One editable impression phrase per line',105)
        self.lib_layout=line('Optional .docx path with {{PLACEHOLDERS}}')
        for k,w in [('Template name',self.lib_name),('Scan type',self.lib_scan),('Procedure',self.lib_procedure),
                    ('Findings starter',self.lib_findings),('Impression phrase library',self.lib_phrases),
                    ('Word layout (.docx)',self.lib_layout)]:field(form,k,w)
        iv.addWidget(group)
        row=QHBoxLayout();row.addWidget(btn('Browse Word layout',self.pick_layout,True))
        row.addWidget(btn('Use demo layout',self.set_demo_layout,True));row.addWidget(btn('Save template',self.save_template));iv.addLayout(row)
        iv.addWidget(label('Use a DE-IDENTIFIED departmental template with {{INDICATION}}, {{PROCEDURE}}, {{FINDINGS}}, {{IMPRESSION}}, and patient header placeholders. Direct export from unmarked patient-specific Word files is deliberately blocked.','Muted'))
        iv.addStretch();scroll.setWidget(inside);v.addWidget(scroll,1)
        return page

    def refresh_template_list(self):
        if not hasattr(self,'library_combo'):return
        current=self.library_combo.currentData()
        self.library_combo.blockSignals(True);self.library_combo.clear()
        for t in db.templates():self.library_combo.addItem(t['name']+'  |  '+t['scan'],t['id'])
        self.library_combo.blockSignals(False)
        if current:
            idx=self.library_combo.findData(current)
            if idx>=0:self.library_combo.setCurrentIndex(idx)
        self.select_template_library()

    def select_template_library(self,*_):
        tid=self.library_combo.currentData()
        if not tid:return
        t=db.template(tid)
        if not t:return
        self.lib_name.setText(t['name']);self.lib_scan.setText(t['scan'])
        self.lib_procedure.setPlainText(t['procedure_text'])
        self.lib_findings.setPlainText(t['findings'])
        self.lib_phrases.setPlainText('\n'.join(t['phrases']))
        self.lib_layout.setText(t.get('layout_path') or '')

    def duplicate_template(self):
        tid=self.library_combo.currentData()
        if not tid:return
        name,ok=QInputDialog.getText(self,'Duplicate template','New template name:')
        if ok and name.strip():
            try:
                new_id=db.create_template(name,self.lib_scan.text(),tid)
                self.refresh_template_list()
                idx=self.library_combo.findData(new_id)
                if idx>=0:self.library_combo.setCurrentIndex(idx)
            except Exception as e:self.alert('Cannot duplicate',e)

    def pick_layout(self):
        path,_=QFileDialog.getOpenFileName(self,'Select an edited tokenized Word layout',str(ROOT),'Word (*.docx)')
        if path:self.lib_layout.setText(path)

    def set_demo_layout(self):
        path=ROOT/'examples'/'Autumn_Blank_Layout.docx'
        if not path.exists():rep.make_placeholder_layout(path)
        self.lib_layout.setText(str(path))

    def save_template(self):
        tid=self.library_combo.currentData()
        if not tid:return
        try:
            db.update_template(tid,self.lib_name.text(),self.lib_procedure.toPlainText(),self.lib_findings.toPlainText(),
                               [p.strip() for p in self.lib_phrases.toPlainText().splitlines() if p.strip()],
                               self.lib_layout.text().strip())
            self.ok('Template saved','Template library updated. Reopen an unsaved report to load the changed template.')
            self.refresh_template_list()
        except Exception as e:self.alert('Template update failed',e)

    def documents_page(self):
        page=QWidget();v=QVBoxLayout(page);v.setSpacing(10)
        v.addWidget(label('Clinical documents','Title'))
        self.doc_banner=label('Select a visit in the worklist first.','Muted');v.addWidget(self.doc_banner)
        row=QHBoxLayout();row.addWidget(btn('Attach clinical report',self.upload_doc))
        row.addWidget(btn('Open document',self.open_document,True));row.addWidget(btn('Extract local document text',self.extract_document,True));row.addWidget(btn('AI text + indication draft',self.ai_document,True));row.addStretch();v.addLayout(row)
        self.docs_table=QTableWidget(0,4)
        self.docs_table.setHorizontalHeaderLabels(['ID','Document label','Original filename','Attached on'])
        self.docs_table.setColumnHidden(0,True);self.setup_table(self.docs_table)
        self.docs_table.setMaximumHeight(225);v.addWidget(self.docs_table)
        v.addWidget(label('Document text preview (NOT AI interpretation)','Section'))
        self.doc_preview=QTextEdit();self.doc_preview.setReadOnly(True)
        self.doc_preview.setPlaceholderText('DOCX, text-based PDF and TXT can be previewed. Scanned image PDFs need OCR, which is not included.');v.addWidget(self.doc_preview,1)
        row=QHBoxLayout();row.addWidget(btn('Copy selected text to indication',self.copy_doc_to_indication,True));row.addStretch();v.addLayout(row)
        v.addWidget(label('Only fictional or de-identified materials. AI processing is optional and requires explicit confirmation; otherwise documents remain local.','Muted'))
        return page

    def refresh_documents(self):
        if not hasattr(self,'docs_table'):return
        self.doc_banner.setText('Current examination: '+(f"{self.active['name']} · {self.active['scan']} · Visit {self.active['visit_id']}" if self.active else 'None selected'))
        docs=db.documents(self.active['visit_id']) if self.active else []
        self.docs_table.setRowCount(len(docs))
        for i,d in enumerate(docs):
            for j,k in enumerate(('id','label','filename','uploaded_at')):self.docs_table.setItem(i,j,QTableWidgetItem(str(d[k])))

    def selected_document(self):
        if not self.active:return None
        row=self.docs_table.currentRow()
        if row<0:return None
        cell=self.docs_table.item(row,0)
        if not cell:return None
        matches=[d for d in db.documents(self.active['visit_id']) if d['id']==int(cell.text())]
        return matches[0] if matches else None

    def upload_doc(self):
        if not self.ensure_visit():return
        path,_=QFileDialog.getOpenFileName(self,'Select prior clinical report',str(Path.home()),
            'Clinical documents (*.pdf *.docx *.txt *.png *.jpg *.jpeg)')
        if not path:return
        name,ok=QInputDialog.getText(self,'Document label','Describe this report (e.g. USG KUB):',text=Path(path).stem)
        if not ok:return
        try:
            db.attach_document(self.active['visit_id'],path,name.strip() or 'Clinical document')
            self.refresh_documents();self.ok('Attached','File copied into this fictional local demo dataset.')
        except Exception as e:self.alert('Upload failed',e)

    def open_document(self):
        d=self.selected_document()
        if not d:return self.alert('Select document','Choose an attachment from the table.')
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(db.FILES/d['stored_filename'])))

    def extract_document(self):
        d=self.selected_document()
        if not d:return self.alert('Select document','Choose an attachment from the table.')
        try:
            text=rep.extract_document_text(db.FILES/d['stored_filename'])
            if text is None:
                self.doc_preview.setPlainText('This file is a photograph or image. Automatic OCR is not included in the current prototype.')
            else:self.doc_preview.setPlainText(text or 'No selectable text found; scanned PDF may require OCR.')
        except Exception as e:self.alert('Cannot read document',e)

    def ai_document(self):
        d=self.selected_document()
        if not d:return self.alert('Select document','Choose an attachment first.')
        answer=QMessageBox.question(self,'External AI processing',
            'Send this document to the configured external AI provider? Use only materials approved for this service. The result must be checked against the original.',
            QMessageBox.Yes|QMessageBox.No,QMessageBox.No)
        if answer!=QMessageBox.Yes:return
        try:
            from ai_tools import summarize
            result=summarize(db.FILES/d['stored_filename'])
            self.doc_preview.setPlainText('UNVERIFIED AI DRAFT — select only reviewed indication text to copy.\n\n'
                +'EXTRACTED TEXT:\n'+result['extracted_text']+'\n\nSUGGESTED INDICATION:\n'+result['indication'])
        except Exception as e:self.alert('AI extraction unavailable',e)

    def copy_doc_to_indication(self):
        if not self.ensure_visit():return
        text=self.doc_preview.textCursor().selectedText().replace('\u2029','\n').strip()
        if not text:return self.alert('Select source text','Highlight the exact relevant wording in the document text preview first.')
        if len(text)>2000:return self.alert('Too much text','Select a shorter extract (under 2,000 characters).')
        old=self.indication.toPlainText().strip()
        self.indication.setPlainText(old+'\n'+text if old else text)
        self.ind_ok.setChecked(False)
        self.nav.setCurrentRow(3)

    def dicom_page(self):
        page=QWidget();v=QVBoxLayout(page);v.setSpacing(11)
        v.addWidget(label('Xeleris DICOM explorer','Title'))
        v.addWidget(label('Read-only experimental DICOM inspection. Only structured NUM measurements may be discoverable; image/screenshot exports often have none. No extraction is automatically trusted.','Muted'))
        row=QHBoxLayout();row.addWidget(btn('Choose DICOM file',self.open_dicom))
        row.addWidget(btn('Send selected value to measurement field',self.assign_candidate,True));row.addStretch();v.addLayout(row)
        self.dicom_info=QTextEdit();self.dicom_info.setReadOnly(True);self.dicom_info.setMaximumHeight(150)
        self.dicom_info.setPlainText('No DICOM loaded. Try a de-identified DICOM Structured Report (SR).')
        v.addWidget(self.dicom_info)
        self.dicom_candidates=QTableWidget(0,4);self.dicom_candidates.setHorizontalHeaderLabels(['Label (as exported)','Value','Unit','SR nesting'])
        self.setup_table(self.dicom_candidates);v.addWidget(self.dicom_candidates,1)
        row=QHBoxLayout();row.addWidget(label('Destination field:','Muted'))
        self.dicom_dest=QComboBox();self.dicom_dest.addItems(MEAS);row.addWidget(self.dicom_dest,1);row.addStretch();v.addLayout(row)
        v.addWidget(label('Before accepting a number: verify the patient, acquisition, units, side and value on the Xeleris workstation. DICOM network transfer is available through dicom_network.py; see DEPLOYMENT.md.','Muted'))
        self.dicom_image=QLabel('Image preview (not diagnostic)');self.dicom_image.setAlignment(Qt.AlignCenter)
        v.addWidget(self.dicom_image)
        self.dicom_frame=QSpinBox();self.dicom_frame.setPrefix('Frame: ');self.dicom_frame.valueChanged.connect(self.show_dicom_frame)
        v.addWidget(self.dicom_frame)
        self.dicom_meta={}
        self.dicom_path=None
        return page

    def show_dicom_frame(self, frame):
        if not self.dicom_path:return
        try:
            from dicom_tools import render_frame
            png, count=render_frame(self.dicom_path,frame)
            self.dicom_frame.blockSignals(True);self.dicom_frame.setRange(0,count-1);self.dicom_frame.setValue(frame);self.dicom_frame.blockSignals(False)
            pix=QPixmap();pix.loadFromData(png)
            self.dicom_image.setPixmap(pix.scaled(650,320,Qt.KeepAspectRatio,Qt.SmoothTransformation))
        except Exception as e:self.dicom_image.setText('Image preview unavailable: '+str(e))

    def open_dicom(self):
        path,_=QFileDialog.getOpenFileName(self,'Choose exported DICOM',str(Path.home()),'DICOM (*.dcm *.dicom);;All files (*)')
        if not path:return
        try:
            from dicom_tools import inspect_dicom
            self.dicom_meta, candidates=inspect_dicom(path)
            self.dicom_path=path
            self.show_dicom_frame(0)
            self.dicom_info.setPlainText('\n'.join(f'{k}: {v or "—"}' for k,v in self.dicom_meta.items()))
            self.dicom_candidates.setRowCount(len(candidates))
            for i,item in enumerate(candidates):
                for j,k in enumerate(('label','value','unit','depth')):
                    self.dicom_candidates.setItem(i,j,QTableWidgetItem(str(item[k])))
            if not candidates:self.ok('No structured measurements','No coded SR NUM values found. This can be normal for image-only DICOM exports; manually enter verified values.')
        except Exception as e:self.alert('DICOM could not be read',e)

    def assign_candidate(self):
        if not self.ensure_visit():return
        row=self.dicom_candidates.currentRow()
        if row<0:return self.alert('Select a value','Select an SR numeric measurement first.')
        labeltxt=self.dicom_candidates.item(row,0).text()
        value=self.dicom_candidates.item(row,1).text()
        unit=self.dicom_candidates.item(row,2).text()
        dest=self.dicom_dest.currentText()
        dicom_pid=(self.dicom_meta or {}).get('PatientID','')
        if dicom_pid and dicom_pid not in (self.active['nm'],self.active['cr']):
            result=QMessageBox.question(self,'Verify DICOM identity',
                f'DICOM Patient ID "{dicom_pid}" differs from NM/CR identifiers in the open visit.\n'
                'Only proceed if you have independently verified the patient and examination.')
            if result!=QMessageBox.StandardButton.Yes:return
        accept=QMessageBox.question(self,'Verify Xeleris measurement',
            f'Source concept: {labeltxt}\nNumeric value: {value} {unit}\nDestination: {dest}\n\n'
            'Have you independently verified laterality, units and measurement against the Xeleris display?')
        if accept!=QMessageBox.StandardButton.Yes:return
        self.inputs[dest].setText(value)
        db.log_review(self.active['visit_id'],self.role_name(),'Unverified DICOM candidate staged',
                      f'Source {labeltxt} {value} {unit} → {dest} (user verified, save draft separately)')
        self.nav.setCurrentRow(3)

    def review_page(self):
        page=QWidget();v=QVBoxLayout(page);v.setSpacing(10)
        v.addWidget(label('Consultant review & dispatch','Title'))
        v.addWidget(label('Demonstration workflow only. Changing the role selector is NOT secure login or genuine clinical approval.','Muted'))
        self.review_banner=label('Open a patient visit to inspect status and recorded corrections.','Section');v.addWidget(self.review_banner)
        self.review_status=label('—','Muted');v.addWidget(self.review_status)
        self.review_notes=QTextEdit();self.review_notes.setReadOnly(True);v.addWidget(self.review_notes,1)
        self.review_comment=area('Verbal / paper / Word correction details to record (demo).',95)
        v.addWidget(label('Review or offline correction note','Section'));v.addWidget(self.review_comment)
        action=QHBoxLayout()
        action.addWidget(btn('Record offline correction',self.record_offline,True))
        action.addWidget(btn('Return for revision',lambda:self.move_status('Changes Requested'),True))
        action.addWidget(btn('Approve (demo)',lambda:self.move_status('Approved (Demo)')))
        v.addLayout(action)
        row=QHBoxLayout();row.addWidget(btn('Mark printed (demo)',lambda:self.move_status('Printed (Demo)'),True))
        row.addWidget(btn('Mark dispatched (demo)',lambda:self.move_status('Dispatched (Demo)'),True));row.addStretch();v.addLayout(row)
        v.addWidget(label('Consultant review of the final corrected version remains mandatory; a role dropdown is not identity verification.','Muted'))
        return page

    def refresh_reviews(self):
        if not hasattr(self,'review_notes'):return
        if not self.active:
            self.review_banner.setText('Open a patient visit first.');return
        r=db.report(self.active['visit_id']);status=r['status'] if r else 'Pending'
        self.review_banner.setText(f"{self.active['name']} · NM {self.active['nm']} · {self.active['scan']}")
        self.review_status.setText('Current status: '+status+(f" · Report version {r['version']}" if r else ''))
        items=[]
        for x in db.get_reviews(self.active['visit_id']):items.append(f"[{x['created_at']}] {x['actor']} · {x['kind']}\n{x['note']}")
        for x in db.get_revisions(self.active['visit_id'])[:8]:items.append(f"[{x['created_at']}] {x['actor']} · Version {x['version']}: {x['action']}")
        self.review_notes.setPlainText('\n\n'.join(items) if items else 'No review events yet.')

    def record_offline(self):
        if not self.ensure_visit():return
        text=self.review_comment.toPlainText().strip()
        if not text:return self.alert('Missing note','Write the verbal, paper or Word correction note first.')
        db.log_review(self.active['visit_id'],self.role_name(),'Offline review note (not approval)',text)
        self.review_comment.clear();self.refresh_reviews()

    def move_status(self,target):
        if not self.ensure_visit():return
        role=self.role_name()
        if target in ('Approved (Demo)','Changes Requested') and role!='Consultant (demo)':
            return self.alert('Select Consultant demo role','Switch to Consultant (demo) to exercise this demonstration action.')
        if target=='Dispatched (Demo)' and role!='Receptionist (demo)':
            return self.alert('Select Receptionist demo role','Dispatch tracking is under the Receptionist demo role.')
        try:
            db.change_status(self.active['visit_id'],target,role,self.review_comment.toPlainText().strip())
            self.review_comment.clear();self.refresh_all()
            if target=='Approved (Demo)':self.lock_editor(True)
            self.ok('Status updated',f'Visit marked {target}. This is a simulated workflow, not real clinical approval.')
        except Exception as e:self.alert('Cannot change status',e)

    def guide_page(self):
        page=QWidget();v=QVBoxLayout(page)
        v.addWidget(label('How to use Autumn','Title'))
        doc=QTextBrowser()
        doc.setHtml('''<div style="font-size:13px;line-height:1.6;color:#2d3e52">
        <h2>Start here</h2><p><b>1.</b> Register a fictional visit on the Patient registration page.<br>
        <b>2.</b> Open it from Patient worklist (double-click a row).<br>
        <b>3.</b> Choose a starting template, enter measurements, edit findings and write the impression.<br>
        <b>4.</b> Verify clinical text, save the draft and export an editable Word file.<br>
        <b>5.</b> Use Consultant review to simulate comments, requests for correction and approval.</p>
        <h2>Document reading</h2><p>Add fictional DOCX, TXT or text-based PDF reports from Clinical documents. Extract text locally and highlight relevant sentences. The system does <b>not</b> currently provide AI interpretation or OCR.</p>
        <h2>Word revisions</h2><p>Keep the original exported report. Edit a <b>copy</b> in Word without deleting the section headings, then import the corrected copy in the Reporting studio. Review the changes before accepting them.</p>
        <h2>DICOM exploration</h2><p>Try only de-identified DICOM SR files. The explorer reads numeric SR content when present; it cannot infer quantitative values from ordinary image DICOMs.</p>
        <h2>Privacy</h2><p>Prototype roles are not authenticated; files are unencrypted. Never enter real patient records or use this for signed/dispatched clinical reporting.</p>
        <p>For full illustrated setup, testing checklist, limitations, and templates, open <b>AUTUMN_USER_GUIDE.docx</b> in this project folder.</p>
        </div>''')
        v.addWidget(doc,1)
        row=QHBoxLayout();row.addWidget(btn('Open project folder',lambda:QDesktopServices.openUrl(QUrl.fromLocalFile(str(ROOT))),True))
        row.addWidget(btn('Open user guide',self.open_user_guide));row.addWidget(btn('Backup demo database',self.backup_db,True));row.addStretch();v.addLayout(row)
        return page

    def open_user_guide(self):
        p=ROOT/'AUTUMN_USER_GUIDE.docx'
        if p.exists():QDesktopServices.openUrl(QUrl.fromLocalFile(str(p)))
        else:self.alert('Guide missing','See README_FIRST.txt in the project folder.')

    def backup_db(self):
        path,_=QFileDialog.getSaveFileName(self,'Back up fictional demo data',str(Path.home()/'Autumn_Demo_Backup.sqlite3'),'SQLite (*.sqlite3)')
        if path:
            try:db.backup(path);self.ok('Backup complete','Demo database backed up to '+path)
            except Exception as e:self.alert('Backup failed',e)

    def refresh_all(self):
        self.refresh_overview();self.refresh_worklist();self.refresh_reviews()


def main():
    app=QApplication(sys.argv)
    app.setStyle('Fusion')
    app.setFont(QFont('Segoe UI',10))
    w=Autumn();w.show()
    if '--smoke-test' in sys.argv:
        app.processEvents()
        assert w.stack.count()==9, 'Expected all nine desktop pages'
        w.close()
        return 0
    return app.exec()

if __name__=='__main__':
    sys.exit(main())
