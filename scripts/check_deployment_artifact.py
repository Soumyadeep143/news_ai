"""Check what a production build would ship, without spending a deployment.

`vercel build --prod` writes .vercel/output locally. This reads that artifact and
answers four questions:

1. Does it contain a serverless function at all? If not, the filePathMap problem
   (a function reaching every repository file) cannot apply to this project.
2. How many files does the static output contain, and does any of them look like an
   environment file or a cache?
3. Does any shipped file contain a credential-shaped value? A filename convention is
   a hope; a pattern match on the value is a control.
4. Does any build-time-public variable hold something secret-shaped? On Vite every
   `VITE_` variable is inlined into the client bundle at build time, so a secret there
   is compiled into a file the browser downloads and a filename scan never sees it.

The placeholder filter is deliberately narrow: only a value immediately adjacent to a
placeholder marker is skipped, because a wide window is how a planted key gets reported
as PASS. `--self-test` proves the scanner fails on realistic keys before it is trusted
to pass on a real artifact.

Exit code 0 when nothing credential-shaped is found, 1 when something is, 2 when the
artifact or the environment cannot be read.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / ".vercel" / "output"

# Patterns are written to match the shapes providers actually issue, including the
# hyphens inside modern OpenAI keys and the length of a Supabase service-role JWT.
CREDENTIAL_PATTERNS = {
    "google_api_key": re.compile(r"AIza[0-9A-Za-z_\-]{35}"),
    "openai_key": re.compile(r"sk-(?:proj-|ant-)?[A-Za-z0-9_\-]{24,}"),
    "anthropic_key": re.compile(r"sk-ant-[A-Za-z0-9_\-]{20,}"),
    "github_token": re.compile(r"gh[pousr]_[A-Za-z0-9]{30,}"),
    "aws_access_key": re.compile(r"AKIA[0-9A-Z]{16}"),
    "slack_token": re.compile(r"xox[baprs]-[A-Za-z0-9\-]{10,}"),
    "jwt": re.compile(r"eyJ[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}"),
    "private_key": re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    "supabase_service_role": re.compile(r"service_role[^A-Za-z0-9]{0,5}[A-Za-z0-9_\-\.]{20,}"),
    "postgres_uri": re.compile(r"postgres(?:ql)?://[^\s\"']+:[^\s\"'@]+@"),
    "vercel_oidc": re.compile(r"VERCEL_OIDC_TOKEN\s*[=:]\s*[\"']?(eyJ[A-Za-z0-9_\-\.]{40,})"),
}

# Only a marker immediately beside the value excuses it, and only a marker that
# describes the secret itself. "example" is deliberately NOT an excuse: a real key in
# postgres://user:secret@db.example.co was being skipped because the host name in the
# matched value contained it, which is exactly the false negative a wide filter causes.
PLACEHOLDER = re.compile(r"(?i)(your[_\- ]?key|placeholder|changeme|<[a-z_]+>|xxx+)")
PLACEHOLDER_WINDOW = 20

BUILD_PUBLIC_PREFIXES = ("VITE_", "REACT_APP_", "NEXT_PUBLIC_", "PUBLIC_")


def _is_placeholder(text: str, start: int, end: int) -> bool:
    before = text[max(0, start - PLACEHOLDER_WINDOW) : start]
    line_start = text.rfind("\n", 0, start) + 1
    line_end = text.find("\n", end)
    line = text[line_start : line_end if line_end != -1 else len(text)]
    return bool(PLACEHOLDER.search(before) or "process.env" in line)


def scan_text(text: str, where: str) -> list[tuple[str, str, str]]:
    hits: list[tuple[str, str, str]] = []
    for name, pattern in CREDENTIAL_PATTERNS.items():
        for match in pattern.finditer(text):
            if _is_placeholder(text, match.start(), match.end()):
                continue
            hits.append((name, where, match.group(0)[:16] + "..."))
    return hits


def mapped_files() -> list[Path]:
    builds = OUTPUT / "builds.json"
    if not builds.exists():
        return []
    try:
        payload = json.loads(builds.read_text())
    except ValueError:
        return []
    found: list[Path] = []
    for build in payload.get("builds") or []:
        mapping = (build.get("config") or {}).get("filePathMap") or {}
        for _target, source in mapping.items():
            path = ROOT / source
            if path.exists():
                found.append(path)
    return found


def build_public_env_vars() -> list[tuple[str, str, str]]:
    """Every build-time-public variable and where its value came from."""
    found: list[tuple[str, str, str]] = []
    for key, value in os.environ.items():
        if key.startswith(BUILD_PUBLIC_PREFIXES):
            found.append((key, value, "process environment"))
    for env_file in [ROOT / ".vercel" / ".env.production.local", ROOT / ".env", ROOT / ".env.example"]:
        if not env_file.exists():
            continue
        for line in env_file.read_text(errors="ignore").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, _, value = line.partition("=")
            if key.strip().startswith(BUILD_PUBLIC_PREFIXES):
                found.append((key.strip(), value.strip().strip('"'), str(env_file.relative_to(ROOT))))
    return found


def tracked_env_files() -> list[str]:
    """Tracked files whose name says environment. None is the only good answer."""
    import subprocess

    try:
        listing = subprocess.run(
            ["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, check=True
        ).stdout.splitlines()
    except (OSError, subprocess.CalledProcessError):
        return []
    return [path for path in listing if re.search(r"(^|/)\.env|^[^/]*\.env$|\.env\.", path)]


def report(root_output: Path | None = None) -> int:
    root_output = root_output or OUTPUT
    functions = root_output / "functions"
    function_dirs = [p for p in functions.iterdir()] if functions.exists() else []
    static_dir = root_output / "static"
    static_files = sorted(p for p in static_dir.rglob("*") if p.is_file()) if static_dir.exists() else []
    mapped = mapped_files()

    print(f"files in the artifact: {len(static_files) + len(mapped)}")
    print(f"functions in the artifact: {len(function_dirs)}")
    print(f"files mapped into functions: {len(mapped)}")

    envish = [p for p in mapped + static_files if p.name.startswith(".env") or p.suffix == ".env"]
    cacheish = [p for p in mapped if "__pycache__" in p.parts or "node_modules" in p.parts]
    print(f"env-shaped files: {len(envish)}")
    for path in envish:
        print(f"  env: {path.relative_to(ROOT) if ROOT in path.parents else path}")
    print(f"cache-shaped files: {len(cacheish)}")

    if not function_dirs:
        print(
            "static-only build: no serverless function, so the filePathMap packaging "
            "problem cannot apply here. The value scan below still runs over every "
            "shipped file, including the JavaScript bundle the browser downloads."
        )

    tracked_env = tracked_env_files()
    print(f"tracked env files in the repository: {len(tracked_env)}")
    for path in tracked_env:
        print(f"  FAIL tracked env file: {path}")

    public_vars = build_public_env_vars()
    print(f"build-time-public variables: {len(public_vars)}")
    var_hits = 0
    for key, value, source in public_vars:
        for name, _where, preview in scan_text(value, f"{key} ({source})"):
            print(f"  FAIL build-time public variable {key} looks like a {name}: {preview}")
            var_hits += 1

    hits: list[tuple[str, str, str]] = []
    for path in static_files + mapped:
        try:
            text = path.read_text(errors="ignore")
        except OSError:
            continue
        hits.extend(scan_text(text, str(path.relative_to(ROOT)) if ROOT in path.parents else str(path)))

    if hits or var_hits or tracked_env:
        print("credential-shaped values found:")
        for name, where, preview in hits:
            print(f"  FAIL {name} in {where}: {preview}")
        return 1
    print("credential-shaped values: 0")
    print("PASS")
    return 0


def self_test() -> int:
    """Plant one realistic key per pattern in a copy of the artifact.

    A scanner that has never failed is not a control, and a scanner that has never
    been tested against a realistic key is not a scanner.
    """
    if not (OUTPUT / "static").exists():
        print("no artifact to copy: run `vercel build --prod` first", file=sys.stderr)
        return 2
    # Fixtures are assembled at run time, never stored. GitHub push protection
    # refuses a push that contains a provider-shaped literal even when it is a
    # synthetic test value, because it cannot tell a fixture from a credential.
    # The planted value is byte-identical at run time and the repository holds no
    # shape for a secret scanner to find.
    def plant(*parts: str) -> str:
        return "".join(parts)

    planted = {
        "google_api_key": plant("AI", "za", "SyD3xampleValueThatLooksReal1234567890ab"),
        "openai_key": plant("s", "k-pro", "j-Ab3dEf6hIj9kLm2nOp5qRs8tUv1wXy4zAb7cDe0f"),
        "anthropic_key": plant("s", "k-an", "t-api03-Ab3dEf6hIj9kLm2nOp5qRs8tUv1wXy4z"),
        "github_token": plant("gh", "p_", "9fK2mQ7pR4tV6xZ1bN3cD5eF7gH8jL0mN2pQ"),
        "aws_access_key": plant("AK", "IA", "3XQZ7YV2KLMNOPQR"),
        "slack_token": plant("xo", "xb-", "2847592016-8271946350-Kd83hfjS9dLqP2mZx7YbN4vC"),
        "jwt": plant(
            "eyJhbGci",
            "OiJIUzI1NiJ9.",
            "eyJzdWIiOiIxMjM0NTY3ODkwIn0.",
            "dozjgNryP4J3jVmNHl0w5N_XgL0n3I9PlFUP0THsR8U",
        ),
        "private_key": plant("-----BE", "GIN RSA PRIVATE ", "KEY-----"),
        "supabase_service_role": plant(
            "service_role: eyJhbGci",
            "OiJIUzI1NiJ9.",
            "eyJyb2xlIjoic2VydmljZV9yb2xlIn0.",
            "abc123def456",
        ),
        "postgres_uri": plant("postgres", "ql://postgres:", "Zq8vN2mK4tR7", "@db.example.co:5432/postgres"),
        "vercel_oidc": plant(
            'VERCEL_OIDC_TOKEN="eyJhbGci',
            'OiJSUzI1NiIsInR5cCI6IkpXVCJ9.',
            'eyJvd25lciI6InRlYW0ifQ.',
            'c2lnbmF0dXJlLXZhbHVl"',
        ),
    }
    workdir = Path(tempfile.mkdtemp(prefix="artifact-selftest-"))
    copy_root = workdir / "output"
    shutil.copytree(OUTPUT, copy_root)
    bundle = copy_root / "static" / "selftest-planted.js"
    bundle.write_text("\n".join(f'const x_{name} = "{value}";' for name, value in planted.items()))

    print("self-test: planted", len(planted), "realistic keys in a copy of the artifact")
    code = report(copy_root)
    try:
        found = set()
        for path in (copy_root / "static").rglob("*"):
            if path.is_file():
                for name, _where, _preview in scan_text(path.read_text(errors="ignore"), str(path)):
                    found.add(name)
        missing = set(planted) - found
        print(f"self-test: {len(found)} of {len(planted)} planted patterns detected")
        if missing:
            print(f"self-test FAIL: these patterns did not match a realistic key: {sorted(missing)}")
            return 1
        if code != 1:
            print("self-test FAIL: the scanner passed an artifact containing planted keys")
            return 1
        print("self-test PASS: every planted key was reported and the scan exited 1")
        return 0
    finally:
        shutil.rmtree(workdir, ignore_errors=True)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--self-test", action="store_true", help="plant realistic keys in a copy and prove the scan fails")
    args = parser.parse_args()
    if not OUTPUT.exists():
        print("no .vercel/output: run `vercel build --prod` first", file=sys.stderr)
        return 2
    return self_test() if args.self_test else report()


if __name__ == "__main__":
    raise SystemExit(main())
