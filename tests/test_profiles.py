"""
Test of the Jacket Duty Q(T) with a linear cooling profile, T(t) = T_SAT -t*(T_SAT-T_FINAL)/(BATCH_TIME_S)), 
a cubic cooling profile, T(t) = T_SAT - (T_SAT-T_FINAL) * (t/t_batch) ** 3
and a natural cooling profile, T(t) = T_COOLANT + (T_SAT-T_COOLANT) * exp(-t/tau), 
where tau is the time constant: tau = t_batch / ln((T_SAT - T_COOLANT) / (T_FINAL - T_COOLANT))

"""

import pytest
import numpy as np
from crystal_batch import profiles

REL = 1e-3 # agreed tolerance: matches hand calc to ~4 sig figs
BATCH_TIME_S = 21600 # s (6 hr), batch time
T_SAT = 323.15  # K (50 °C)
T_FINAL = 288.15  # K (15 °C)
T_COOLANT = 283.15  # K (10 °C), chilled water.
M_WATER = 350.0  # kg
M_SHELL = 89.76  # kg, wetted stainless steel shell (316L)
M_PA_KG = 12.54 # kg, 12.04 kg dissolved + 0.5 kg seed, 04 p.2



def _check(actual, expected):
    assert actual == pytest.approx(expected, rel=REL)


# --- linear_profile(t_batch,T_SAT,T_FINAL) ----------------------------------------------
@pytest.mark.filterwarnings("error")
def test_linear_profile_start():
    assert profiles.linear_T(0,T_SAT,T_FINAL,BATCH_TIME_S) == pytest.approx(T_SAT)

@pytest.mark.filterwarnings("error")
def test_linear_profile_halfway():
    assert profiles.linear_T(BATCH_TIME_S/2, T_SAT, T_FINAL, BATCH_TIME_S) == pytest.approx((T_SAT+T_FINAL)/2)

@pytest.mark.filterwarnings("error")
def test_linear_profile_end():
    assert profiles.linear_T(BATCH_TIME_S, T_SAT, T_FINAL, BATCH_TIME_S) == pytest.approx((T_FINAL))

@pytest.mark.filterwarnings("error")
def test_linear_profile_out_of_bounds():
    with pytest.raises(ValueError):
        profiles.linear_T(-1, T_SAT, T_FINAL, BATCH_TIME_S)
    with pytest.raises(ValueError):
        profiles.linear_T(BATCH_TIME_S+1, T_SAT, T_FINAL, BATCH_TIME_S)

# --- cubic_profile(t_batch,T_SAT,T_FINAL) ----------------------------------------------
@pytest.mark.filterwarnings("error")
def test_cubic_profile_start():
    assert profiles.cubic_T(0, T_SAT, T_FINAL, BATCH_TIME_S) == pytest.approx(T_SAT)

@pytest.mark.filterwarnings("error")
def test_cubic_profile_halfway():
    assert profiles.cubic_T(BATCH_TIME_S/2, T_SAT, T_FINAL, BATCH_TIME_S) == pytest.approx(T_SAT -(T_SAT - T_FINAL)/8)

@pytest.mark.filterwarnings("error")
def test_cubic_profile_end():
    assert profiles.cubic_T(BATCH_TIME_S,T_SAT,T_FINAL,BATCH_TIME_S) == pytest.approx(T_FINAL)

@pytest.mark.filterwarnings("error")
def test_cubic_profile_out_of_bounds():
    with pytest.raises(ValueError):
        profiles.cubic_T(-1, T_SAT, T_FINAL, BATCH_TIME_S)
    with pytest.raises(ValueError):
        profiles.cubic_T(BATCH_TIME_S+1, T_SAT, T_FINAL, BATCH_TIME_S)

# --- natural_profile(t_batch,T_SAT,T_FINAL,T_COOLANT) ----------------------------------------------
@pytest.mark.filterwarnings("error")
def test_natural_profile_start():
    assert profiles.natural_T(0, T_SAT, T_FINAL, BATCH_TIME_S, T_COOLANT) == pytest.approx(T_SAT)

@pytest.mark.filterwarnings("error")
def test_natural_profile_halfway():
    assert profiles.natural_T(BATCH_TIME_S/2, T_SAT, T_FINAL, BATCH_TIME_S, T_COOLANT) == pytest.approx(T_COOLANT + np.sqrt((T_SAT-T_COOLANT)*(T_FINAL-T_COOLANT)))

@pytest.mark.filterwarnings("error")
def test_natural_profile_end():
    assert profiles.natural_T(BATCH_TIME_S, T_SAT, T_FINAL, BATCH_TIME_S, T_COOLANT) == pytest.approx(T_FINAL)

@pytest.mark.filterwarnings("error")
def test_natural_profile_out_of_bounds():
    with pytest.raises(ValueError):
        profiles.natural_T(-1, T_SAT, T_FINAL, BATCH_TIME_S, T_COOLANT)
    with pytest.raises(ValueError):
        profiles.natural_T(BATCH_TIME_S+1, T_SAT, T_FINAL, BATCH_TIME_S, T_COOLANT)

@pytest.mark.filterwarnings("error")
def test_natural_profile_coolant_too_warm():
    with pytest.raises(ValueError):
        profiles.natural_T(0, T_SAT, T_FINAL, BATCH_TIME_S, T_FINAL)
