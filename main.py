#!/usr/bin/env python3
"""Launcher for Eaglys GitBridge (GitLab -> GitHub repo transfer).

Runs without installation: `python main.py`.
"""
import os
import sys

# Allow running straight from a checkout without `pip install`.
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "src"))

from eaglys_gitbridge.app import main

if __name__ == "__main__":
    sys.exit(main())
