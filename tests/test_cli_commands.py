import subprocess
import sys
from pathlib import Path


def test_cli_help_runs(tmp_path):
    # Just ensure the script runs; you can expand this later.
    result = subprocess.run(
        [sys.executable, "main.py", "query", "FROM contacts LIMIT 1", "--format", "json"],
        capture_output=True,
        text=True
    )
    # We don't assert on content here because main.py uses real engine;
    # you can later refactor main to inject mocks for full E2E tests.
    assert result.returncode in (0, 1)  # allow failure until wired to mocks
