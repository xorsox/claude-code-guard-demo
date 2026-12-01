"""Run the whole test suite. When every test passes, write the marker the Stop guard checks."""
import sys
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / ".claude" / "hooks"))
from guardlib import load_config  # noqa: E402  (one home for the marker path)


def main() -> int:
    # tests/ has no __init__.py, so it is its own top level (unittest refuses a non-package start dir below top_level_dir).
    suite = unittest.defaultTestLoader.discover(str(ROOT / "tests"))
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    if not result.wasSuccessful():
        return 1
    marker = ROOT / load_config()["tests_marker"]
    marker.parent.mkdir(parents=True, exist_ok=True)
    marker.write_text(time.strftime("%Y-%m-%dT%H:%M:%S"), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
