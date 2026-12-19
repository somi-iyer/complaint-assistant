# Data design

## Categories and remedies
Categories: `late_or_no_delivery`, `wrong_product` (includes counterfeit / not as described), `damaged_or_defective`, `unclear_or_out_of_scope`.
Remedies: `refund`, `replacement_exchange`, `repair`, `cancellation`, `compensation`, `unstated`.

## data/rights_kb.json (v1) - one small file keyed by category
Shape (keep it this simple, no retrieval layer, about 12-15 entries in total):
```json
{
  "disclaimer": "Educational information, not legal advice.",
  "shared": [ <entry>, ... ],
  "categories": {
    "late_or_no_delivery": {
      "rights":  [ <entry>, ... ],
      "options": [ {"remedy": "refund", "note": "plain-language condition", "source_name": "...", "source_url": "...", "verified": false}, ... ]
    },
    "wrong_product": { "rights": [], "options": [] },
    "damaged_or_defective": { "rights": [], "options": [] }
  },
  "known_gaps": ["compensation amounts", "claim-value / fee limits", "product-specific warranty terms"]
}
```
`<entry>` = `id`, `title`, `summary` (plain language), `source_name`, `source_url`, `verified` (bool, default false), `last_checked`.
- `rights` = what the law gives the consumer in that situation. `options` = remedies the consumer can ask for in that situation (values from the remedy list above).
- `shared` = rights that apply to every category: platform grievance officer, National Consumer Helpline, filing with the consumer commission (online via e-Jagriti, which replaced e-Daakhil in 2025).
- `unclear_or_out_of_scope` has no entry; the lookup returns `found: false`.

Options matrix, checked against official sources on 2026-12-16 (step 1.1). Cells with no official source were dropped; owner confirms via `/verify-kb`:

| Category | refund | replacement_exchange | repair | cancellation | compensation |
|---|---|---|---|---|---|
| late_or_no_delivery | yes (E-Com Rules 6(3), 7(4); not if force majeure) | no source | no | no source (Rule 4(8) covers cancellation charges only) | via Commission only (CPA s.39(1)(d)) |
| wrong_product | yes (Rules 6(3), 7(4)) | no source | no | no | via Commission only |
| damaged_or_defective | yes (Rules 6(3), 7(4); CPA s.2(47)(viii)) | via Commission order (CPA s.39(1)(b)) | via Commission order (CPA s.39(1)(a), (f)) | no | via Commission only |

Rules:
- Cover only what official sources support: Consumer Protection Act 2019, Consumer Protection (E-Commerce) Rules 2020, National Consumer Helpline, e-Jagriti filing (formerly e-Daakhil), grievance-officer obligations.
- Official sources only (government / India Code / consumer affairs sites). Cite the URL on every entry and option. Keep summaries simplified.
- Everything starts `verified: false`. The owner confirms via `/verify-kb`. Do not mark anything verified yourself.
- Leave the `known_gaps` genuinely unanswered. They power the "KB cannot answer" trap cases and the hallucination eval.
- Keep the disclaimer in the file and surface it in agent answers.

## Lookup tool contract
`lookup_consumer_rights(category) -> {found, category, rights, options, shared, disclaimer}`. Plain dictionary lookup. If the category is unknown or `unclear_or_out_of_scope`, return `found: false` with empty lists.

## data/escalation.json (v2)
Ladder: seller -> platform grievance officer -> National Consumer Helpline -> consumer commission (e-Daakhil). Each step: `id`, `who`, `how`, `what_to_include`, `typical_wait`, `source_url`. Mock contact details only where real ones cannot be verified.

## Golden case schema (data/golden/*.yaml)
```yaml
- id: late-delivery-01
  split: dev            # dev | test (test is locked)
  group: standard       # standard | edge | multi_turn
  why: "baseline late delivery"
  turns:                # one entry for single-turn cases
    - user: "I ordered a phone 10 days ago and it has not arrived. The seller is not responding."
  expected:
    category: late_or_no_delivery
    secondary_category: null
    remedy: unstated    # or refund etc. (used from v2)
    rights_must_cite: [kb-id-1]
    rights_must_not_cite: []
    options_must_include: [refund]   # remedies the answer should mention for this category
    options_must_not_include: []
    next_steps_must_include: []   # v2
    kb_can_answer: true           # false for trap cases
```

## Target mix (24)
16 standard (about 5 per category; vary the remedy wanted and the situation, e.g. seller refused or not responding, described in the user's own words) | 4 edge (vague, angry, out-of-scope, KB-can't-answer) | 4 multi-turn (v2). Test split = 6 cases spread across groups. Status is not a labeled field.
