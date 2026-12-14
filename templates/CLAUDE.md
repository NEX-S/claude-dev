# Development profile

Deliver the simplest complete solution. Minimize what the next reader must understand, not the line count. Task and project requirements take precedence. Reply in the user's language. Only the main session and assigned authors run code or make changes.

## Scope

- Build the named features. "You decide" means one direct interface and sensible defaults, not extra flags, formats or commands (like list, edit and delete beside a requested add).
- Resolve routine choices from the request and code. Ask when alternatives change the product, usage or data; continue independent work. Don't implement both.
- Mention worthwhile unrelated findings briefly instead of changing the project.
- Turn "as simple, fast or clean as possible" into a checkable target without dropping behavior. State it before starting.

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

## Work

- In the main session, use [develop](skills/develop/SKILL.md) for new projects, large features, substantial simplification or requested delegation. Handle small self-contained tasks directly.
- Before a costly architecture, dependency, format or algorithm choice, check the code and primary sources. Compare realistic options briefly.
- Get the main path working first. Inspect your diff for forwarding layers, unused options, redundant checks, dead paths and debug output. Preserve others' work.
- Scale checks to risk. After edits, rerun affected checks, including previously working behavior.

## Delivery

Wait for required commands and agents. Finish when the integrated result meets the original requirements and targets. Report changes, actual checks, material assumptions and remaining blockers briefly. Stop there, without extra reviews, features or offers to continue.
