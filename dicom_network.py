"""DICOM DIMSE tools: echo, query, C-GET, send and allowlisted storage SCP.
Use only on an approved LAN/VPN; DIMSE here has no encryption or user login.
"""
import argparse
from pathlib import Path
import pydicom
from pydicom.dataset import Dataset
from pynetdicom import AE, evt, StoragePresentationContexts, build_role
from pynetdicom.sop_class import (Verification, StudyRootQueryRetrieveInformationModelFind,
                                  StudyRootQueryRetrieveInformationModelGet)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--ae',default='AUTUMN',help='Local AE title, max 16 characters')
    sub=p.add_subparsers(dest='command',required=True)
    for cmd in ('echo','find','get','send'):
        c=sub.add_parser(cmd);c.add_argument('host');c.add_argument('port',type=int);c.add_argument('remote_ae')
        if cmd=='find': c.add_argument('--patient-id',required=True)
        if cmd=='get': c.add_argument('--study-uid',required=True);c.add_argument('--output',type=Path,required=True)
        if cmd=='send': c.add_argument('file',type=Path)
    c=sub.add_parser('receive');c.add_argument('--bind',default='127.0.0.1');c.add_argument('--port',type=int,default=11112)
    c.add_argument('--output',required=True,type=Path);c.add_argument('--allow-ip',action='append',required=True)
    c.add_argument('--allow-ae',action='append',required=True)
    a=p.parse_args()
    if not 1<=len(a.ae)<=16: p.error('AE title must be 1–16 characters')
    ae=AE(ae_title=a.ae);ae.acse_timeout=15;ae.dimse_timeout=30;ae.network_timeout=30

    def save(event):
        if a.command=='receive':
            peer=event.assoc.requestor
            if peer.address not in a.allow_ip or peer.ae_title.strip() not in a.allow_ae: return 0xA700
        try:
            ds=event.dataset;ds.file_meta=event.file_meta
            uid=str(ds.SOPInstanceUID)
            if not uid or len(uid)>64 or any(x not in '0123456789.' for x in uid): return 0xC210
            a.output.mkdir(parents=True,exist_ok=True)
            target=a.output/(uid+'.dcm')
            # Never overwrite existing instances, even when a sender reuses a UID.
            if target.exists(): return 0x0111
            import tempfile,os
            with tempfile.NamedTemporaryFile(dir=a.output,suffix='.part',delete=False) as f: temp=Path(f.name)
            try:
                ds.save_as(str(temp),enforce_file_format=True)
                os.link(temp,target)
            finally: temp.unlink(missing_ok=True)
            return 0x0000
        except Exception: return 0xA700

    if a.command=='receive':
        for context in StoragePresentationContexts: ae.add_supported_context(context.abstract_syntax)
        ae.add_supported_context(Verification)
        ae.require_called_aet=True;ae.require_calling_aet=a.allow_ae
        ae.start_server((a.bind,a.port),block=True,evt_handlers=[(evt.EVT_C_STORE,save)])
        return
    roles=[];handlers=[]
    if a.command=='echo': ae.add_requested_context(Verification)
    elif a.command=='find': ae.add_requested_context(StudyRootQueryRetrieveInformationModelFind)
    elif a.command=='get':
        ae.add_requested_context(StudyRootQueryRetrieveInformationModelGet)
        # DIMSE permits at most 128 presentation contexts per association.
        for context in StoragePresentationContexts[:120]:
            ae.add_requested_context(context.abstract_syntax)
            roles.append(build_role(context.abstract_syntax,scp_role=True))
        handlers=[(evt.EVT_C_STORE,save)]
    else:
        ds=pydicom.dcmread(a.file)
        ae.add_requested_context(ds.SOPClassUID, [ds.file_meta.TransferSyntaxUID])
    assoc=ae.associate(a.host,a.port,ae_title=a.remote_ae,ext_neg=roles,evt_handlers=handlers)
    if not assoc.is_established: raise SystemExit('Association refused/timed out: verify AE titles, ports and firewall')
    try:
        if a.command=='echo':
            status=assoc.send_c_echo()
            if not status or status.Status!=0: raise SystemExit('C-ECHO failed')
            print('C-ECHO successful')
        elif a.command=='send':
            status=assoc.send_c_store(ds)
            if not status or status.Status!=0: raise SystemExit('C-STORE failed')
            print('C-STORE successful')
        else:
            ds=Dataset();ds.QueryRetrieveLevel='STUDY'
            if a.command=='find':
                ds.PatientID=a.patient_id;ds.StudyInstanceUID='';ds.StudyDate='';ds.StudyDescription=''
                iterator=assoc.send_c_find(ds,StudyRootQueryRetrieveInformationModelFind)
            else:
                ds.StudyInstanceUID=a.study_uid
                iterator=assoc.send_c_get(ds,StudyRootQueryRetrieveInformationModelGet)
            final=None
            for status,identifier in iterator:
                if status is None: raise SystemExit('DIMSE timeout')
                final=status.Status
                if identifier is not None: print(identifier)
            if final!=0: raise SystemExit(f'DIMSE failed/warning: {final!r}; check transfer counts and files')
            print('Completed successfully')
    finally: assoc.release()

if __name__=='__main__': main()
