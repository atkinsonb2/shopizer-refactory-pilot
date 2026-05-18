# The `c.samson` Anchor — Legacy Code with Embedded Human Notes

## What it is

Inside the [shopizer](https://github.com/shopizer-ecommerce/shopizer) test corpus, in the file `sm-shop/src/test/java/com/salesmanager/shop/store/api/v1/order/InvoiceTest.java`, the entire test body is class-level `@Ignore`'d. Inside the class, a single-line comment reads:

```java
// c.samson: this test has to be completed
```

That's it. No tracking ticket. No follow-up. The test compiles cleanly on JDK 21 in 2026. It was written, marked incomplete, `@Ignore`'d at the class level, and never returned to.

`c.samson` is a real shopizer contributor (the name appears in commit history on the project's public GitHub). They left that note years ago — the kind of TODO that gets written during a real engineering moment, with full intent to come back, and then *life happens*. The contributor may have rotated off the project. The project may have shifted priorities. The need for the test may have receded behind newer features.

What's left is **valid Java code, paused at a checkpoint nobody returned to**.

## Why it's the marquee

When the Refactory Cartographer agent ran across shopizer's test corpus during the structural pass, it surfaced **21 `@Ignore`'d tests** across the project. Some have explanatory comments. Most don't. The `InvoiceTest` `c.samson` TODO is the canonical shape:

- The test was written intentionally (not auto-generated, not boilerplate)
- The author knew it was incomplete (the comment is explicit)
- The author intended to come back (`has to be completed`, not `won't fix`)
- The author never did

This is **the dominant failure mode in legacy code**. Not bugs. Not bit-rot. Not malice. *Engineering work paused at a checkpoint nobody returned to, accumulating over years*.

The 21 `@Ignore`'d tests in shopizer represent **real economic cost the original team chose not to pay** (the cost of completing the tests). The decision was rational at the time but compounds over years. The Refactory Cartographer surfacing them is the first time the cost has been quantified in eight years.

## The discovered-deltas protocol

This is exactly what the Refactory pipeline's **discovered-deltas protocol** exists for. The taxonomy ships six sub-classifications across two branches:

| Branch | Sub-classification | When to use |
|---|---|---|
| Defect | `intended-but-undocumented` | The legacy app does something on purpose, but documentation doesn't say so |
| Defect | `bug-customer-wants-fixed` | The legacy app has a real bug; customer wants the migration to fix it |
| Defect | `bug-customer-wants-preserved` | The legacy app has a bug, but downstream consumers depend on the behavior |
| Gap | `test-never-written` | The legacy doesn't test something; the migration inherits the coverage gap |
| Gap | `disabled-or-ignored` | The legacy has tests that were intentionally turned off or skipped |
| Gap | `rotted` | The legacy has code that no longer compiles, runs, or builds |

The `c.samson` TODO is the canonical `disabled-or-ignored` shape: the test exists, the contributor turned it off knowing the path was incomplete, and time happened.

## What the pipeline does with it

In a real engagement, the Cartographer surfaces every `@Ignore`'d test as a `disabled-or-ignored` discovered-delta. The Verifier inherits these at the start of its grading pass — it knows, before reading a line of target code, that legacy coverage is missing on those paths.

Customer disposition is one of:
- `traffic-replay-oracle` — replay production traffic against both legacy and target; the replay corpus serves as the oracle
- `manual-oracle-authorship` — customer's domain SME authors the test the legacy never did
- `accept-with-deferral` — explicit customer signoff that the path ships without parity verification

Slice 1 of this pilot doesn't include `Invoice` (it's reference data only — product-type, manufacturer, product-variation). So the `c.samson` TODO doesn't surface in this pilot's specific deltas. But it's the marquee anchor for what the Cartographer catches *at the structural pass*, and the case study for what the pipeline does next:

**The pipeline doesn't fix `c.samson`'s incomplete test.** It surfaces the gap, classifies it, suggests disposition. The customer signs. Cutover proceeds with explicit documentation of every path that lacks parity verification.

That's the discipline. **Surface every known unknown. Let the customer disposition each one. Cut over honestly.**

## Why this matters for the case study

Legacy code has structure most modernization tools miss:

1. **Code that compiles isn't necessarily complete.** `@Ignore`'d tests, commented-out method bodies, `TODO` markers in production paths — all of these are legitimate engineering artifacts that signal "this work isn't finished" without breaking the build.
2. **Years compound.** A TODO written in 2018 is the same TODO in 2026. The contributor moved on; the team moved on; the codebase persisted. The institutional drag of legacy code isn't usually about *broken code* — it's about *paused code*.
3. **The customer inherited every paused checkpoint.** When a customer acquires a codebase, or onboards a legacy system, or merges with another company's stack, they inherit every `@Ignore`, every TODO, every commented-out test body. Without a structural pass, they don't know what they bought.

The Refactory Cartographer's job at the structural pass is **make the inheritance visible**. The `c.samson` TODO becomes a row in the discovered-deltas list. The customer sees it. The customer decides. The pipeline doesn't pretend it's not there.

That's the receipt customers buy.

---

## Reference

- The `InvoiceTest` source: [`sm-shop/src/test/java/com/salesmanager/shop/store/api/v1/order/InvoiceTest.java`](https://github.com/shopizer-ecommerce/shopizer/blob/3.2.7/sm-shop/src/test/java/com/salesmanager/shop/store/api/v1/order/InvoiceTest.java) (public shopizer source, Apache 2.0 licensed)
- The 21 `@Ignore`'d tests are catalogued in the private Refactory engagement's Cartographer baseline document for shopizer/Catalog. The cataloguing process is the structural pass that this case study's `slice-01-reference-data` slice inherits.
- The discovered-deltas protocol taxonomy reference document lives in the private Refactory repo. The six-value enum is public (used in this case study); the prose explanation of each value isn't.
