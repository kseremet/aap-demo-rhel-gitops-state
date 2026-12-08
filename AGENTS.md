# RHEL GitOps State Demo

This folder is the human-maintained desired-state side of the RHEL GitOps event
demo **From Admin to Maintainer: Agentic Ops and GitOps for RHEL**.

## Purpose

RHEL desired state is reviewed in Git and applied by AAP using RHEL System
Roles. Maintainers can make changes directly or review a CrewAI proposal.
Every change should leave a clear diff and verification steps.

## Ownership rules

- RHEL desired state belongs here.
- `group_vars/all/` contains fleet-wide intent.
- `group_vars/<group>/` contains role-specific intent.
- `host_vars/<host>/` contains stable host-specific intent.
- Host names are stable identities; management IP addresses are supplied by the
  platform-owned AAP inventory.
- Do not add KubeVirt provisioning, VM deletion, SSH key generation, OpenShift
  tokens, or generated discovery output here.

## Required variable layering

The merge order is fleet baseline, then group overlay, then host overlay.
The most specific layer wins. Inspect `tasks/prepare_vars.yml`, `site.yml`,
and the relevant variable files before proposing changes.

- Use the existing baseline, group, and host variable names for an existing
  subsystem. For a new configurable role, define separate layer dictionaries
  following the existing naming pattern. Add the recursive merge and any
  required type conversion to `tasks/prepare_vars.yml`.
- Give each layer an empty default when there is no setting at that scope.
  This preserves the behavior of hosts outside the requested change without
  needing placeholder files.
- Produce the final role inputs in `tasks/prepare_vars.yml` under the exact
  variable names expected by the role. Keep merging, key mapping, default
  selection, and type conversion there. For example, prepare
  `crypto_policies_policy` and `crypto_policies_reboot_ok` there from the merged
  crypto policy configuration.
- Keep `site.yml` focused on invoking roles with the prepared inputs, any
  applicability guard, and tags. Keep role-input processing and assignment
  out of the invocation's `vars:` block. For optional configuration, gate the
  role on a prepared policy value being present. Keep host names out of role
  conditions. A canary's values belong in `host_vars/<canary>/`.
- Include the scoped declarations, merge logic, and role wiring together
  when introducing a new role. Explain the effective values for the target
  and at least one host outside scope.
- Use the official RHEL System Role and its versioned documentation when a
  supported role meets the requirement. For a system-wide crypto-policy
  canary, verify the current policy and the installed subpolicy, honor any
  reboot constraint, and use the existing local TLS probe where available.
- Use read-only evidence. For observed drift from an existing declaration,
  identify the declared value and propose reconciliation when that is enough.
  When proposing a new state, include syntax, scope, and host verification.

## Demonstration narrative

1. Show the fleet and its groups in AAP.
2. Change one desired-state file in Git.
3. Commit and push the change.
4. Let AAP sync the project and run reconciliation.
5. Verify the RHEL host converges to the declared state.
6. Repeat with baseline, group, and host-specific changes.

## Companion repository

The platform/bootstrap repository is `aap-demo-rhel-gitops-platform`. It creates
the VMs, discovers their visible management IPs, creates the AAP credentials and
inventory, and configures the AAP project that points to this repository.
