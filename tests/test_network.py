"""Exercise real loopback DIMSE, including file transfer and study retrieval."""
import os
import socket
import subprocess
import sys
import time
from pathlib import Path
from pynetdicom import AE,evt
from pynetdicom.sop_class import Verification, StudyRootQueryRetrieveInformationModelFind, StudyRootQueryRetrieveInformationModelGet
from pydicom.uid import SecondaryCaptureImageStorage
from pydicom.dataset import Dataset
from test_upgrade import make_dicom

ROOT=Path(__file__).resolve().parents[1]
def run(*args):
    return subprocess.run([sys.executable,str(ROOT/'dicom_network.py'),*map(str,args)],capture_output=True,text=True,timeout=30)

def test_receiver_echo_store_and_peer_restriction(tmp_path):
    with socket.socket() as s:
        s.bind(('127.0.0.1',0));port=s.getsockname()[1]
    out=tmp_path/'received';image=tmp_path/'source.dcm';ds=make_dicom(image)
    proc=subprocess.Popen([sys.executable,str(ROOT/'dicom_network.py'),'--ae','AUTUMN','receive','--port',str(port),'--output',str(out),'--allow-ip','127.0.0.1','--allow-ae','TEST_SCU'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    try:
        for _ in range(30):
            try:
                with socket.create_connection(('127.0.0.1',port),timeout=.2):break
            except OSError:time.sleep(.1)
        r=run('--ae','TEST_SCU','echo','127.0.0.1',port,'AUTUMN');assert r.returncode==0,r.stdout+r.stderr
        r=run('--ae','UNREGISTERED','echo','127.0.0.1',port,'AUTUMN');assert r.returncode!=0
        r=run('--ae','TEST_SCU','send','127.0.0.1',port,'AUTUMN',image);assert r.returncode==0,r.stdout+r.stderr
        assert (out/(str(ds.SOPInstanceUID)+'.dcm')).is_file()
        r=run('--ae','TEST_SCU','send','127.0.0.1',port,'AUTUMN',image);assert r.returncode!=0
    finally:proc.terminate();proc.wait(timeout=10)

def test_study_query_and_get(tmp_path):
    image=tmp_path/'source.dcm';ds=make_dicom(image)
    ae=AE(ae_title='TEST_PACS')
    ae.add_supported_context(StudyRootQueryRetrieveInformationModelFind)
    ae.add_supported_context(StudyRootQueryRetrieveInformationModelGet)
    ae.add_supported_context(SecondaryCaptureImageStorage,scu_role=False,scp_role=True)
    def find(event):
        ident=Dataset();ident.QueryRetrieveLevel='STUDY';ident.StudyInstanceUID=ds.StudyInstanceUID;ident.PatientID='FICTIONAL'
        yield 0xFF00,ident
    def get(event):
        yield 1
        yield 0xFF00,ds
    peer=ae.start_server(('127.0.0.1',0),block=False,evt_handlers=[(evt.EVT_C_FIND,find),(evt.EVT_C_GET,get)])
    try:
        port=peer.server_address[1]
        r=run('find','127.0.0.1',port,'TEST_PACS','--patient-id','FICTIONAL')
        assert r.returncode==0 and str(ds.StudyInstanceUID) in r.stdout,r.stdout+r.stderr
        out=tmp_path/'get'
        r=run('get','127.0.0.1',port,'TEST_PACS','--study-uid',ds.StudyInstanceUID,'--output',out)
        assert r.returncode==0,r.stdout+r.stderr
        assert (out/(str(ds.SOPInstanceUID)+'.dcm')).exists()
    finally:peer.shutdown()
