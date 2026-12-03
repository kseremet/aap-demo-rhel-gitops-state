"""Reset must refuse dirty/invalid state and preserve the presenter's Git context."""
import importlib.util
from pathlib import Path
import subprocess

import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("reset_state", ROOT / "tools/reset_state.py")
reset = importlib.util.module_from_spec(spec)
spec.loader.exec_module(reset)


def git(root, *args):
    return subprocess.check_output(["git", "-C", str(root), *args], text=True).strip()


@pytest.fixture
def repo(tmp_path):
    git(tmp_path, "init", "-q")
    git(tmp_path, "config", "user.email", "test@example.invalid")
    git(tmp_path, "config", "user.name", "Test")
    for i, host in enumerate(("web-01", "web-02", "db-01", "app-01")):
        p = tmp_path / f"host_vars/{host}/network.yml"
        p.parent.mkdir(parents=True)
        p.write_text(f'network_host_overlay:\n  primary_dhcp:\n    mac: "02:00:00:00:00:{i:02x}"\n')
    p = tmp_path / "group_vars/all/storage.yml"
    p.parent.mkdir(parents=True)
    p.write_text("size: 2g\n")
    git(tmp_path, "add", ".")
    git(tmp_path, "commit", "-qm", "Prepared opening")
    baseline = git(tmp_path, "rev-parse", "HEAD")
    return tmp_path, baseline


def test_clean_reset_restores_only_variables_without_changing_head_or_index(repo):
    root, baseline = repo
    (root / "group_vars/all/storage.yml").write_text("size: 6g\n")
    (root / "application.txt").write_text("keep this\n")
    git(root, "add", ".")
    git(root, "commit", "-qm", "Scenario")
    head, index = git(root, "rev-parse", "HEAD"), git(root, "write-tree")
    reset.restore(root, baseline, apply=True)
    assert (root / "group_vars/all/storage.yml").read_text() == "size: 2g\n"
    assert (root / "application.txt").read_text() == "keep this\n"
    assert git(root, "rev-parse", "HEAD") == head
    assert git(root, "write-tree") == index
    assert git(root, "diff", "--cached") == ""


@pytest.mark.parametrize("dirty", ["tracked", "untracked", "staged"])
def test_dirty_checkout_is_refused_without_modifying_anything(repo, dirty):
    root, baseline = repo
    path = root / ("group_vars/all/storage.yml" if dirty != "untracked" else "notes.txt")
    path.write_text("preserve my work\n")
    if dirty == "staged":
        git(root, "add", str(path.relative_to(root)))
    index = git(root, "write-tree")
    with pytest.raises(ValueError, match="dirty"):
        reset.restore(root, baseline, apply=True)
    assert path.read_text() == "preserve my work\n"
    assert git(root, "write-tree") == index


def test_placeholder_baseline_is_refused(repo):
    root, _ = repo
    path = root / "host_vars/web-01/network.yml"
    path.write_text("network_host_overlay:\n  primary_dhcp:\n    mac: CHANGE_ME_WEB01_DHCP_MAC\n")
    git(root, "add", ".")
    git(root, "commit", "-qm", "Unprepared identity")
    with pytest.raises(ValueError, match="placeholders"):
        reset.restore(root, "HEAD", apply=True)
    assert git(root, "status", "--porcelain") == ""


def test_invalid_ref_and_symlink_baseline_are_refused(repo):
    root, _ = repo
    with pytest.raises(subprocess.CalledProcessError):
        reset.restore(root, "does-not-exist", apply=True)
    path = root / "group_vars/all/external.yml"
    path.symlink_to("/etc/passwd")
    git(root, "add", ".")
    git(root, "commit", "-qm", "Invalid symlink baseline")
    with pytest.raises(ValueError, match="regular YAML"):
        reset.restore(root, "HEAD", apply=True)
    assert git(root, "status", "--porcelain") == ""
