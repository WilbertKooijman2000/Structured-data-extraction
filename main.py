from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional
import anthropic
import json
import re

app = FastAPI(title="Structured Data Extractor", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

client = anthropic.Anthropic()


# ── Request / Response Models ──────────────────────────────────────────────────

class ExtractionRequest(BaseModel):
    text: str
    schema_type: str = "invoice"   # invoice | contract | medical | custom
    custom_fields: Optional[list[str]] = None


class ExtractionResponse(BaseModel):
    schema_type: str
    extracted: dict
    confidence: str        # high | medium | low
    raw_text_length: int


# ── Prompt Templates ───────────────────────────────────────────────────────────

SCHEMAS = {
    "invoice": {
        "fields": ["vendor_name", "invoice_number", "invoice_date", "due_date",
                   "total_amount", "currency", "line_items", "tax_amount",
                   "payment_terms", "billing_address"],
        "description": "financial invoice or bill"
    },
    "contract": {
        "fields": ["parties", "effective_date", "expiration_date", "contract_value",
                   "jurisdiction", "governing_law", "key_obligations",
                   "termination_clauses", "payment_schedule"],
        "description": "legal contract or agreement"
    },
    "medical": {
        "fields": ["patient_name", "date_of_birth", "visit_date", "diagnosis",
                   "prescribed_medications", "dosages", "physician_name",
                   "follow_up_date", "allergies"],
        "description": "medical record or clinical note"
    },
}

def build_prompt(text: str, schema_type: str, custom_fields: list[str] | None) -> str:
    if schema_type == "custom" and custom_fields:
        fields = custom_fields
        description = "document"
    else:
        schema = SCHEMAS.get(schema_type, SCHEMAS["invoice"])
        fields = schema["fields"]
        description = schema["description"]

    fields_str = "\n".join(f'  "{f}": <extracted value or null>' for f in fields)

    return f"""You are a structured data extraction engine. Extract information from the {description} below.

Return ONLY a valid JSON object with these fields:
{{
{fields_str},
  "_confidence": "high" | "medium" | "low"
}}

Rules:
- Use null for any field not found in the text
- For dates, use ISO format (YYYY-MM-DD)
- For amounts, return numeric values (no currency symbols)
- "_confidence" reflects your overall certainty: high = most fields found clearly, medium = some ambiguity, low = little data found
- Return ONLY the JSON, no explanation, no markdown fences

Text to extract from:
---
{text}
---"""


# ── Endpoint ───────────────────────────────────────────────────────────────────

@app.post("/extract", response_model=ExtractionResponse)
async def extract(req: ExtractionRequest):
    if not req.text.strip():
        raise HTTPException(status_code=400, detail="text cannot be empty")

    if req.schema_type not in SCHEMAS and req.schema_type != "custom":
        raise HTTPException(
            status_code=400,
            detail=f"schema_type must be one of: {list(SCHEMAS.keys()) + ['custom']}"
        )

    prompt = build_prompt(req.text, req.schema_type, req.custom_fields)

    message = client.messages.create(
        model="claude-opus-4-5",
        max_tokens=1024,
        messages=[{"role": "user", "content": prompt}]
    )

    raw = message.content[0].text.strip()

    # Strip markdown fences if model adds them anyway
    raw = re.sub(r"^```(?:json)?\s*", "", raw)
    raw = re.sub(r"\s*```$", "", raw)

    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        raise HTTPException(status_code=500, detail=f"Model returned invalid JSON: {raw[:200]}")

    confidence = data.pop("_confidence", "medium")

    return ExtractionResponse(
        schema_type=req.schema_type,
        extracted=data,
        confidence=confidence,
        raw_text_length=len(req.text),
    )


@app.get("/schemas")
async def list_schemas():
    return {
        "available": list(SCHEMAS.keys()) + ["custom"],
        "schemas": {k: v["fields"] for k, v in SCHEMAS.items()}
    }


@app.get("/health")
async def health():
    return {"status": "ok"}
