"""Build the experimental HDR variant from a clean SDK. Run check.exe --export first."""
import argparse
from contextlib import contextmanager
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[2]
SDK = ROOT / "thirdparty/rexglue-sdk"
HEADERS = SDK / "src/graphics/shaders/bytecode/d3d12_5_1"


@contextmanager
def overlay():
    originals = {}
    try:
        for suffix in ("cs", "msaa_cs"):
            name = f"resolve_direct_convert_hdr_{suffix}.h"
            path = HEADERS / name
            subprocess.run(["git", "diff", "--quiet", "HEAD", "--", str(path)],
                           cwd=SDK, check=True)
            data = (ROOT / "out/hdr" / name).read_bytes()
            if not data.startswith(f"const BYTE {path.stem}[] = {{".encode()):
                raise ValueError(f"Unexpected shader header: {name}")
            originals[path] = path.read_bytes(), data
            path.write_bytes(data)
        yield
    finally:
        for path, (original, candidate) in originals.items():
            if path.read_bytes() == candidate:
                path.write_bytes(original)
            else:
                print(f"Concurrent edit preserved: {path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check-only", action="store_true")
    args = parser.parse_args()
    with overlay():
        if not args.check_only:
            subprocess.run(["cmd.exe", "/d", "/c", "build.cmd", "-release", "fable_2"],
                           cwd=ROOT, check=True)
