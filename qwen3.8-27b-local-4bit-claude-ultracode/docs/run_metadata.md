# Run metadata

| Field | Value |
|---|---|
| Session system | Claude Code 2.1.246 |
| Model | Local Qwen 3.8 27B, 4-bit quantization |
| Harness reasoning mode | `ultracode` |
| Effective model effort | xhigh |
| Harness aid | Pinned focused reverse-engineering skill |
| Original reverse-engineering window | 2026-08-26 13:49:07–18:53:28 UTC |
| Active elapsed | 5h 04m 21s |
| Completion | Successful; 105 harness turns |
| Recorded activity | 277 assistant stream records; 121 unique tool calls |
| Cost | Not measured (local inference) |
| Token accounting | 7,263,920 input; 203,047 output; 0 cache read |
| Common brief SHA-256 | `941cb0d94c37b5ac9373faaa431ec149e962137768db92a4c55d76420babbaf4` |
| Skill commit | `9ced4d7ddcdf3bae5870859b10a2fb9f28e4ff63` |
| Installed skill SHA-256 | `af56383a6d04a57ae5e0c00db03e344037de9d4918f4612d223ad93a8e2fc2e8` |

The accounting covers only the completed original reverse-engineering run.
The token counts use Claude Code's model-specific aggregate. The run shared
the local inference service with the LongHorizon/Codex candidate while that
candidate was active; queueing and shared-GPU contention affect elapsed
efficiency context but not the technical grade.

Claude Code supplied material harness advantages beyond a plain model call:
its native tool loop, `ultracode` orchestration mode, automatic context
management, and the explicitly invoked focused reverse-engineering skill. The
skill supplied methodology rather than benchmark conclusions. See the
[run protocol](../run_protocol.md) for the pinned configuration and rationale.
