"""What goes into the installed package: every round, without its solutions or anything a test run or a file browser left there."""
import base64
import io
import sys
import tempfile
import types
import zipfile
from pathlib import Path

ROOT = Path(__file__).parent.parent
interface = types.ModuleType("interface")                      # the build tool isn't needed to run its hook
interface.BuildHookInterface = object
for name in ("hatchling", "hatchling.builders", "hatchling.builders.hooks", "hatchling.builders.hooks.plugin"):
    sys.modules[name] = types.ModuleType(name)
sys.modules["hatchling.builders.hooks.plugin.interface"] = interface
sys.path.insert(0, str(ROOT))
import hatch_build  # noqa: E402

tmp = Path(tempfile.mkdtemp())
for name in ("round.json", "repo/a.py", "repo/.DS_Store", "repo/.pytest_cache/x", "repo/__pycache__/a.pyc", "repo/.venv/y", "repo/db.sqlite3",
             "parts/1/hidden/tests/test_h.py", "solution/a.py", "tempting/a.py"):
    p = tmp / "rounds/tiny" / name
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("x")

hook = hatch_build.CustomBuildHook()
hook.root, hook.directory = str(tmp), str(tmp / "dist")
build = {"force_include": {}}
hook.initialize("", build)
[packed] = build["force_include"]
names = zipfile.ZipFile(io.BytesIO(base64.b85decode(Path(packed).read_bytes()))).namelist()
assert names == ["parts/1/hidden/tests/test_h.py", "repo/a.py", "round.json"], names
print("ALL GOOD")
