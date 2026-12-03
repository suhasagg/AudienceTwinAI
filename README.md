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

### 01. Lifecycle state machine

![AudienceTwinAI: Lifecycle state machine](docs/graphics/google-ads/01-system-architecture.svg)

**Concept and architecture.** Converted and churned are absorbing terminal states; daily transitions compete.

**How to read it.** Nodes represent domain entities; links are proposed dependencies or associations. Components: Inactive; Engaged; Converted; Churned.

### 02. Paired treatment simulation

![AudienceTwinAI: Paired treatment simulation](docs/graphics/google-ads/02-knowledge-graph.svg)

**Concept and architecture.** Keep the cohort and random draws fixed; vary only the intervention assumptions.

**How to read it.** Branches represent separate inputs or analyses that must be reconciled at the downstream stage. Components: Fixed cohort + seed; No-treatment baseline; Hypothetical ad exposure; Paired contribution delta.

### 03. Time-varying consent

![AudienceTwinAI: Time-varying consent](docs/graphics/google-ads/03-agent-workflow.svg)

**Concept and architecture.** Intersect past and present permissions; missing consent denies eligibility.

**How to read it.** Read the sequence from left to right; each stage preserves the relevant evidence or state. Components: Cohort enrollment; Event-time consent; Current consent; Eligible intersection; Suppress small groups.

### 04. Temporal graph projection

![AudienceTwinAI: Temporal graph projection](docs/graphics/google-ads/04-data-pipeline.svg)

**Concept and architecture.** The proposed adapter maps authorized aggregate exposure, not Google-supplied member lists.

**How to read it.** Nodes represent domain entities; links are proposed dependencies or associations. Components: Audience; Pseudonymous cohort; Product event; Campaign exposure; Consent version; Lifecycle state.

### 05. Simulation fan-in

![AudienceTwinAI: Simulation fan-in](docs/graphics/google-ads/05-governance.svg)

**Concept and architecture.** Both branches must complete; replay validates numeric output before optional evidence ranking.

**How to read it.** Branches represent separate inputs or analyses that must be reconciled at the downstream stage. Components: Pinned snapshot; Evidence audit; Simulation replay; Join + evaluator.

### 06. Budget and eligibility gate

![AudienceTwinAI: Budget and eligibility gate](docs/graphics/google-ads/06-evaluation.svg)

**Concept and architecture.** Fail closed on cohort, complement or budget violations.

**How to read it.** Read the sequence from left to right; each stage preserves the relevant evidence or state. Components: Candidate intervention; Purpose check; Cohort threshold; Budget cap; Accept or reject.

### 07. Uncertainty report

![AudienceTwinAI: Uncertainty report](docs/graphics/google-ads/07-use-case.svg)

**Concept and architecture.** All reported quantities are model outputs, not observed lift or calibrated predictions.

**How to read it.** Compare the distinct criteria or scenarios; cells are not numerical measurements. Components: Conversion quantiles; Contribution quantiles; Positive-draw fraction; Assumption sensitivity; Baseline trajectory; Treatment trajectory.

### 08. Google data boundary

![AudienceTwinAI: Google data boundary](docs/graphics/google-ads/08-cloud-deployment.svg)

**Concept and architecture.** Separate aggregate reports from the simulated cohort model; never infer person-level matching.

**How to read it.** The rows separate source inputs from proposed normalization and analysis outputs. Components: Ads metadata; GA4 aggregates; BigQuery cohort table; Explicit mapping; Synthetic twin; Read-only report.

### 09. Intervention comparison

![AudienceTwinAI: Intervention comparison](docs/graphics/google-ads/09-domain-controls.svg)

**Concept and architecture.** Compare hypothetical interventions under a shared budget and consent policy.

**How to read it.** Branches represent separate inputs or analyses that must be reconciled at the downstream stage. Components: Eligible cohort; Discount offer; Email treatment; Advertising treatment; Rank modeled contribution.

### 10. Twin validation

![AudienceTwinAI: Twin validation](docs/graphics/google-ads/10-domain-validation.svg)

**Concept and architecture.** Verify reproducibility, lifecycle conservation and suppression before use.

**How to read it.** Read the sequence from left to right; each stage preserves the relevant evidence or state. Components: Fixed seed; Zero treatment; Absorbing states; Consent revocation; Replay and audit.
