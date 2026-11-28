"""Run PARADOX straight from the skill folder: no pip install needed (Python 3.11+, stdlib only).
Usage: python <skill-folder>/scripts/paradox.py <command> --project <path>"""
import sys
from pathlib import Path

if sys.version_info < (3, 11):
    sys.exit("PARADOX needs Python 3.11 or newer")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from paradox.cli import main  # noqa: E402

sys.exit(main())
