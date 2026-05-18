# shopizer/Catalog — a Refactory pilot

**The Refactory pipeline against an open-source Java Spring Boot codebase. Honest about what was caught, what was resolved, what was deferred.**

This repo is the public artifact for slice 1 of a pilot refactor of [shopizer](https://github.com/shopizer-ecommerce/shopizer) — a 108K-LOC Java Spring Boot e-commerce platform — through the [Wolfberg LLC](https://wolfberg.ai) Refactory pipeline. One bounded slice. Five named artifacts. Every gap surfaced with severity and disposition, the way a real engagement ships.

---

## What this is

A public pilot run, end-to-end, of all six Refactory agents against a slice of real legacy code:

- **Cartographer** — read the legacy app, emit a structural map
- **Architect** — read the map, emit a target topology + slice plan against a configured target dictionary
- **Migrator** — generate target code for one slice
- **Verifier** — independently grade the Migrator's emission against the legacy reference
- **Cutover Pilot** — sequence the rollout
- **Concertmaster** — orchestrate handoffs, gate on cost, persist artifacts

This pilot exercised the Cartographer → Architect → Migrator → Verifier path on a single slice. The pipeline produces the receipts a customer signs at cutover. The artifacts in this repo are those receipts.

## What this isn't

- A finished refactor. One slice of one bounded context. Full shopizer/Catalog refactor is multi-slice work that lands in a customer-funded engagement.
- A scrubbed marketing artifact. The Verifier surfaced eight findings. All eight are in this repo with severity and disposition.
- The Refactory pipeline source itself. The agent prompts and runtime live in a private repo (IP separation per Wolfberg's operating model). Skeleton docs in `pipeline/` show the shape without the prompts.

---

## The receipt

**1,003 production LOC of reference-data Java refactored to a Keystone target topology.**

| | |
|---|---|
| **Slice** | `slice-01-reference-data` — product-type, manufacturer, product-variation entities + repositories + services |
| **Source modules** | 6 (across `sm-core-model` and `sm-core`) |
| **Target dictionary** | `keystone-l44-v1` (Phase 1: `data.table`, `workflow.pipeline`, `compliance.audit-event`) |
| **Files emitted** | 13 (3 KMS+PITR DynamoDB tables in Terraform, 1 Lintel worker-Lambda, pytest scaffolding, README) |
| **Pipeline API cost** | **$3.46** ($2.41 Migrator + $1.05 Verifier, Anthropic Claude Opus 4.7) |
| **Operator time** | ~2.9 hours end-to-end |
| **Total cost** | **~$584** ($3.46 API + ~$580 operator @ $200/hr blended) |
| **Traditional consulting equivalent** | $9,000–$14,000 for same scope (porting + parity verification) |
| **Multiplier** | **15–24× cheaper** end-to-end |

The Verifier surfaced **eight findings**, ranging from one architectural blocker to three minor edge cases. All eight are dispositioned in [`deltas/`](deltas/). One delta — `vd-002`, an auth wire-up gap — is the kind of finding the Refactory pipeline exists to catch before cutover.

---

## The pipeline working as designed

The Migrator generated 13 files of target code in 186 seconds for $2.41. It also surfaced four discovered-deltas of its own — including the auth-primitive gap.

But the Migrator soft-pedaled. It emitted a delta with `sub_classification: missing-primitive-coverage` (a value outside the canonical six-value taxonomy) and didn't assign a severity. In a different pipeline, that's how a public Lambda surface with no auth wrapper would ship.

The Verifier ran next, independently, against the same target code. It read what the Migrator emitted, compared against the legacy reference, and **escalated the auth-primitive gap to a blocker**. It also caught two things the Migrator missed entirely:

- A JPA `@UniqueConstraint(MERCHANT_ID, CODE)` on the `Manufacturer` entity that didn't carry over to DynamoDB — silent data-integrity defect, major severity
- An `audit-event` emission that conflates `created` and `updated` action verbs — major severity because audit-event is a load-bearing cross-cutting concern

**That's the case study.** Not "the pipeline produced perfect code on the first try." The pipeline produced substantively correct code, then an independent grader caught the gaps the implementer missed or punted on, with severity and suggested disposition for every finding. The customer signs off on what's deferred. The receipt is structured, auditable, and the way mature engineering teams treat parity-to-legacy.

Refactory's claim isn't *generate perfect code*. It's *surface every gap honestly, before cutover, with severity and disposition the customer can sign*.

---

## The eight deltas, dispositioned

Full reports in [`slice-01-reference-data/verifier-output/parity_report.md`](slice-01-reference-data/verifier-output/parity_report.md). Summary:

| ID | Sev | Classification | What it is | Disposition on this pilot |
|---|---|---|---|---|
| `vd-002` | **blocker** | gap / intended-but-undocumented | `auth.jwt-endpoint` cited by Architect mapping but not in Phase-1 dictionary; Migrator emitted Lambda with no auth | **Deferred** to Phase 2 with explicit signoff. Auth wrapper at API Gateway / Cognito authorizer layer in follow-on engagement |
| `vd-005` | major | defect / bug-customer-wants-fixed | JPA `@UniqueConstraint(MERCHANT_ID, CODE)` on Manufacturer lost in DynamoDB target | **Surfaced** for customer disposition (would be fix-in-target in real engagement). Verifier-caught Migrator miss |
| `vd-007` | major | defect / bug-customer-wants-fixed | `audit-event` conflates create vs update action verbs | **Surfaced** for customer disposition (fix-in-target). Verifier-caught Migrator miss |
| `vd-003` | major | gap / intended-but-undocumented | `caching` cross-cut not migrated; read-path regression for reference data | **Surfaced** — `accept-with-deferral` if customer confirms current read volumes within DynamoDB on-demand budgets |
| `vd-004` | major | gap / intended-but-undocumented | Scan-grade access pattern for uniqueness checks; `data.indexed-table` is Phase 2 | **Surfaced** — `accept-with-deferral` pending Phase 2 dictionary evolution |
| `vd-006` | minor | defect / bug-customer-wants-fixed | DynamoDB Scan ordering undefined; store-specific override of global may not deterministically win | **Surfaced** — `fix-in-target`, add explicit tiebreak |
| `vd-008` | minor | defect / bug-customer-wants-fixed | DynamoDB idempotent delete diverges from legacy `ServiceException`-on-missing | **Surfaced** — operator/customer choice between fix-in-target or accept idempotent semantics |
| `vd-001` | minor | gap / test-never-written | `ProductVariation` has no dedicated legacy test; Migrator authored one | **Surfaced** — `manual-oracle-authorship`; customer SME reviews the authored test |

**Severity rollup:** 1 blocker, 4 major, 3 minor, 0 cosmetic.

**Parity report status on this artifact:** `blocked` (per the Verifier's empirical run; vd-002 is the structural reason). On a real engagement this advances to `publish-ready-with-deferral` once the customer signs the auth-deferral. On this public pilot, the blocker stays surfaced so the case study is honest about what was caught.

See [`deltas/README.md`](deltas/README.md) for per-delta reproduction notes.

---

## c.samson — the marquee for legacy code with embedded human notes

When the Cartographer agent ran across shopizer's test corpus, it surfaced **21 `@Ignore`'d tests** across the project, plus various TODOs and commented-out test bodies. The marquee finding was `InvoiceTest.java` — its entire body class-level-`@Ignore`'d with a single-line comment: `// c.samson: this test has to be completed`.

`c.samson` is a real human — a former shopizer contributor who left that note years ago. The InvoiceTest is *valid Java that compiles cleanly* on JDK 21, with a body the contributor knew was incomplete and never came back to. It's the canonical shape of legacy code: not broken, not unmaintained, just *paused at a checkpoint nobody returned to*.

The Cartographer flagged it as a `disabled-or-ignored` discovered-delta. In a real engagement, the disposition would be: ask the customer whether the path is still in-scope, and if so, the Migrator inherits the obligation to author the test the legacy never did. The discovered-deltas protocol exists for exactly this shape — *known unknowns the customer inherited at acquisition and never paid down*.

The `c.samson` TODO doesn't appear in slice 1's scope (`Invoice` isn't a Catalog reference-data entity), but it's the marquee anchor for what the Refactory pipeline catches at the structural pass. See [`docs/c-samson-anchor.md`](docs/c-samson-anchor.md) for the full narrative.

---

## Repo layout

```
shopizer-refactory-pilot/
├── README.md                                  # This file
├── LICENSE                                    # Apache 2.0 (inherited from shopizer)
├── ATTRIBUTION.md                             # shopizer source attribution
├── pipeline/                                  # Refactory pipeline architecture (skeleton, no verbatim prompts)
│   └── README.md
├── slice-01-reference-data/
│   ├── README.md                              # Slice scope + economics summary
│   ├── migrator-output/
│   │   ├── code/                              # 13 files — Terraform + Python + tests
│   │   ├── manifest.json                      # Byte counts + sha256 + primitive tags
│   │   ├── output.json                        # Migrator emission (migrator_output_v1 schema)
│   │   ├── parity_assertions.md               # 10 parity claims (human-readable)
│   │   └── slice_completion_report.md
│   ├── verifier-output/
│   │   ├── output.json                        # Verifier emission (verifier_output_v1 schema + parity_report extension)
│   │   ├── parity_report.md                   # 8 deltas + gate decision
│   │   ├── discovered_deltas.md
│   │   └── api_call_log.json
│   └── cost_report.md                         # Combined pipeline economics
├── deltas/
│   └── README.md                              # All 8 deltas with reproduction notes + disposition
└── docs/
    └── c-samson-anchor.md                     # The InvoiceTest TODO narrative
```

---

## The framing — why the receipts look like this

Most code-modernization tools optimize for *zero findings*. Refactory optimizes for *every finding surfaced with severity and disposition, before cutover, in a structured artifact the customer signs*.

The difference matters because the customer's contract is **parity-to-legacy as the correctness oracle**. If the pipeline silently fixes legacy bugs, the customer's downstream consumers (other services, partner integrations, compliance/audit) break in production. If the pipeline silently misses bugs, the customer ships latent defects they didn't agree to inherit. The honest middle path is: surface every finding, classify it (defect or gap, six sub-classifications), score severity, suggest disposition, and let the customer sign each one off.

That's why the Verifier is structurally independent of the Migrator. An agent that authors the target code is biased about grading it. The Verifier didn't write a line of the Migrator's emission — it read the target code, read the legacy reference, and graded honestly. The 8 deltas in this pilot include 2 that the Migrator missed entirely; that's exactly the failure mode the Verifier exists to catch.

The economics — 15–24× cheaper than traditional consulting for the same scope — are real but not the headline. The headline is *the customer gets an audit-grade receipt of every finding, structured for signoff, at a price that doesn't blow the engagement budget*. The cost numbers are in [`slice-01-reference-data/cost_report.md`](slice-01-reference-data/cost_report.md) with full extrapolation guardrails.

---

## Reproducibility

The pipeline source — agent prompts, validation harnesses, persistence Terraform module — lives in a private Wolfberg LLC repo. This public pilot exposes the *outputs*, not the *implementation*. The skeleton in `pipeline/` shows the agent contracts and handoff shapes without the system prompts themselves.

To reproduce the pipeline run against shopizer/Catalog from scratch:
- Clone shopizer at the same commit (`6a4a0a6`) — preserved as the Cartographer baseline
- Source the Cartographer baseline structural map from a Refactory engagement
- Run the Architect against the configured target dictionary (`keystone-l44-v1` Phase 1)
- Run the Migrator with `--slice-id slice-01-reference-data` and `--cost-cap 20`
- Run the Verifier with `--migrator-output <path>` and `--cost-cap 15`

Anthropic Opus 4.7 model. ~$3.46 API spend end-to-end. Outputs land in artifacts matching this repo's `slice-01-reference-data/` layout.

---

## What's next

This pilot is one slice of one bounded context. The R-INIT spec sequences nine more slices for shopizer/Catalog end-to-end: attribute domain, category, product core, pricing/availability/variant, API v1 routes, API v2 product, search. Each slice fires the same pipeline, with the same artifact shape, dispositioning every delta the Verifier surfaces.

Multi-slice full refactor is customer-funded engagement work. This public pilot is the proof artifact — the evidence that the pipeline works honestly on a real codebase, with structured receipts the customer signs.

For engagement inquiries: [wolfberg.ai/contact](https://wolfberg.ai/contact)

---

## License + attribution

This repo inherits shopizer's Apache 2.0 license. See [LICENSE](LICENSE) and [ATTRIBUTION.md](ATTRIBUTION.md). The Refactory pipeline source is © Wolfberg LLC and not distributed here.
