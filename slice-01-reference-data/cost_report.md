# End-to-End Pipeline Economics — slice-01-reference-data

The canonical receipt for the Refactory pipeline applied to this slice. Pairs the Migrator (R-08b) and Verifier (R-08c) stages with operator time + traditional consulting comparison.

---

## 1. Slice + scope

| Field | Value |
|---|---|
| Slice | `slice-01-reference-data` |
| Production LOC | ~1,003 |
| Source modules | 6 (product-type, manufacturer, product-variation across `sm-core-model` + `sm-core`) |
| Target dictionary | `keystone-l44-v1` v`phase-1-three-rows-2026-05-12` |
| Files emitted | 13 |
| Verifier deltas | 8 (1 blocker, 4 major, 3 minor, 0 cosmetic) |

---

## 2. API spend — Migrator stage (R-08b)

| Metric | Value |
|---|---|
| Model | Claude Opus 4.7 |
| Input tokens | 65,952 |
| Output tokens | 18,984 |
| Cost — input ($15/Mtok) | $0.9893 |
| Cost — output ($75/Mtok) | $1.4238 |
| **Total Migrator API** | **$2.4131** |
| Cost cap | $20.00 |
| Headroom | $17.59 (88% unused) |
| Wall time | 186.5 s (one call; one retry after a mid-stream transport disconnect) |

**Input composition** (~41K user-message tokens before model overhead):
- Migrator system prompt: ~1.6K tokens
- Target dictionary primitive reference body: ~10K tokens
- Trimmed target_topology (slice-scoped mappings + cross-cutting): ~5K tokens
- Cartographer module_graph (capped at 60K chars): ~12K tokens
- Legacy source excerpts (17 Java files, ~39K chars): ~10K tokens
- Schema instructions: ~3K tokens

**Why the cost came in low:** the input was trimmed aggressively. The target_topology was filtered to slice-scoped mappings only (not the full 60-mapping emission). The legacy source excerpt block was bounded at 200K chars. Naive un-trimmed input would push toward $10-20 per slice; trimmed input ran at $2.41.

---

## 3. API spend — Verifier stage (R-08c)

| Metric | Value |
|---|---|
| Model | Claude Opus 4.7 |
| Input tokens | 44,740 |
| Output tokens | 5,110 |
| Cost — input | $0.6711 |
| Cost — output | $0.3833 |
| **Total Verifier API** | **$1.0543** |
| Cost cap | $15.00 |
| Headroom | $13.95 (93% unused) |
| Wall time | 63.2 s (one call, no retry) |

**Why the Verifier was cheaper than the Migrator:** the Verifier reads target code (compact, ~25K chars total across 13 files) plus the Migrator emission document (~30K chars trimmed) plus legacy source. Verifier output is also smaller — the prompt explicitly instructs "prefer fewer, higher-severity records over exhaustive enumeration." Quality of finding beats quantity.

---

## 4. Operator-time

| Stage | Wall time | Notes |
|---|---|---|
| R-08b — implement empirical Migrator path | ~45 min | Most of the work; ported pattern from Architect harness |
| R-08b — fix module-path matching bug | ~10 min | First smoke-test returned 0 legacy files |
| R-08b — fix transport-retry coverage | ~5 min | First live call dropped mid-stream |
| R-08b — fire empirical run + author cost report | ~35 min | One Migrator call + report authoring |
| R-08b — commit + PR | ~10 min | |
| **R-08b subtotal** | **~1.8 hrs** | |
| R-08c — implement empirical Verifier path | ~30 min | Pattern lifted directly from R-08b's Migrator harness |
| R-08c — fire empirical Verifier run | ~2 min | One call, no retry |
| R-08c — author parity report + cost report | ~25 min | |
| R-08c — commit + PR | ~10 min | |
| **R-08c subtotal** | **~1.1 hrs** | |
| **Pipeline total operator time** | **~2.9 hrs** | |

---

## 5. End-to-end pipeline cost vs. traditional consulting

**Refactory pipeline (this run):**

| Component | Quantity |
|---|---|
| Migrator API spend | $2.41 |
| Verifier API spend | $1.05 |
| **Total API spend** | **$3.46** |
| Operator oversight | 2.9 hours |

Operator hours are reported as a quantity, not monetized at an hourly rate. They're the human-in-the-loop time the pipeline still requires (build the harness, fire the run, author the parity report). On a billed engagement the operator overhead is folded into the engagement fee, not unit-priced per slice.

**Traditional consulting equivalent for the same scope:**

The grounding inputs (industry-published market data — Big-4 and boutique consulting market pricing, not Wolfberg's rates):
- 1,003 production LOC of legacy Java to refactor + verify
- Industry yard-stick for legacy-to-cloud refactor: 100–500 LOC per developer-day; $150–250/hr blended consulting rate (Big-4 / boutique median)
- Manual parity verification: 200–500 LOC reviewed per hour by a senior engineer

**Porting work (Migrator-equivalent), at market consulting rates:**
- Floor: 1,003 LOC / 500 LOC/dev-day = ~2 dev-days = 16 hrs at market floor = **$3,200**
- Ceiling: 1,003 LOC / 100 LOC/dev-day = ~10 dev-days = 80 hrs at market ceiling = **$20,000**
- Midpoint: **$8,000–$12,000** for porting alone

**Parity verification (Verifier-equivalent), at market consulting rates:**
- 1,003 LOC / 300 LOC/hr review = ~3-5 hours of senior eng
- Plus discovery write-up + disposition collection: 2-3 hours
- Total: 5-8 hours at market rates = **$1,000–$2,000**

**Combined market-consulting equivalent: $9,000–$14,000** for the same 1,003-LOC scope.

**The spread:** $3.46 in API spend, plus 2.9 hours of operator oversight, against $9K–$14K of market-consulting labor. Direct multiplier on API spend alone is roughly three orders of magnitude below the consulting floor.

---

## 6. What does NOT factor into this cost line

The traditional consulting comparison covers porting + parity-verification work. It does NOT cover:

- Target-shape design (one-time per engagement; the Architect's `target_topology` emission)
- Cartographer baseline (one-time per engagement; the structural map)
- Cutover staging (per slice, handled by the Cutover Pilot agent + customer engineering)
- Customer-side disposition collection (per delta; an operator-handoff, not an agent task)
- Post-cutover operational support

Multi-slice engagements absorb these in the engagement budget; per-slice unit economics improve as the engagement progresses (the Cartographer baseline + Architect topology are sunk costs after slice 1, not re-paid per slice).

## 7. Extrapolation guardrails

**Refactory's per-slice API cost is bounded by input size, not output.** Input scales with:
- Target dictionary body (constant per engagement)
- Trimmed target_topology (linear in slice mappings; bounded by trimming)
- Cartographer module_graph (constant per engagement; cap-truncated for larger codebases)
- Legacy source excerpts (linear in slice LOC; capped at 200K chars in the current harness)

A 5K-LOC slice would likely cost $5–10 in Migrator API; a 10K-LOC slice $10–20. The $20 Migrator cost cap covers the directive's slice-size band (1.5K–5K LOC). Slices over 10K LOC likely need to split per Architect rule 8.

**The pricing-math line:** Refactory's engagement value lives in design + verification + customer-relationship work, not in LOC-per-dollar porting throughput. API spend at three-orders-of-magnitude below the consulting floor makes the engagement budget feasible; the structured audit receipt (8 deltas with severity + disposition) makes the engagement *valuable*.

## 8. Combined-stage receipt

Two API calls. Three minutes of total wall time. Eight findings surfaced with severity and disposition. One blocker caught before any cutover could ship a Lambda surface without auth. Two major findings the Migrator missed entirely, caught by the independent Verifier.

End-to-end pipeline: **$3.46 in API spend** across **2.9 hours of operator oversight**.
Market-consulting equivalent: **$9K–$14K**.

That's the pricing math.
