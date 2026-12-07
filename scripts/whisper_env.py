"""
whisper_env.py — find a Python that already has faster-whisper, and only then
suggest installing one.

The skill does not care where Whisper lives. It cares that *some* interpreter
can `import faster_whisper`. This module looks, in order:

    1. --python <exe>                    explicit, always wins
    2. $WHISPER_PYTHON                   one env var beats every guess
    3. ./.venv                           the current working folder (recommended)
    4. <this skill>/.venv
    5. ./.rollup-env/<skill>/venv        environments other Rollup skills left here
    6. ../*/<sibling skill>/.venv        other Rollup skills, if Whisper is there
    7. python / python3 / py -3          whatever is on PATH
    8. the interpreter running this

The first two are configuration, the rest are convenience. Nothing is installed
implicitly — `resolve()` only reports, and the install path is the caller's
choice (see `install_hint`).

Import it from scripts, or run it directly to see what it finds:

    python scripts/whisper_env.py
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

PROBE = "import faster_whisper, sys; print('faster-whisper', getattr(faster_whisper, '__version__', 'ok'))"
SKILL = Path(__file__).resolve().parent.parent


def _project_env_homes() -> list[Path]:
    """Environments a skill leaves in the project: .rollup-env/<skill>."""
    cwd = Path.cwd()
    homes: list[Path] = []
    root = cwd / ".rollup-env"
    if root.is_dir():
        homes.extend(sorted(p for p in root.iterdir() if p.is_dir()))
    return homes


def _venv_python(venv: Path) -> Path | None:
    for rel in ("Scripts/python.exe", "bin/python", "bin/python3"):
        p = venv / rel
        if p.exists():
            return p
    return None


def _candidates(explicit: str | None) -> list[tuple[str, str]]:
    out: list[tuple[str, str]] = []

    if explicit:
        out.append((explicit, "--python"))
    env = os.environ.get("WHISPER_PYTHON")
    if env:
        out.append((env, "WHISPER_PYTHON"))

    for venv, label in [
        (Path.cwd() / ".venv", "current folder .venv"),
        (SKILL / ".venv", "skill .venv"),
    ]:
        py = _venv_python(venv)
        if py:
            out.append((str(py), label))

    # environments this library leaves in the project: <work>/.rollup-env/<skill>/venv
    for home in _project_env_homes():
        py = _venv_python(home / "venv")
        if py:
            out.append((str(py), f"project {home.parent.parent.name}/.rollup-env/{home.name}"))

    # other skills in the same library, e.g. therollupskills/*/.venv
    try:
        for sib in sorted(SKILL.parent.glob("*/.venv")):
            if sib.resolve() == (SKILL / ".venv").resolve():
                continue
            py = _venv_python(sib)
            if py:
                out.append((str(py), f"sibling {sib.parent.name}/.venv"))
    except Exception:
        pass

    for name in ("python", "python3", "py"):
        found = shutil.which(name)
        if found:
            out.append((found, f"PATH ({name})"))

    out.append((sys.executable, "current interpreter"))

    seen, uniq = set(), []
    for exe, src in out:
        key = os.path.normcase(os.path.abspath(exe))
        if key in seen:
            continue
        seen.add(key)
        uniq.append((exe, src))
    return uniq


def _works(exe: str, timeout: int = 60) -> str | None:
    """Return the probe line if this interpreter can import faster-whisper."""
    try:
        p = subprocess.run([exe, "-c", PROBE], capture_output=True, text=True, timeout=timeout)
    except Exception:
        return None
    if p.returncode != 0:
        return None
    return (p.stdout or "").strip() or "importable"


def resolve(explicit: str | None = None) -> tuple[str | None, str | None, list[tuple[str, str]]]:
    """
    Returns (python_exe, how_it_was_found, tried).

    `tried` is every candidate examined, so the caller can show the user what was
    actually checked rather than a shrug.
    """
    tried: list[tuple[str, str]] = []
    for exe, src in _candidates(explicit):
        info = _works(exe)
        tried.append((f"{exe}  [{src}]", info or "no faster-whisper"))
        if info:
            return exe, src, tried
    return None, None, tried


def install_hint(folder: Path | None = None) -> str:
    """The exact commands to put Whisper in the folder the user is working in."""
    folder = folder or Path.cwd()
    venv = folder / ".venv"
    if os.name == "nt":
        return "\n".join([
            f"  cd {folder}",
            "  python -m venv .venv",
            "  .venv\\Scripts\\python.exe -m pip install -U faster-whisper",
            f"  set WHISPER_PYTHON={venv}\\Scripts\\python.exe",
        ])
    return "\n".join([
        f"  cd {folder}",
        "  python3 -m venv .venv",
        "  .venv/bin/python -m pip install -U faster-whisper",
        f"  export WHISPER_PYTHON={venv}/bin/python",
    ])


def main() -> None:
    explicit = None
    args = sys.argv[1:]
    for i, a in enumerate(args):
        if a == "--python" and i + 1 < len(args):
            explicit = args[i + 1]

    exe, how, tried = resolve(explicit)
    print("whisper_env: candidates checked")
    for cand, status in tried:
        mark = "*" if exe and cand.startswith(exe) else " "
        print(f" {mark} {cand}\n     {status}")
    print()
    if exe:
        print(f"whisper_env: USING {exe}   ({how})")
        print(f"             set WHISPER_PYTHON={exe} to make this permanent")
        return
    print("whisper_env: no interpreter with faster-whisper found.")
    print("  Point the skill at one you already have:")
    print("    set WHISPER_PYTHON=C:\\path\\to\\python.exe      (or --python <exe>)")
    print("  …or install it into the folder you are working in:")
    print(install_hint())
    raise SystemExit(1)


if __name__ == "__main__":
    main()
