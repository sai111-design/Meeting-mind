"""Root conftest — ensures the project root is in sys.path for all tests."""

import sys
from pathlib import Path

# Allow 'from backend.xxx import yyy' without installing the package.
_PROJECT_ROOT = str(Path(__file__).parent)
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)

# Pre-import to fail fast if the path is wrong (and to warm the cache so
# downstream conftests don't get confused by re-import paths).
import backend  # noqa: F401, E402
import backend.db  # noqa: F401, E402
import backend.db.connection  # noqa: F401, E402
