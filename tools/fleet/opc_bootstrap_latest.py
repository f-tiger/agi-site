#!/usr/bin/env python3
"""Evergreen Version-Agnostic Bootstrap Entrypoint for All 4 OPC Scheduled Roles.

Eliminates hardcoded version tags (`V29` / `V31` / `V34` / `V35`) and hardcoded
single-repo sync lists (`../siteready-ai`) from `Scheduled Tasks` triggers.

At wake-up, any of the 4 scheduled houses runs:
  python3 /home/antigravity/f-tiger/agi-site/tools/fleet/opc_bootstrap_latest.py --role <opc-moss|opc-rainmaker|opc-ic|opc-cro>

What it does automatically:
  1. Bootstraps `gh auth status` once so Git credential helpers & `gh api` are ready.
  2. Discovers all mounted companion repositories (`agi-site`, `evolutionary-furnace`,
     `siteready-ai`, `siteready-cloud-private`) and fast-forwards clean working trees
     to latest `origin/main` (skipping dirty trees safely so local work is never lost).
  3. Hot-loads the latest `main` version of private framework `f-tiger/evolutionary-furnace`
     (even when unmounted, via `gh api` into `/tmp/evolutionary-furnace-live/<sha>/`).
  4. Probes remote `HEAD` availability for `f-tiger/siteready-cloud-private`.
  5. Outputs a structured JSON manifest pointing the agent to the freshly synced
     `AGENTS.md`, `data/opc-moss-charter.json`, and authoritative role prompt file.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
from pathlib import Path
import subprocess
import sys
from typing import Any, Sequence

THIS_DIR = Path(__file__).resolve().parent
ROOT = THIS_DIR.parents[1]
WORKSPACE_OWNER_DIR = ROOT.parent
if str(THIS_DIR) not in sys.path:
    sys.path.insert(0, str(THIS_DIR))

import opc_furnace_v3_gates as furnace_v3  # noqa: E402


ROLE_TO_PROMPT: dict[str, str] = {
    "opc-moss": "docs/opc-moss-ceo-automation.md",
    "opc-rainmaker": "docs/opc-rainmaker-automation.md",
    "opc-ic": "docs/opc-ic-supervisor-automation.md",
    "opc-cro": "docs/opc-daily-automation.md",
}

COMPANION_REPOS: tuple[str, ...] = (
    "agi-site",
    "evolutionary-furnace",
    "siteready-ai",
    "siteready-cloud-private",
)


def _sync_mounted_repo(repo_dir: Path, *, allow_network: bool = True) -> dict[str, Any]:
    git_marker = repo_dir / ".git"
    if not git_marker.exists():
        return {"mounted": False, "status": "unmounted"}

    dirty = False
    try:
        st = subprocess.run(
            ["git", "-C", str(repo_dir), "status", "--porcelain"],
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
        dirty = bool(st.stdout.strip())
    except Exception:
        pass

    synced = False
    if allow_network:
        try:
            subprocess.run(
                ["git", "-C", str(repo_dir), "fetch", "origin", "main", "--quiet"],
                capture_output=True,
                timeout=10,
                check=False,
            )
            if not dirty:
                ff = subprocess.run(
                    ["git", "-C", str(repo_dir), "merge", "--ff-only", "origin/main", "--quiet"],
                    capture_output=True,
                    timeout=8,
                    check=False,
                )
                synced = ff.returncode == 0
        except Exception:
            synced = False

    head_sha = None
    try:
        rev = subprocess.run(
            ["git", "-C", str(repo_dir), "rev-parse", "HEAD"],
            capture_output=True,
            text=True,
            timeout=4,
            check=False,
        )
        if rev.returncode == 0:
            head_sha = rev.stdout.strip()
    except Exception:
        pass

    return {
        "mounted": True,
        "dirty_preserved": dirty,
        "fast_forwarded": synced,
        "head_sha": head_sha,
    }


def _probe_remote_repo_head(owner_repo: str, *, allow_network: bool = True) -> str | None:
    if not allow_network:
        return None
    try:
        proc = subprocess.run(
            ["gh", "api", f"repos/{owner_repo}/commits/main", "--jq", ".sha"],
            capture_output=True,
            text=True,
            timeout=6,
            check=False,
        )
        sha = proc.stdout.strip() if proc.returncode == 0 else ""
        return sha if len(sha) == 40 else None
    except Exception:
        return None


def bootstrap_role(role: str, *, allow_network: bool = True) -> dict[str, Any]:
    if role not in ROLE_TO_PROMPT:
        raise ValueError(f"Unknown OPC role {role!r}; expected one of {sorted(ROLE_TO_PROMPT)}")

    now_iso = dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    gh_auth_ok = False
    if allow_network:
        try:
            proc = subprocess.run(["gh", "auth", "status"], capture_output=True, timeout=5, check=False)
            gh_auth_ok = proc.returncode == 0
        except Exception:
            gh_auth_ok = False

    repo_states: dict[str, Any] = {}
    for rname in COMPANION_REPOS:
        rpath = ROOT if rname == "agi-site" else (WORKSPACE_OWNER_DIR / rname)
        state = _sync_mounted_repo(rpath, allow_network=allow_network)
        if not state["mounted"] and rname in ("evolutionary-furnace", "siteready-cloud-private"):
            rem_sha = _probe_remote_repo_head(f"f-tiger/{rname}", allow_network=allow_network)
            state["remote_gh_api_head_sha"] = rem_sha
            state["remote_reachable"] = rem_sha is not None
        repo_states[rname] = state

    furnace_meta = furnace_v3.load_latest_furnace_runtime(
        force_offline=not allow_network,
        force_reload=True,
    )

    charter_path = ROOT / "data" / "opc-moss-charter.json"
    charter_id = None
    moss_mode = None
    if charter_path.is_file():
        try:
            ch = json.loads(charter_path.read_text(encoding="utf-8"))
            charter_id = ch.get("charter_id")
            moss_mode = ch.get("mode") or ch.get("moss_governance_mode")
        except Exception:
            pass

    prompt_rel = ROLE_TO_PROMPT[role]
    prompt_abs = str((ROOT / prompt_rel).resolve())
    agents_abs = str((ROOT / "AGENTS.md").resolve())

    return {
        "ok": True,
        "bootstrapped_at_utc": now_iso,
        "bootstrap_protocol": "EVERGREEN_VERSION_AGNOSTIC_LATEST_MAIN",
        "role": role,
        "gh_auth_ok": gh_auth_ok,
        "active_charter_id": charter_id,
        "moss_governance_mode": moss_mode,
        "furnace_runtime": furnace_meta,
        "repositories": repo_states,
        "mandatory_next_read": {
            "agents_rules_path": agents_abs,
            "authoritative_role_prompt_path": prompt_abs,
            "charter_path": str(charter_path.resolve()),
            "instruction": (
                f"Re-read freshly synced {agents_abs} and {prompt_abs} from disk NOW; "
                "they supersede any older V* version string stored in the Scheduled Tasks trigger UI."
            ),
        },
    }


def selftest() -> int:
    for r in ROLE_TO_PROMPT:
        manifest = bootstrap_role(r, allow_network=False)
        assert manifest["ok"] is True and manifest["role"] == r
        assert Path(manifest["mandatory_next_read"]["authoritative_role_prompt_path"]).is_file(), manifest
        assert manifest["furnace_runtime"]["source_mode"] == "embedded_v4_fallback"
    print("ok: opc_bootstrap_latest selftest passed across all 4 roles (opc-moss, opc-rainmaker, opc-ic, opc-cro)")
    return 0


def main(argv: Sequence[str]) -> int:
    parser = argparse.ArgumentParser(description="Evergreen Version-Agnostic Bootstrap for OPC Scheduled Roles.")
    parser.add_argument("--role", choices=sorted(ROLE_TO_PROMPT.keys()), default="opc-moss")
    parser.add_argument("--no-network", action="store_true", help="Skip network git fetch / gh api calls.")
    parser.add_argument("--selftest", action="store_true", help="Run offline deterministic unit tests.")
    args = parser.parse_args(list(argv))

    if args.selftest:
        return selftest()

    manifest = bootstrap_role(args.role, allow_network=not args.no_network)
    print(json.dumps(manifest, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
