"""Built-in print templates (HTML).

Templates are plain HTML with ``{{placeholder}}`` tokens and a ``{{LINES}}``
marker for the line-item rows. They are stored in the ``print_templates`` table
so a customer can edit them **without touching Python**; these built-ins are the
fallback used when a stored template has no body. Both Dari (RTL) and English
are supported via the ``dir`` attribute.
"""

from __future__ import annotations

_BASE_CSS = """
body { font-family: 'Vazirmatn','Segoe UI',sans-serif; color:#111; margin:24px; }
.header { display:flex; justify-content:space-between; align-items:flex-start; }
.title { font-size:22px; font-weight:700; }
.muted { color:#555; font-size:12px; }
table { width:100%; border-collapse:collapse; margin-top:16px; }
th,td { border:1px solid #ccc; padding:6px 8px; font-size:12px; }
th { background:#eef2ff; text-align:start; }
.totals { margin-top:12px; width:40%; margin-inline-start:auto; }
.totals td { border:none; }
.grand { font-weight:700; font-size:14px; }
.footer { margin-top:24px; font-size:11px; color:#666; }
"""

INVOICE_A4 = """<!DOCTYPE html>
<html dir="{{dir}}"><head><meta charset="utf-8"><style>{{css}}</style></head><body>
<div class="header">
  <div>
    <div class="title">{{business_name}}</div>
    <div class="muted">{{business_address}}</div>
    <div class="muted">{{business_phone}}</div>
  </div>
  <div>
    <div class="title">{{doc_title}}</div>
    <div class="muted">No: {{number}}</div>
    <div class="muted">Date: {{doc_date}}</div>
  </div>
</div>
<div class="muted">Party: {{party_name}}</div>
<table>
  <thead><tr><th>#</th><th>Item</th><th>Qty</th><th>Price</th><th>Disc</th><th>Total</th></tr></thead>
  <tbody>{{LINES}}</tbody>
</table>
<table class="totals">
  <tr><td>Subtotal</td><td>{{subtotal}}</td></tr>
  <tr><td>Discount</td><td>{{discount_total}}</td></tr>
  <tr><td>Tax</td><td>{{tax_total}}</td></tr>
  <tr class="grand"><td>Total {{currency}}</td><td>{{grand_total}}</td></tr>
  <tr><td>Paid</td><td>{{paid_total}}</td></tr>
</table>
<div class="footer">{{qr}} &nbsp; Thank you for your business. &nbsp; {{footer}}</div>
</body></html>"""

RECEIPT_80MM = """<!DOCTYPE html>
<html dir="{{dir}}"><head><meta charset="utf-8"><style>
body{font-family:monospace;width:72mm;margin:4px;color:#000;font-size:12px}
h3{text-align:center;margin:2px}
table{width:100%}td{font-size:11px}
.r{text-align:end}.c{text-align:center}hr{border:none;border-top:1px dashed #000}
</style></head><body>
<h3>{{business_name}}</h3>
<div class="c">{{business_phone}}</div>
<hr><div>No: {{number}} &nbsp; {{doc_date}}</div>
<div>Party: {{party_name}}</div><hr>
<table>{{LINES}}</table><hr>
<table>
<tr><td>Subtotal</td><td class="r">{{subtotal}}</td></tr>
<tr><td>Total {{currency}}</td><td class="r"><b>{{grand_total}}</b></td></tr>
<tr><td>Paid</td><td class="r">{{paid_total}}</td></tr>
</table><hr><div class="c">{{footer}}</div>
</body></html>"""

# Repair intake / delivery + fee receipt share a compact generic layout.
GENERIC_DOC = """<!DOCTYPE html>
<html dir="{{dir}}"><head><meta charset="utf-8"><style>{{css}}</style></head><body>
<div class="header">
  <div><div class="title">{{business_name}}</div><div class="muted">{{business_phone}}</div></div>
  <div><div class="title">{{doc_title}}</div><div class="muted">No: {{number}}</div>
       <div class="muted">Date: {{doc_date}}</div></div>
</div>
<div class="muted">Party: {{party_name}}</div>
<p>{{notes}}</p>
<table><thead><tr><th>Item</th><th>Qty</th><th>Total</th></tr></thead>
<tbody>{{LINES}}</tbody></table>
<table class="totals"><tr class="grand"><td>Total {{currency}}</td><td>{{grand_total}}</td></tr></table>
<div class="footer">{{footer}}</div>
</body></html>"""

DEFAULT_TEMPLATES: dict[str, str] = {
    "invoice_a4": INVOICE_A4,
    "invoice_a5": INVOICE_A4,
    "receipt_80mm": RECEIPT_80MM,
    "receipt_58mm": RECEIPT_80MM,
    "repair_intake": GENERIC_DOC,
    "repair_delivery": GENERIC_DOC,
    "fee_receipt": GENERIC_DOC,
    "expense_voucher": GENERIC_DOC,
}


def base_css() -> str:
    return _BASE_CSS


def default_body(template_code: str) -> str:
    return DEFAULT_TEMPLATES.get(template_code, GENERIC_DOC)
