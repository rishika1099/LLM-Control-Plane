import hashlib, os
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RESULTS=os.path.join(ROOT,"results"); DASHBOARD=os.path.join(ROOT,"dashboard")
BIT_CHOICES=[2,3,4,6,8,16]
SEED_LABEL="precision-ladder/v1"
def seed(label:str)->int: return int(hashlib.md5(f"{SEED_LABEL}:{label}".encode()).hexdigest()[:8],16)
