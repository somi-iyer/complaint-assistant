# 0009 v1 legal facts are inserted by code; forced-tool fallback
After classify and lookup, the model returns only JSON parts: a friendly opening, the ids of the useful rights entries, practical tips, and topics the facts do not cover. Code builds the answer and prints rights, remedies, deadlines, contacts and sources word for word from the verified KB.

Why: at step 1.4 every prompt edit fixed one hallucination slip and caused another, because the model reworded legal facts each time. A self-check call (tried 2026-12-20, then removed) fixed some slips but missed others, for example "you have a right to a replacement".

Details:
- All options for the category and the core complaint path (grievance officer, National Consumer Helpline, Consumer Commission) are always shown. Other entries are shown only if the model picks them.
- Model-written text that makes a legal claim (word list) or states a number the consumer did not give is dropped and recorded in `trace.dropped_text`.
- If the JSON cannot be read, the answer still contains every verified right for the category.
- If the model records a second category, code looks up its rights too (no extra model call). Every category keeps at least one right, the main category comes first, and identical options appear once.

Checks added with it (no tokens): accuracy also needs the text and source of each right in `rights_must_cite`; tool_usage also checks arguments (one classify with the right categories, one lookup per category, nothing else).

Forced-tool fallback: Groq can reject a forced tool call ("model did not call a tool", seen twice on vague-01 on 2026-12-20). On that exact error the agent asks again without forcing; other errors are still raised. `trace.forced_call_fallback` records it, and the evals still fail the case if classification is skipped.

Trade-off: answers are longer and more formal. Completeness, options and most of hallucination now pass largely by design, so those scores say less about the model; category choice, the gap check and the model-written text are still really tested.
Owner approved 2026-12-20. The v2 scope note becomes 0010.
