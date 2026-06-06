# Mini AI Ticket Classifier

A Python tool that uses a local open-source LLM (via [Ollama](https://ollama.com)) to analyse support/incident tickets and return structured JSON classifications.

## Requirements

| Tool | Version |
|------|---------|
| Python | 3.10+ |
| [Ollama](https://ollama.com) | latest |
| `requests` (pip) | any recent |

## Setup

**1. Install Ollama** – download from [ollama.com](https://ollama.com) or run the installer:
```bash
curl -fsSL https://ollama.com/install.sh | sh
```

**2. Start Ollama and pull the model:**
```bash
ollama serve          # starts the local API server (keep this running)
ollama pull llama3.2  # ~2 GB, one-time download
```

**3. Install the Python dependency:**
```bash
pip install requests
```

## Run

```bash
python classifier.py
```

The script will:
1. Read the five sample tickets from `tickets.json`
2. Send each ticket to the local LLM with the prompt in `prompt.txt`
3. Parse and validate the JSON response
4. Print a summary to stdout and save all results to `example_output.json`

### Switching models

Edit the `MODEL` constant at the top of `classifier.py`:
```python
MODEL = "mistral"   # or "gemma2", "phi3", "llama3.1", etc.
```
Then `ollama pull <model>` before running.

## Project Structure

```
.
├── classifier.py       # main script
├── tickets.json        # five sample support tickets
├── prompt.txt          # prompt template sent to the LLM
├── example_output.json # pre-generated output (committed for reference)
└── README.md
```

## Output Format

Each ticket produces a JSON object:
```json
{
  "category": "Deployment Failure",
  "priority": "critical",
  "summary": "Payment service deployment failed and payment processing is unavailable.",
  "recommended_action": "Trigger emergency rollback of payment-service v2.4.1."
}
```

**Allowed `priority` values:** `low` | `medium` | `high` | `critical`


## Validation

The script validates every response before saving:
- Checks that all four required fields are present
- Confirms `priority` is one of the four allowed values
- Attempts to recover valid JSON from responses that include markdown fences or surrounding text
- On failure, records a descriptive error in the output and continues processing remaining tickets

## What I Would Improve With More Time

1. **Structured outputs / function calling** – use Ollama's `/api/chat` with JSON-mode or a constrained grammar to guarantee valid JSON on the first try, eliminating the need for regex-based extraction.
2. **Confidence scoring** – add a second LLM pass (or log-prob analysis) to rate the model's certainty per ticket, flagging low-confidence results for human review.
3. **Retry with backoff** – if validation fails, re-prompt with the error message included so the model can self-correct.
4. **Async processing** – run all tickets concurrently with `asyncio` + `httpx` for a significant speed-up on larger batches.
5. **Persistent storage** – write results to SQLite or a PostgreSQL table instead of a flat JSON file, enabling querying and trend analysis.
6. **Evaluation dataset** – build a labelled set of tickets to measure classification accuracy and catch regressions when upgrading models.
7. **CI pipeline** – add a lightweight test suite that mocks the Ollama API and asserts correct validation behaviour, runnable without a GPU.
