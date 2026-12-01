"""
Tests for crystal_batch.energy against the hand calculations.

Reference answers: validation/04_energy_balance_hand.pdf (p.1-10); validation/06_energy_balance_writeup.pdf p.1-10.
Tests are for 350 kg water, wetted stainless steel shell (316L), and 50 °C saturated solution cooled to 15 °C. 
"""

import pytest
from crystal_batch import energy, balance, solubility   # plain import: red (not skipped) until energy.py exists


REL = 1e-3 # agreed tolerance: matches hand calc to ~4 sig figs
M_WATER = 350.0  # kg
M_SHELL = 89.76  # kg, wetted stainless steel shell (316L)
M_PA_KG = 12.54 # kg, 12.04 kg dissolved + 0.5 kg seed, 04 p.2
T_SAT = 323.15  # K (50 °C)
T_SAT_LOWER = 318.15 # K (45 °C), for q_pa test of other cooling window
T_FINAL = 288.15  # K (15 °C)
T_ABOVE_TABLE = 330.0 # K, above NIST table range
SEED_KG = 0.5 # kg, seed mass, 04 p.2

def _check(actual, expected):
    assert actual == pytest.approx(expected, rel=REL)


# --- q_water (m_water,T_sat,T_final) ----------------------------------------------
@pytest.mark.filterwarnings("error")
def test_q_water():
    _check(energy.q_water(M_WATER, T_SAT, T_FINAL), 51.22e6)  # J, 04 p.4


def test_q_water_outside_table_warns():
    with pytest.warns(UserWarning):
        energy.q_water(M_WATER,T_ABOVE_TABLE,T_FINAL)  # K, above NIST table range


# --- q_shell (m_shell,T_sat,T_final) ----------------------------------------------
@pytest.mark.filterwarnings("error")
def test_q_shell():
    _check(energy.q_shell(M_SHELL, T_SAT, T_FINAL), 1.571e6)  # J, 04 p.6


#--- q_pa (m_pa_kg,T_sat,T_final) ----------------------------------------------
@pytest.mark.filterwarnings("error")
def test_q_pa():
    _check(energy.q_pa(M_PA_KG, T_SAT, T_FINAL), 0.515e6)  # J, 04 p.3


@pytest.mark.filterwarnings("error")
def test_q_pa_other_window():
    _check(energy.q_pa(M_PA_KG, T_SAT_LOWER,T_FINAL), 0.4382e6)  # J, 04 p.11


# --- q_ml_correction (m_water, T_sat, T_final) ----------------------------------------------
def test_q_ml_extrapolated_warns(): # warns when T_final < 293.15 K (20 °C)
    with pytest.warns(UserWarning):
        q = energy.q_ml_correction(M_WATER, T_SAT, T_FINAL) 
    _check(q, 0.197e6)  # J, 06 Path Consistency Check (24.97 mol * 225.5 * 35)


# --- q_cryst(m_water, T_sat, T_final) ----------------------------------------------
def test_q_cryst_extrapolated_warns(): 
    with pytest.warns(UserWarning):
        q = energy.q_cryst(M_WATER, T_SAT, T_FINAL)
    _check(q, 1.622e6) #J, 04 p.8 (54.64 * 29.69 kJ/mol)


# --- q_jacket(m_water, m_pa_kg, m_shell, T_sat, T_final) ----------------------------------------------
def test_q_jacket_extrapolated_warns():
    with pytest.warns(UserWarning):
        q = energy.q_jacket(M_WATER, M_PA_KG, M_SHELL, T_SAT, T_FINAL)
    _check(q, 55.12e6) # J, 06 p.8 Total Jacket Duty


def test_q_jacket_hotter_start_bigger_duty():
    with pytest.warns(UserWarning):
        q_hot = energy.q_jacket(M_WATER, M_PA_KG, M_SHELL, T_SAT, T_FINAL)
        q_cool = energy.q_jacket(M_WATER, M_PA_KG, M_SHELL, T_SAT_LOWER, T_FINAL) # 12.54 kg PA, 45 °C start; direction check
    assert q_hot > q_cool  # hotter start, bigger duty


def test_q_jacket_route_b_check_route_a(): #Hess's Law: same start/end state, same Q (06 Route B Check)
    with pytest.warns(UserWarning):
        m_dis = balance.dissolved(M_WATER, T_SAT) # kg
        q_route_a = energy.q_jacket(M_WATER, m_dis + SEED_KG, M_SHELL, T_SAT, T_FINAL) 

        dT = T_SAT - T_FINAL # K
        mol_per_kg = 1000 / solubility.M_PA # mol/kg (M_PA = 151.16 g/mol)

        q_route_b = ((energy.q_water(M_WATER, T_SAT, T_FINAL)) + 
                     (energy.q_shell(M_SHELL, T_SAT, T_FINAL))+
                     (energy.q_pa(SEED_KG, T_SAT, T_FINAL)) + 
                     (energy.q_pa(m_dis, T_SAT, T_FINAL)) + 
                     m_dis * mol_per_kg * solubility.R * solubility.B * dT +
                     balance.product(M_WATER, T_SAT, T_FINAL) * mol_per_kg * solubility.delta_H(T_FINAL)
        )
    assert q_route_a == pytest.approx(q_route_b, rel=1e-9)  

