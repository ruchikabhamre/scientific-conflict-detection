# Assignment 1 – Detecting Scientific Conflicts with Prompting

Engineering with Generative AI, Winter Semester 2026/27 · Ruchika Bhamre (434183)

This project gives an LLM the abstracts of two papers (Paper A and Paper B), asks it to identify the scientific conflict between them, and compares the answer with a hand-written gold label. It tests three prompting strategies on three paper pairs.

## Paper pairs

| Pair | Paper A | Paper B | Gold conflict type |
|---|---|---|---|
| 1 | He et al. 2017, *Neural Collaborative Filtering* | Rendle et al. 2020, *Neural Collaborative Filtering vs. Matrix Factorization Revisited* | methodological_disagreement |
| 2 | Bem 2011, *Feeling the Future* | Ritchie, Wiseman & French 2012, *Failing the Future* | replication_failure |
| 3 | Kahneman & Deaton 2010, *High income improves evaluation of life but not emotional well-being* | Killingsworth 2021, *Experienced well-being rises with income, even above $75,000 per year* | contradictory_results |

The full bibliographic details, DOIs, evidence and explanations are in `gold_labels/pairN.json`.

## Repository layout

```
gold_labels/   pair1.json, pair2.json, pair3.json    my own reference answers
inputs/        pairN_a.txt, pairN_b.txt              abstracts given to the model (same text for every strategy)
prompts/       zero_shot.txt, few_shot.txt, structured_comparison.txt, categories.txt
run.py         runs the strategies and saves the model's JSON answers
evaluate.py    compares the answers with the gold labels and builds the results table
outputs/<provider>/pairN__<strategy>.json            model outputs (prompt, raw reply, parsed JSON)
results/       results table (.md / .csv) and manual scoring sheet
```

## Prompting strategies

1. **zero_shot** – direct instruction with the list of conflict categories; return JSON only.
2. **few_shot** – the same instruction plus two worked examples (invented papers, showing `effect_size_disagreement` and `definition_scope_mismatch`).
3. **structured_comparison** – the model first compares the two papers step by step (question, data, method, finding), then gives the JSON answer.

Each answer is a JSON object with `conflicting_claim`, `conflict_type` and `explanation`.

## How to run

Requires Python 3.9 or later.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### Option A – free local model, no API key (used for the report)

1. Install Ollama from https://ollama.com (or unpack `ollama-darwin.tgz` from its GitHub releases) and start it: `ollama serve`
2. Download the model: `ollama pull qwen2.5:7b` (about 4.7 GB)
3. Run: `python run.py --provider ollama` then `python evaluate.py --provider ollama`

Ollama is called with temperature 0 and seed 42, so the outputs are reproducible on the same machine.

### Option B – hosted API

Set the API key for the provider you use (only one is needed):

```bash
export ANTHROPIC_API_KEY=...     # Claude (default provider)
export OPENAI_API_KEY=...        # OpenAI
export GEMINI_API_KEY=...        # Google Gemini (has a free tier)
```

Instead of exporting it, you can put the line (e.g. `ANTHROPIC_API_KEY=...`) in a file named `.env` in the project folder. `run.py` reads it, and `.env` is git-ignored.

Run all three strategies on all three pairs:

```bash
python run.py --provider anthropic            # default model: claude-opus-5-5
python run.py --provider openai               # default model: gpt-4.1-mini
python run.py --provider gemini               # default model: gemini-2.5-flash
python run.py --provider gemini --model <model-id>   # any other model
```

Test the pipeline without an API key (writes placeholder answers to `outputs/mock/`, not real results):

```bash
python run.py --provider mock
```

Evaluate:

```bash
python evaluate.py --provider anthropic
```

The conflict type is checked automatically. The first run creates `results/<provider>_manual_scores.csv`; fill in `claim_correct` (yes / partial / no) and `explanation_score` (1–5) by hand, then run `evaluate.py` again to get the final table in `results/<provider>_results.md`.

## Reproducibility notes

- The paper texts in `inputs/` are fixed, so every strategy sees exactly the same input.
- OpenAI and Gemini are called with `temperature=0`. Current Claude models do not accept a temperature setting, so Claude outputs can vary slightly between runs. The outputs in `outputs/` are the ones used in the report.
- Each output file stores the exact prompt and the raw model reply.
