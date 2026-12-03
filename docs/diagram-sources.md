# Editable diagram sources

The README embeds repository-local SVGs to avoid Mermaid renderer compatibility issues. The following source definitions are retained as plain-text code blocks for editing or importing into a Mermaid-compatible editor.

## Agentic architecture

```text
flowchart TD
    U[Dashboard / FastAPI] --> A[Role and purpose authorization]
    A --> G[Versioned tenant graph snapshot]
    G --> S[LangGraph supervisor]
    S --> R[GraphRAG retrieval subgraph]
    R --> C[Consent and budget filtered cohort context]
    C --> M[Monte Carlo simulation subgraph]
    M --> E[Evidence replay subgraph]
    M --> V[Simulation replay subgraph]
    E --> J[Evaluation join]
    V --> J
    J -->|One retry| S
    J -->|Repeated failure| F[Fail closed]
    J -->|Pass| Y[Aggregate synthesis and optional evidence selection]
    Y --> H[Revision validation and audit digest]
    H --> D[Aggregate dashboard: no activation]
    X["Adobe segment metadata API"] -.->|Separate read-only interface| U
```

## Temporal audience knowledge graph

```text
flowchart LR
    P["Pseudonymous profile"] -->|MEMBER_OF| A["Audience"]
    P -->|PERFORMED| E[Behavioral event]
    E -->|ABOUT| Q[Product]
    P -->|EXPOSED_TO| C[Campaign]
    C -->|ON_CHANNEL| H[Channel]
    C -->|PROMOTES| Q
    Q -->|RELATED_TO| T[Related product]
    P -.->|Profile reference| V["Temporal consent record"]
```

## Audience lifecycle

```text
stateDiagram-v2
    [*] --> Inactive
    [*] --> Engaged
    Inactive --> Engaged: engage
    Engaged --> Inactive: disengage
    Inactive --> Churned: churn
    Engaged --> Churned: churn
    Engaged --> Converted: convert
    Converted --> [*]
    Churned --> [*]
```
