"""Pure-Python smoke test for the database, report checks and Word roundtrip."""
import sys, tempfile, json
from pathlib import Path
from docx import Document
import store
import report_tools as rep

def run():
    with tempfile.TemporaryDirectory(prefix='autumn_selftest_') as work:
        root=Path(work)
        store.DATA=root/'demo_data';store.FILES=store.DATA/'documents';store.DB=store.DATA/'demo.sqlite3'
        store.init()
        first=store.register('TEST-NM-1','TEST-CR-1','Fictional Test',34,'Female','2026-10-19','Tc-99m EC Renogram','Fictional follow-up')
        second=store.register('TEST-NM-1','TEST-CR-2','Fictional Test',35,'Female','2026-10-20','Tc-99m DMSA Scan','Fictional second visit')
        assert len(store.all_visits('TEST-NM-1'))==2
        try:store.register('TEST-NM-1','TEST-CR-3','Different Name',34,'Female','2026-10-21','Tc-99m EC Renogram')
        except ValueError:pass
        else:raise AssertionError('Identity mismatch not detected')
        try:store.register('TEST-NM-1','TEST-CR-1','Fictional Test',34,'Female','2026-10-19','Tc-99m EC Renogram')
        except ValueError:pass
        else:raise AssertionError('Duplicate visit not detected')
        t=next(x for x in store.templates('Tc-99m EC Renogram') if 'F+10' in x['name'])
        fields=dict(indication='Fictional follow-up.',procedure='Demo procedure.',
                    findings='Right kidney text; left kidney text.',
                    impression='Demo imaging conclusion.',
                    params={'detectors':'2','minutes':20,'furosemide':'F+10',
                            'Right split function (%)':'55','Left split function (%)':'45'},
                    indication_verified=True,findings_verified=True)
        assert not rep.issues(store.visit(first),fields)
        bad=dict(fields);bad['params']=dict(fields['params'],**{'Left split function (%)':'65'})
        assert any('sum' in x for x in rep.issues(store.visit(first),bad))
        ver=store.save_report(first,t['id'],fields['indication'],fields['procedure'],fields['findings'],fields['impression'],fields['params'],True,True)
        assert ver==1 and store.report(first)['status']=='Draft'
        orig=root/'original.docx';edit=root/'edited.docx'
        rep.build_word(orig,store.visit(first),fields,t['name'],version=ver)
        doc=Document(orig)
        for p in doc.paragraphs:
            if 'Right kidney text' in p.text:
                p.text='Verified revised right kidney text; left kidney text.'
        doc.save(edit)
        diffs=rep.compare_word(orig,edit,first)
        assert 'FINDINGS' in diffs and 'IMPRESSION' not in diffs, diffs
        new_v=store.stage_word_corrections(first,t['id'],fields['indication'],fields['procedure'],
            diffs['FINDINGS']['edited'],fields['impression'],fields['params'],True,False,['FINDINGS'])
        assert new_v==2 and store.report(first)['status']=='Changes Requested'
        store.change_status(first,'Ready for Review','Resident (demo)','Revised')
        try:store.change_status(first,'Approved (Demo)','Resident (demo)')
        except ValueError:pass
        else:raise AssertionError('Resident incorrectly approved draft')
        store.change_status(first,'Approved (Demo)','Consultant (demo)')
        assert store.report(first)['status']=='Approved (Demo)'
        try:store.save_report(first,t['id'],fields['indication'],fields['procedure'],fields['findings'],fields['impression'],fields['params'],True,True)
        except ValueError:pass
        else:raise AssertionError('Approved report not locked')
        blank=root/'layout.docx';rep.make_placeholder_layout(blank)
        custom=root/'custom.docx';rep.build_word(custom,store.visit(second),fields,'Demo template',layout_path=blank,version=1)
        assert '{{' not in '\n'.join(p.text for p in Document(custom).paragraphs)
        # Readonly / metadata acceptance check
        assert store.stats()['visits']==2
    print('PASS — SQLite, identity guards, duplicate guards, templates, checklist,')
    print('       Word export/reimport, offline revisions, approval lock and demo layout.')

if __name__=='__main__':
    try:run()
    except Exception as e:
        print('FAIL —',e)
        raise
