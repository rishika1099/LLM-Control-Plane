import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RESULTS = os.path.join(ROOT, "results")
DASHBOARD = os.path.join(ROOT, "dashboard")

BATCH = 2
HEADS = 8
HEAD_DIM = 64
SEQ_LENS = [256, 512, 1024, 2048, 4096, 8192]
WARMUP = 5
ITERS = 20
