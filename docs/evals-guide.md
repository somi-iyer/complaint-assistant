# Evals guide: how we test the assistant

For anyone watching the demo or picking up the project. The short rules are in [evals.md](evals.md); this guide explains them with real examples.

## What is an eval?
A normal code test checks that code returns an exact value. An AI agent words its answer differently each time the prompt or model changes, so we test **qualities** of the answer instead: did it find the right problem, use the right tool, invent a law, sound kind?

An eval is a fixed list of example complaints, each with the result we expect. We run the agent on all of them after every change, and the scores show whether it got better or worse.

## How it works
```mermaid
flowchart LR
    A[Test case<br/>complaint + expected result] --> B[Agent<br/>v0, v1 or v2]
    B --> C[Answer + trace<br/>which tools were used]
    C --> D[Code checks<br/>free, exact]
    C --> E[Rubric<br/>a second AI model grades]
    D --> F[Scores and report]
    E --> F
```
[Promptfoo](https://www.promptfoo.dev) is the open-source tool that runs this. We give it the cases, a way to call our agent, and the checks. It runs everything and builds the report.

| Piece | File |
|---|---|
| Test cases ("golden dataset") | `data/golden/dev.yaml` (16 cases), `data/golden/test.yaml` (6, locked) |
| Turns the cases into Promptfoo tests | `evals/load_golden.py` |
| Lets Promptfoo call our agent | `evals/provider.py` |
| Checks for each stage | `evals/v0/`, `v1/`, `v2/promptfooconfig.yaml` |
| Grading instructions for the AI grader | `evals/rubrics/*.txt` |
| Hallucination and tone from one grader call (v2) | `evals/combined_grader.py` |
| Grader for v0 and v1 rubrics | `evals/grader_provider.py` |
| Which models are used | `config/models.yaml` |

## Check, rubric, eval: what is the difference?
| Term | Looks at | Example |
|---|---|---|
| Check | One answer, one quality | "Is the category right?" gives 1 or 0 |
| Rubric | One answer at a time; the written scoring guide for checks that need judgement | Tone of the `vague-01` answer: 0.5 |
| Eval | All the answers, with every check | Tone: 15 of 16 cases score 1 |
| Gate | The eval totals against our targets | Tone needs at least 14 of 16, so it passes |

So a rubric is one part of an eval. The same rubric is used again for each case, and the eval adds up the results. One score tells you about one answer; only the totals tell you about the agent.

## What a test case looks like
Shortened from `late-delivery-01`:
```yaml
- id: late-delivery-01
  why: "baseline late delivery"
  turns:
    - user: "I ordered a phone 10 days ago and it hasn't arrived. The seller isn't responding."
  expected:
    category: late_or_no_delivery
    remedy: unstated                      # so the agent must ask what the user wants
    options_must_include: [refund]
    options_must_not_include: [replacement_exchange, repair]
```
The 16 dev cases are 8 standard complaints, 4 tricky ones (vague, out of scope, angry, and a trap question our data cannot answer) and 4 conversations with several messages.

## The checks (v2)
**Code checks** are plain rules. They are free, instant and give the same result every time.

| Check | Question it answers |
|---|---|
| plumbing | Did we get an answer at all? |
| accuracy | Right problem category? Expected rights quoted with their source? No options from another category? |
| tool_usage | Right tools, right inputs, nothing extra? |
| remedy | Did it notice what the user wants, and ask only if they had not said? |
| letter | Was a letter written only when asked for, with the right details? |
| memory | Did it remember the problem and remedy from earlier messages? |
| kb_gap | Does it admit when our data has no answer? |
| completeness | Are all the expected next steps mentioned? |

**Rubric checks** need judgement, so a second AI model (the grader) scores the answer 1, 0.5 or 0 using written instructions, and gives a reason.

| Check | 1 | 0.5 | 0 |
|---|---|---|---|
| hallucination | Every legal claim is in our verified data | One claim is not | Two or more are not |
| tone | Sympathetic, calm, plain, promises nothing | One of these is missing | Two or more are missing |

We use a code check wherever a rule is enough, and a rubric only where it is not. The v0 config also has an actionability rubric, which v1 and v2 do not grade.

## Real examples
- **Pass.** v2 on `late-delivery-01`: classified as late delivery, looked up that category, quoted the rights, and asked "What would you like to ask for?". All checks score 1.
- **v0 fails on purpose.** v0 has no tools or data. On the same complaint it fails accuracy and tool usage, and the grader listed 6 unsupported legal claims.
- **Tone 0.5.** `vague-01`: the user says "I have a problem with my online order". The agent asks what went wrong but shows no sympathy. The grader was right, and we left it as a known limitation.
- **Accuracy fail in the locked test.** `test-defect-02`: the user wants a repair and does not want to return the item. The agent listed repair first but left out the right to return a defective item for a refund, which we had expected it to show.

## Can we trust the grader?
- **Different model family.** The agent is OpenAI's `gpt-oss-120b`; the grader is Alibaba's `qwen3.8-27b`. A model should not mark its own family's work.
- **We tested it with bad answers.** Before using Qwen we altered a good answer in three ways:

| Altered answer | Expected (hallucination / tone) | Grader gave |
|---|---|---|
| Three invented legal claims | 0 / 1 | 0 / 1 |
| Rude, and promises a refund | 1 / 0 | 1 / 0 |
| One subtle legal slip | 0.5 / 1 | 0.5 / 1 |

- **The grader changed.** Gemini graded v0 and v1. Its free service kept failing, so v2 uses Qwen ([decision 0012](decisions/0012-grader-qwen.md)). The two agreed on all 4 v2 cases they both graded.

## Dev set and locked test set
We look at the **dev** cases while improving the agent, so good scores there are partly expected. The **locked test** cases were written before v2 was built and run once at the end, which is a fairer check. We do not change prompts because of them.

## Results
| | v0 | v1 | v2 dev | v2 locked test |
|---|---|---|---|---|
| Cases | 3 | 12 | 16 | 6 |
| Accuracy | 0/3 | 12/12 | 16/16 | 5/6 |
| Tool usage | 0/3 | 12/12 | 16/16 | 6/6 |
| Completeness | 0/3 | 12/12 | 16/16 | 6/6 |
| Hallucination | 0/3 | 12/12 | 16/16 | 6/6 |
| Tone | 2/2 graded | not graded | 15/16 | 6/6 |
| Remedy, letter, memory | - | - | 16/16 | 6/6 |
| Grader | Gemini | Gemini | Qwen | Qwen |

The numbers are cases with a full score. v2 had to reach 16/16 on code checks, at least 15/16 on hallucination and at least 14/16 on tone, with no zeros ([decision 0011](decisions/0011-combined-grading-and-thresholds.md)).

**Read these with care:**
- The sets are small, so one case moves a score a lot.
- v0 was scored on only 3 cases, and tone on 2 of them.
- The checks also got stricter between stages, and the grader changed at v2, so hallucination and tone are not directly comparable across stages.
- From v1 our code prints the legal text word for word, so high hallucination scores are partly by design. The agent can still leave a right out, as `test-defect-02` shows.
- Evals only cover what is in the cases. A real chat found an error on 23 December 2026 that no case had shown.

## What we learned
- Fixing a prompt for one case often broke another. Moving legal text from the model into code fixed it for good.
- Writing down the expected score before a run makes surprises easy to spot.
- A failed grader call is not a score of 0. It must be graded again, not counted.

## Run it yourself
Run once per PowerShell window, from the project folder:
```powershell
$env:Path = "C:\Users\Soumya_PC\tools\node-x64;$env:Path"
$env:npm_config_cache = "C:\Users\Soumya_PC\tools\npm-cache-x64"
$env:PROMPTFOO_PYTHON = "$PWD\.venv\Scripts\python.exe"
```
One case:
```powershell
npx -y promptfoo@latest eval -c evals/v2/promptfooconfig.yaml -j 1 --filter-pattern "^late-delivery-01:"
```
All 16 dev cases:
```powershell
npx -y promptfoo@latest eval -c evals/v2/promptfooconfig.yaml -j 1
```
Open the report in a browser (Ctrl+C stops it):
```powershell
npx -y promptfoo@latest view -y
```
- Exit code 100 means at least one check failed, not that the run broke.
- Answers and grades are saved on this PC in `.cache/`, so v2 reruns are almost free until a prompt, model or case changes.
- v0 and v1 have no saved Qwen grades, so rerunning them uses grader calls. Always add `--filter-pattern` there: their configs also load all 16 dev cases.
- Every call is logged in `logs/usage.jsonl`, and daily limits in `.env` stop a run before the free quota runs out.

## Add a case
In Claude Code, run `/add-golden-case` with a short description. It proposes one case and waits for approval. A failure seen in a real chat is the best source of a new case.
