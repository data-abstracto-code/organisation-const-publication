
"""Run the Amort-const research registry."""
from pathlib import Path
from runpy import run_path

if __name__ == "__main__":
    runtime = Path(__file__).resolve().parent / ".registry" / "ac_runtime.py"
    raise SystemExit(run_path(str(runtime))["main"]())
