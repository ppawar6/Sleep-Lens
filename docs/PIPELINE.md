# Full pipeline and checkpoint boundary

```mermaid
flowchart TD
 A[Public abstracts and citations] --> B[LLM summaries]
 A --> C[LLM structured source extraction]
 B --> D[LLM structured summary extraction]
 C --> E[Evidence validation and concept alignment]
 D --> E
 E --> F[Source and summary graphs]
 F --> G[Descriptive coverage and graph statistics]
 E --> H[Independent review and labels]
 H --> I[Paper grouped train validation test split]
 I --> J[GCN and non graph baseline training]
 J --> K[Held out evaluation and reader feedback]
```


```mermaid
flowchart LR
 M[corpus_manifest.csv] --> N[source import and eligibility check]
 N --> O[blank independent worksheets]
 O --> P[agreement and disagreements]
 P --> Q[adjudicated decisions]
 N --> R[source text graph]
 N --> S[summary text graph]
 R --> T[alignment with evidence spans]
 S --> T
 Q --> U[paper-grouped evaluation]
 T --> V[reader feedback and figures]
 U --> V
```
