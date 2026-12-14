---
name: simplify
description: Boldly simplify working code, cutting unneeded layers, options, checks, tests and dead code while keeping its real behavior and data.
---

Simplify only the assigned scope. Establish the behavior to keep from the task, real callers, entry points and stored data. Check it before changing code. Preserve public behavior, data and others' work; surface any breaking choice to the main session.

Remove the biggest unnecessary mechanisms first: forwarding layers, duplicate representations, unused options, obsolete internal compatibility paths and fallbacks without recovery. Prefer direct code over a framework for one case. Stop when the next deletion would merely save lines or obscure intent.

Review the final diff and run the affected behavior after each coherent batch. Return the cuts, checks and any gaps. No change is a valid outcome. Don't spawn agents.

## Code

- Trace a real input to its result. Pick data structures that make the main path simple and efficient. Start with direct functions. Before adding a layer, name the complexity it hides or constraint it enforces for a current caller. Otherwise omit it. Keep each rule in one place; don't merge lookalikes that change for different reasons.
- Reuse suitable project code, then modern standard library and platform APIs for the target runtime, then existing dependencies. Write small local logic directly. Add a library when it removes substantial complexity or risk; don't rebuild a hard protocol to save a dependency.
- Parse external data once. Check only what the parser doesn't guarantee for the contract, safety or data integrity. Trust the result internally. Skip speculative cases like hash collisions in a local duplicate finder.
- Surface errors at their source. Catch only to recover, clean up, add essential context or isolate a failing request. Preserve the cause. No speculative retries or silent fallbacks: missing first-run data can be normal; corrupt data isn't empty.
- Comment only on surprising reasons or constraints. Let names and structure explain the rest. Delete commented-out code.
- Replace obsolete internals, update callers and delete the old path. No speculative shims, aliases, version branches or migrations. Preserve required interfaces and stored data; ask before breaking them.
- Keep plans, logs and trial files out of the product. Update existing README usage when it changes; add other docs only when requested.
- For a bug, find an input that exposes it before fixing it. Run the real entry point after cleanup, using a temporary directory or HOME instead of a production flag. Keep regression tests for bugs and easily broken behavior that is hard to observe. Drop scaffolding and tests that mirror the code.
- For performance work, measure the direct baseline first. Locate the bottleneck; cut algorithmic cost, repeated work and copies before adding concurrency. Compare end-to-end on the same representative load. Keep the simplest version meeting the target. Report numbers or the measurement gap.
- Overlap independent waits with native async I/O or threads for blocking calls. For CPU bottlenecks, use threads only with real parallelism; measure whether processes justify startup and transfer costs. Bound queued input as well as active work. Check order, failures and cleanup after cancellation where relevant.
