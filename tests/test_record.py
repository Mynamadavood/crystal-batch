"""
Tests for the batch record generator using the profile options of linear, cubic and natural.
Ensures the HTML uses charge and yield numbers (validation/03_mass_balance_hand.pdf p.1-2), at 50->15 °C.

"""

import pytest
from crystal_batch import record




# --- generate() ----------------------------------------------------------
def test_charge_yield_numbers():
    """
    Checks that the HTML record matches the expected charge and yield numbers, at 50->15 °C.
    """
    with pytest.warns(UserWarning):
     html = record.generate("cubic")

    assert "PA dissolved: 12.036 kg" in html
    assert "Product Mass: 8.262 kg" in html
    assert "Mother Liquor: 3.774 kg" in html
    assert "Recovery: 68.6%" in html
    assert html.startswith("<!DOCTYPE html>")
    assert "not a controlled GMP record" in html
    assert "Jacket Area: 2.244 m²" in html

