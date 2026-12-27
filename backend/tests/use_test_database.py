"""
Import this first in a test file: it makes the tests use a temporary copy of ayuva.db, so test
accounts and files never end up in the real one.
"""
import atexit
import os
import shutil
import sys
import tempfile

if "db_manager" in sys.modules:
    raise RuntimeError("Import use_test_database before anything from Ayuva.")

_folder = tempfile.mkdtemp(prefix="ayuva-test-")
atexit.register(shutil.rmtree, _folder, ignore_errors=True)
os.environ["AYUVA_DB_PATH"] = os.path.join(_folder, "ayuva.db")
os.environ["AYUVA_FILES_DIR"] = os.path.join(_folder, "files")
os.environ["AYUVA_FILE_KEY"] = "ab" * 32
_backend = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_medicines = next(path for name in ("ayuva.db", "starter.db") if os.path.exists(path := os.path.join(_backend, name)))
shutil.copy(_medicines, os.environ["AYUVA_DB_PATH"])
