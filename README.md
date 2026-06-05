# Project 01 — Structured Data Extraction

Extract structured fields (names, dates, amounts, etc.) from messy unstructured text using an LLM.

| Concept | Where to look |
|---|---|
| Prompt engineering for JSON output | `app/main.py` → `build_prompt()` |
| Pydantic for I/O validation | `app/main.py` → `ExtractionRequest / Response` |
| Schema-driven extraction | `SCHEMAS` dict + `custom_fields` parameter |
| Handling LLM output safely | JSON parsing + markdown-fence stripping |
| FastAPI routing + error handling | `/extract`, `/schemas`, `/health` endpoints |

## Architecture

```
Unstructured text
       │
       ▼
 build_prompt()          ← injects schema fields + rules
       │
       ▼
 Anthropic Claude         ← returns JSON string
       │
       ▼
 JSON parse + validate    ← strips fences, extracts _confidence
       │
       ▼
 ExtractionResponse       ← structured Pydantic model
```

## Quickstart

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Set your API key
export ANTHROPIC_API_KEY=sk-ant-...

# 3. Start the server
uvicorn app.main:app --reload

# 4. Test it
curl -X POST http://localhost:8000/extract \
  -H "Content-Type: application/json" \
  -d '{"text": "Invoice #001 from Acme, $500, due 2024-04-01", "schema_type": "invoice"}'

# 5. Run the rich examples
python examples/sample_texts.py

# 6. Run tests
pytest tests/ -v                          # unit tests only
pytest tests/ -v -m integration           # also hits the API
```

## Supported schemas

| Schema | Key fields extracted |
|---|---|
| `invoice` | vendor, invoice #, dates, amounts, line items |
| `contract` | parties, dates, value, jurisdiction, obligations |
| `medical` | patient, diagnosis, medications, physician, follow-up |
| `custom` | any fields you specify in `custom_fields` |

## Key design decisions

**Why return `_confidence` from the model?**  
The model has seen the full text and knows how much was ambiguous. A rule-based confidence score (e.g. "% non-null fields") is cheaper but misses cases where the model found a value it's unsure about. Asking the model to self-report is more honest.

**Why strip markdown fences?**  
Even with explicit instructions to return only JSON, Claude (and other models) will occasionally wrap output in ```json ... ```. Stripping defensively makes the pipeline robust without sacrificing prompt clarity.

**Why Pydantic for I/O?**  
FastAPI + Pydantic gives you automatic request validation, serialization, and auto-generated OpenAPI docs at `/docs`. In production this matters — bad input fails fast with a clear error rather than a confusing 500.

## API Reference

`POST /extract`
```json
{
  "text": "...",
  "schema_type": "invoice",        // invoice | contract | medical | custom
  "custom_fields": ["field1", ...]  // required when schema_type = "custom"
}
```

`GET /schemas` — list all available schemas and their fields  
`GET /health` — liveness check  
`GET /docs` — auto-generated Swagger UI
