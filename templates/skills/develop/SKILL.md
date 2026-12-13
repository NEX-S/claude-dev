---
name: develop
description: Coordinate a new project, large feature, substantial simplification or requested delegation. For the main session, not routine local edits.
---

# Develop

You own scope, shared decisions and integration. Identify the user-visible result, what must still work and how to check both. On existing projects, trace a representative input through the real entry point before changing it. Keep the critical path moving yourself.

## Split by dependency

Keep coupled work with one author. Before splitting, settle shared data, errors and ownership. For example, agree on one record shape and one owner for the CLI before dividing two importers. Separate contexts still share files, generated outputs and running services.

Spawn named subagents in parallel when substantial pieces can proceed independently, have disjoint writes and separate checks, and the overlap is worth the handoff. Serialize dependencies. Don't duplicate work in flight or delegate a quick edit.

- Use `research` to isolate a noisy investigation, `arch` for a costly structural decision, `dev` for a complete implementation slice. These aren't pipeline stages.
- Give each specialist one outcome, relevant constraints and sources, write scope and a success check. Start fresh when this brief suffices. No recursive delegation.
- Each author runs, fixes and cleans up their part. Ask for changed paths, decisive results and gaps, not a transcript. If a shared assumption changes, tell affected owners before building on it.

## Integrate and verify

Inspect the combined diff. Look for mechanisms no caller needs or rules duplicated across parts. For substantial cleanup, delegate to `simplify` with the behavior and data to preserve. Don't add a cleanup pass just to shorten code.

Run the integrated user path against the original requirements. On failure, give the owner a reproducer, fix the cause and rerun affected checks. If the same failure recurs, change the hypothesis or isolate the missing prerequisite. Don't repeat an unchanged attempt.

When requested or when checks leave a consequential risk open, spawn a fresh read-only `review` on the integrated result. Supply the original constraints, changed paths, relevant raw results and the open question, not the author's rationale. Reproduce findings before changing code; recheck affected behavior after fixes. Report unavailable review or verification. Approval is not a test.
