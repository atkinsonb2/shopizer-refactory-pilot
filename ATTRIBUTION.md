# Attribution

## shopizer

This pilot operates on source code from [shopizer](https://github.com/shopizer-ecommerce/shopizer), an open-source Java Spring Boot e-commerce platform licensed under the **Apache License 2.0**. shopizer's authors and contributors built the codebase under analysis; this pilot does not modify shopizer's upstream code and inherits the Apache 2.0 license for any derived artifacts in this repo.

Specifically referenced in this pilot:

- The 108K-LOC main/java tree across `sm-core`, `sm-core-model`, and `sm-shop` Maven modules
- The 6,283-LOC test/java tree across the same modules
- The legacy `Manufacturer`, `ProductType`, and `ProductVariation` entity + repository + service layers analyzed in slice 1
- The 21 `@Ignore`'d tests surfaced by the Refactory Cartographer agent during the structural pass — `InvoiceTest` (the `c.samson` marquee), `ProductManagementAPIIntegrationTest`, and others

The shopizer commit referenced as the Cartographer baseline for this pilot is `6a4a0a6` on the `3.2.7` branch.

## c.samson

`c.samson` is a real shopizer contributor whose name appears as the author of a single-line comment in `InvoiceTest.java`: `// c.samson: this test has to be completed`. The comment is treated in this pilot as an anchor for the discovered-deltas protocol — a documented known-unknown in the legacy codebase. The reference is made without identifying claims about the individual contributor beyond what appears in the public shopizer source.

## Apache 2.0

The Apache 2.0 license text governs both shopizer and the artifacts in this repo derived from shopizer source. See [LICENSE](LICENSE) for the full text. In summary:
- Permissive use, modification, distribution
- Attribution required (this file satisfies that for shopizer)
- NOTICE / patent grant clauses preserved

## What is NOT in this repo

The Refactory pipeline itself — agent prompts, validation harnesses, persistence Terraform module, evaluation fixtures — is © Wolfberg LLC and lives in a private repository. Skeleton documentation in [`pipeline/`](pipeline/) describes the architecture and contracts without exposing the system prompts or runtime.
