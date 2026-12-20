"""Alias so `run_all.py --real` finds a consistent entry point in every project.

The real work lives in bench_real.py; this just forwards to it.
"""
from bench_real import main

if __name__ == "__main__":
    main()
