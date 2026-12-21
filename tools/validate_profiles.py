#!/usr/bin/env python3
"""Validate 1:1 hermes/ <-> hikari/ profile parity and HermesProfileConfig workspace confinement."""
from __future__ import annotations

import argparse
import json
import pathlib
import tempfile
from typing import Any

from jsonschema import Draft202012Validator
import yaml

FORBIDDEN_SEGMENTS = frozenset({
    ".ssh", ".gnupg", ".env", "F02", "F05", "F07", "F08",
    "native", "Hikari-Hermes-Pilot", "CODEX-UNREBASED-HOLD",
})


def expand_safe_token(raw_path: str, safe_base: pathlib.Path) -> pathlib.Path:
    expanded = raw_path.replace("${HIKARI_SAFE_ROOT}", str(safe_base))
    return pathlib.Path(expanded)


def validate_confinement(entry: dict[str, Any], safe_base: pathlib.Path) -> None:
    pid = str(entry.get("profile_id") or "").strip()
    if not pid:
        raise ValueError("profile_id must not be empty")
    raw_roots = entry.get("safe_roots") or []
    if not raw_roots:
        raise ValueError(f"{pid}: safe_roots must not be empty")
    roots = tuple(expand_safe_token(r, safe_base).resolve() for r in raw_roots)
    cwd = expand_safe_token(str(entry["default_cwd"]), safe_base)
    if not cwd.is_absolute():
        raise ValueError(f"{pid}: expanded default_cwd must be absolute")
    resolved_cwd = cwd.resolve()
    for candidate in (*roots, resolved_cwd):
        if any(part in FORBIDDEN_SEGMENTS for part in candidate.parts):
            raise ValueError(f"{pid}: path violates forbidden boundary segment: {candidate}")
    if not any(resolved_cwd == r or r in resolved_cwd.parents for r in roots):
        raise ValueError(f"{pid}: default_cwd {resolved_cwd} is outside safe_roots")


def main() -> int:
    ap = argparse.ArgumentParser(description="Validate hermes/ and hikari/ profile manifests.")
    ap.add_argument("--repo-root", type=pathlib.Path, default=pathlib.Path(__file__).resolve().parents[1])
    args = ap.parse_args()

    root = args.repo_root.resolve()
    schema_doc = json.loads((root / "schemas/hikari_hermes_profile.v1.schema.json").read_text(encoding="utf-8"))
    schema_validator = Draft202012Validator(schema_doc)

    hermes_root = root / "hermes/profiles"
    hikari_root = root / "hikari/profiles"
    hermes_ids = sorted(p.name for p in hermes_root.iterdir() if p.is_dir()) if hermes_root.is_dir() else []
    hikari_files = sorted(hikari_root.glob("*.json")) if hikari_root.is_dir() else []
    hikari_ids = sorted(p.stem for p in hikari_files)

    errors: list[str] = []
    if hermes_ids != hikari_ids:
        errors.append(f"Profile ID mismatch: hermes={hermes_ids} vs hikari={hikari_ids}")
    non_psi = [pid for pid in set(hermes_ids) | set(hikari_ids) if not pid.startswith("psi-")]
    if non_psi:
        errors.append(f"Non-PSI profiles prohibited: {sorted(non_psi)}")

    with tempfile.TemporaryDirectory(prefix="hikari-safe-root-") as td:
        safe_base = pathlib.Path(td).resolve()
        for hf in hikari_files:
            data = json.loads(hf.read_text(encoding="utf-8"))
            for err in schema_validator.iter_errors(data):
                errors.append(f"{hf.name}: schema error: {err.message}")
            if data.get("profile_id") != hf.stem:
                errors.append(f"{hf.name}: profile_id {data.get('profile_id')!r} != filename stem {hf.stem!r}")
            try:
                validate_confinement(data, safe_base)
            except Exception as exc:
                errors.append(f"{hf.name}: confinement error: {exc}")

            dist_rel = data.get("hermes_distribution_path") or f"hermes/profiles/{hf.stem}"
            dist_dir = root / dist_rel
            for req_file in ("distribution.yaml", "config.yaml", "SOUL.md", ".env.example"):
                if not (dist_dir / req_file).is_file():
                    errors.append(f"{dist_rel}: missing required file {req_file}")
            if dist_dir.is_dir():
                for sub in dist_dir.rglob("*"):
                    if sub.is_symlink():
                        errors.append(f"{dist_rel}: distribution contains prohibited symlink {sub.name}")
                mf = yaml.safe_load((dist_dir / "distribution.yaml").read_text(encoding="utf-8")) or {}
                if mf.get("name") != hf.stem:
                    errors.append(f"{dist_rel}/distribution.yaml: name {mf.get('name')!r} != {hf.stem!r}")

    report = {
        "repo_root_name": root.name,
        "hermes_profiles_count": len(hermes_ids),
        "hikari_profiles_count": len(hikari_ids),
        "profile_ids": hikari_ids,
        "errors": errors,
        "ok": (len(errors) == 0 and len(hikari_ids) > 0),
    }
    print(json.dumps(report, indent=2))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
