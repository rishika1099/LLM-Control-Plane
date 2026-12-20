import hashlib, os
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RESULTS=os.path.join(ROOT,"results"); DASHBOARD=os.path.join(ROOT,"dashboard"); CACHE=os.path.join(ROOT,"cache")
LOCAL_MODEL="mlx-community/Qwen2.5-1.5B-Instruct-4bit"
NLI_MODEL="sentence-transformers/all-MiniLM-L6-v2"   # cached embedder for span attribution
ENTAIL_THRESH=0.5
SEED_LABEL="provenance-summariser/v1"
def seed(label:str)->int: return int(hashlib.md5(f"{SEED_LABEL}:{label}".encode()).hexdigest()[:8],16)
