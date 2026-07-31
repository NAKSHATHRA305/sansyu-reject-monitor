import os
import sys

# Make the backend/ folder (parent of this api/ folder) importable so that
# `import main`, `import models`, etc. resolve exactly like they do when you
# run `uvicorn main:app` locally. No existing backend files are modified.
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from main import app  # noqa: E402