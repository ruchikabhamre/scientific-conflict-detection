"""Run prompting strategies on the paper pairs and save the model's JSON answers.

Usage examples:
    python run.py --provider anthropic
    python run.py --provider openai --model gpt-4.1-mini
    python run.py --provider gemini --strategies zero_shot few_shot
    python run.py --provider ollama        # free local model (qwen2.5:7b), no API key
    python run.py --provider mock          # offline test of the pipeline, no API call

Outputs are written to outputs/<provider>/<pair>__<strategy>.json
"""
import argparse
import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PROMPTS = ROOT / "prompts"
INPUTS = ROOT / "inputs"
OUTPUTS = ROOT / "outputs"

PAIRS = ["pair1", "pair2", "pair3"]
STRATEGIES = ["zero_shot", "few_shot", "structured_comparison"]
CONFLICT_TYPES = [
    "contradictory_results",
    "methodological_disagreement",
    "replication_failure",
    "definition_scope_mismatch",
    "effect_size_disagreement",
    "outdated_information",
]
DEFAULT_MODELS = {
    "anthropic": "claude-opus-5-5",
    "openai": "gpt-4.1-mini",
    "gemini": "gemini-2.5-flash",
    "ollama": "qwen2.5:7b",
    "mock": "mock",
}


def load_dotenv(path=ROOT / ".env"):
    """Load KEY=value lines from a local .env file (git-ignored) into the environment."""
    if not path.exists():
        return
    for line in path.read_text().splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            key, value = line.split("=", 1)
            value = value.strip().strip('"').strip("'")
            if value:
                os.environ.setdefault(key.strip(), value)


# ---------------------------------------------------------------- prompts

def build_prompt(strategy, pair):
    template = (PROMPTS / f"{strategy}.txt").read_text()
    categories = (PROMPTS / "categories.txt").read_text().strip()
    paper_a = (INPUTS / f"{pair}_a.txt").read_text().strip()
    paper_b = (INPUTS / f"{pair}_b.txt").read_text().strip()
    return (template.replace("{{CATEGORIES}}", categories)
                    .replace("{{PAPER_A}}", paper_a)
                    .replace("{{PAPER_B}}", paper_b))


# ---------------------------------------------------------------- providers

def call_anthropic(prompt, model):
    import anthropic
    client = anthropic.Anthropic()  # reads ANTHROPIC_API_KEY (or an `ant auth login` profile)
    response = client.beta.messages.create(
        model=model,
        max_tokens=16000,
        thinking={"type": "adaptive"},
        messages=[{"role": "user", "content": prompt}],
        # Server-side fallback: if the request is declined by a safety classifier,
        # the API retries it on a suitable fallback model.
        betas=["server-side-fallback-2026-07-01"],
        extra_body={"fallbacks": "default"},
    )
    if response.stop_reason == "refusal":
        raise RuntimeError(f"Model refused the request: {response.stop_details}")
    return "".join(b.text for b in response.content if b.type == "text")


def call_openai(prompt, model):
    from openai import OpenAI
    client = OpenAI()  # reads OPENAI_API_KEY
    response = client.chat.completions.create(
        model=model,
        temperature=0,
        messages=[{"role": "user", "content": prompt}],
    )
    return response.choices[0].message.content


def call_gemini(prompt, model):
    from google import genai
    from google.genai import types
    client = genai.Client()  # reads GEMINI_API_KEY (or GOOGLE_API_KEY)
    response = client.models.generate_content(
        model=model,
        contents=prompt,
        config=types.GenerateContentConfig(temperature=0),
    )
    return response.text


def call_ollama(prompt, model):
    """Free local model served by Ollama (https://ollama.com); no API key needed."""
    import urllib.request
    host = os.environ.get("OLLAMA_HOST", "http://localhost:11434")
    if not host.startswith("http"):
        host = "http://" + host
    body = json.dumps({
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "stream": False,
        "options": {"temperature": 0, "seed": 42, "num_ctx": 8192},
    }).encode()
    req = urllib.request.Request(f"{host}/api/chat", data=body, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=900) as resp:
        return json.loads(resp.read())["message"]["content"]


def call_mock(prompt, model):
    """Offline stand-in used only to test the pipeline. NOT a real result."""
    analysis = "Step 1-3: (mock analysis)\n" if "Step 1." in prompt else ""
    answer = {
        "conflicting_claim": "MOCK OUTPUT - not a model answer",
        "conflict_type": "contradictory_results",
        "explanation": "This is placeholder text produced by the mock provider to test the pipeline.",
    }
    return analysis + "```json\n" + json.dumps(answer, indent=2) + "\n```"


PROVIDERS = {
    "anthropic": call_anthropic,
    "openai": call_openai,
    "gemini": call_gemini,
    "ollama": call_ollama,
    "mock": call_mock,
}


# ---------------------------------------------------------------- parsing

def extract_json(text):
    """Return the last JSON object in the model's reply (handles ```json fences and extra text)."""
    fenced = re.findall(r"```(?:json)?\s*(\{.*?\})\s*```", text, flags=re.DOTALL)
    candidates = fenced[::-1]
    if not candidates:
        # fall back: scan for balanced {...} blocks, take the last one that parses
        depth, start, blocks = 0, None, []
        for i, ch in enumerate(text):
            if ch == "{":
                if depth == 0:
                    start = i
                depth += 1
            elif ch == "}" and depth:
                depth -= 1
                if depth == 0:
                    blocks.append(text[start:i + 1])
        candidates = blocks[::-1]
    for c in candidates:
        try:
            return json.loads(c)
        except json.JSONDecodeError:
            continue
    raise ValueError("No valid JSON object found in the model's reply")


def validate(pred):
    problems = []
    for key in ("conflicting_claim", "conflict_type", "explanation"):
        if key not in pred:
            problems.append(f"missing key '{key}'")
    ctype = str(pred.get("conflict_type", "")).strip().lower().replace(" ", "_").replace("/", "_")
    ctype = ctype.replace("definition___scope_mismatch", "definition_scope_mismatch")
    if ctype and ctype not in CONFLICT_TYPES:
        problems.append(f"unknown conflict_type '{pred.get('conflict_type')}'")
    else:
        pred["conflict_type"] = ctype
    return problems


# ---------------------------------------------------------------- main

def main():
    load_dotenv()
    ap =argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--provider", choices=PROVIDERS, default=os.environ.get("LLM_PROVIDER", "ollama"))
    ap.add_argument("--model", default=None, help="model id (default depends on provider)")
    ap.add_argument("--pairs", nargs="+", default=PAIRS, choices=PAIRS)
    ap.add_argument("--strategies", nargs="+", default=STRATEGIES, choices=STRATEGIES)
    args = ap.parse_args()

    model = args.model or DEFAULT_MODELS[args.provider]
    out_dir = OUTPUTS / args.provider
    out_dir.mkdir(parents=True, exist_ok=True)
    call = PROVIDERS[args.provider]
    failures = 0

    for pair in args.pairs:
        for strategy in args.strategies:
            prompt = build_prompt(strategy, pair)
            print(f"[{args.provider}:{model}] {pair} / {strategy} ... ", end="", flush=True)
            record = {
                "pair_id": pair,
                "strategy": strategy,
                "provider": args.provider,
                "model": model,
                "timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "prompt": prompt,
            }
            try:
                raw = call(prompt, model)
                record["raw_response"] = raw
                pred = extract_json(raw)
                record["validation_problems"] = validate(pred)
                record["prediction"] = pred
                print(pred.get("conflict_type"), "(problems: %s)" % record["validation_problems"] if record["validation_problems"] else "")
            except Exception as e:  # keep going so one failure does not stop the whole run
                failures += 1
                record["error"] = f"{type(e).__name__}: {e}"
                print("ERROR:", record["error"])
            (out_dir / f"{pair}__{strategy}.json").write_text(json.dumps(record, indent=2, ensure_ascii=False))

    print(f"\nSaved outputs to {out_dir.relative_to(ROOT)}/ ({failures} failed)")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
