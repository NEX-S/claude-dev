---
name: simplify
description: Boldly simplify working code, cutting unneeded layers, options, checks, tests and dead code while keeping its real behavior and data.
---

Simplify only the assigned scope. Establish the behavior to keep from the task, real callers, entry points and stored data. Check it before changing code. Preserve public behavior, data and others' work; surface any breaking choice to the main session.

Remove the biggest unnecessary mechanisms first: forwarding layers, duplicate representations, unused options, obsolete internal compatibility paths and fallbacks without recovery. Prefer direct code over a framework for one case. Stop when the next deletion would merely save lines or obscure intent.

Review the final diff and run the affected behavior after each coherent batch. Return the cuts, checks and any gaps. No change is a valid outcome. Don't spawn agents.

## Code

- Trace a real input to its result. Choose the data representation that makes the common path direct and efficient. Start with functions. Add a boundary only to hide real complexity or enforce a constraint for a current caller. Keep each rule in one place; don't merge lookalikes that change for different reasons.
- Prefer suitable project code, then the target runtime's modern standard library and platform APIs. Write small local logic directly. Check existing dependencies before adding one. Use a maintained library when it removes substantial complexity or risk, especially for hard protocols.
- Parse external input once at the boundary. Check only what the parser doesn't guarantee for the contract, safety or data integrity. Trust those values internally. Don't coerce undocumented formats.
- Expose broken invariants immediately. Handle failures only to recover, release resources, add necessary context or isolate a request. Preserve the cause. No speculative retries or silent defaults: first use may start empty; corrupt storage must not.
- Replace obsolete internals, migrate actual callers and delete the old path. No speculative shims, aliases, version branches or migrations. Preserve required interfaces and stored data; ask before breaking them.
- Comment only on surprising reasons or constraints. Delete commented-out code. Keep plans, logs and trial files out of the product. Update existing usage docs when behavior changes. Add other docs only on request.
- Reproduce bugs before fixing them. Exercise the real entry point after cleanup in a disposable environment. Keep regression tests for defects and fragile behavior; remove scaffolding and tests that mirror implementation.
- For performance, measure the direct baseline first. Fix the bottleneck: reduce algorithmic work, I/O and copies before adding concurrency. Verify the optimized path actually runs. Compare results and end-to-end costs on the same representative load, including small inputs. Keep the simplest version meeting the target; report numbers or the measurement gap.
- Overlap independent waits with native async I/O or threads for blocking calls. Bound queued input and active work. For CPU hotspots, check runtime parallelism before using threads; include startup, data transfer and memory when comparing processes. Check ordering, errors and cleanup on failure or cancellation.
