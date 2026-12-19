import subprocess
import sys


def test_heldout_leakage_script_passes_in_current_repo():
    result = subprocess.run(
        [sys.executable, "scripts/check_heldout_leakage.py"],
        check=False,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0
    assert "passed" in result.stdout
