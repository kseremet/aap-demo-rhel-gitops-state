# Testing log

The human GitOps deck and clean active-state workflow have offline/browser
validation. Partial does not establish live fleet or webhook readiness.

| Component | Status | Last tested | Notes |
|---|---|---|---|
| Active desired-state YAML and scope | Partial | 2026-11-28 | All 26 active variable files parsed with duplicate-key rejection. Group and host storage inheritance and network never-default behavior checked using Ansible's combine filter. Existing active values were preserved except removal of the unbound secondary profile and broad profile cleanup from the opening network baseline. |
| Prepared-baseline repository reset | Partial | 2026-11-28 | Six regression cases cover clean variable-only restore, dirty tracked/untracked/staged refusal, placeholder refusal, invalid refs and symlink refusal; HEAD/index and unrelated content preserved. Playbook syntax and production-profile lint pass. |
| Human GitOps HTML deck | Partial | 2026-11-28 | All 24 scenes reviewed in a browser. Full-file copying from the highlighted view preserves management identity and storage bindings. Notes, YAML library, keyboard navigation, profile persistence, conflicting-drift rejection and copy locking checked. Synthetic browser profile was cleared. |
| Human GitOps live sequence | Not tested | — | Networking, group/host storage, idempotency and drift must be rehearsed on the actual fleet. |
| Main-only webhook reconciliation | Not tested | — | Supplied by platform configuration; verify authenticated main-only delivery and source revision before the event. |
| SELinux scope/tag wiring | Offline test added; not run in this environment | — | `python3 tests/test_selinux_scope.py` checks baseline → web-group → host merge inputs, confirms web-01 receives the mapping/restore path and web-02 has empty inputs, and checks both tasks have the `selinux` tag plus role skip conditions. The test is offline and does not apply state to hosts. |

## SELinux PR validation procedure

Use the project Ansible/AAP execution environment and a valid inventory. The
`prepare_vars.yml` SELinux-specific task is tagged `selinux`, independently of
the other preparation tasks. To confirm selection without applying changes:

```bash
ansible-playbook -i /absolute/path/to/managed-inventory.yml site.yml \
  --tags selinux --list-tasks
python3 tests/test_selinux_scope.py
```

The task listing should include **Prepare SELinux role inputs** and **Enforce
SELinux policy and file contexts**. Since the role is dynamically included,
`--list-tasks` may list the include task without enumerating the role's internal
tasks. The offline test checks declared input scope and tag/condition wiring;
it does not assert live web-02 state. No unmerged branch was applied to hosts.

Role inputs match the installed SELinux role README on `web-01` (RHEL 9.9;
`redhat.rhel_system_roles` is in `collections/requirements.yml`):
`selinux_fcontexts` is a list of dictionaries and `selinux_restore_dirs` a list
of filesystem trees. Versioned reference: SELinux role README v1.120.5, sections
`selinux_fcontexts` and `selinux_restore_dirs`,
[reference URL](http://rhel-gitops-wiki.koray.svc.cluster.local:8080/roles/redhat.rhel_system_roles/1.120.5/selinux),
snapshot `03c5f60b56936646188f`.

## Validation notes

- The combined platform/state suite passed 47 checks: 35 existing checks and
  12 new deck/reset checks. JavaScript syntax and documentation links/snippets
  passed. The deck contains 21 opening reference files and 11 alternative examples.
- Scenario declarations moved from commented variable blocks into the deck's
  canonical content. The active web-02 host kernel exception and baseline values
  are preserved. Templates were removed and reset now requires a reviewed Git
  baseline in a clean dedicated presenter clone.
- No commits, pushes, host changes, webhook reconfiguration or live reset were
  performed. Reset behavior was exercised only in temporary test repositories.

## Open issues

- Complete actual network identity in the private presenter setup; syntax checks
  cannot establish that addresses are approved, unused or on the intended L2.
- Rehearse network/default-route behavior, disk identity/capacity, storage fixture
  recreation, idempotency, drift recovery, reset and actual session timings.
- Implement/verify authenticated main-only delivery and approved SCM revision selection.
- Prepare and validate the opening Git tag after actual management identity and
  runtime fixtures agree. Repository reset does not shrink XFS or remove an
  undeclared runtime network profile by omission.
