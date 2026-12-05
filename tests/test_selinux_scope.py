"""Offline regression checks for the layered, web-01-only SELinux policy."""
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]


def load_yaml(relative_path):
    with (ROOT / relative_path).open(encoding="utf-8") as stream:
        return yaml.safe_load(stream) or {}


def recursive_combine(base, overlay):
    result = dict(base)
    for key, value in overlay.items():
        if isinstance(value, dict) and isinstance(result.get(key), dict):
            result[key] = recursive_combine(result[key], value)
        else:
            result[key] = value
    return result


def merged_role_inputs(host):
    baseline = load_yaml("group_vars/all/selinux.yml")
    group = load_yaml("group_vars/web_servers/selinux.yml")
    host_vars = load_yaml(f"host_vars/{host}/selinux.yml")
    fcontexts = recursive_combine(
        recursive_combine(baseline.get("selinux_fcontexts_baseline", {}),
                          group.get("selinux_fcontexts_group", {})),
        host_vars.get("selinux_fcontexts_host", {}),
    )
    restore_dirs = recursive_combine(
        recursive_combine(baseline.get("selinux_restore_dirs_baseline", {}),
                          group.get("selinux_restore_dirs_group", {})),
        host_vars.get("selinux_restore_dirs_host", {}),
    )
    return list(fcontexts.values()), list(restore_dirs.values())


def test_selinux_inputs_are_merged_only_for_web01():
    fcontexts, restore_dirs = merged_role_inputs("web-01")
    assert fcontexts == [{
        "target": "/srv/rhel-gitops-selinux-demo(/.*)?",
        "setype": "httpd_sys_content_t",
        "state": "present",
    }]
    assert restore_dirs == ["/srv/rhel-gitops-selinux-demo"]
    assert merged_role_inputs("web-02") == ([], [])


def test_selinux_merge_and_role_are_selected_by_selinux_tag():
    prepare = load_yaml("tasks/prepare_vars.yml")
    site = load_yaml("site.yml")[0]
    selinux_merge = [task for task in prepare if task.get("name") == "Prepare SELinux role inputs"]
    selinux_role = [task for task in site["tasks"] if task.get("name") == "Enforce SELinux policy and file contexts"]
    assert len(selinux_merge) == len(selinux_role) == 1
    assert "selinux" in selinux_merge[0]["tags"]
    assert selinux_merge[0]["ansible.builtin.set_fact"] == {
        "selinux_fcontexts": "{{ _fcontexts.values() | list }}",
        "selinux_restore_dirs": "{{ _restore_dirs.values() | list }}",
    }
    merge_vars = selinux_merge[0]["vars"]
    assert "selinux_fcontexts_baseline" in merge_vars["_fcontexts"]
    assert "selinux_fcontexts_group" in merge_vars["_fcontexts"]
    assert "selinux_fcontexts_host" in merge_vars["_fcontexts"]
    assert merge_vars["_fcontexts"].index("combine(selinux_fcontexts_group") < merge_vars["_fcontexts"].index("combine(selinux_fcontexts_host")
    assert "selinux_restore_dirs_baseline" in merge_vars["_restore_dirs"]
    assert "selinux_restore_dirs_group" in merge_vars["_restore_dirs"]
    assert "selinux_restore_dirs_host" in merge_vars["_restore_dirs"]
    assert merge_vars["_restore_dirs"].index("combine(selinux_restore_dirs_group") < merge_vars["_restore_dirs"].index("combine(selinux_restore_dirs_host")
    assert "selinux" in selinux_role[0]["tags"]
    assert selinux_role[0]["when"] == (
        "selinux_fcontexts | length > 0 or selinux_restore_dirs | length > 0"
    )
    assert "vars" not in selinux_role[0]
    include_role = selinux_role[0]["ansible.builtin.include_role"]
    assert include_role["name"] == "redhat.rhel_system_roles.selinux"
    assert include_role["apply"] == {"tags": ["selinux"]}
    assert "vars" not in include_role


if __name__ == "__main__":
    test_selinux_inputs_are_merged_only_for_web01()
    test_selinux_merge_and_role_are_selected_by_selinux_tag()
    print("SELinux scope and tag checks passed")
