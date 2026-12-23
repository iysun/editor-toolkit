#!/usr/bin/env python3
"""Build project-managed Rust artifacts for the Emacs editor-toolkit glue."""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GIX_DIFF_PACKAGE = "gix_diff"


def run(cmd: list[str], *, env: dict[str, str] | None = None) -> None:
    print("+", " ".join(cmd), flush=True)
    subprocess.run(cmd, cwd=ROOT, env=env, check=True)


def exe_suffix() -> str:
    return ".exe" if os.name == "nt" else ""


def require_file(path: Path, hint: str) -> None:
    if not path.is_file():
        raise SystemExit(f"missing build artifact: {path}\n{hint}")
    print(f"artifact: {path} ({path.stat().st_size} bytes)")


def find_mingw_bin() -> Path | None:
    for name in ("MINGW_BIN", "MSYS2_UCRT64_BIN"):
        value = os.environ.get(name)
        if value and (Path(value) / "x86_64-w64-mingw32-gcc.exe").is_file():
            return Path(value)
    which = shutil.which("x86_64-w64-mingw32-gcc.exe") or shutil.which("x86_64-w64-mingw32-gcc")
    if which:
        return Path(which).parent

    roots: list[Path] = []
    if os.environ.get("SCOOP"):
        roots.append(Path(os.environ["SCOOP"]) / "apps" / "msys2")
    roots.extend(
        [
            Path.home() / "scoop" / "apps" / "msys2",
            Path(r"C:\msys64"),
            Path(r"D:\Scoop\apps\msys2"),
        ]
    )
    seen: set[str] = set()
    for base in roots:
        key = str(base)
        if key in seen or not base.exists():
            continue
        seen.add(key)
        direct = base / "ucrt64" / "bin" / "x86_64-w64-mingw32-gcc.exe"
        if direct.is_file():
            return direct.parent
        for candidate in sorted(base.glob("*/ucrt64/bin/x86_64-w64-mingw32-gcc.exe"), reverse=True):
            return candidate.parent
    return None


def build_lspmux() -> None:
    run(["cargo", "build", "--release", "-p", "lspmux"])
    path = ROOT / "target" / "release" / f"lspmux{exe_suffix()}"
    require_file(
        path,
        "Run through `make lspmux` or install it with `make install-lspmux`.",
    )


def install_lspmux() -> None:
    run(["cargo", "install", "--path", ".", "--bin", "lspmux", "--force", "--locked"])
    found = shutil.which("lspmux")
    print(f"lspmux installed: {found or 'not found on PATH; check CARGO_HOME/bin'}")


def build_hover_ui() -> None:
    run(["cargo", "build", "--release", "-p", "iys-hover-ui"])
    path = ROOT / "target" / "release" / f"iys-hover-ui{exe_suffix()}"
    require_file(path, "iys-hover-ui is expected at target/release/ by Emacs glue.")


def build_gix_diff() -> None:
    if os.name == "nt":
        mingw_bin = find_mingw_bin()
        if mingw_bin is None:
            raise SystemExit(
                "x86_64-w64-mingw32-gcc.exe not found.\n"
                "Install MSYS2 UCRT64 (e.g. `scoop install msys2`) or set MINGW_BIN "
                "to the directory containing x86_64-w64-mingw32-gcc.exe."
            )
        env = os.environ.copy()
        env["PATH"] = str(mingw_bin) + os.pathsep + env.get("PATH", "")
        env.setdefault("CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER", "x86_64-w64-mingw32-gcc.exe")
        print(f"using mingw: {mingw_bin}", flush=True)
        run(
            [
                "cargo",
                "build",
                "--release",
                "--target",
                "x86_64-pc-windows-gnu",
                "-p",
                GIX_DIFF_PACKAGE,
            ],
            env=env,
        )
        source = ROOT / "target" / "x86_64-pc-windows-gnu" / "release" / "gix_diff.dll"
        dest = ROOT / "gix-diff" / "gix-diff.dll"
    else:
        run(["cargo", "build", "--release", "-p", GIX_DIFF_PACKAGE])
        if sys.platform == "darwin":
            source = ROOT / "target" / "release" / "libgix_diff.dylib"
            dest = ROOT / "gix-diff" / "gix-diff.dylib"
        else:
            source = ROOT / "target" / "release" / "libgix_diff.so"
            dest = ROOT / "gix-diff" / "gix-diff.so"
    require_file(source, "gix-diff build did not produce the expected dynamic module.")
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, dest)
    require_file(dest, "failed to copy the gix-diff module next to its Elisp glue.")


def check_workspace() -> None:
    run(["cargo", "check", "-p", "lspmux", "-p", "iys-hover-ui"])


def test_workspace() -> None:
    run(["cargo", "test", "-p", "lspmux"])


def clean() -> None:
    run(["cargo", "clean"])
    for name in ("gix-diff.dll", "gix-diff.so", "gix-diff.dylib"):
        path = ROOT / "gix-diff" / name
        if path.exists():
            path.unlink()
            print(f"removed: {path}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "target",
        nargs="?",
        default="all",
        choices=[
            "all",
            "lspmux",
            "install-lspmux",
            "hover-ui",
            "iys-hover-ui",
            "gix-diff",
            "check",
            "test",
            "clean",
        ],
        help="artifact or action to build (default: all)",
    )
    args = parser.parse_args()
    if args.target == "all":
        build_lspmux()
        build_hover_ui()
        build_gix_diff()
        install_lspmux()
    elif args.target == "lspmux":
        build_lspmux()
    elif args.target == "install-lspmux":
        install_lspmux()
    elif args.target in ("hover-ui", "iys-hover-ui"):
        build_hover_ui()
    elif args.target == "gix-diff":
        build_gix_diff()
    elif args.target == "check":
        check_workspace()
    elif args.target == "test":
        test_workspace()
    elif args.target == "clean":
        clean()
    return 0


if __name__ == "__main__":
    sys.exit(main())
