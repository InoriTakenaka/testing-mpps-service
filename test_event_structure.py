import logging
from pynetdicom import AE, evt
from pynetdicom.sop_class import ModalityPerformedProcedureStep

logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger('TEST')

def test_handler(event):
    # 最基本的调试 - 打印事件对象
    print("=== EVENT RECEIVED ===")
    print(f"Event type: {type(event)}")
    print(f"Event repr: {repr(event)}")
    print(f"Event dir: {dir(event)}")
    
    # 尝试获取各种属性
    try:
        print(f"\n1. Testing attribute_list:")
        attr_list = event.attribute_list
        print(f"   Success: {type(attr_list)}")
    except Exception as e:
        print(f"   Failed: {e}")
    
    try:
        print(f"\n2. Testing request:")
        req = event.request
        print(f"   Success: {type(req)}")
        print(f"   Request dir: {[x for x in dir(req) if not x.startswith('_')]}")
    except Exception as e:
        print(f"   Failed: {e}")
    
    try:
        print(f"\n3. Testing assoc:")
        assoc = event.assoc
        print(f"   Success: {type(assoc)}")
    except Exception as e:
        print(f"   Failed: {e}")
    
    return 0x0000

def start_test_server():
    ae = AE(ae_title='TEST_SCP')
    ae.add_supported_context(ModalityPerformedProcedureStep)
    
    handlers = [
        (evt.EVT_N_CREATE, test_handler),
    ]
    
    print("Starting test server on port 11113...")
    ae.start_server(('0.0.0.0', 11113), block=True, evt_handlers=handlers)

if __name__ == "__main__":
    start_test_server()
