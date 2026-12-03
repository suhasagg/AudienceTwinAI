# AudienceTwin AI — Agentic Audience Digital Twin

**Simulate before you activate.** Independent Adobe Real-Time CDP companion reference implementation combining temporal GraphRAG, synthetic audience lifecycle simulation, uncertainty-aware scenario comparison, and privacy-conscious aggregate evidence.

![Scenario comparison and uncertainty](docs/graphics/scenario-comparison.svg)

## Product capabilities

- Typed temporal knowledge graph: pseudonymous profile, audience, event, product, campaign and channel; time-bounded edges and purpose-specific consent records.
- Multi-hop GraphRAG: lexical audience resolution, evidence-grounded product and campaign affinities, audience overlap, and consent-aware target discovery. Not pretrained vector search or causal graph discovery.
- Fixed-cohort digital twin: inactive → engaged → converted/churned; competing daily transitions and absorbing terminal states. Simulate up to five interventions against a no-treatment baseline.
- Hypothetical discount, personalized product offers, email and advertising. Graph-derived eligibility, historical and latest consent intersection, budget checks and minimum-cohort/complement checks.
- Seeded Monte Carlo simulation with parameter uncertainty, lifecycle trajectories, modeled conversion, revenue, contribution, incremental contribution quantiles and fraction of positive draws.
- Native LangGraph supervisor and compiled retrieval, simulation and audit subgraphs; parallel evidence and simulation replay with synchronized join and a single bounded retry. Explicit local sequential engine for offline development.
- Optional evidence-ID ranking using an OpenAI-compatible model. No generated metrics, write actions or unconstrained agent plans.
- Tenant-specific graph revisions, hashed API keys, role and channel-purpose scope, revision validation, aggregate audit digest, read-only AEP metadata adapter, responsive dashboard, Docker and CI.

## Architecture

![Agentic GraphRAG architecture](docs/graphics/architecture.svg)

[Editable diagram sources](docs/diagram-sources.md)

The native workflow uses `add_edge(['evidence_audit','simulation_audit'], 'evaluate')` so evaluation waits for both specialists. Narrow subgraph output schemas prevent shared-state write conflicts. The native dependency is optional; local mode executes the same functions serially. The supervisor is a bounded fixed-plan coordinator, not an unrestricted autonomous LLM planner.

## Knowledge graph and digital twin

![Temporal audience knowledge graph](docs/graphics/knowledge-graph.svg)

Actual `MEMBER_OF` edge direction is profile → audience; the audience retrieval follows incoming edges. Consent is a typed record, not a graph edge. Only consent-eligible profiles contribute to aggregates. Targeting optionally traverses audience ← profile → event → product, then intersects channel consent. The simulation uses initial observed engagement as a proxy. Audience membership itself remains fixed; lifecycle transitions are modeled, not actual future segment memberships.

![Audience lifecycle state transitions](docs/graphics/lifecycle.svg)

Each day uses start-of-day population counts. Churn is sampled first; surviving inactive members may engage, surviving engaged members may convert, then remaining engaged members may disengage. Terminal states are absorbing. All trials conserve population. Rates are sampled around the supplied assumptions per trial and clipped to [0,1]. Scenarios share parameter draws but have independent process noise. No treatment outcome is learned from the graph. Rates, multipliers, prices, contact costs and margin are explicit assumptions, not estimates from customer data. All currency values are USD.

## Quick start

Python 3.11+ recommended.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements-local.txt
cp .env.example .env
python -m audiencetwin.keys
```

Replace `TWIN_KEYS='{}'` in `.env` with the printed `TWIN_KEYS=...` line. Keep the plaintext keys private.

```bash
set -a; source .env; set +a
uvicorn audiencetwin.api:create_app --factory --host 127.0.0.1 --port 8000
```

Open http://127.0.0.1:8000. Enter the generated admin key and seed the synthetic graph. Select Loyal customers and High purchase intent, edit the scenario assumptions and run. The dashboard displays modeled outcomes, trajectories, evidence and governance. Admin demo seeding replaces the tenant's graph. Do not enable demo mode with real data.

### Native LangGraph and Docker

After setting `.env`, run `docker compose up --build`. Compose uses the native workflow and an SQLite volume, binds the API to loopback and runs as a non-root user. Alternatively install `requirements.txt` and set `WORKFLOW_ENGINE=langgraph` before launching the API. Neither native LangGraph nor the Docker deployment was executed here.

### Standalone example

```bash
python -m examples.run
```

No external model, Adobe credentials or database needed. The recorded output is in `examples/sample_result.json`, generated against 600 synthetic profiles; 380 eligible members of the loyal audience. Fourteen days, 500 trials, seed 42, $500 per-scenario contact budget, $120 per conversion and 45% gross margin. All intervention effects are invented assumptions for demonstration.

![Recorded audience intelligence metrics](docs/graphics/audience-metrics.svg)

![Projected conversion trajectories](docs/graphics/conversion-trajectories.svg)

![Incremental contribution uncertainty](docs/graphics/contribution-uncertainty.svg)

### Illustrative counterfactual calculator

![Static example of the simplified counterfactual calculator](docs/graphics/counterfactual-calculator.svg)

The calculator is an illustrative static equivalent of the interactive example, not the actual Monte Carlo result.

The recommendation is the alternative with highest positive expected incremental contribution, or baseline when none qualifies. This is a model preference, not permission to launch a campaign. Intervals show 5th–95th percentiles of the simulation draws, not statistical confidence intervals. Compare probabilities and quantiles before interpreting expected contribution.

## API

```bash
export URL=http://127.0.0.1:8000
export ADMIN='your-generated-admin-key'
export ANALYST='your-generated-analyst-key'
curl -s -X POST "$URL/v1/demo" -H "X-API-Key: $ADMIN"
curl -s "$URL/v1/audiences" -H "X-API-Key: $ANALYST"
curl -s -X POST "$URL/v1/simulations" -H "X-API-Key: $ANALYST" \
  -H 'Content-Type: application/json' \
  -d '{"question":"Compare loyal audience offers","audience":"loyal","compare_to":"intent","horizon_days":14,"trials":500,"budget":500,"interventions":[{"id":"offer","label":"Camera offer","channel":"email","product":"camera","conversion_multiplier":1.6,"engagement_multiplier":1.45,"contact_cost":0.55}]}'
```

| Method | Endpoint | Scope |
|---|---|---|
| GET | `/health` | Public |
| POST | `/v1/demo` | Admin; demo enabled |
| POST | `/v1/graph` | Admin; typed snapshot replacement |
| GET | `/v1/audiences` | Authenticated tenant |
| POST | `/v1/simulations` | Analytics plus all requested channel purposes |
| GET | `/v1/adobe/definitions` | Admin; configured Adobe tenant only |

OpenAPI at `/openapi.json`. No write/activation endpoints for marketing platforms. The query accepts bounded assumptions, seed, horizon (1–30 days), trial count (100–2000), at most five interventions, and optional historical `as_of`. Ingestion accepts `Snapshot` (nodes, edges, consents) validated by typed Pydantic contracts. The store keeps the latest graph revision and audit hashes. No raw profile paths are returned. See `docs/OPERATIONS.md` for retention and privacy limitations.

## Adobe Experience Platform integration

Configure `AEP_TENANT`, `AEP_ACCESS_TOKEN`, `AEP_CLIENT_ID`, `AEP_ORG_ID`, and `AEP_SANDBOX`. The adapter uses `GET https://platform.adobe.io/data/core/ups/segment/definitions?limit=50` to list first-page segment metadata only. No automatic XDM profile/event ingestion, memberships, PQL evaluation or destination activation. See [Adobe Segmentation Service documentation](https://experienceleague.adobe.com/en/docs/experience-platform/segmentation/api/segment-definitions). Independent project; not an Adobe product.

Optional evidence ranking: `LLM_API_KEY`, `LLM_MODEL`, and a trusted `LLM_BASE_URL` (defaults to OpenAI-compatible endpoint). Only question and aggregate graph evidence are transmitted. The model may select verified IDs, not modify counts or recommendations. Malformed or unavailable results fall back safely. Do not enable with sensitive information before review.

## Source layout

| Module | Responsibility |
|---|---|
| `models.py` | Typed graph, consent and simulation input contracts |
| `graph.py` | Temporal graph traversal and lexical retrieval |
| `twin.py` | Cohort construction, Monte Carlo state transitions, financial estimates |
| `workflow.py` | Supervisor, specialist subgraphs, deterministic replay and synthesis |
| `store.py` | Tenant graph revisions and audit digest |
| `api.py` | FastAPI, role/purpose checks, dashboard hosting |
| `adobe.py` | Read-only AEP segment metadata |
| `llm.py` | Optional validated evidence ranking |
| `demo.py` | Synthetic profiles, graph and scenario definitions |
| `keys.py` | Generate hashed demo API key configuration |
| `web/` | Responsive simulation dashboard |
| `examples/` | Standalone run and recorded results |
| `tests/` | Local and native parity regression tests |


```bash
python -m pytest -q
python -m compileall -q audiencetwin
node --check web/app.js
```

See [verification report](docs/VERIFICATION.md) and [production readiness checklist](docs/OPERATIONS.md). Local engine passed 17 tests, with one native LangGraph parity test skipped. Live integrations and deployment are unverified. This is a production-oriented reference implementation, **not a production-certified digital twin or validated causal prediction engine**. Default graph storage is SQLite with typed adjacency lists, not Neo4j. Small-cohort suppression is not differential privacy. No actual profile activation or causal calibration is supplied.

## Google Ads engineering — repository-specific visual design gallery

Temporal audience lifecycle twin. Native workflow simulates fixed cohorts with competing daily transitions, parameter uncertainty and consent checks. Google Ads exposure is a proposed intervention input, not a live activation. The ten diagrams below are independent conceptual proposals; they do not claim Google integration, deployment, measured results or affiliation.

### Adaptation strategy for the current repository

Reuse models.py, graph.py, twin.py, workflow.py and store.py. Add a Google reporting adapter and explicit aggregate cohort/response-parameter mappings. Keep synthetic lifecycle state transitions and all activation disabled.

Google integration references: [Google Ads reporting](https://developers.google.com/google-ads/api/docs/reporting/uireports) · [GA4 Data API](https://developers.google.com/analytics/devguides/reporting/data/v1). These are proposed adapter contracts; live data access and field compatibility must be validated separately.

### 01. Lifecycle state machine

![AudienceTwinAI: Lifecycle state machine](docs/graphics/google-ads/01-system-architecture.svg)

**Concept and architecture.** Converted and churned are absorbing terminal states; daily transitions compete.

**How to read it.** Nodes represent domain entities; links are proposed dependencies or associations. Components: Inactive; Engaged; Converted; Churned.

**Step-by-step workflow:** Initialize an eligible fixed cohort; each day draw competing transition probabilities from inactive or engaged into other states. Converted/churned remain terminal and daily population totals remain conserved.

**How to adapt the current repository:** Reuse twin.py transition engine; represent hypothetical Ads exposure as a bounded intervention with explicit parameters, not user-level tracking.

**Outputs, failure handling and validation:** Test absorbing states, probability sum limits and population conservation under every treatment.

### 02. Paired treatment simulation

![AudienceTwinAI: Paired treatment simulation](docs/graphics/google-ads/02-knowledge-graph.svg)

**Concept and architecture.** Keep the cohort and random draws fixed; vary only the intervention assumptions.

**How to read it.** Branches represent separate inputs or analyses that must be reconciled at the downstream stage. Components: Fixed cohort + seed; No-treatment baseline; Hypothetical ad exposure; Paired contribution delta.

**Step-by-step workflow:** Create paired no-treatment and treatment runs with shared cohort, seed and parameter draws. Compute contribution differences per draw and summarize quantiles.

**How to adapt the current repository:** Reuse twin.py's seeded simulation; extend models.py intervention channel metadata and add calibrated parameter source IDs only when supported.

**Outputs, failure handling and validation:** Check identical intervention yields zero delta and all runs replay with the same input and seed.

### 03. Time-varying consent

![AudienceTwinAI: Time-varying consent](docs/graphics/google-ads/03-agent-workflow.svg)

**Concept and architecture.** Intersect past and present permissions; missing consent denies eligibility.

**How to read it.** Read the sequence from left to right; each stage preserves the relevant evidence or state. Components: Cohort enrollment; Event-time consent; Current consent; Eligible intersection; Suppress small groups.

**Step-by-step workflow:** Evaluate consent at observation time and current time; intersect permissions, derive cohort size, suppress small groups and complements.

**How to adapt the current repository:** Reuse graph.py consent-aware traversal and models.py contracts; ingest consent from approved first-party systems, never from a campaign label.

**Outputs, failure handling and validation:** Test revocation after observation, missing consent and undersized cohort; deny before simulation.

### 04. Temporal graph projection

![AudienceTwinAI: Temporal graph projection](docs/graphics/google-ads/04-data-pipeline.svg)

**Concept and architecture.** The proposed adapter maps authorized aggregate exposure, not Google-supplied member lists.

**How to read it.** Nodes represent domain entities; links are proposed dependencies or associations. Components: Audience; Pseudonymous cohort; Product event; Campaign exposure; Consent version; Lifecycle state.

**Step-by-step workflow:** Map audience, cohort, product event, campaign exposure and consent records to typed temporal edges. Pin the snapshot used to construct the cohort.

**How to adapt the current repository:** Extend graph.py and store.py with proposed source-qualified campaign metadata and aggregate exposure measurements. No member-level Ads export is assumed.

**Outputs, failure handling and validation:** Reject cross-tenant edges, invalid dates and unknown mappings; return source revision for every cohort input.

### 05. Simulation fan-in

![AudienceTwinAI: Simulation fan-in](docs/graphics/google-ads/05-governance.svg)

**Concept and architecture.** Both branches must complete; replay validates numeric output before optional evidence ranking.

**How to read it.** Branches represent separate inputs or analyses that must be reconciled at the downstream stage. Components: Pinned snapshot; Evidence audit; Simulation replay; Join + evaluator.

**Step-by-step workflow:** Supervisor dispatches evidence audit and simulation replay independently. Join waits for both typed results, then evaluator compares counts and simulated metrics before synthesis.

**How to adapt the current repository:** Reuse existing workflow.py fan-in and single retry; Google adapter data must be frozen before branching so both use identical evidence.

**Outputs, failure handling and validation:** Simulate slow/missing audit, stale data and altered numeric results; abstain on repeated failure.

### 06. Budget and eligibility gate

![AudienceTwinAI: Budget and eligibility gate](docs/graphics/google-ads/06-evaluation.svg)

**Concept and architecture.** Fail closed on cohort, complement or budget violations.

**How to read it.** Read the sequence from left to right; each stage preserves the relevant evidence or state. Components: Candidate intervention; Purpose check; Cohort threshold; Budget cap; Accept or reject.

**Step-by-step workflow:** Validate requested treatment channel, current purpose, cohort thresholds and budget before generating exposure. Rejected requests do not enter simulator.

**How to adapt the current repository:** Reuse models.py input checks and twin.py eligibility/budget logic; add channel-specific spend and currency mapping for Google scenarios.

**Outputs, failure handling and validation:** Verify cap violations, disallowed channel and minimum complement all fail without partial plan publication.

### 07. Uncertainty report

![AudienceTwinAI: Uncertainty report](docs/graphics/google-ads/07-use-case.svg)

**Concept and architecture.** All reported quantities are model outputs, not observed lift or calibrated predictions.

**How to read it.** Compare the distinct criteria or scenarios; cells are not numerical measurements. Components: Conversion quantiles; Contribution quantiles; Positive-draw fraction; Assumption sensitivity; Baseline trajectory; Treatment trajectory.

**Step-by-step workflow:** For each Monte Carlo draw calculate conversion, revenue and incremental contribution. Summarize quantiles and positive-draw fraction; contrast baseline and treatment curves.

**How to adapt the current repository:** Reuse twin.py financial model; expose explicit assumptions and uncertainty bounds alongside aggregate Ads reference metrics.

**Outputs, failure handling and validation:** Test quantile order, reproducibility and no claims of calibrated forecast or observed causal lift.

### 08. Google data boundary

![AudienceTwinAI: Google data boundary](docs/graphics/google-ads/08-cloud-deployment.svg)

**Concept and architecture.** Separate aggregate reports from the simulated cohort model; never infer person-level matching.

**How to read it.** The rows separate source inputs from proposed normalization and analysis outputs. Components: Ads metadata; GA4 aggregates; BigQuery cohort table; Explicit mapping; Synthetic twin; Read-only report.

**Step-by-step workflow:** Read allowed Ads metadata and GA4 aggregate outcomes; map them through authorized cohort-level keys into BigQuery-staged features and a synthetic snapshot.

**How to adapt the current repository:** Add a Google read-only adapter parallel to adobe.py. Preserve metric grain and timestamps; do not infer cross-device or individual identity matching.

**Outputs, failure handling and validation:** Test incompatible dimensions, missing cohort mapping and quota failures; do not advance revision on incomplete ingestion.

### 09. Intervention comparison

![AudienceTwinAI: Intervention comparison](docs/graphics/google-ads/09-domain-controls.svg)

**Concept and architecture.** Compare hypothetical interventions under a shared budget and consent policy.

**How to read it.** Branches represent separate inputs or analyses that must be reconciled at the downstream stage. Components: Eligible cohort; Discount offer; Email treatment; Advertising treatment; Rank modeled contribution.

**Step-by-step workflow:** Compare discount, email and hypothetical advertising interventions under the same cohort, budget and seed. Rank modeled contribution while retaining uncertainty.

**How to adapt the current repository:** Reuse existing intervention types and simulator; add channel-specific assumptions and explicit cost sources for Google media.

**Outputs, failure handling and validation:** Ensure no-treatment baseline is common and no plan can be exported as a real ad activation.

### 10. Twin validation

![AudienceTwinAI: Twin validation](docs/graphics/google-ads/10-domain-validation.svg)

**Concept and architecture.** Verify reproducibility, lifecycle conservation and suppression before use.

**How to read it.** Read the sequence from left to right; each stage preserves the relevant evidence or state. Components: Fixed seed; Zero treatment; Absorbing states; Consent revocation; Replay and audit.

**Step-by-step workflow:** Build fixtures for exact transitions, zero treatment, consent revocation, budget limits and minimum cohort size. Replay native and local engines.

**How to adapt the current repository:** Expand tests with mocked Google reports and cohort mapping contracts; test numerical replay independently of optional LLM evidence selection.

**Outputs, failure handling and validation:** Gate release on conservation, deterministic replay, consent refusal and aggregate privacy; no empirical lift claimed.

## Meta / Facebook engineering — repository-specific visual gallery

**Meta audience lifecycle digital twin.** Reuse models.py, graph.py, twin.py, workflow.py and store.py. Meta ad exposure, Messenger inquiry and hypothetical offers are synthetic interventions; no member-level platform export or real activation.

All diagrams are independent proposed adaptations, not live Meta integrations, internal Meta architecture, official affiliation or measured outcomes. Verify API version, app review, permissions and platform terms before implementation.

### 01. Lifecycle transition graph

![AudienceTwinAI: Lifecycle transition graph](docs/graphics/meta-facebook/01-lifecycle-transition-graph.svg)

**Concept and step-by-step workflow:** Simulate competing transitions daily from eligible inactive/engaged states. Converted and churned are absorbing; consent controls eligibility for hypothetical exposure.

**Diagram reading guide:** Inactive cohort → Engaged cohort; Inactive cohort → Churned cohort; Engaged cohort → Converted cohort; Engaged cohort → Churned cohort; Ad exposure assumption → Engaged cohort; Consent record → Ad exposure assumption. Arrows denote proposed dependencies or processing order, not proof of causal effects.

**How to adapt the current repository:** Reuse twin.py fixed-cohort state machine; add approved Meta channel labels and explicit treatment parameters.

**Expected outputs, failure handling and validation:** Test population conservation and probability sums; exposure association does not establish causal transition.

### 02. Paired click-to-message treatment

![AudienceTwinAI: Paired click-to-message treatment](docs/graphics/meta-facebook/02-paired-click-to-message-treatment.svg)

**Concept and step-by-step workflow:** Compare baseline and synthetic treatment using common seed and parameter draws; model engagement and conversion transitions without sending messages.

**Diagram reading guide:** Fixed eligible cohort → No treatment; Fixed eligible cohort → Hypothetical message-ad treatment; No treatment → Incremental contribution distribution; Hypothetical message-ad treatment → Incremental contribution distribution. Arrows denote proposed dependencies or processing order, not proof of causal effects.

**How to adapt the current repository:** Extend intervention contract in models.py with proposed click-to-message cost and response assumptions; reuse twin.py replay.

**Expected outputs, failure handling and validation:** Identical treatment gives zero delta; modeled contribution is not observed business outcome.

### 03. Consent and exposure window

![AudienceTwinAI: Consent and exposure window](docs/graphics/meta-facebook/03-consent-and-exposure-window.svg)

**Concept and step-by-step workflow:** At simulation start, intersect historical/current permissions; enforce purpose and cohort threshold before exposing aggregate results.

**Diagram reading guide:** Cohort enrollment → Historical purpose check → Current consent check → Synthetic exposure → Aggregate suppression. Arrows denote proposed dependencies or processing order, not proof of causal effects.

**How to adapt the current repository:** Reuse graph.py temporal eligibility and minimum-cohort checks; source consent from authorized first-party systems.

**Expected outputs, failure handling and validation:** Test revocation and missing consent; deny undersized or disallowed cohort.

### 04. Intervention comparison tree

![AudienceTwinAI: Intervention comparison tree](docs/graphics/meta-facebook/04-intervention-comparison-tree.svg)

**Concept and step-by-step workflow:** Run hypothetical alternatives under equal budget and shared cohort; compare conversion and contribution quantiles, not actual campaign ranking.

**Diagram reading guide:** Eligible cohort → Feed ad scenario; Eligible cohort → Reels ad scenario; Eligible cohort → Message-ad scenario; Feed ad scenario → Rank reviewed outcomes; Reels ad scenario → Rank reviewed outcomes; Message-ad scenario → Rank reviewed outcomes. Arrows denote proposed dependencies or processing order, not proof of causal effects.

**How to adapt the current repository:** Reuse twin.py multi-intervention capability; map approved placement labels to explicit response distributions.

**Expected outputs, failure handling and validation:** Validate shared baseline, identical seeds and budget conservation; no live delivery.

### 05. Meta measurement input boundary

![AudienceTwinAI: Meta measurement input boundary](docs/graphics/meta-facebook/05-meta-measurement-input-boundary.svg)

**Concept and step-by-step workflow:** Retrieve permitted reporting metrics and approved cohort features separately, reconcile date and attribution definitions, then import typed synthetic scenario inputs.

**Diagram reading guide:** Ad-set aggregate reports → Authorized cohort summaries → Explicit source mapping → Versioned graph → Synthetic twin. Arrows denote proposed dependencies or processing order, not proof of causal effects.

**How to adapt the current repository:** Add read-only Marketing API adapter parallel to adobe.py and preserve store.py atomic revisions.

**Expected outputs, failure handling and validation:** Reject identity-level join, missing mapping and incompatible grain; no real Meta audience membership access.

### 06. Twin replay fan-in

![AudienceTwinAI: Twin replay fan-in](docs/graphics/meta-facebook/06-twin-replay-fan-in.svg)

**Concept and step-by-step workflow:** Run evidence checks and numerical replay independently, wait for both, compare metrics and citations, then synthesize.

**Diagram reading guide:** Pinned scenario → Evidence audit; Pinned scenario → Simulation audit; Evidence audit → Evaluator and synthesis; Simulation audit → Evaluator and synthesis. Arrows denote proposed dependencies or processing order, not proof of causal effects.

**How to adapt the current repository:** Reuse workflow.py native fan-in and bounded retry; pin report revision and seed before dispatch.

**Expected outputs, failure handling and validation:** Tampered metric, stale revision or missing audit yields abstention after bounded retry.

### 07. Uncertainty and financial outputs

![AudienceTwinAI: Uncertainty and financial outputs](docs/graphics/meta-facebook/07-uncertainty-and-financial-outputs.svg)

**Concept and step-by-step workflow:** Compute per-draw modeled outcomes and report uncertainty intervals and assumptions. Separate campaign report observations from simulated figures.

**Diagram reading guide:** Independent evaluation dimensions: Lifecycle trajectory; Conversion quantile; Spend assumption; Contribution quantile; Positive-draw fraction; Sensitivity. No measured values are implied.

**How to adapt the current repository:** Reuse financial estimation in twin.py; add source/assumption labels and Meta placement scenario breakdown.

**Expected outputs, failure handling and validation:** Test quantile order and replay; no causal lift or calibrated forecast claim.

### 08. Lifecycle twin validation

![AudienceTwinAI: Lifecycle twin validation](docs/graphics/meta-facebook/08-lifecycle-twin-validation.svg)

**Concept and step-by-step workflow:** Use synthetic populations and treatment fixtures, test state conservation, eligible cohort and budget checks, compare replay output.

**Diagram reading guide:** Independent evaluation dimensions: Absorbing states; Zero treatment; Consent revocation; Budget cap; Cohort threshold; Deterministic replay. No measured values are implied.

**How to adapt the current repository:** Extend tests with mocked Meta reporting inputs and intervention assumptions; optional model only ranks evidence.

**Expected outputs, failure handling and validation:** Gate on deterministic numeric replay and privacy refusal; no measured performance.

Official references: [Meta Marketing API](https://developers.facebook.com/docs/marketing-api/) · [Insights API](https://developers.facebook.com/docs/marketing-api/insights/) · [Graph API](https://developers.facebook.com/docs/graph-api/overview/).

## Microsoft / Azure engineering — repository-specific visual gallery

**Dynamics 365 customer lifecycle and synthetic journey digital twin.** Reuse models.py, graph.py, twin.py, workflow.py and store.py. Customer Insights interactions and Microsoft Advertising reports can inform explicit synthetic parameters only, not inferred member-level targeting.

Independent proposed adaptations; no claim of live Microsoft integration, internal architecture, certification or measured results.

### 01. Lifecycle state transition model

![AudienceTwinAI: Lifecycle state transition model](docs/graphics/microsoft-azure/01-lifecycle-state-transition-model.svg)

**Concept and step-by-step workflow:** Simulate competing daily transitions for a fixed eligible cohort. Converted and churned states are terminal; preserve population and validate probabilities.

**Diagram reading guide:** Inactive → Engaged; Inactive → Churned; Engaged → Converted; Engaged → Churned; Converted → Terminal count audit; Churned → Terminal count audit. Arrows describe proposed processing/dependencies, with branching semantics explained above.

**How to adapt the current repository:** Reuse twin.py lifecycle engine; label hypothetical Customer Insights trigger/journey or advertising exposure as bounded intervention input, not observed state transition.

**Expected outputs, failure handling and validation:** Test absorbing states and exact conservation; no causal inference from interaction reports.

### 02. Customer Insights intervention alternatives

![AudienceTwinAI: Customer Insights intervention alternatives](docs/graphics/microsoft-azure/02-customer-insights-intervention-alternatives.svg)

**Concept and step-by-step workflow:** Compare baseline and hypothetical journey/ad exposure under shared seed, cohort and budget; compute contribution quantiles using explicit assumptions.

**Diagram reading guide:** Fixed synthetic cohort → No intervention; Fixed synthetic cohort → Journey message scenario; Fixed synthetic cohort → Advertising scenario; No intervention → Paired comparison; Journey message scenario → Paired comparison; Advertising scenario → Paired comparison. Arrows describe proposed processing/dependencies, with branching semantics explained above.

**How to adapt the current repository:** Reuse twin.py paired simulation; extend intervention vocabulary and parameter/source metadata in models.py.

**Expected outputs, failure handling and validation:** Identical treatments yield zero delta; no actual journey activation or message delivery.

### 03. Business-unit consent boundary

![AudienceTwinAI: Business-unit consent boundary](docs/graphics/microsoft-azure/03-business-unit-consent-boundary.svg)

**Concept and step-by-step workflow:** Resolve business-unit scope, intersect historical/current permission, suppress small counts and complements before simulation results are exposed.

**Diagram reading guide:** Segment reference → Business-unit scope; Business-unit scope → Event-time consent; Business-unit scope → Current consent; Event-time consent → Eligible cohort; Current consent → Eligible cohort. Arrows describe proposed processing/dependencies, with branching semantics explained above.

**How to adapt the current repository:** Reuse temporal graph eligibility and policy; add authoritative Dataverse/Customer Insights consent mapping where allowed.

**Expected outputs, failure handling and validation:** Wrong unit, revoked or missing consent denies; no membership inferred from segment metadata.

### 04. Aggregate parameter preparation

![AudienceTwinAI: Aggregate parameter preparation](docs/graphics/microsoft-azure/04-aggregate-parameter-preparation.svg)

**Concept and step-by-step workflow:** Read separate authorized aggregate sources, normalize event/report dates, goal definitions and currency, review any parameter calibration before generating synthetic inputs.

**Diagram reading guide:** Customer Insights aggregate → Metric definitions; Advertising goal report → Metric definitions; Metric definitions → Assumption review; Assumption review → Synthetic snapshot. Arrows describe proposed processing/dependencies, with branching semantics explained above.

**How to adapt the current repository:** Add read-only adapters beside adobe.py and store.py atomic import; preserve observed metrics separately from modeled probabilities.

**Expected outputs, failure handling and validation:** Reject mismatched grain and unsupported joins; no individual identity matching.

### 05. Replay and evidence verification

![AudienceTwinAI: Replay and evidence verification](docs/graphics/microsoft-azure/05-replay-and-evidence-verification.svg)

**Concept and step-by-step workflow:** Replay seeded transitions independently of evidence/consent audit, wait for both, compare metrics and source IDs, then render modeled outcomes.

**Diagram reading guide:** Pinned twin request → Numerical replay; Pinned twin request → Evidence and consent audit; Numerical replay → Evaluator; Evidence and consent audit → Evaluator; Evaluator → Cited report. Arrows describe proposed processing/dependencies, with branching semantics explained above.

**How to adapt the current repository:** Reuse native workflow.py barrier and retry; pin all source revisions and random inputs before dispatch.

**Expected outputs, failure handling and validation:** Test corrupt result and missing audit; fail closed after bounded retry.

### 06. Twin evaluation design

![AudienceTwinAI: Twin evaluation design](docs/graphics/microsoft-azure/06-twin-evaluation-design.svg)

**Concept and step-by-step workflow:** Use known synthetic fixtures to check lifecycle conservation, deterministic replay, consent eligibility, budget and uncertainty output.

**Diagram reading guide:** Synthetic cohorts → Zero treatment; Synthetic cohorts → Revoked consent; Synthetic cohorts → Budget constraint; Zero treatment → Invariant report; Revoked consent → Invariant report; Budget constraint → Invariant report. Arrows describe proposed processing/dependencies, with branching semantics explained above.

**How to adapt the current repository:** Extend existing tests with mock Customer Insights segment/interaction metadata and Advertising report values.

**Expected outputs, failure handling and validation:** No calibrated forecast or empirical uplift; report model assumptions and limits.

References: [Microsoft Advertising report types](https://learn.microsoft.com/en-us/advertising/guides/report-types) · [Customer Insights](https://learn.microsoft.com/en-us/dynamics365/customer-insights/) · [Universal Event Tracking](https://learn.microsoft.com/en-us/advertising/guides/universal-event-tracking).

## Amazon / AWS engineering — repository-specific visual gallery

Synthetic retail lifecycle using models.py, graph.py, twin.py, workflow.py and store.py; no exported shopper histories.

Independent proposed adaptations; no live access, internal Amazon architecture, production certification or measured outcomes. Confirm permissions, API version, data terms and marketplace before implementation.

### 01. Retail lifecycle transition

![AudienceTwinAI: Retail lifecycle transition](docs/graphics/amazon-aws/01-retail-lifecycle-transition.svg)

**Concept and step-by-step workflow:** Simulate competing daily transitions under fixed population; converted/churned states absorb.

**Diagram reading guide:** Inactive → Exploring; Inactive → Churned; Exploring → Converted; Exploring → Churned; Converted → Population audit; Churned → Population audit. Arrows denote proposed dependencies, not causal proof.

**How to adapt the current repository:** Reuse twin.py state machine; add hypothetical retail exploration treatment parameters.

**Expected outputs, failure handling and validation:** Verify state conservation and valid probabilities.

### 02. Ad treatment alternatives

![AudienceTwinAI: Ad treatment alternatives](docs/graphics/amazon-aws/02-ad-treatment-alternatives.svg)

**Concept and step-by-step workflow:** Compare scenarios using identical seed and budget; report modeled contribution distributions.

**Diagram reading guide:** Fixed cohort → No treatment; Fixed cohort → Sponsored exposure; Fixed cohort → Display exposure; No treatment → Paired comparison; Sponsored exposure → Paired comparison; Display exposure → Paired comparison. Arrows denote proposed dependencies, not causal proof.

**How to adapt the current repository:** Reuse paired simulation and models.py intervention contract; label all parameter assumptions.

**Expected outputs, failure handling and validation:** Same treatment yields zero delta; no real exposure.

### 03. Aggregate calibration boundary

![AudienceTwinAI: Aggregate calibration boundary](docs/graphics/amazon-aws/03-aggregate-calibration-boundary.svg)

**Concept and step-by-step workflow:** Normalize allowed aggregates and document suppression; review assumptions rather than infer causal transition probabilities.

**Diagram reading guide:** AMC aggregate → Metric alignment; Retailer aggregate → Metric alignment; Metric alignment → Assumption review; Assumption review → Synthetic input. Arrows denote proposed dependencies, not causal proof.

**How to adapt the current repository:** Add read-only source adapter before store.py snapshot import; retain observed versus modeled types.

**Expected outputs, failure handling and validation:** Reject grain mismatch and suppressed data.

### 04. Cohort consent checks

![AudienceTwinAI: Cohort consent checks](docs/graphics/amazon-aws/04-cohort-consent-checks.svg)

**Concept and step-by-step workflow:** Intersect local temporal consent; for aggregate sources require explicit eligibility contract.

**Diagram reading guide:** Local authorized cohort → Historical permission; Local authorized cohort → Current permission; Historical permission → Eligible set; Current permission → Eligible set; Eligible set → Suppressed result. Arrows denote proposed dependencies, not causal proof.

**How to adapt the current repository:** Reuse graph.py temporal policy and minimum cohort checks.

**Expected outputs, failure handling and validation:** Test revocation and undersized output.

### 05. Twin replay barrier

![AudienceTwinAI: Twin replay barrier](docs/graphics/amazon-aws/05-twin-replay-barrier.svg)

**Concept and step-by-step workflow:** Run numeric replay and evidence audit independently, join and validate metrics before narrative.

**Diagram reading guide:** Pinned scenario → Numerical replay; Pinned scenario → Evidence audit; Numerical replay → Evaluator; Evidence audit → Evaluator; Evaluator → Cited report. Arrows denote proposed dependencies, not causal proof.

**How to adapt the current repository:** Reuse workflow.py barrier; pin source and parameter revisions.

**Expected outputs, failure handling and validation:** Tampering or missing audit yields abstention.

### 06. Retail twin sensitivity

![AudienceTwinAI: Retail twin sensitivity](docs/graphics/amazon-aws/06-retail-twin-sensitivity.svg)

**Concept and step-by-step workflow:** Perturb declared retail assumptions and compare conditional modeled contribution ranges.

**Diagram reading guide:** Baseline → Lower response; Baseline → Stock constraint; Baseline → Higher returns; Lower response → Uncertainty report; Stock constraint → Uncertainty report; Higher returns → Uncertainty report. Arrows denote proposed dependencies, not causal proof.

**How to adapt the current repository:** Extend existing stress tests with hypothetical inventory and return economics.

**Expected outputs, failure handling and validation:** No observed sales uplift or calibrated forecast.

References: [Amazon Ads API](https://advertising.amazon.com/about-api) · [Amazon Marketing Cloud](https://advertising.amazon.com/solutions/products/amazon-marketing-cloud).

## Netflix engineering — repository-specific visual gallery

**Synthetic streaming discovery and subscription lifecycle twin.** Reuse models.py, graph.py, twin.py, workflow.py and store.py; all lifecycle states and interventions remain synthetic.

Independent proposed adaptations inspired by public engineering writing; no private Netflix access, deployed integration, certification or measured results. Examples use fictional or appropriately licensed data.

### 01. Discovery lifecycle state machine

![AudienceTwinAI: Discovery lifecycle state machine](docs/graphics/netflix/01-discovery-lifecycle-state-machine.svg)

**Concept and step-by-step architecture:** Define competing transition probabilities for fixed fictional cohort; engaged/exited terminal states apply within one explicitly bounded experiment window, not lifetime membership behavior.

**Diagram reading guide:** Inactive → Browsing; Inactive → Exited; Browsing → Engaged; Browsing → Exited; Engaged → Population audit; Exited → Population audit. Arrows represent proposed processing dependencies; conditions and joins follow the workflow above.

**How to adapt the current repository:** Reuse twin.py lifecycle state machine with mapped domain states and explicit time window; add title-discovery treatment schema.

**Expected outputs, failure handling and validation:** Test probability bounds and conservation; no actual churn or retention data.

### 02. Notification pacing counterfactual

![AudienceTwinAI: Notification pacing counterfactual](docs/graphics/netflix/02-notification-pacing-counterfactual.svg)

**Concept and step-by-step architecture:** Compare synthetic notification frequencies using shared seed and eligible cohort. Apply explicit fatigue and engagement assumptions with uncertainty.

**Diagram reading guide:** Fixed eligible cohort → No notification; Fixed eligible cohort → Sparse treatment; Fixed eligible cohort → Higher-frequency treatment; No notification → Paired outcomes; Sparse treatment → Paired outcomes; Higher-frequency treatment → Paired outcomes. Arrows represent proposed processing dependencies; conditions and joins follow the workflow above.

**How to adapt the current repository:** Reuse paired intervention simulation; add frequency and fatigue parameters, modeled cost/benefit only when justified; no messaging integration.

**Expected outputs, failure handling and validation:** Identical treatments yield zero delta; no observed causal effect or actual send.

### 03. Eligibility and purpose gate

![AudienceTwinAI: Eligibility and purpose gate](docs/graphics/netflix/03-eligibility-and-purpose-gate.svg)

**Concept and step-by-step architecture:** Apply local synthetic permission and user-selected notification preferences at both event and current time, enforce cohort threshold before returning results.

**Diagram reading guide:** Approved fictional population → Historical eligibility; Approved fictional population → Current preference; Historical eligibility → Eligible cohort; Current preference → Eligible cohort; Eligible cohort → Suppressed output. Arrows represent proposed processing dependencies; conditions and joins follow the workflow above.

**How to adapt the current repository:** Reuse graph.py temporal consent and policy; add explicit notification-purpose metadata and revocation fixtures.

**Expected outputs, failure handling and validation:** Missing grant or too-small population denied; no sensitive trait inference.

### 04. Scenario parameter provenance

![AudienceTwinAI: Scenario parameter provenance](docs/graphics/netflix/04-scenario-parameter-provenance.svg)

**Concept and step-by-step architecture:** Separate observed fixture data from assumed transition effects, normalize time and outcome definitions and review calibration before simulation.

**Diagram reading guide:** Aggregate fictional observations → Compatibility review; Explicit response assumptions → Compatibility review; Compatibility review → Versioned parameters; Versioned parameters → Twin input. Arrows represent proposed processing dependencies; conditions and joins follow the workflow above.

**How to adapt the current repository:** Extend models.py and store.py with parameter version and provenance; keep illustrative probabilities clearly marked.

**Expected outputs, failure handling and validation:** Reject incompatible windows and unsupported estimates; no Netflix private metrics.

### 05. Twin numerical replay

![AudienceTwinAI: Twin numerical replay](docs/graphics/netflix/05-twin-numerical-replay.svg)

**Concept and step-by-step architecture:** Run numerical replay independently from eligibility audit; wait for both, compare modeled quantities and evidence before returning outcome.

**Diagram reading guide:** Pinned treatment → Replay seeded states; Pinned treatment → Audit consent and evidence; Replay seeded states → Join evaluator; Audit consent and evidence → Join evaluator; Join evaluator → Qualified report. Arrows represent proposed processing dependencies; conditions and joins follow the workflow above.

**How to adapt the current repository:** Reuse native workflow.py fan-in and bounded retry; pin all parameters and source revisions.

**Expected outputs, failure handling and validation:** Tampered metrics, missing audit or stale revision yields abstention.

### 06. Subscriber experience sensitivity

![AudienceTwinAI: Subscriber experience sensitivity](docs/graphics/netflix/06-subscriber-experience-sensitivity.svg)

**Concept and step-by-step architecture:** Perturb explicit discovery/notification assumptions, compare modeled outcome and eligibility constraints; quantify conditional ranges rather than actual retention.

**Diagram reading guide:** Synthetic baseline → Lower engagement; Synthetic baseline → Higher fatigue; Synthetic baseline → Different opportunity count; Lower engagement → Conditional outcome range; Higher fatigue → Conditional outcome range; Different opportunity count → Conditional outcome range. Arrows represent proposed processing dependencies; conditions and joins follow the workflow above.

**How to adapt the current repository:** Extend twin.py sensitivity tests with synthetic pacing opportunities and reviewable response parameters.

**Expected outputs, failure handling and validation:** No calibrated Netflix retention forecast; test population and treatment constraints.

Public inspiration: [Netflix Technology Blog](https://netflixtechblog.com/thinking-fast-slow-for-a-personalized-notification-system-4d89b26525cd). The diagrams are independent application proposals, not a reproduction of Netflix's architecture.
