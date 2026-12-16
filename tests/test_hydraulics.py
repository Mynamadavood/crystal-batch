"""Tests for the hydraulics of the  slurry transfer line on selected  1/2" and 3/4" pipes including:

Velocity:u = 4Q/(πD²), m/s
Reynolds number, ρuD/μ 
Friction factor, Darcy f (Colebrook, iterate from Haaland) 
Pressure drop; (friction, fittings and static terms), Pa 
Head loss; ΔP/(ρg), m
Durand velocity; F_L√(2gD(s−1)), m/s
"""

import pytest
from crystal_batch import hydraulics

REL = 1e-3 # agreed tolerance, 0.1% relative error 
Q = 4.01e-4 # Volumetric flow rate, m³/s
RHO = 1004.46 # Density of slurry kg/m³, docs/Hydraulics.md §1d (M_T/V_T)
MU = 1.1376e-3 # dynamic viscosity, Pa.s , NIST Chemistry WebBook, water at 15 °C
EPS = 4.6e-5 # pipe roughness (commercial steel) m , Sinnott (2005), Chemical Engineering Design 4th ed.
D_HALF = 0.01576 # inside diameter of 1/2"  m, ASME B36.19M (2004), Sch 40S (OD = 0.0213 m, wall thickness = 0.00277 m)
D_3Q4 = 0.02096 # inside diameter of 3/4"  m, ASME B36.19M (2004), Sch 40S (OD = 0.0267 m, wall thickness = 0.00287 m)
G = 9.81 # m/s², standard gravity
L = 10.0 # m, length of pipe, docs/Hydraulics.md  §12 A3 
DZ = 2.0 # m, vertical height change, docs/Hydraulics.md §12 A3  
SUM_K = 5.0 # sum of K values for fittings, bends, valves, etc.  docs/Hydraulics.md §12 A3  
F_L = 1.815 # corrected Durand Coefficient, Durand and Condolios, (1952), via Miedema (2016) §6.27.3

S_RATIO = 1282 / 999.1  # ρ_s Espeau 2005 (16.3 °C) / ρ_water 15 °C NIST; A2



u_HALF = hydraulics.velocity(Q,D_HALF) # m/s, velocity in 1/2" pipe
u_3Q4 = hydraulics.velocity(Q,D_3Q4) # m/s, velocity in 3/4" pipe
RE_HALF = hydraulics.reynolds(RHO, u_HALF, D_HALF, MU) # Reynolds number in 1/2" pipe
RE_3Q4 = hydraulics.reynolds(RHO, u_3Q4, D_3Q4, MU) # Reynolds number in 3/4" pipe


DP_12 = hydraulics.pressure_drop(Q, D_HALF, L, DZ, SUM_K, RHO, MU, EPS, G) # dict of ΔP terms, Pa.
DP_34 = hydraulics.pressure_drop(Q, D_3Q4, L, DZ, SUM_K, RHO, MU, EPS, G) # dict of ΔP terms, Pa.


def _check(actual, expected):
    assert actual == pytest.approx(expected, rel=REL)

# --- velocity(Q,D) ----------------------------------------------
@pytest.mark.filterwarnings("error")
def test_velocity():
    _check(hydraulics.velocity(Q,D_HALF), 2.056)
    _check(hydraulics.velocity(Q,D_3Q4), 1.162)

@pytest.mark.filterwarnings("error")
def test_velocity_out_of_bounds():
    with pytest.raises(ValueError):
        hydraulics.velocity(-1,D_HALF)
    with pytest.raises(ValueError):
        hydraulics.velocity(Q,0)

# --- Reynolds_number(rho,D,rho,mu) ----------------------------------------------
@pytest.mark.filterwarnings("error")
def test_Reynolds_number():
    _check(hydraulics.reynolds(RHO, u_HALF, D_HALF, MU), 2.86e4)
    _check(hydraulics.reynolds(RHO, u_3Q4, D_3Q4, MU), 2.15e4)

@pytest.mark.filterwarnings("error")
def test_Reynolds_number_out_of_bounds():
    with pytest.raises(ValueError):
        hydraulics.reynolds(-1, u_HALF, D_HALF, MU)
    with pytest.raises(ValueError):
        hydraulics.reynolds(RHO, -1, D_HALF, MU)
    with pytest.raises(ValueError):
        hydraulics.reynolds(RHO, u_HALF, 0, MU)
    with pytest.raises(ValueError):
        hydraulics.reynolds(RHO, u_HALF, D_HALF, -1)

# --- friction_factor(Re,D,eps) ----------------------------------------------
@pytest.mark.filterwarnings("error")
def test_friction_factor():
    _check(hydraulics.friction_factor(RE_HALF, D_HALF, EPS), 0.0300)
    _check(hydraulics.friction_factor(RE_3Q4, D_3Q4, EPS), 0.0298)

@pytest.mark.filterwarnings("error")
def test_friction_factor_out_of_bounds():
    with pytest.raises(ValueError):
        hydraulics.friction_factor(2000, D_HALF, EPS)
    with pytest.raises(ValueError):
        hydraulics.friction_factor(RE_HALF, 0, EPS)
    with pytest.raises(ValueError):
        hydraulics.friction_factor(RE_HALF, D_HALF, -1)
    
# --- pressure_drop(Q, D, L, dz, sum_K, rho, mu, eps, g) ----------------------------------------------
@pytest.mark.filterwarnings("error")
def test_pressure_drop():
    _check(DP_12["total"], 70.7e3) #  total ΔP, Pa.
    _check(DP_34["total"], 32.75e3) #  total ΔP, Pa.
    _check(DP_12["friction"], 40.4e3) # friction ΔP term, Pa.
    _check(DP_34["friction"], 9.65e3) # friction ΔP term, Pa.
    _check(DP_12["static"], 19.71e3) #  static ΔP term, Pa.
    _check(DP_34["static"], 19.71e3) # static ΔP term, Pa.
    _check(DP_12["fittings"], 10.615e3) #  fittings ΔP term, Pa.
    _check(DP_34["fittings"], 3.39e3) #  fittings ΔP term, Pa.

@pytest.mark.filterwarnings("error")
def test_pressure_drop_out_of_bounds():
    with pytest.raises(ValueError):
        hydraulics.pressure_drop(Q, D_HALF, 0, DZ, SUM_K, RHO, MU, EPS, G)
    with pytest.raises(ValueError):
        hydraulics.pressure_drop(Q, D_HALF, L, DZ, -1, RHO, MU, EPS, G)

@pytest.mark.filterwarnings("error")
def test_pressure_drop_static_greater_than_friction_fittings():
    assert DP_34["static"] > DP_34["friction"] + DP_34["fittings"]

#--- head_loss(delta_P, rho, G) ----------------------------------------------
@pytest.mark.filterwarnings("error")
def test_head_loss():
    _check(hydraulics.head_loss(DP_12["total"], RHO, G), 7.17)
    _check(hydraulics.head_loss(DP_34["total"], RHO, G), 3.32)

@pytest.mark.filterwarnings("error")
def test_head_loss_out_of_bounds():
    with pytest.raises(ValueError):
        hydraulics.head_loss(DP_12["total"], -1, G)
    with pytest.raises(ValueError):
        hydraulics.head_loss(DP_12["total"], RHO, 0)

#--- durand_velocity(D, S_RATIO, F_L) ----------------------------------------------
@pytest.mark.filterwarnings("error")
def test_durand_velocity():
    _check(hydraulics.durand_velocity(D_HALF, S_RATIO, F_L=1.55), 0.459)
    _check(hydraulics.durand_velocity(D_3Q4, S_RATIO, F_L=1.55), 0.529)
    _check(hydraulics.durand_velocity(D_3Q4, S_RATIO, F_L), 0.6195)

@pytest.mark.filterwarnings("error")
def test_durand_velocity_out_of_bounds():
    with pytest.raises(ValueError):
        hydraulics.durand_velocity(0, S_RATIO, F_L)
    with pytest.raises(ValueError):
        hydraulics.durand_velocity(D_HALF, 1.0, F_L)
    with pytest.raises(ValueError):
        hydraulics.durand_velocity(D_HALF, S_RATIO, 0)