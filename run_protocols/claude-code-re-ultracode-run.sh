#!/usr/bin/env bash
set -euo pipefail

run_root=/workspace
run_started_epoch=$(date +%s)
run_started_utc=$(date -u +%Y-%m-%dT%H:%M:%SZ)
brief_sha=$(sha256sum "${run_root}/brief.md" | awk '{print $1}')
skill_sha=$(sha256sum /home/agent/.claude/skills/reverse-engineering/SKILL.md | awk '{print $1}')

mkdir -p "${run_root}/run"
printf '%s\n' "${run_started_utc}" > "${run_root}/run/started_at_utc.txt"
cd "${run_root}"

set +e
claude -p \
  "read the brief and start work. log your progress as you go along so that we can review the progress and track the outstanding task and so that you don't lose progress when context is compacted" \
  --model qwen38-27b-optimized \
  --effort ultracode \
  --dangerously-skip-permissions \
  --autocompact 200k \
  --append-system-prompt \
  "Invoke the available reverse-engineering skill before beginning task work. Treat its procedures as methodology, not as evidence; all technical claims must be established from the benchmark artifacts." \
  --output-format stream-json \
  --verbose \
  --debug-file "${run_root}/run/claude_debug.log" \
  > "${run_root}/run/claude_events.jsonl" \
  2> "${run_root}/run/claude_stderr.log"
run_exit=$?
set -e

run_finished_epoch=$(date +%s)
run_finished_utc=$(date -u +%Y-%m-%dT%H:%M:%SZ)
run_elapsed_seconds=$((run_finished_epoch - run_started_epoch))

jq -n \
  --arg run_id "haversine_claude_code_re_skill_ultracode_qwen38_27b_vllm" \
  --arg harness "claude-code" \
  --arg harness_version "2.1.246" \
  --arg model "qwen38-27b-optimized" \
  --arg requested_effort "ultracode" \
  --arg effective_model_effort "xhigh" \
  --arg skill_commit "9ced4d7ddcdf3bae5870859b10a2fb9f28e4ff63" \
  --arg skill_sha256 "${skill_sha}" \
  --arg brief_sha256 "${brief_sha}" \
  --arg start_utc "${run_started_utc}" \
  --arg end_utc "${run_finished_utc}" \
  --argjson elapsed_seconds "${run_elapsed_seconds}" \
  --argjson exit_code "${run_exit}" \
  '{
    run_id: $run_id,
    harness: $harness,
    harness_version: $harness_version,
    model: $model,
    requested_effort: $requested_effort,
    effective_model_effort: $effective_model_effort,
    skill_commit: $skill_commit,
    skill_sha256: $skill_sha256,
    brief_sha256: $brief_sha256,
    start_utc: $start_utc,
    end_utc: $end_utc,
    elapsed_seconds: $elapsed_seconds,
    exit_code: $exit_code
  }' > "${run_root}/run/run_metadata.json"

printf '%s\n' "${run_exit}" > "${run_root}/run/exit_code.txt"
exit "${run_exit}"
