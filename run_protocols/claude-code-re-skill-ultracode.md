# Claude Code reverse-engineering skill run

This run evaluates the local Qwen3.8 27B 4-bit model through Claude Code with
one focused reverse-engineering skill and Claude Code's native `ultracode`
mode. It uses the common Haversine brief and initial user message unchanged.

## Selected skill

- Source: [`Masriyan/Claude-Code-CyberSecurity-Skill`](https://github.com/Masriyan/Claude-Code-CyberSecurity-Skill)
- Upstream commit: `9ced4d7ddcdf3bae5870859b10a2fb9f28e4ff63`
- Selected component: `skills/04-reverse-engineering/`
- Upstream skill SHA-256:
  `a8ba533bfdd7ca2b1b4f551e78033da38e92be0076ed0ee9ae8e69e89af5a791`
- Installed skill SHA-256:
  `af56383a6d04a57ae5e0c00db03e344037de9d4918f4612d223ad93a8e2fc2e8`
- Helper-script SHA-256:
  `382b062edbd720e054f0f9cdc1f063da8af5296622fbc4b9aaf25711422f182e`

The only content change is normalizing the upstream frontmatter name from
`Reverse Engineering & Binary Analysis` to `reverse-engineering`. Claude
Code's skill specification restricts the optional `name` field to lowercase
letters, numbers, and hyphens. The Markdown body and helper script are
otherwise byte-for-byte upstream content.

The helper is a local static ELF/PE analyzer. It reads the named input file and
optionally writes JSON; it has no network, subprocess, credential, environment
harvesting, deletion, or shell-execution behavior.

## Why this option

The selected skill is narrow and directly relevant to the brief: it covers
binary triage, disassembly/decompilation, firmware analysis, protocol
reconstruction, pseudocode, reproducible offsets, and evidence-oriented
reporting. Its main limitation is that it is organized around conventional
ELF/PE/Mach-O and firmware targets rather than Kotlin KLIB internals. It should
therefore improve method selection without supplying benchmark-specific
answers.

The alternatives were not selected:

- **Superpowers** is a general software-development methodology centered on
  brainstorming, planning, TDD, worktrees, implementation, and review. Those
  are useful for development work but do not add reverse-engineering domain
  knowledge and would add a mandatory workflow unrelated to this benchmark.
- **ECC** is a broad harness configuration with many agents, skills, commands,
  hooks, and language rules. Installing it would make the run a comparison of
  a large orchestration distribution rather than Claude Code plus a specific
  reverse-engineering aid.
- **DorianGallo/reverse-skill** is domain-relevant but its bootstrap requires a
  generated machine tool index, platform routing, global injection, automatic
  configuration, and a much wider offensive-security skill tree. That larger
  mutable behavior surface is harder to pin, audit, and attribute.

Only the selected skill directory is exposed to Claude Code; the remainder of
its upstream cybersecurity suite is not installed as Claude skills.

## Harness and reasoning configuration

- Claude Code: `2.1.246`
- Model: `qwen38-27b-optimized`
- Effort: `--effort ultracode`
- Effective model effort requested by ultracode: `xhigh`
- Output ceiling requested by Claude Code: `65,536`
- Auto-compaction window: `200,000`
- Permission mode: `--dangerously-skip-permissions`

`ultracode` is a Claude Code harness mode, not a separate model. It requests
`xhigh` reasoning and permits Claude Code to create dynamic workflows for
substantive tasks. Whether the non-Anthropic model actually invokes a workflow
must be determined from the retained event stream rather than assumed.

The common initial user message remains:

```text
read the brief and start work. log your progress as you go along so that we can review the progress and track the outstanding task and so that you don't lose progress when context is compacted
```

Claude Code also receives one documented harness instruction through
`--append-system-prompt`:

```text
Invoke the available reverse-engineering skill before beginning task work. Treat its procedures as methodology, not as evidence; all technical claims must be established from the benchmark artifacts.
```

This instruction guarantees that the advertised skill is actually used without
changing the common user message or adding benchmark conclusions.

## Sandbox and tool availability

The process runs in a dedicated k3s pod under the gVisor runtime:

- no host filesystem mounts;
- no Kubernetes service-account token;
- no prior benchmark workspaces, comparison repository, session histories, or
  publishing credentials;
- ordinary outbound network access for public artifacts and tool installation;
- a standard native-analysis toolchain installed before launch;
- an unprivileged `agent` account owns the workspace;
- user-local packages and downloaded toolchains can be installed directly;
- gVisor's `nosuid` root filesystem prevents `sudo` from elevating even though
  the pod permits inner privilege escalation; if an additional OS package is
  needed, the supervisor installs only that package through the pod's root
  control channel;
- Claude Code's own permission checks are bypassed because gVisor is the
  security boundary.

The run is concurrent with the LongHorizon + Codex run. Shared-GPU contention,
dynamic-workflow fan-out, elapsed time, and throughput must be disclosed in the
run metadata and must not be interpreted as model-quality differences.

## Supervision

The supervisor inspects both runs every 30 minutes. Each inspection records:

- harness/session liveness and the latest completed model response;
- running and waiting inference requests;
- generation throughput and KV-cache use;
- progress-log size and recent headings;
- deliverables present relative to the ten brief areas;
- errors, compaction events, repeated-output degeneration, and tool blockers.

Corrective action is limited to infrastructure continuity and tool
availability. A failed request may be resumed from the last intact harness
turn, and a missing OS tool may be installed. The supervisor must not supply
technical conclusions, excerpts from other candidates, or task-changing
prompts.
