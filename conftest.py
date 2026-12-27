import os
import tempfile

# Set before app.py is imported, so tests never touch the real data directory.
os.environ["DATA_DIR"] = tempfile.mkdtemp(prefix="portal-test-")
os.environ.pop("DATABASE", None)
