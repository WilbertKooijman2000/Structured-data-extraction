"""
Example unstructured texts to test the extractor.
Run: python examples/sample_texts.py
"""

INVOICE_TEXT = """
ACME Supplies B.V.
Prinsenstraat 44, 1015 DB Amsterdam
KVK: 12345678 | BTW: NL123456789B01

FACTUUR / INVOICE

Aan / To:
TechCorp Nederland B.V.
Herengracht 500, 1017 CB Amsterdam

Factuurnummer: INV-2024-0892
Factuurdatum: 15 maart 2024
Vervaldatum: 14 april 2024

Omschrijving                   Aantal   Prijs     Totaal
--------------------------------------------------------------
Cloud Hosting (maand maart)       1    €2.400,00  €2.400,00
Onderhoud & Support               8u   €125,00    €1.000,00
Licenties (x5 seats)              5    €80,00     €400,00
--------------------------------------------------------------
Subtotaal                                          €3.800,00
BTW 21%                                             €798,00
TOTAAL                                             €4.598,00

Betalingsvoorwaarden: 30 dagen netto
IBAN: NL91 ABNA 0417 1643 00
"""

CONTRACT_TEXT = """
SERVICE AGREEMENT

This Service Agreement ("Agreement") is entered into as of January 1, 2024,
by and between DataFlow Inc., a Delaware corporation ("Service Provider"),
and GrowthCo Ltd., a company incorporated in England and Wales ("Client").

1. SERVICES
Service Provider agrees to provide data analytics consulting services.

2. TERM
This Agreement commences on January 1, 2024 and expires on December 31, 2024,
unless terminated earlier pursuant to Section 7.

3. COMPENSATION
Client shall pay Service Provider €8,500 per month, due on the first business day
of each calendar month.

4. GOVERNING LAW
This Agreement shall be governed by the laws of the Netherlands.

5. TERMINATION
Either party may terminate this Agreement with 30 days written notice.
"""

MEDICAL_TEXT = """
PATIENT VISIT NOTES — CONFIDENTIAL

Patient: Jan de Vries
Date of Birth: 12-04-1985
Visit Date: 22 February 2024

Physician: Dr. S. Bakker, Huisarts
Practice: Huisartsenpraktijk De Linde

PRESENTING COMPLAINT:
Patient presents with persistent cough (3 weeks), mild fever, fatigue.

ASSESSMENT:
Diagnosis: Community-acquired pneumonia (J18.9)

ALLERGIES: Penicillin (rash)

PRESCRIBED MEDICATIONS:
- Amoxicilline 500mg, 3x per day, 7 days (given penicillin allergy, switching to Azithromycine 500mg 1x dag 5 days)
- Paracetamol 1000mg PRN max 4x/day

FOLLOW-UP:
Return visit scheduled: 7 maart 2024
If no improvement within 48h, contact practice immediately.
"""

if __name__ == "__main__":
    import httpx, json

    BASE = "http://localhost:8000"
    examples = [
        ("invoice", INVOICE_TEXT),
        ("contract", CONTRACT_TEXT),
        ("medical", MEDICAL_TEXT),
    ]

    for schema, text in examples:
        print(f"\n{'='*60}")
        print(f"SCHEMA: {schema.upper()}")
        print('='*60)
        r = httpx.post(f"{BASE}/extract", json={"text": text, "schema_type": schema})
        data = r.json()
        print(f"Confidence: {data['confidence']}")
        print(json.dumps(data['extracted'], indent=2, ensure_ascii=False))
