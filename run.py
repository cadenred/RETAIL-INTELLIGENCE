"""Convenience launcher: run from the project root with `python run.py`."""
import subprocess,sys
subprocess.run([sys.executable,'-m','uvicorn','backend.main:app','--reload','--host','127.0.0.1','--port','8000'],check=True)
