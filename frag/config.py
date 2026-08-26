import hashlib, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RESULTS = os.path.join(ROOT, "results")
DASHBOARD = os.path.join(ROOT, "dashboard")

# Workload shape, held fixed across every arm so the only variable is allocation size spread.
MEAN_BIG_MB = 64.0      # mean size of the transient activation allocated each step
SMALL_MB = 8.0          # persistent tensor size, identical in every arm
WORKING_SET = 16        # how many persistent tensors stay live (so live payload = 128 MB)
STEPS = 300
CAP_FRACTION = 0.35     # share of the device's recommended max memory this process may use

SEED_LABEL = "fragmentation-detective/v2"


def seed(label: str) -> int:
    return int(hashlib.md5(f"{SEED_LABEL}:{label}".encode()).hexdigest()[:8], 16)
