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
    assert html.count("not a controlled GMP record") == 1

# --- _setpoints() ----------------------------------------------------------
def _setpoint_rows(profile): 
    """
    Returns the data rows of the setpoint table for profile.

    """
    with pytest.warns(UserWarning):
       t, q_dot = record._duty_curve(profile)
    html = record._setpoints(profile,t,q_dot)

    rows = html.split("<tr>")[2:]

    return rows


def test_setpoints_13_rows():
    """
    Checks table is built with 13 data rows (0-6 h every 0.5 h).
    """
    assert len(_setpoint_rows("cubic")) == 13

def test_setpoints_cubic_last_row_fails():
    """
    Ensures the last cubic data row fails (08 p.15-18)
    """

    rows = _setpoint_rows("cubic")

    assert "FAIL" in rows[-1]
    assert not any("FAIL" in r for r in rows[:-1])


def test_setpoints_linear_all_pass():
    """
    Checks the linear data rows all pass
    """
    rows = _setpoint_rows("linear")
    assert not any("FAIL" in r for r in rows)

def test_cubic_fail_cell_styled():
    """
    Ensures the FAIL cell carries the fail CSS class to show cubic 6 h row fails capacity (08 pp.15–18).
    """

    with pytest.warns(UserWarning):
        html = record.generate("cubic")

    assert "class='fail'>FAIL" in html


# --- _signoff() ----------------------------------------------------------
def test_signoff_present():
    """
    Ensures the sign-off section of HTML is present with the neccessary row label e.g. Approved.
    """
    with pytest.warns(UserWarning):
        html = record.generate("cubic")

    assert "Sign-off" in html
    assert "Approved" in html

# --- _sources() ----------------------------------------------------------
def test_sources_link_08():
    """
    Ensures that hand-calculation "08_jacket_capacity_hand.pdf" is present in the HTML sources section.
    """
    with pytest.warns(UserWarning):
        html = record.generate("cubic")

    assert "../validation/08_jacket_capacity_hand.pdf" in html





