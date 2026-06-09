import logging
from pynetdicom import AE
from pynetdicom.sop_class import ModalityPerformedProcedureStep
from pydicom.uid import generate_uid
from pydicom import Dataset

logging.basicConfig(level=logging.DEBUG)

def test_mpps_n_create():
    ae = AE(ae_title='TEST_SCU')
    ae.add_requested_context(ModalityPerformedProcedureStep)
    
    ds = Dataset()
    ds.PatientName = "Test^Patient"
    ds.PatientID = "12345"
    ds.Modality = "CT"
    ds.PerformedProcedureStepStatus = "IN PROGRESS"
    
    sop_instance_uid = generate_uid()
    
    print("\n=== Test N-CREATE Request ===")
    print("Target SCP: 172.68.10.240:11112")
    print("SOP Instance UID:", sop_instance_uid)
    
    try:
        assoc = ae.associate('172.68.10.240', 11112, ae_title='MOCK_MPPS_SCP')
        
        if assoc.is_established:
            print("Connection established successfully")
            
            status_ds, attr_list = assoc.send_n_create(
                ds,
                ModalityPerformedProcedureStep,
                sop_instance_uid
            )
            
            print("N-CREATE request sent")
            status = status_ds.Status if status_ds else None
            print("Status code:", hex(status) if status else "None")
            
            if status == 0x0000:
                print("N-CREATE SUCCESS!")
                # N-CREATE成功后立即测试N-SET
                test_mpps_n_set(assoc, sop_instance_uid)
            else:
                print("N-CREATE FAILED, status code:", hex(status))
            
            assoc.release()
        else:
            print("Connection establishment failed")
            
    except Exception as e:
        print("ERROR:", str(e))
        import traceback
        traceback.print_exc()

def test_mpps_n_set(assoc, sop_instance_uid):
    """测试N-SET请求，将状态从IN PROGRESS改为COMPLETED"""
    print("\n=== Test N-SET Request ===")
    print("SOP Instance UID:", sop_instance_uid)
    
    try:
        # 创建修改数据集 - 包含要更新的状态
        mod_ds = Dataset()
        mod_ds.PerformedProcedureStepStatus = "COMPLETED"
        
        print("Sending N-SET with status: COMPLETED")
        
        # 发送N-SET请求 - pynetdicom 3.x 参数顺序: (modification_list, class_uid, instance_uid)
        status_ds, attr_list = assoc.send_n_set(
            mod_ds,                           # modification_list - 第一个参数
            ModalityPerformedProcedureStep,  # class_uid - 第二个参数
            sop_instance_uid                  # instance_uid - 第三个参数
        )
        
        print("N-SET request sent")
        status = status_ds.Status if status_ds else None
        print("Status code:", hex(status) if status else "None")
        
        if status == 0x0000:
            print("N-SET SUCCESS!")
        else:
            print("N-SET FAILED, status code:", hex(status))
            
    except Exception as e:
        print("ERROR in N-SET:", str(e))
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_mpps_n_create()
