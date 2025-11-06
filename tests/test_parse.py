
import pytest
from app.ocr import parse_invoice_text

def test_parser_basic():
    txt = "Vendor Co\nInvoice #1234\nDate: 2024-11-06\nItem A 10.00\nTotal 10.00"
    res = parse_invoice_text(txt)
    assert res['invoice_number'] == '1234'
    assert res['total'] == 10.00
