import json
import re
import sys
from pathlib import Path

import requests

# Config

OLLAMA_URL = "http://localhost:11434/api/generate"
MODEL = "llama3.2"         
TICKETS_FILE = Path("tickets.json")
PROMPT_FILE = Path("prompt.txt")
OUTPUT_FILE = Path("example_output.json")

REQUIRED_FIELDS = {"category", "priority", "summary", "recommended_action"}
VALID_PRIORITIES = {"low", "medium", "high", "critical"}


# LLM call

def call_ollama(prompt: str) -> str:
    """Send a prompt to Ollama and return the raw text response."""
    payload = {
        "model": MODEL,
        "prompt": prompt,
        "stream": False,
        "options": {
            "temperature": 0.1,  
        },
    }
    try:
        response = requests.post(OLLAMA_URL, json=payload, timeout=120)
        response.raise_for_status()
        return response.json()["response"].strip()
    except requests.exceptions.ConnectionError:
        print(
            "\nERROR: Could not connect to Ollama. "
            "Make sure Ollama is running (`ollama serve`) and the model is pulled "
            f"(`ollama pull {MODEL}`).\n"
        )
        sys.exit(1)
    except requests.exceptions.HTTPError as exc:
        print(f"\nERROR: Ollama returned HTTP {exc.response.status_code}: {exc.response.text}\n")
        sys.exit(1)


# JSON
def extract_json(raw: str) -> dict:
    cleaned = re.sub(r"```(?:json)?\s*", "", raw).strip().rstrip("`").strip()

    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        pass

    match = re.search(r"\{.*\}", cleaned, re.DOTALL)
    if match:
        try:
            return json.loads(match.group())
        except json.JSONDecodeError:
            pass

    raise ValueError(f"Could not extract valid JSON from model response:\n{raw}")


def validate(data: dict) -> list[str]:
    """Return a list of validation error messages (empty list = valid)."""
    errors = []
    missing = REQUIRED_FIELDS - data.keys()
    if missing:
        errors.append(f"Missing fields: {', '.join(sorted(missing))}")

    priority = data.get("priority", "")
    if priority not in VALID_PRIORITIES:
        errors.append(
            f"Invalid priority '{priority}'. Must be one of: {', '.join(sorted(VALID_PRIORITIES))}"
        )

    for field in ("category", "summary", "recommended_action"):
        if field in data and not isinstance(data[field], str):
            errors.append(f"Field '{field}' must be a string.")

    return errors




def main():
    tickets = json.loads(TICKETS_FILE.read_text())
    prompt_template = PROMPT_FILE.read_text()

    results = []

    for ticket in tickets:
        ticket_text = f"[{ticket['id']}] {ticket['title']}\n{ticket['body']}"
        prompt = prompt_template.replace("{ticket_text}", ticket_text)

        print(f"Processing {ticket['id']}: {ticket['title'][:60]}...")

        raw = call_ollama(prompt)

        try:
            parsed = extract_json(raw)
        except ValueError as exc:
            print(f"  ✗ PARSE ERROR for {ticket['id']}: {exc}\n")
            results.append({
                "ticket_id": ticket["id"],
                "error": "parse_error",
                "raw_response": raw,
            })
            continue

        errors = validate(parsed)
        if errors:
            print(f"  ✗ VALIDATION ERROR for {ticket['id']}:")
            for e in errors:
                print(f"      - {e}")
            results.append({
                "ticket_id": ticket["id"],
                "error": "validation_error",
                "validation_errors": errors,
                "parsed": parsed,
            })
            continue

        print(f"  ✓ category={parsed['category']!r}  priority={parsed['priority']!r}")
        results.append({"ticket_id": ticket["id"], "result": parsed})

    print(f"\nDone. {sum(1 for r in results if 'result' in r)}/{len(results)} tickets classified successfully.")

    OUTPUT_FILE.write_text(json.dumps(results, indent=2))
    print(f"Results saved to {OUTPUT_FILE}")

    print("\n--- Results ---")
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
