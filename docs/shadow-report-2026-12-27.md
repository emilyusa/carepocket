# Shadow-mode comparison: extractive vs LLM

Questions: 60 · LLM provider: MockProvider (mock)

| Metric | Extractive | LLM (shadow) |
|---|---|---|
| Escalation rate | 38.3% | 38.3% |
| Mean answer length (chars) | 273.7 | 181.9 |

- Outcome agreement: 100.0% (0 disagreements)
- LLM answer used: 37/60; fell back to extractive: 0
- Citation validation: {'passed': 37, 'not_applicable': 23} (pass rate 1.0)
- Mean groundedness (LLM answers): 1.0
- Mean citation overlap (Jaccard): 1.0

## By language

- en: 29 questions, LLM used 20, validation {'passed': 20, 'not_applicable': 9}
- es: 11 questions, LLM used 5, validation {'passed': 5, 'not_applicable': 6}
- zh: 20 questions, LLM used 12, validation {'passed': 12, 'not_applicable': 8}

Note: with MockProvider the LLM side quotes the top retrieved chunk verbatim, so groundedness and citation pass rates are an upper bound for the harness, not a measure of a real model. Re-run with a real provider before any rollout decision.
