#!/usr/bin/env python3
"""Counts-only SEC-BOUND-0005 pre-commit redaction & forbidden-file scanner."""
from __future__ import annotations

import argparse
import json
import pathlib
import re
import subprocess

HOME_RX = re.compile(r"/home/[A-Za-z0-9._-]+|/Users/[A-Za-z0-9._-]+")
STORAGE_RX = re.compile(r"/storage/AI\b")
LAN_RX = re.compile(r"\b(?:10\.\d{1,3}|192\.168|172\.(?:1[6-9]|2\d|3[01]))(?:\.\d{1,3}){2}\b")
SNOWFLAKE_RX = re.compile(r"\b\d{17,20}\b")
TOKEN_RX = re.compile(
    r"(?:ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|sk-[A-Za-z0-9]{16,}|"
    r"xox[bp]-[A-Za-z0-9-]{10,}|AIza[0-9A-Za-z_-]{35}|-----BEGIN [A-Z ]*PRIVATE KEY-----|"
    r"[A-Za-z0-9_-]{23,28}\.[A-Za-z0-9_-]{6,7}\.[A-Za-z0-9_-]{27,})"
)
INTERNAL_PUBLIC_RX = re.compile(
    r"(?:hikari-lab-[A-Za-z0-9._-]+(?::[A-Za-z0-9._-]+)*|(?<![A-Za-z0-9_-])vulkan0-local(?![A-Za-z0-9_-])|LicenseRef-GTS-Commercial)"
)

FORBIDDEN_PATH_RX = re.compile(
    r"(?:^|/)(?:\.env(?:\.(?!example$|template$).+)?|auth\.json|auth\.lock|log_hash_salt|"
    r"state\.db.*|lcm\.db.*|projects\.db.*|.*\.sqlite.*|.*\.pem|.*\.key|.*\.lock|.*\.bak.*|"
    r"sessions|logs|memories|pairing|credentials|audio_cache|image_cache)(?:/|$)"
)


def list_candidate_files(repo_root: pathlib.Path) -> list[str]:
    res = subprocess.run(
        ["git", "-C", str(repo_root), "ls-files"],
        stdin=subprocess.DEVNULL, capture_output=True, text=True, shell=False, check=True,
    )
    tracked = set(ln.strip() for ln in res.stdout.splitlines() if ln.strip())
    st = subprocess.run(
        ["git", "-C", str(repo_root), "status", "--porcelain"],
        stdin=subprocess.DEVNULL, capture_output=True, text=True, shell=False, check=True,
    )
    for ln in st.stdout.splitlines():
        if len(ln) > 3:
            rel = ln[3:].strip().strip('"')
            p = repo_root / rel
            if p.is_file():
                tracked.add(rel)
            elif p.is_dir():
                for sf in p.rglob("*"):
                    if sf.is_file():
                        tracked.add(sf.relative_to(repo_root).as_posix())
    return sorted(tracked)


def main() -> int:
    ap = argparse.ArgumentParser(description="Counts-only SEC-BOUND-0005 leak scanner.")
    ap.add_argument("--repo-root", type=pathlib.Path, default=pathlib.Path(__file__).resolve().parents[1])
    ap.add_argument("--strict-public", action="store_true", help="Also reject internal GTS model/license slugs.")
    args = ap.parse_args()

    root = args.repo_root.resolve()
    files = list_candidate_files(root)
    violations: dict[str, dict[str, int]] = {}
    forbidden_files: list[str] = []

    for rel in files:
        if FORBIDDEN_PATH_RX.search(rel):
            forbidden_files.append(rel)
        fp = root / rel
        if not fp.is_file():
            continue
        txt = fp.read_bytes().decode("utf-8", errors="replace")
        is_scanner_tool = rel in ("tools/scan_redaction.py", "tools/export_public.py")
        counts = {
            "home_path": 0 if is_scanner_tool else len(HOME_RX.findall(txt)),
            "storage_path": 0 if is_scanner_tool else len(STORAGE_RX.findall(txt)),
            "lan_ip": 0 if is_scanner_tool else len(LAN_RX.findall(txt)),
            "snowflake": 0 if is_scanner_tool else len(set(SNOWFLAKE_RX.findall(txt))),
            "token_shape": 0 if is_scanner_tool else len(TOKEN_RX.findall(txt)),
        }
        if args.strict_public and not is_scanner_tool and not rel.startswith("LICENSES/"):
            counts["internal_slug"] = len(INTERNAL_PUBLIC_RX.findall(txt))
        if any(v > 0 for v in counts.values()):
            violations[rel] = counts

    report = {
        "repo_root_name": root.name,
        "strict_public": args.strict_public,
        "scanned_files_count": len(files),
        "forbidden_files_count": len(forbidden_files),
        "violating_files_count": len(violations),
        "violations_counts_only": violations,
        "ok": (len(forbidden_files) == 0 and len(violations) == 0 and len(files) > 0),
    }
    print(json.dumps(report, indent=2))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
