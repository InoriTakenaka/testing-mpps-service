"""
MPPS (Modality Performed Procedure Step) SCP Server

Implements MPPS Service Class using pynetdicom.
Handles N-CREATE and N-SET requests from SCU clients.

Usage:
    python mpps-service.py

Listens on 172.68.10.240:11112 with AE Title 'MOCK_MPPS_SCP'
"""

import sys
import os
from pynetdicom import AE, evt
from pynetdicom.sop_class import ModalityPerformedProcedureStep
from pydicom.dataset import Dataset
from pydicom.sequence import Sequence

LOG_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'mpps_server.log')

def log(msg):
    """Write log message to both console and file."""
    print(msg, flush=True)
    with open(LOG_FILE, 'a') as f:
        f.write(msg + '\n')

def log_dicom_data(ds, indent=0, max_value_len=200):
    """
    Recursively log all DICOM data elements with proper indentation.
    Handles nested sequences and datasets.
    Format: (GGGG,EEEE) KEYWORD: VALUE
    """
    prefix = "  " * indent
    
    if ds is None:
        log(f"{prefix}(None)")
        return
    
    if isinstance(ds, Sequence):
        log(f"{prefix}[Sequence with {len(ds)} items]")
        for i, item in enumerate(ds):
            log(f"{prefix}  Item[{i}]:")
            log_dicom_data(item, indent + 2, max_value_len)
        return
    
    if isinstance(ds, Dataset):
        for elem in ds:
            tag_str = f"({elem.tag.group:04X},{elem.tag.element:04X})"
            keyword = elem.keyword if elem.keyword else "Unknown"
            
            if isinstance(elem.value, Sequence):
                log(f"{prefix}{tag_str} {keyword}: [Sequence]")
                log_dicom_data(elem.value, indent + 1, max_value_len)
            elif isinstance(elem.value, Dataset):
                log(f"{prefix}{tag_str} {keyword}: [Dataset]")
                log_dicom_data(elem.value, indent + 1, max_value_len)
            else:
                value_str = str(elem.value)
                if len(value_str) > max_value_len:
                    value_str = value_str[:max_value_len-3] + "..."
                log(f"{prefix}{tag_str} {keyword}: {value_str}")
        return
    
    log(f"{prefix}{ds}")

mpps_database = {}


def print_database():
    """Print all data in mpps_database."""
    log("=" * 60)
    log("Current mpps_database contents:")
    log("=" * 60)
    
    if not mpps_database:
        log("  (Database is empty)")
    else:
        for idx, (uid, data) in enumerate(mpps_database.items(), 1):
            log(f"  [{idx}] SOP Instance UID: {uid}")
            if isinstance(data, dict):
                for tag, value in data.items():
                    if isinstance(value, (Dataset, Sequence)):
                        log(f"      {tag}:")
                        log_dicom_data(value, 3)
                    else:
                        value_str = str(value)
                        if len(value_str) > 100:
                            value_str = value_str[:97] + "..."
                        log(f"      {tag}: {value_str}")
            else:
                log(f"      {data}")
            log("-" * 40)
    
    log("=" * 60)


def handle_n_create(event):
    """Handle N-CREATE request for MPPS IN PROGRESS."""
    log("\n!!! handle_n_create CALLED !!!")
    
    try:
        log("=" * 60)
        log("Received N-CREATE request")
        log("=" * 60)
        
        # Print Request Header
        log("--- REQUEST HEADER ---")
        req = event.request
        log(f"Affected SOP Class UID: {req.AffectedSOPClassUID}")
        log(f"Affected SOP Instance UID: {req.AffectedSOPInstanceUID}")
        log(f"Message ID: {req.MessageID}")
        # Print all available attributes in request object
        log("Request object attributes:")
        for attr in dir(req):
            if not attr.startswith('_'):
                try:
                    value = getattr(req, attr)
                    if not callable(value):
                        value_str = str(value)
                        if len(value_str) > 50:
                            value_str = value_str[:47] + "..."
                        log(f"  {attr}: {value_str}")
                except Exception:
                    log(f"  {attr}: (cannot access)")
        log("--- END REQUEST HEADER ---")
        
        # Print all data received from SCU
        log("\n--- SCU REQUEST DATA (ALL FIELDS) ---")
        req_ds = event.attribute_list
        
        if req_ds:
            log(f"Total elements in dataset: {len(req_ds)}")
            log("-" * 50)
            log_dicom_data(req_ds, 1)
        else:
            log("  (Empty dataset received)")
        log("--- END SCU REQUEST DATA ---")
        
        # Store in database with SOP Class UID and status
        db_entry = {
            'SOPClassUID': req.AffectedSOPClassUID,
            'SOPInstanceUID': req.AffectedSOPInstanceUID,
        }
        
        if req_ds:
            for elem in req_ds:
                db_entry[f"{elem.tag} ({elem.keyword})"] = elem.value
        
        mpps_database[req.AffectedSOPInstanceUID] = db_entry
        
        # Print database after update
        print_database()
        
        status_ds = Dataset()
        status_ds.Status = 0x0000
        
        log("N-CREATE successful")
        log("=" * 60)
        
        return status_ds, None
        
    except Exception as e:
        log(f"!!! EXCEPTION in handle_n_create: {str(e)}")
        import traceback
        log(traceback.format_exc())
        
        status_ds = Dataset()
        status_ds.Status = 0x0110
        status_ds.ErrorComment = str(e)[:64]
        
        return status_ds, None


def handle_n_set(event):
    """Handle N-SET request for MPPS COMPLETED or DISCONTINUED."""
    log("\n!!! handle_n_set CALLED !!!")
    
    try:
        log("=" * 60)
        log("Received N-SET request")
        log("=" * 60)
        
        # Print Request Header
        log("--- REQUEST HEADER ---")
        req = event.request
        log(f"Affected SOP Class UID: {req.AffectedSOPClassUID}")
        log(f"Requested SOP Instance UID: {req.RequestedSOPInstanceUID}")
        log(f"Message ID: {req.MessageID}")
        # Print all available attributes in request object
        log("Request object attributes:")
        for attr in dir(req):
            if not attr.startswith('_'):
                try:
                    value = getattr(req, attr)
                    if not callable(value):
                        value_str = str(value)
                        if len(value_str) > 50:
                            value_str = value_str[:47] + "..."
                        log(f"  {attr}: {value_str}")
                except Exception:
                    log(f"  {attr}: (cannot access)")
        log("--- END REQUEST HEADER ---")
        
        # Print all modification data received from SCU
        log("\n--- SCU MODIFICATION DATA (ALL FIELDS) ---")
        mod_list = event.modification_list
        
        if mod_list:
            log(f"Total elements in modification list: {len(mod_list)}")
            log("-" * 50)
            log_dicom_data(mod_list, 1)
        else:
            log("  (Empty modification list received)")
        log("--- END SCU MODIFICATION DATA ---")
        
        instance_uid = req.RequestedSOPInstanceUID
        
        if instance_uid not in mpps_database:
            log(f"WARNING: Unknown MPPS Instance - creating new entry: {instance_uid}")
            
            db_entry = {
                'SOPClassUID': req.AffectedSOPClassUID,
                'SOPInstanceUID': instance_uid,
            }
            mpps_database[instance_uid] = db_entry
        
        if mod_list:
            for elem in mod_list:
                mpps_database[instance_uid][f"{elem.tag} ({elem.keyword})"] = elem.value
        
        # Print database after update
        print_database()
        
        status_ds = Dataset()
        status_ds.Status = 0x0000
        
        log("N-SET successful")
        log("=" * 60)
        
        return status_ds, None
        
    except Exception as e:
        log(f"!!! EXCEPTION in handle_n_set: {str(e)}")
        import traceback
        log(traceback.format_exc())
        
        status_ds = Dataset()
        status_ds.Status = 0x0110
        status_ds.ErrorComment = str(e)[:64]
        
        return status_ds, None


def start_mpps_server(host='172.68.10.240', port=11112, ae_title='MOCK_MPPS_SCP'):
    """Start MPPS SCP Server."""
    if os.path.exists(LOG_FILE):
        os.remove(LOG_FILE)
    
    log("=" * 60)
    log("MPPS SCP Server Starting")
    log("=" * 60)
    log(f"Host: {host}")
    log(f"Port: {port}")
    log(f"AE Title: {ae_title}")
    log(f"SOP Class: Modality Performed Procedure Step")
    log(f"Log File: {LOG_FILE}")
    log("=" * 60)
    
    ae = AE(ae_title=ae_title)
    ae.add_supported_context(ModalityPerformedProcedureStep)
    
    handlers = [
        (evt.EVT_N_CREATE, handle_n_create),
        (evt.EVT_N_SET, handle_n_set)
    ]
    
    log("Server started, waiting for connections...")
    
    ae.start_server((host, port), block=True, evt_handlers=handlers)


if __name__ == "__main__":
    start_mpps_server()
