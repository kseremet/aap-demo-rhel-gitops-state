![Status](https://img.shields.io/badge/Status-WIP-yellow)
![Red Hat AAP](https://img.shields.io/badge/AAP-2.6%2B-red)
![RHEL System Roles](https://img.shields.io/badge/RHEL%20System%20Roles-certified-red)

# RHEL GitOps Desired State

This repository declares the intended configuration of four RHEL systems:
`web-01`, `web-02`, `db-01`, and `app-01`. AAP supplies the target inventory and
credentials and reconciles approved state using `site.yml` and
`redhat.rhel_system_roles`.

## How to run the human GitOps demonstration

The companion platform repository contains the local HTML deck at
`docs/decks/human-gitops/index.html` and the presenter runbook at
`docs/human-gitops-runbook.md`. Open the deck, complete its non-secret local
identity setup, and use its **Copy full file** buttons. Each snippet is the
complete resulting file for its named step. The "New lines" view explains the
change; copying still includes the entire resulting YAML file.

There are no commented-out scenario declarations in `group_vars/` or
`host_vars/`. Empty group overlay dictionaries mean no group-specific intent.
Alternative declarations are in the deck's YAML library. Do not activate every
alternative at once. The old broad uncomment helper is retired.

| Step | Declare or observe | Expected scope |
|---|---|---|
| Opening | Fleet baseline and actual management MACs | All four hosts; `/data` at 2 GiB. |
| Network | Secondary connection behavior plus unique host MAC/address | All four hosts; DHCP management and default route retained. |
| Group | Web-content volume and stable disk bindings | Both web hosts at 5 GiB; no web volume on non-web hosts. |
| Host | Web-01 volume-size exception | Web-01 at 6 GiB; web-02 stays at 5 GiB. |
| Optional policy | One web-group kernel setting | Web group only, subject to explicit host exceptions. |
| Idempotency | Apply the same approved Git revision | Declared values remain stable. |
| Drift | Reconcile a controlled secondary-interface deviation | Approved network address is restored. |

1. Work in a clean dedicated presenter clone; preserve development checkouts.
2. Prepare valid management identity, secondary network addressing, and disposable
   disk bindings before running a playbook. Committed `CHANGE_ME_*` management
   MAC tokens must be replaced with verified identities for the actual lab.
3. Review the complete YAML file and Git diff, run syntax checks, commit only the
   intended paths, and push the approved branch.
4. Watch the authenticated main-branch event, AAP project sync and reconciliation.
   Verify the job's SCM revision before interpreting the result.
5. Observe actual host state; deck diagrams illustrate expected outcomes and are
   not live telemetry. Each file copy replaces its named file, so reconcile any
   unrelated local changes before pasting into a different starting state.

The platform must configure and validate the main-only push route. Declaring a
JT does not itself install a webhook. PR branches and unmerged agent proposals
must not apply host configuration. A manual AAP relaunch supplies the trigger for
idempotency and drift demonstrations.

## Local preparation and validation

Use the existing validated Ansible environment. Copy configuration only when
absent and provide Automation Hub authentication through the approved local
secret configuration, not tracked files.

```bash
test -f ansible.cfg || cp ansible.cfg.example ansible.cfg
ansible-galaxy collection install -r collections/requirements.yml -p collections
ansible-playbook -i /absolute/path/to/managed-inventory.yml \
  --limit 'web-01:web-02:db-01:app-01' site.yml --syntax-check
```

| Dependency | Purpose |
|---|---|
| `redhat.rhel_system_roles` | Supported subsystem roles; installed in `collections/` locally and in the AAP reconciliation EE. |
| Ansible/AAP | Inventory, credentials, execution, audit and reconciliation. |
| Git hosting | Reviewable desired state and authenticated delivery to the execution path. |

The runtime `ansible.cfg`, `vault.yml`, local collections and private presenter
profiles are ignored. The deck does not carry API tokens or SSH keys. Registration
and subscription configuration must use the event's approved secret handling;
do not copy it into presentation snippets.

## Scope and merge behavior

| Layer | Location | Meaning |
|---|---|---|
| Fleet | `group_vars/all/` | Shared baseline. |
| Group | `group_vars/<group>/` | Service-specific intent. |
| Host | `host_vars/<host>/` | Device identity and explicit exceptions. |

Ansible provides inventory scope and variable precedence. This repository
explicitly combines separate dictionaries recursively in `tasks/prepare_vars.yml`,
then converts the merged values into each role's input format. Arbitrary
same-named dictionaries are not automatically deep-merged by Ansible.

The opening network baseline contains only the management DHCP profile. The deck
adds a complete secondary profile with `auto_gateway: false`. Broad unlisted-
profile deletion and management-firewall changes are outside this narrow demo.
The active web-02 kernel exception is retained.

## Repository-only reset

Reset uses a reviewed prepared-baseline Git commit/tag, not copied skeleton files.
Prepare that commit after setting valid management MACs, before enabling scenarios.
Use a clean dedicated clone; dirty checkouts and placeholder baselines are refused.
Do not discard or stash unrelated development work to make reset proceed.

```bash
# In a clean presenter clone, inspect and validate the prepared baseline first.
python3 tools/reset_state.py --ref YOUR_REVIEWED_BASELINE_TAG
ansible-playbook playbooks/reset_demo.yml \
  -e demo_reset_ref=YOUR_REVIEWED_BASELINE_TAG \
  -e demo_reset_confirm=true
git diff --check
git diff
```

This changes only working-tree `group_vars/` and `host_vars/` files, leaving HEAD
and index unchanged. It does not apply to hosts, restore infrastructure, remove
presenter identity, or shrink XFS. Review the resulting diff before a reset commit
and push; an automatic main-branch route will execute approved reset changes too.
A 6 GiB filesystem cannot be reset to 5 GiB by reverting YAML. Recreate disposable
storage fixtures through the rehearsed lab reset procedure before another
creation/growth demonstration.

## Layout

| Path | Purpose |
|---|---|
| `site.yml` | Role composition and reconciliation entry point. |
| `tasks/prepare_vars.yml` | Explicit merge and role-input conversion. |
| `group_vars/`, `host_vars/` | Active desired state only. |
| `playbooks/reset_demo.yml`, `tools/reset_state.py` | Guarded restoration from a reviewed Git baseline. |
| `tests/` | Offline reset safety regression checks. |
| `docs/testing.md` | Validation status and remaining live rehearsal. |

## Before marking the demonstration ready

Verify actual devices and network identity, main-only event routing, full-file
paste order, unchanged reruns, secondary-interface drift correction, and fixture
reset. See the testing log for checks performed; documentation and static checks
alone are not an end-to-end rehearsal.
