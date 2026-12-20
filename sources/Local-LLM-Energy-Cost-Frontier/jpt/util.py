import hashlib
SEED_LABEL = "joules-per-token/v1"
def seed(label: str) -> int:
    return int(hashlib.md5(f"{SEED_LABEL}:{label}".encode()).hexdigest()[:8], 16)
