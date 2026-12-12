import shutil
import uuid
from pathlib import Path

import pytest


@pytest.fixture
def workdir():
    """Workspace-local temporary directory (pytest's tmp_path is blocked by the sandbox)."""
    path = Path("runs/_oversight_tests") / uuid.uuid4().hex
    path.mkdir(parents=True, exist_ok=True)
    try:
        yield path
    finally:
        shutil.rmtree(path, ignore_errors=True)
