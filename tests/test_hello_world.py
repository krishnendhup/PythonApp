import subprocess
import sys
from pathlib import Path

import hello_world

SCRIPT = Path(__file__).resolve().parent.parent / "hello_world.py"


def test_main_prints_greeting(capsys):
    hello_world.main()
    assert capsys.readouterr().out == "Hello, World!\n"


def test_script_runs_as_program():
    result = subprocess.run(
        [sys.executable, str(SCRIPT)], capture_output=True, text=True, check=True
    )
    assert result.stdout == "Hello, World!\n"
