# Rust: expose the real contract through types and ownership

Consult this reference for borrowed inputs, enum behavior, conversions, trait design, and async shutdown.
Confidence describes cached derivation evidence. Ordinary Rust idioms are not automatically distinctive personal preferences.
Examples are invented, independent, standard-library-only library fragments; compile each with Rust 2021 or later.

## 1. Borrow the view the operation needs

**Confidence: qualified direct.** A review replaced borrowed vector input with a byte slice and explicitly linked the choice to lint guidance.
Use `&[T]` when an operation only reads contiguous elements; callers can supply vectors, arrays, or subslices without allocating.
Use `&mut [T]` for mutation that preserves length; use `&mut Vec<T>` when resizing or vector-specific behavior is part of the contract.
Take ownership when retaining or consuming the allocation is intended. Small `Copy` domain values may reasonably pass by value.
An authored refactor changed both unnecessary mutable receivers and borrowed small values; there is no blanket “borrow everything” rule.
This is confirmed agreement with a language idiom, not strong evidence of a uniquely personal style.

```rust
pub fn all_enabled(flags: &[bool]) -> bool {
    flags.iter().all(|flag| *flag)
}

#[test]
fn accepts_array_vector_and_empty_view() {
    let array = [true, true, false];
    let vector = vec![true, true];
    assert!(all_enabled(&array[..2]));
    assert!(all_enabled(&vector));
    assert!(all_enabled(&[]));
    assert!(!all_enabled(&array));
}
```

## 2. Put a meaningful state classification on its enum

**Confidence: qualified direct, with an applied enum method.** A review asked for an `is_*` method grouping states with shared behavior.
The substantive choice distinguished a conclusive negative result from failure to establish any conclusion.
Name the classification after its domain meaning; callers should not repeatedly rediscover which variants count as final.
Keep an exhaustive `match` where the caller genuinely handles variants differently. A named predicate need not replace every match.
Use payloads when states carry different data; evidence does not justify turning every boolean into an elaborate state machine.

```rust
#[derive(Clone, Copy)]
pub enum Assessment { Accepted, Declined, Waiting, Unavailable }

impl Assessment {
    pub fn is_decided(self) -> bool {
        matches!(self, Self::Accepted | Self::Declined)
    }
}

#[test]
fn negative_decision_is_still_decided() {
    assert!(Assessment::Accepted.is_decided());
    assert!(Assessment::Declined.is_decided());
    assert!(!Assessment::Waiting.is_decided());
    assert!(!Assessment::Unavailable.is_decided());
}
```

## 3. Centralize conversions without pretending validation is infallible

**Confidence: repeated direct plus authored boundary refactors.** Reviews proposed `impl Into<T>` inputs and accepted conversion-trait based mutation access.
Authored changes separated general-purpose values from narrower client values and separated external message shapes from validated state shapes.
Convert at the semantic boundary so callers do not duplicate variant decoding, string parsing, or field reshaping.
Use `From` for genuinely infallible conversion and `TryFrom` when conversion can reject input.
When conversion also needs a validator or runtime context, a named fallible constructor is appropriate; a trait is not obligatory.
Use `impl Into<T>` where several natural input forms reduce call-site noise. A concrete type is clearer for a single meaningful input form.
`AsMut<T>` was liked but explicitly optional. A direct `state_mut` method can communicate restricted mutation more clearly.
Exposing `&mut T` is inappropriate if callers could violate invariants that only narrower operations preserve.
The evidence supports existing conversion idioms, not generalized combinator chains or forcing every branch into `map`/`and_then`.

## 4. Remove unused trait machinery, not useful shared contracts

**Confidence: repeated direct, with a counterexample.** A one-implementation task trait was challenged because its consumer did not use it.
The same review sought a concrete closure-backed task shape; the final diff used a concrete boxed-future task and a task collection.
A later review requested sharing a trait across two concrete implementations rather than duplicating the contract.
Remove a trait when it adds unused concepts or implies behavior its implementations do not actually own.
Retain or introduce a trait when real consumers use a shared capability or need a test seam. Multiple implementations alone are not the entire test.
Boxing can be justified by heterogeneous stored futures; do not add it to a static path merely to resemble the historical task design.
The async review briefly favored recursion, then acknowledged boxing complications; the final completion collector used a loop.
Use current toolchain capabilities and actual allocation costs. Do not repeat an old compiler limitation as a timeless Rust restriction.

## 5. Return recoverable state independently of execution success

**Confidence: repeated direct, with applied shutdown changes.** Reviews required retaining the first task failure and returning latest state even on failure.
Cancellation, completion, state delivery, persistence, and error reporting are separate events; ordering must make each one explicit.
An empty nonblocking receive does not establish producer completion. Await the relevant owners before receiving their final state.
Do not use `?` on execution status before the recovery state reaches its persistence owner.
Keep execution and persistence failures visible together rather than allowing one to replace the other.

The fragment below starts after a caller has arranged task cancellation and joining. Its future must return only after all state writers finish.
It illustrates the persistence boundary, not a task supervisor or a filesystem durability guarantee.

```rust
use std::future::Future;

#[derive(Debug, PartialEq)]
pub struct Progress { pub completed: u64 }

#[derive(Debug, PartialEq)]
pub struct FinishError {
    pub progress: Progress,
    pub execution: Option<String>,
    pub persistence: Option<String>,
}

pub async fn persist_finished<F, P>(finished: F, persist: P) -> Result<Progress, FinishError>
where
    F: Future<Output = (Progress, Result<(), String>)>,
    P: FnOnce(&Progress) -> Result<(), String>,
{
    let (progress, execution) = finished.await;
    let persistence = persist(&progress);

    match (execution, persistence) {
        (Ok(()), Ok(())) => Ok(progress),
        (execution, persistence) => Err(FinishError {
            progress,
            execution: execution.err(),
            persistence: persistence.err(),
        }),
    }
}
```

## Calibration

Historical panic suggestions and broad read-error fallbacks are not reusable safety policy.
Use recoverable errors for untrusted input and distinguish missing state from unreadable or corrupt state.
Historical type refactors demonstrate choices, not proof that every algorithm branch or conversion in those diffs was correct.
Keep repository formatting, local error libraries, and established test seams; none needs replacing to express these preferences.
