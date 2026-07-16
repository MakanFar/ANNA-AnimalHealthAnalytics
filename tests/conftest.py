"""Test configuration.

Adds the main-server ``assets`` directory to ``sys.path`` so the pure helper
modules can be imported without the production Windows/Apache layout.
"""
import os
import sys

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
ASSETS_DIR = os.path.join(REPO_ROOT, "Apache24", "anna_main", "assets")

if ASSETS_DIR not in sys.path:
    sys.path.insert(0, ASSETS_DIR)
