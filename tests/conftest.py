"""Test configuration and fixtures."""

import sys
from pathlib import Path

# Ensure the skill root is importable for tests
SKILL_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(SKILL_ROOT / "scripts"))
