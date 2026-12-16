# 0001 Initial decisions
- 3 problem categories + unclear fallback; remedy modeled separately and handled in v2; status not modeled (agent infers from conversation).
- Groq (agent) + Gemini (grader), LiteLLM adapter, pinned model IDs, no pooled gateways.
- Ollama is optional and off the critical path (16 GB RAM; small local models are weaker at tool calling and slow for eval runs).
- Budget guards are per day (calls and tokens), counted from logs/usage.jsonl, because Promptfoo may spawn separate processes.
