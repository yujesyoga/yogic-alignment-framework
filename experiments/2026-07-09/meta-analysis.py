#!/usr/bin/env python3
"""Compatibility entry point: corrected repository-relative clustered analysis."""
from pathlib import Path
import runpy

if __name__ == '__main__':
    runpy.run_path(str(Path(__file__).resolve().parents[1] / 'v1.5' / 'analyze_legacy.py'), run_name='__main__')
