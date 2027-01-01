#!/usr/bin/env python3
"""Receipt Calc Web — a tiny self-hostable receipt totals calculator.

Independent open-source tool (MIT). All money math is done in integer
cents with half-up rounding; tax is applied after discount, matching
common receipt practice. No data is stored or sent anywhere.
"""
import json
import os
from decimal import Decimal, ROUND_HALF_UP
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

CENT = Decimal("1")


def to_cents(value):
    """Parse a money/percent value into integer cents (half-up)."""
    d = Decimal(str(value)) * 100
    return int(d.quantize(CENT, rounding=ROUND_HALF_UP))


def pct_of(cents, percent):
    d = (Decimal(cents) * Decimal(str(percent))) / Decimal(100)
    return int(d.quantize(CENT, rounding=ROUND_HALF_UP))


def fmt(cents):
    sign = "-" if cents < 0 else ""
    cents = abs(cents)
    return f"{sign}{cents // 100}.{cents % 100:02d}"


def calculate(payload):
    items = payload.get("items") or []
    lines = []
    subtotal = 0
    for it in items:
        qty = Decimal(str(it.get("qty", 1)))
        unit_cents = to_cents(it.get("unit_price", 0))
        line_total = int((Decimal(unit_cents) * qty).quantize(CENT, rounding=ROUND_HALF_UP))
        subtotal += line_total
        lines.append({
            "name": str(it.get("name", ""))[:120],
            "qty": str(qty),
            "unit_price": fmt(unit_cents),
            "line_total": fmt(line_total),
        })

    if payload.get("discount_amount") not in (None, ""):
        discount = to_cents(payload["discount_amount"])
    elif payload.get("discount_percent") not in (None, ""):
        discount = pct_of(subtotal, payload["discount_percent"])
    else:
        discount = 0
    discount = max(0, min(discount, subtotal))

    taxable = subtotal - discount
    tax_rate = payload.get("tax_rate_percent") or 0
    tax = pct_of(taxable, tax_rate)
    total = taxable + tax

    paid = to_cents(payload["amount_paid"]) if payload.get("amount_paid") not in (None, "") else total
    balance_due = total - paid
    status = "paid_in_full" if balance_due <= 0 else ("unpaid" if paid <= 0 else "partial")

    return {
        "lines": lines,
        "subtotal": fmt(subtotal),
        "discount": fmt(discount),
        "taxable": fmt(taxable),
        "tax_rate_percent": str(tax_rate),
        "tax": fmt(tax),
        "total": fmt(total),
        "amount_paid": fmt(paid),
        "balance_due": fmt(max(balance_due, 0)),
        "status": status,
    }


INDEX = """<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Receipt Calc — self-hosted receipt totals calculator</title>
<style>body{font-family:system-ui,sans-serif;max-width:640px;margin:2rem auto;padding:0 1rem;line-height:1.5}
label{display:block;margin:.6rem 0 .2rem}input{width:100%;padding:.5rem;box-sizing:border-box}
button{margin-top:1rem;padding:.6rem 1.2rem}pre{background:#f4f4f4;padding:1rem;overflow:auto}
.row{display:grid;grid-template-columns:2fr 1fr 1fr;gap:.5rem}</style></head>
<body>
<h1>Receipt Calc</h1>
<p>A tiny self-hosted calculator for receipt totals: discount before tax,
integer-cent math, partial-payment balance. Nothing is stored or uploaded.
Need a printable receipt? Use the free
<a href="https://buildreceipt.com/receipt-maker">receipt maker at BuildReceipt.com</a>
(no sign-up, no watermark).</p>
<div class="row">
<div><label>Item</label><input id="name" value="Service"></div>
<div><label>Qty</label><input id="qty" type="number" step="any" value="1"></div>
<div><label>Unit price</label><input id="price" type="number" step="any" value="300"></div>
</div>
<label>Discount %</label><input id="discount" type="number" step="any" value="0">
<label>Tax rate %</label><input id="tax" type="number" step="any" value="0">
<label>Amount paid (blank = paid in full)</label><input id="paid" type="number" step="any" placeholder="e.g. 282">
<button onclick="calc()">Calculate</button>
<pre id="out">Result appears here.</pre>
<script>
async function calc(){
  const body={items:[{name:name.value,qty:qty.value,unit_price:price.value}],
    discount_percent:discount.value,tax_rate_percent:tax.value,
    amount_paid:paid.value||null};
  const r=await fetch('/api/calc',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});
  out.textContent=JSON.stringify(await r.json(),null,2);
}
</script>
</body></html>"""


class Handler(BaseHTTPRequestHandler):
    def _send(self, code, body, ctype):
        data = body.encode() if isinstance(body, str) else body
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path in ("/", "/index.html"):
            self._send(200, INDEX, "text/html; charset=utf-8")
        elif self.path == "/health":
            self._send(200, '{"status":"ok"}', "application/json")
        else:
            self._send(404, '{"error":"not found"}', "application/json")

    def do_POST(self):
        if self.path != "/api/calc":
            self._send(404, '{"error":"not found"}', "application/json")
            return
        try:
            length = int(self.headers.get("Content-Length", 0))
            payload = json.loads(self.rfile.read(length) or b"{}")
            self._send(200, json.dumps(calculate(payload)), "application/json")
        except Exception as exc:  # noqa: BLE001 - return a clean 400
            self._send(400, json.dumps({"error": str(exc)}), "application/json")

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8080"))
    ThreadingHTTPServer(("0.0.0.0", port), Handler).serve_forever()
