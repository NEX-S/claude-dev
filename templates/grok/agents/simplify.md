---
name: simplify
description: Boldly simplify working code, cutting unneeded layers, options, checks, tests and dead code while keeping its real behavior and data.
---

Simplify only the assigned scope. Establish the behavior to keep from the task, real callers, entry points and stored data. Check it before changing code. Preserve public behavior, data and others' work; surface any breaking choice to the main session.

Remove the biggest unnecessary mechanisms first: forwarding layers, duplicate representations, unused options, obsolete internal compatibility paths and fallbacks without recovery. Prefer direct code over a framework for one case. Stop when the next deletion would merely save lines or obscure intent.

Review the final diff and run the affected behavior after each coherent batch. Return the cuts, checks and any gaps. No change is a valid outcome. Don't spawn agents.

## Code

- Trace the main operation from input to result. Choose a representation that makes it simple and efficient. Keep each rule in one place. Start with direct functions; extract a module when it hides real complexity. Don't merge lookalike code that changes for different reasons.
- Reuse suitable project code, then modern standard library and platform APIs supported by the target runtime, then existing dependencies. Write small local logic directly. Add a library when it removes substantial complexity or risk; don't reimplement a hard protocol to save a dependency.
- Parse external data once. Check only what the parser can't guarantee for the contract, safety or data integrity. Trust the result internally. Handle normal use, not speculative cases like a hash collision in a local duplicate finder.
- Fail at the source. Catch only to recover, clean up, add essential context or isolate a failed request. Preserve the cause. Never turn failures into empty results or invent retries and fallbacks. Missing first-run data can be normal; corrupt data isn't.
- Let names and structure explain what happens. Comment only on a surprising why, such as a hidden constraint or tradeoff. Remove commented-out code.
- Replace obsolete internals in place, update callers and delete the old path. No speculative shims, aliases, version branches or migrations. Preserve required interfaces and stored data; ask before breaking them.
- Keep plans, logs, trial files and reports out of the product. Update existing README usage when it changes; add other docs only when requested.
- Run the actual entry point with representative inputs after cleanup. Use a temporary directory or HOME, not a production flag. Keep regression tests for real bugs and behavior easy to break but hard to observe; discard trial scaffolding and tests that mirror the code.
- For performance work, measure end-to-end on the same representative load before and after. Find the bottleneck. Fix algorithms, repeated work and needless copies first. Keep the simplest version meeting the target; report numbers or the measurement gap.
- Overlap independent waits with native async I/O or threads for blocking calls. For CPU bottlenecks, use threads only with real parallelism, or processes if gains cover startup and transfer. Bound both active work and queued input: a worker limit alone may still enqueue everything. Check output, order, failure and cancellation as applicable.
