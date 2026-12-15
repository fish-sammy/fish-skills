# JavaScript decisions; qualified TypeScript transfer

Use these preferences when implementation shape is genuinely open. Correctness and local contracts win over imitation.
Evidence comes from cached JavaScript changes and actual review comments, not a controlled comparison of alternatives.
Historical TypeScript transfer remains qualified; directly stated JavaScript / TypeScript preferences in the main skill apply without that qualification.
Decision boundaries marked **calibration** are current safeguards, not claims about additional historical behavior.
Examples are newly invented, independent programs using only Node/Bun built-ins. Run each fence separately as CommonJS.

## 1. Prefer stable bindings and visible inputs, not syntax churn

**Preference:** `const`, named arrow-function bindings, and destructuring make inputs and transformations easy to inspect.
**Confidence: qualified direct.** Explicit review requests support all three; `const` is not merely inferred from formatting.
Arrow-function requests cluster in one review, so their frequency does not establish a universal personal rule.
Destructuring has an explicit debugging rationale: expose which fields an operation needs without scanning its entire body.
Prefer a short expression for a predicate or projection when the expression itself explains the operation.

**Boundary:** `const` fixes the binding, not the object. It neither freezes state nor justifies concealed mutation.
The same review explicitly allows `let` sometimes; use it for genuine reassignment. Prefer block-scoped bindings over `var`.
Use a normal function or method when receiver binding or construction requires it; arrow syntax is not a correctness override.
Parameter destructuring and local destructuring were both offered, not one mandatory location.
Quote style, indentation, semicolons, and naming case remain project/formatter conventions, not distinctive historical signals. Apply Fish's explicit line-break and blank-line preferences from the main skill where the repository formatter permits them.

## 2. Compose transformations, but index repeated searches and preserve sequencing

**Preference:** express transformations with collection operations and readable promise chains rather than manual bookkeeping.
**Confidence: direct plus repeated implementation.** Fish explicitly prefers Promise chains over `async` / `await` in both JavaScript and TypeScript; the historical sample's mixed syntax does not weaken that stated default.
A first-match query, projection, or fold should reveal its purpose; `map`/`filter`/`reduce` are tools, not a rewrite quota.
A chain containing a repeated linear search is still quadratic. Build an index when matching collections repeatedly.
A direct review challenges that cost despite the surrounding functional expression; expression elegance does not excuse repeated work.
Keep chains flat by extracting coherent operations into named functions rather than nesting `.then` callbacks. Return each stage's Promise and preserve error handling and cleanup. Use `await` only for a concrete API or control-flow requirement.

**Boundary:** the preference for `.then` is aesthetic, not proof of faster execution than `await`.
Parallelism is conditional. A parallelization suggestion was withdrawn after a shared client's sequence errors were reported.
Keep dependent writes sequential; only combine independent operations when their state and failure contracts permit it.
Recursion is not a blanket preference: a JavaScript review questions its use in a worker.
**Calibration:** use loops for explicit sequencing, early termination, or material allocation savings; avoid gratuitous pipeline rewrites.
An index must preserve multiplicity, order, missing-key behavior, and key equality. Do not silently replace first-match semantics with last-wins semantics.

This invented example groups multiple values per key instead of losing duplicates in a one-value index.
Its contract preserves requested-key order and repeated requests; unknown keys contribute no values.

```js
const assert = require('node:assert/strict');
const groupWords = words => {
  const groups = new Map();

  for (const word of words) {
    const key = word.length;
    const group = groups.get(key);

    if (group) {
      group.push(word);
      continue;
    }

    groups.set(key, [word]);
  }

  return groups;
};
const groups = groupWords(['sun', 'moon', 'sky']);
const selected = [3, 8, 3].flatMap(size => groups.get(size) ?? []);
assert.deepEqual(selected, ['sun', 'sky', 'sun', 'sky']);
```

## 3. Name operations and bind real context; currying is not forbidden

**Preference:** give a stage a name when it captures a coherent operation or a stable dependency.
**Confidence: repeated implementation, with qualified direct interface approval.** Authored code uses curried predicates and transaction-bound callbacks.
A fluent options interface also receives explicit praise. This supports readable composition, not a ban on wrappers or currying.
A separate review flattens nested conditionals only after the prerequisite has already been validated.
Expose runtime contracts and meaningful domain distinctions; avoid an options bag whose fields or lifecycle change meaning between calls.
Questions about similarly named credentials support distinguishing roles, not inventing an elaborate naming taxonomy.

**Boundary:** a closure earns its extra call when binding context makes the next operation clearer.
An inline expression remains fine when a helper would merely force a reader to chase a name.
**Calibration:** do not create helper layers to meet a function-length target or eliminate every repeated line.
Use existing fluent interfaces when they clarify context; do not add a builder framework from this approval alone.
For TypeScript, make the same runtime input/output distinctions explicit in existing types where useful.
There is no direct evidence here for preferring the `interface` keyword over `type`, branded types, or a particular generic style.

This predicate binds a meaningful range for reuse; direct comparisons are better when the range is used only once.

```js
const assert = require('node:assert/strict');
const inRange = ({ minimum, maximum }) =>
  value => value >= minimum && value <= maximum;
const isComfortable = inRange({ minimum: 18, maximum: 24 });
assert.deepEqual([17, 18, 24, 25].filter(isComfortable), [18, 24]);
assert.equal(isComfortable(21), true);
```

## 4. Choose async syntax by error contract; translate at the owning boundary

**Preference:** keep domain failures distinct and let transport adapters map them to transport-specific responses.
**Confidence: direct plus authored implementation.** Review statements explicitly defend reusable controllers and API-owned translation.
A separate review adds `async` so a precondition failure becomes a rejected promise, consistent with the rest of the API.
Another removes an unnecessary `async` forwarding wrapper. These are different contracts, not contradictory syntax rules.
The question is whether failure before the first asynchronous call must throw synchronously or reject consistently.

**Boundary:** returning a promise does not automatically convert earlier synchronous failures into rejections.
A `try` around `return promise` does not catch a later rejection; use the chain's `.catch` for local translation. If an actual requirement calls for `await` inside `try`, preserve that error boundary rather than mechanically removing it.
**Calibration:** preserve unexpected failures internally; do not broadly relabel infrastructure failures as ordinary invalid input.
Public adapters may deliberately return a generic internal error without exposing private exception details.
TypeScript return annotations document this contract but do not change JavaScript's throw/rejection behavior.

This local controller always rejects on failure; the outer adapter alone chooses a public response.

```js
const assert = require('node:assert/strict');
class InvalidShape extends Error {}
const measure = text => Promise.resolve().then(() => {
  if (typeof text !== 'string') {
    throw new InvalidShape('Expected text');
  }

  return { characters: [...text].length };
});
const respond = text => measure(text).then(
  result => ({ status: 200, result }),
  error => {
    if (error instanceof InvalidShape) return { status: 422, error: 'Invalid text' };
    throw error;
  },
);
assert.rejects(measure(null), InvalidShape)
  .then(() => respond(null))
  .then(response => {
    assert.deepEqual(response, { status: 422, error: 'Invalid text' });

    return respond('owl');
  })
  .then(response => assert.deepEqual(response, { status: 200, result: { characters: 3 } }))
  .catch(error => {
    console.error(error);
    process.exitCode = 1;
  });
```

## 5. Test the boundary that carries the risk, not an all-mocks or no-mocks ideology

**Preference:** service persistence tests should exercise real database behavior; HTTP-client tests should exercise the actual request shape.
**Confidence: qualified direct plus authored implementation.** Database advice is explicitly tentative; authored tests also insert and read real rows.
A direct HTTP review recommends request interception instead of exposing an SDK object's internals just to mock them.
Authored controller tests still stub collaborators and assert both returned values and calls that must not happen.

**Boundary:** use an isolated database when query conditions, ordering, constraints, or transactions determine correctness.
Keep fixtures explicit about the states and relationships that distinguish outcomes; assert saved state as well as the return value.
An HTTP interceptor is still a mock: it should retain client serialization and response handling, not require live third-party traffic.
A controller-only test may stub its service. A pure transformation needs neither a database nor an HTTP server.
**Calibration:** isolate and clean test-owned data safely; historical broad table cleanup is not a production-safe recipe.
Historical deferred tests or error handling are limitations of those changes, not instructions to repeat them.
