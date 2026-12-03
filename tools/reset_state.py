#!/usr/bin/env python3
"""Restore declared variables from a reviewed Git baseline, never host state."""
import argparse
from pathlib import Path
import re
import subprocess
import sys


def git(root, *args):
    return subprocess.check_output(["git", "-C", str(root), *args], text=True).strip()


def restore(root, ref, apply=False):
    if git(root, "status", "--porcelain", "--untracked-files=all"):
        raise ValueError("Checkout is dirty. Use a clean dedicated presenter clone; no files were changed.")
    commit = git(root, "rev-parse", "--verify", f"{ref}^{{commit}}")
    paths = git(root, "ls-tree", "-r", "--name-only", commit, "--", "group_vars", "host_vars").splitlines()
    if not paths:
        raise ValueError("The baseline contains no declared group/host state.")
    for path in paths:
        if not path.endswith((".yml", ".yaml")):
            raise ValueError(f"Unexpected variable-tree file: {path}")
        mode = git(root, "ls-tree", commit, "--", path).split()[0]
        if mode != "100644":
            raise ValueError(f"Baseline variable must be a regular YAML file: {path}")
        contents = git(root, "show", f"{commit}:{path}")
        if re.search(r"CHANGE_ME_|__[A-Z0-9_]+__|ACTUAL_.*MAC|APPROVED_.*ADDRESS", contents):
            raise ValueError(f"Baseline still contains presenter placeholders: {path}")
    # Each host in this fleet must retain populated management identity.
    import yaml
    for host in ("web-01", "web-02", "db-01", "app-01"):
        content = yaml.safe_load(git(root, "show", f"{commit}:host_vars/{host}/network.yml"))
        mac = content["network_host_overlay"]["primary_dhcp"]["mac"]
        if not isinstance(mac, str) or not re.fullmatch(r"[0-9a-fA-F]{2}(?::[0-9a-fA-F]{2}){5}", mac):
            raise ValueError(f"Invalid management MAC in baseline for {host}")
    if apply:
        # Restore only declared variables. Never change HEAD, index, runtime,
        # credentials, playbooks, or the presenter's branch. Git also removes
        # tracked variable files absent from the selected baseline.
        subprocess.run(["git", "-C", str(root), "restore", f"--source={commit}",
                        "--worktree", "--", "group_vars", "host_vars"], check=True)
    return commit, len(paths)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ref", required=True, help="Reviewed prepared-baseline commit/tag")
    parser.add_argument("--apply", action="store_true", help="Modify variable files in a clean checkout")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    try:
        commit, count = restore(root, args.ref, args.apply)
    except (ValueError, KeyError, TypeError, subprocess.CalledProcessError) as exc:
        print(f"Reset refused: {exc}", file=sys.stderr)
        return 1
    print(f"{'Restored' if args.apply else 'Validated'} {count} variable files from {commit}.")
    print("HEAD and index are unchanged. Review the diff before committing. No hosts were changed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
