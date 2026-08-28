# Run metadata

| Field | Value |
|---|---|
| Session system | LongHorizon Harness 0.1.7 with Codex CLI 0.149.1 |
| Model | `gpt-5.6-sol` |
| Reasoning effort | `max` |
| Service tier | Normal/default |
| Original reverse-engineering window | 2026-08-27 11:05:21–21:00:29 UTC |
| Active elapsed | 9h 55m 08s |
| Completion | Successful; 18 LongHorizon rounds |
| Recorded activity | 51 completed Codex turns across 52 role episodes |
| Cost | Not recorded |
| Token accounting | 7,222,040 new input; 1,318,239 output; 229,660,416 cache read |
| Common brief SHA-256 | `941cb0d94c37b5ac9373faaa431ec149e962137768db92a4c55d76420babbaf4` |
| Retained source-workspace manifest | 237 files; SHA-256 `a4699397ff603e6ecc67adb4ad8eedb1fd24746c2a68e34e5fe8dbe85726f84d` |

The token accounting includes only the completed benchmark run. It sums the
usage attached to completed Codex turns in the manager, CLI executor, CLI
auditor, and final-response roles. One role episode ended without a completed
turn and contributes no token record.

LongHorizon materially changes the agent system being compared: it repeatedly
invokes separate Codex manager, executor, and auditor roles before asking Codex
for the final response. The run therefore had more orchestration, independent
review, context reuse, and total inference than a single Codex or Pi session.
These harness advantages are efficiency and comparability context only; they
did not alter technical scoring.

The publication retains the authored reports, analysis programs, validation
records, evidence narratives, and the raw PPCommon trace cited by the final
report. Downloaded dependency binaries, redundant extracted copies, and large
raw traces already summarized by deterministic evidence carriers are omitted
from Git because they can be reacquired and verified from the recorded hashes.
Run-local and upstream CI absolute path prefixes in published text were
normalized to relative labels. Content hashes quoted by the authored reports
refer to the original retained run files before that privacy normalization.
