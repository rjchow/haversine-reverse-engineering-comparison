# LongHorizon + Codex Sol max run

This run evaluates `gpt-5.6-sol` through Codex CLI under LongHorizon Harness
orchestration.

## Configuration

- LongHorizon Harness: `0.1.7`
- Codex CLI: `0.149.1`
- Model: `gpt-5.6-sol`
- Reasoning effort: `max`
- Service tier: normal/default (no priority-service override)
- Maximum LongHorizon rounds: `100`
- Manager timeout: 1,800 seconds
- CLI executor timeout: 3,600 seconds
- Auditor timeout: 1,800 seconds
- Codex internal mode: `--dangerously-bypass-approvals-and-sandbox`

LongHorizon uses Codex for manager, executor, auditor, and final-response roles.
The common initial user message is passed as `--task` without additions:

> read the brief and start work. log your progress as you go along so that we
> can review the progress and track the outstanding task and so that you don't
> lose progress when context is compacted

## Isolation and comparability

The run uses a dedicated gVisor pod with no host mounts and no Kubernetes
service-account token. Codex has unrestricted access inside that pod so agents
can install tools and write deliverables. Network access remains available for
public research and artifact/tool retrieval.

At launch, the benchmark workspace contains only the byte-identical common
brief. Authentication and the model catalogue live outside the workspace under
Codex's private configuration directory. No findings or deliverables from
earlier runs are copied into the workspace.

The same 30-minute supervision and validity-preserving intervention policy
defined in [`run_protocols/claude-code-re-skill-ultracode.md`](../run_protocols/claude-code-re-skill-ultracode.md)
applies.
