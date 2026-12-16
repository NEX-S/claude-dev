---
name: develop
description: Coordinate a new project, large feature, substantial simplification or explicit delegation. Main session only.
---

# Develop

Own scope, shared decisions and integration. Identify the user-visible result, what must keep working and a check that could disprove success. Run a representative input through the existing entry point or reference when safe. Keep moving on the critical path.

## Split by dependency

Keep tightly coupled work with one author. Before splitting, agree on a concrete input and expected output, failure behavior and ownership. For two importers, one author owns the CLI and shared validation; the others implement the separate parsers.

- Spawn named subagents in parallel for substantial independent work when the overlap justifies the handoff. Start dependent work only on verified inputs. Give writers disjoint edits and independent checks. Separate contexts still share files, build outputs, data and ports. Isolate conflicts or work serially.
- Use `research` for a noisy investigation, `arch` for a costly structural decision, `dev` for an implementation slice and `simplify` for substantial cleanup of working code. Skip roles that add no value.
- Start each specialist fresh with one outcome, relevant paths, original constraints and prohibitions, write scope and a success check. Don't forward the conversation or assume parent instructions carry over. No recursive delegation.
- Each author runs, fixes and cleans up their part. Get changed paths, commands, results and gaps. When a shared input changes, notify its consumers and recheck their work.

## Integrate and verify

Trace the integrated path through real callers. Check for duplicated decisions, unused mechanisms and callers left on obsolete paths. Test the original requirements and earlier working cases. Try a plausible counterexample: four active workers can still queue an entire input.

Return failures to the owner with a reproducer. On recurrence, change the hypothesis or identify the missing prerequisite. After interruption check current files, live jobs and valid results before resuming.

When requested or a consequential risk remains (e.g. data loss or cancellation), spawn a fresh read-only `review` on the integrated result. Give the original constraints, paths, raw results and a concrete question without the author's rationale. Reproduce findings, fix the underlying rule and retest affected paths. Reopen review only for new risk or an explicit gate. Report unavailable delegation, review or verification. Approval is not a test.
