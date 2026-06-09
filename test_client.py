import logging
from pynetdicom import AE
from pynetdicom.sop_class import ModalityPerformedProcedureStep
from pydicom.uid import generate_uid
from pydicom import Dataset

logging.basicConfig(level=logging.DEBUG)

def test_mpps():
    ae = AE(ae_title='TEST_SCU')
    ae.add_requested_context(ModalityPerformedProcedureStep)
    
    ds = Dataset()
    ds.PatientName = "Test^Patient"
    ds.PatientID = "12345"
    ds.Modality = "CT"
    ds.PerformedProcedureStepStatus = "IN PROGRESS"
    
    sop_instance_uid = generate_uid()
    
    print("Connecting to test server on port 11113...")
    
    try:
        assoc = ae.associate('localhost', 11113, ae_title='TEST_SCP')
        
        if assoc.is_established:
            print("Connection established")
            
            status_ds, attr_list = assoc.send_n_create(
                ds,
                ModalityPerformedProcedureStep,
                sop_instance_uid
            )
            
            status = status_ds.Status if status_ds else None
            print(f"Status: {hex(status)}")
            
            assoc.release()
        else:
            print("Connection failed")
            
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    test_mpps()
