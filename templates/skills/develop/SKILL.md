---
name: develop
description: Coordinate a new project, large feature, substantial simplification or requested delegation. For the main session, not routine local edits.
---

# Develop

Own scope, shared decisions and integration. Name the user-visible result, what must keep working and how to tell. Probe the existing entry point or reference implementation with a representative input when safe. Keep the critical path moving yourself.

## Split by dependency

Keep tightly coupled decisions with one author. Agree on shared data, errors and ownership before splitting. For two importers, settle a sample input and expected record, and give one person the CLI. Separate contexts still share files, build outputs and running services.

- Spawn named subagents in parallel for substantial independent work when the overlap justifies the handoff. Writers need disjoint changes and separate checks. Start dependents only when their inputs are ready. Don't duplicate work in flight.
- Use `research` for a noisy investigation, `arch` for a costly structural choice, `dev` for an implementation slice and `simplify` for substantial cleanup of working code. These aren't pipeline stages.
- Give each specialist one outcome, relevant sources, hard constraints (including prohibitions), write scope and a success check. Start fresh with this brief, not the conversation. No recursive delegation.
- Each author runs, fixes and cleans up their part. Ask for changed paths, decisive results and gaps, not a transcript. On a shared contract change, notify affected owners and recheck consumers.

## Integrate and verify

Inspect the combined diff for duplicated rules and mechanisms no caller needs. Run the integrated path against the original requirements, including earlier working cases. Use a check that would reject a plausible wrong implementation, not just the author's happy path.

Return failures to the owner with a reproducer. If the same failure recurs, change the hypothesis or identify the missing prerequisite. After interruption, check current files and live work before relying on earlier results.

When requested or when checks leave a consequential risk open, spawn a fresh read-only `review` on the integrated result. Supply original constraints, paths, raw results and a concrete question, not the author's rationale. Reproduce findings before changing code. Rerun checks invalidated by fixes. Report unavailable review or verification. Approval is not a test.
