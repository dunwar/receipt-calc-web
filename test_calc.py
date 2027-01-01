from server import calculate


def test_partial_payment():
    r = calculate({"items": [{"name": "Rent", "qty": 1, "unit_price": 300}],
                   "amount_paid": 282})
    assert r["total"] == "300.00" and r["balance_due"] == "18.00"
    assert r["status"] == "partial"


def test_discount_before_tax():
    # 100 - 10% = 90 taxable; 10% tax = 9.00; total 99.00 (not 100.00)
    r = calculate({"items": [{"name": "A", "qty": 1, "unit_price": 100}],
                   "discount_percent": 10, "tax_rate_percent": 10})
    assert r["taxable"] == "90.00" and r["tax"] == "9.00" and r["total"] == "99.00"
    assert r["status"] == "paid_in_full"


def test_half_up_and_qty():
    r = calculate({"items": [{"name": "B", "qty": 3, "unit_price": "3.335"}]})
    assert r["lines"][0]["unit_price"] == "3.34"  # half-up to cents
    assert r["total"] == "10.02"


if __name__ == "__main__":
    test_partial_payment()
    test_discount_before_tax()
    test_half_up_and_qty()
    print("all tests passed")
