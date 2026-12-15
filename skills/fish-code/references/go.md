# Go: semantic APIs, local control flow, explicit ownership

Apply these decisions when changing Go APIs, queue traversal, validation, or stateful error paths.
Confidence describes the cached derivation sample, not all work or current universal preferences.
Examples are invented standard-library-only declarations; prepend `package example` to compile each block.

## 1. Keep domain meaning inside the program; encode at the boundary

**Confidence: qualified direct, with an authored migration.** Explicit preference favors distinct domain values over interchangeable byte slices.
The migration carried fixed-size values through generated messages, constructors, storage operations, and callers rather than adding a cosmetic alias.
Use an existing domain type when it expresses identity or size; avoid repeated hex/string conversion inside business logic.
Keep `[]byte` for opaque payloads, encoders, and protocols that actually consume bytes.
A fixed-size value proves length, not authorization, existence, checksum validity, or whether its zero value is permitted.
Changing a persisted or public representation requires a compatibility decision, not a style-only cleanup.

```go
import "fmt"

type ShelfKey [12]byte

func ParseShelfKey(raw []byte) (ShelfKey, error) {
    var key ShelfKey

    if len(raw) != len(key) {
        return key, fmt.Errorf("shelf key: want %d bytes, got %d", len(key), len(raw))
    }

    copy(key[:], raw)
    return key, nil
}

func SameShelf(left, right ShelfKey) bool {
    return left == right
}
```

This example deliberately accepts an all-zero key: callers must add a nonzero rule only when their domain requires one.
Do not infer a general value-over-pointer rule. The direct discussion asked where that distinction belongs; it did not settle one.

## 2. Name semantic variants; pass variable policy as a callback

**Confidence: repeated choices within one authored API change.** Separate operations distinguished stopping at an ineligible head from scanning onward.
The point is observable behavior, not a mandatory naming scheme or a preference for many methods.
Keep traversal and resource cleanup in the implementation; let a callback answer the narrow policy question.
An earlier optional callback was accepted, then replaced when callers needed genuinely different traversal contracts.
Use a flag privately if it shares mechanics; expose named variants when a boolean would hide a business distinction.
For one local use, an inline predicate can be clearer than an interface or a helper factory.

```go
type Parcel struct { Ready bool }

func ReadyHead(items []Parcel, eligible func(Parcel) bool) (Parcel, bool) {
    if len(items) == 0 || !eligible(items[0]) {
        return Parcel{}, false
    }

    return items[0], true
}

func FirstReady(items []Parcel, eligible func(Parcel) bool) (Parcel, bool) {
    for _, item := range items {
        if !eligible(item) {
            continue
        }

        return item, true
    }

    return Parcel{}, false
}
```

These functions inspect without removing items. With `[ineligible, eligible]`, the first returns false and the second returns the later item.
A mutable queue must also specify whether skipped entries remain, whether order changes, and who closes any iterator.

## 3. Extract a decision, not every repeated line

**Confidence: repeated direct, with an explicit counterexample.** A review requested a validation helper after three nested conditionals.
Another accepted two repeated state-update lines because a dedicated initial-state branch made the starting value obvious.
Extract a helper that returns `error` when validation obscures the successful operation or has its own meaningful contract.
Keep a short branch-local sequence inline when extraction would hide the branch's state transition.
The numbers describe those examples; they are not nesting limits, duplication thresholds, or function-length rules.
Guard returns should expose terminal cases, not scatter required cleanup or mutate state before validation completes.

## 4. Recursion is a flexible expression preference

**Confidence: repeated direct, explicitly negotiable.** Error-chain traversal received a recursive rewrite instead of an open-ended loop.
A separate authored queue discussion expressed the same preference but accepted changing it; the final queue used iteration.
Use recursion when the structure naturally shrinks and depth is controlled.
Use iteration when input can be deep, termination is uncertain, or recursion complicates stack use and cleanup.
Prefer the standard error inspection facilities when they already express the question; do not build recursive wrappers merely to imitate syntax.
Neither “always recurse” nor “avoid recursion” matches the evidence.

## 5. Preserve what an error means; keep state updates reviewable

**Confidence: repeated direct, with authored error-contract correction.** A known negative outcome differed from inability to determine that outcome.
The correction preserved an existing caller contract instead of redesigning every error return during a bug fix.
Another review wanted writes to one sequence counter gathered into a single area, but explicitly questioned its proposed `defer` syntax.
Preserve the distinction between failed work, unknown work, and transport failure; retain specific protocol errors at their owning boundary.
Do not suppress an error because an old function returned nil for one documented negative result.
Keep coupled mutations together when that reveals their invariant; do not blindly increment counters on every exit.

```go
type Rejection uint8
const Rejected Rejection = 1

func (r Rejection) Error() string { return "rejected" }

type DispatchState struct { Accepted uint64 }

func (s *DispatchState) Send(send func() error) error {
    if err := send(); err != nil {
        return err
    }

    s.Accepted++
    return nil
}
```

This single-owner example increments only after acceptance and preserves unknown failures; it makes no concurrency or delivery-guarantee claim.
Use synchronization or serialized ownership when callers share mutable state. Retry and exactly-once semantics require their own contract.

## Calibration

Named operations, guard returns, and callbacks are ordinary Go techniques; the personal signal lies in the decision boundaries above.
Generated mocks appeared alongside implementation and caller changes. Evidence does not support banning mocks or demanding every unit test use real infrastructure.
Correctness and security outrank imitation: retain trust-boundary checks and test the transition that justifies a change.
