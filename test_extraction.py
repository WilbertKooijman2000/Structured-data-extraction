"""
Tests for structured extraction.
Run: pytest tests/ -v
"""
import pytest
from fastapi.testclient import TestClient
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from app.main import app, build_prompt

client = TestClient(app)


# ── Unit tests (no API calls) ──────────────────────────────────────────────────

class TestPromptBuilder:
    def test_invoice_prompt_contains_fields(self):
        prompt = build_prompt("some text", "invoice", None)
        assert "vendor_name" in prompt
        assert "invoice_number" in prompt
        assert "total_amount" in prompt

    def test_custom_fields_prompt(self):
        prompt = build_prompt("some text", "custom", ["product_name", "sku", "price"])
        assert "product_name" in prompt
        assert "sku" in prompt
        assert "price" in prompt

    def test_prompt_includes_text(self):
        text = "unique_marker_xyz_12345"
        prompt = build_prompt(text, "invoice", None)
        assert text in prompt


# ── Integration tests (require running server + ANTHROPIC_API_KEY) ────────────

class TestExtractionEndpoint:
    def test_health(self):
        r = client.get("/health")
        assert r.status_code == 200
        assert r.json()["status"] == "ok"

    def test_list_schemas(self):
        r = client.get("/schemas")
        assert r.status_code == 200
        data = r.json()
        assert "invoice" in data["available"]
        assert "contract" in data["available"]
        assert "medical" in data["available"]
        assert "custom" in data["available"]

    def test_empty_text_returns_400(self):
        r = client.post("/extract", json={"text": "  ", "schema_type": "invoice"})
        assert r.status_code == 400

    def test_invalid_schema_returns_400(self):
        r = client.post("/extract", json={"text": "hello", "schema_type": "nonexistent"})
        assert r.status_code == 400

    @pytest.mark.integration
    def test_invoice_extraction(self):
        """Requires ANTHROPIC_API_KEY in environment."""
        text = """
        Invoice #INV-001 from Acme Corp dated 2024-03-01.
        Total: $1,500.00. Due: 2024-04-01.
        """
        r = client.post("/extract", json={"text": text, "schema_type": "invoice"})
        assert r.status_code == 200
        data = r.json()
        assert data["schema_type"] == "invoice"
        assert data["confidence"] in ("high", "medium", "low")
        assert "extracted" in data
        assert data["extracted"].get("vendor_name") is not None or \
               data["extracted"].get("invoice_number") is not None

    @pytest.mark.integration
    def test_custom_schema(self):
        """Requires ANTHROPIC_API_KEY in environment."""
        text = "Product: Blue Widget XL, SKU: BW-XL-001, Price: €24.99, Stock: 142 units"
        r = client.post("/extract", json={
            "text": text,
            "schema_type": "custom",
            "custom_fields": ["product_name", "sku", "price", "stock_quantity"]
        })
        assert r.status_code == 200
        data = r.json()
        assert "sku" in data["extracted"]
