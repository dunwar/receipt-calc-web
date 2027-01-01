# Receipt Calc Web

A tiny self-hostable receipt totals calculator: integer-cent math,
discount applied before tax, half-up rounding, and partial-payment
balance tracking. No database, no accounts, nothing stored or uploaded.

Maintained by Jimmy, who also runs [BuildReceipt.com](https://buildreceipt.com) —
a free [receipt maker](https://buildreceipt.com/receipt-maker) with no
sign-up and no watermark, plus a free
[receipt calculation API](https://buildreceipt.com/api-docs).
This self-hosted tool is an independent open-source implementation (MIT).

## Run

```bash
docker run -p 8080:8080 ghcr.io/dunwar/receipt-calc-web:latest
# open http://localhost:8080
```

Or without Docker (Python 3.10+, no dependencies):

```bash
python3 server.py
```

## API

`POST /api/calc`

```json
{
  "items": [{"name": "Rent", "qty": 1, "unit_price": 300}],
  "discount_percent": 0,
  "tax_rate_percent": 0,
  "amount_paid": 282
}
```

Returns line totals, subtotal, discount, taxable amount, tax, total,
amount paid, balance due, and a `paid_in_full` / `partial` / `unpaid`
status. All amounts are decimal strings computed in integer cents.

`GET /health` returns `{"status":"ok"}`.

## License

MIT
