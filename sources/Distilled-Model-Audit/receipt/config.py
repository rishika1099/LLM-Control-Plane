import hashlib, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RESULTS = os.path.join(ROOT, "results")
DASHBOARD = os.path.join(ROOT, "dashboard")

N_TRAIN = 20000
N_TEST = 5000
TEACHER_WIDTH = 512
TEACHER_DEPTH = 3
STUDENT_WIDTHS = [16, 32, 64, 128]
STEPS = 2500
BATCH = 128
TEMPERATURE = 4.0
ALPHA = 0.7            # weight on the teacher's soft targets
SEEDS = [0, 1, 2]

SEED_LABEL = "distillation-receipts/v1"


def seed(label: str) -> int:
    return int(hashlib.md5(f"{SEED_LABEL}:{label}".encode()).hexdigest()[:8], 16)
