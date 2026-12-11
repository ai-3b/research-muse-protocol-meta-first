"""Batch example: python example_batch.py [count]  (Lab only)."""
import sys

from example_register import load_config
from musepy.runner import run_batch

if __name__ == "__main__":
    count = int(sys.argv[1]) if len(sys.argv) > 1 else 1
    run_batch(load_config(), count)
