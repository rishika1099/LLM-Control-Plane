import hashlib, os
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RESULTS=os.path.join(ROOT,"results"); DASHBOARD=os.path.join(ROOT,"dashboard")
POOL_MB=512
SEED_LABEL="fragmentation-detective/v1"
def seed(label:str)->int: return int(hashlib.md5(f"{SEED_LABEL}:{label}".encode()).hexdigest()[:8],16)
