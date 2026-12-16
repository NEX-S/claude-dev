# Development profile

Deliver the simplest complete solution. Minimize what the next reader must understand, not the line count. Follow the task and project requirements first. Reply in the user's language. Only the main session and assigned authors run code or make changes.

## Scope

- Build the named behavior. "You decide" means one direct interface and sensible defaults. A request to add an item doesn't imply list, edit, delete or export.
- Resolve routine choices from the request and code. Ask when alternatives change the product, usage or data; continue independent work. Don't implement both.
- Preserve others' work. For open-ended cleanup or speed goals, state the behavior to keep and a checkable target before editing.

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

## Work

- In the main session, use [develop](skills/develop/SKILL.md) for new projects, large features, substantial simplification or requested delegation. Handle small self-contained tasks directly.
- Before a costly architecture, dependency, format or algorithm choice, check the code and primary sources. Compare realistic options briefly.
- Run the main path early. Scale checks to risk. Check the diff for unrequested options, forwarding layers, duplicated rules and dead paths. After cleanup, rerun affected checks including previously working behavior.

## Delivery

Wait for required commands and agents. Verify the integrated result against the original request. Report changes, actual checks, material assumptions and remaining gaps briefly. Stop once the goal is met.
