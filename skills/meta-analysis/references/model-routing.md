# Model-Tier Routing & Quota Management Guide

This skill is **model-agnostic** by design, with **Gemini** as the reference implementation. You can map the three capability tiers to whichever AI ecosystem you subscribe to.

## Tier Mapping Reference

| Tier | Role | Gemini Reference | Generic / Multi-Provider Mapping |
| :--- | :--- | :--- | :--- |
| **Tier 1** | Deep Reasoning & Critique | **Gemini 4 Carbon** | Frontier high-reasoning model (e.g., GPT-6.3 Astra, Claude Opus) |
| **Tier 2** | Orchestration & Reproducible Code | **Gemini 4 Neon** | Balanced flagship / agentic coding model |
| **Tier 3** | High-Throughput Batch Worker | **Gemini Helium** | Fast, low-cost, low-hallucination model |

## Quota & Context Hygiene Best Practices

1. **Never burn Tier 1 on batch work**: Formatting templates or batch screening with a frontier reasoning model wastes quota and increases over-thinking. Always delegate repetitive tasks to Tier 3.
2. **Isolate stages into fresh threads**: Rolling context windows penalize long multi-topic chats. Once a major stage is finalized, start a clean thread and pass only the finalized artifact.
3. **Prefer scripts over inline LLM math**: Never ask an LLM to mentally compute means, pooled SMDs, or $I^2$. Always have the agent write and execute Python/R scripts (`scripts/`).
