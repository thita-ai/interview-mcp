"""Packs each round into one file for the installed package, without its solutions."""
import base64
import io
import zipfile
from pathlib import Path

from hatchling.builders.hooks.plugin.interface import BuildHookInterface

LEFT_OUT = {"solution", "tempting", "__pycache__", ".venv", ".pytest_cache", ".DS_Store"}


class CustomBuildHook(BuildHookInterface):
    def initialize(self, version, build_data):
        out = Path(self.directory) / "packed-rounds"
        out.mkdir(parents=True, exist_ok=True)
        for old in out.iterdir():
            old.unlink()
        for r in sorted((Path(self.root) / "rounds").glob("*/round.json")):
            buffer = io.BytesIO()
            with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as z:
                for p in sorted(r.parent.rglob("*")):
                    rel = p.relative_to(r.parent)
                    if p.is_file() and rel.parts[0] not in LEFT_OUT and not LEFT_OUT & set(rel.parts[1:]) and p.suffix not in (".pyc", ".sqlite3"):
                        z.writestr(zipfile.ZipInfo(rel.as_posix(), (2026, 1, 1, 0, 0, 0)), p.read_bytes(), zipfile.ZIP_DEFLATED)
            name = f"{r.parent.name}.round"
            (out / name).write_bytes(base64.b85encode(buffer.getvalue()))
            build_data["force_include"][str(out / name)] = f"thita_mcp/rounds/{name}"
