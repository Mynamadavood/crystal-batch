"""
Energy calculation module for crystal batch processing, including water, stainless steel shell, jacket duty, crystallisation and paracetamol.  
Verifications: Hand calculations in validation/04_energy_balance_hand.pdf (p.1-10) and System Boundaries and Assumptions in validation/06_energy_balance_writeup.pdf p.1-10.

"""
import numpy as np
import warnings

from .balance import mother_liquor, product

from .solubility import M_H2O, M_PA, R, B, delta_H #g/mol, gas constant, Fujiwara et al. (2002) constants


T_NIST = np.array([288.15, 293.15, 298.15, 303.15, 308.15, 313.15, 318.15, 323.15]) # K, Increments of 5 K
H_NIST = np.array([1.1363,1.5134,1.8902,2.2667,2.6432,3.0197,3.3961,3.7727]) # kJ/mol, enthalpy of water from NIST Chemistry WebBook, SRD 69  water isobaric 0.101325 MPa, default ref. state, accessed 2026-11-30.

XU_A = 17.645 # J/mol.K, from Xu et al. (2006), J. Therm. Anal. Calorim. 83(1), 187-191.
XU_B = 0.5226 # J/mol.K^2, from Xu et al. (2006), J. Therm. Anal. Calorim. 83(1), 187-191. Form I, fit 150-330 K

Cp_Shell = 0.500e3 #  J/(kg·K), Atlas Steels Grade 316/316L datasheet (rev. Jan 2011), mean 0–100 °C


#--- q_water(m_water,T_sat,T_final) ----------------------------------------------

def q_water(m_water,T_sat,T_final):
    """
    Calculates the heat energy (Q, in Joules) required to cool water from saturated temperature to final temperature.
    Calculation uses enthalpy difference from NIST Chemistry WebBook, giving range from 288.15 K to 323.15 K (15 °C to 50 °C).  Interpolation is used for temperatures in between the NIST values.

    Parameters
    ----------
    m_water : float, Mass of water in kg [kg]
    T_sat : float, Saturated temperature in Kelvin [K]
    T_final : float, Final temperature in Kelvin [K]

    Returns
    -------
    float, Heat energy required to cool water in Joules [J]
    """
    if T_final > T_sat:
        raise ValueError("Final temperature must be less than or equal to saturated temperature.")

    if min(T_sat, T_final) < T_NIST[0] or max(T_sat, T_final) > T_NIST[-1]:
        warnings.warn("Temperature chosen falls outside of the valid range of the NIST enthalpy data (288.15 K to 323.15 K).", stacklevel=2)

    
    n_H2O = m_water / (M_H2O/1000) # mols
    delta_H_per_H2O_mole = np.interp(T_sat,T_NIST,H_NIST) - np.interp(T_final, T_NIST, H_NIST) # kJ/mol

    Q_Water = n_H2O * delta_H_per_H2O_mole * 1000 # J

    return Q_Water


def q_shell(m_shell,T_sat,T_final):
    """
    Calculates the heat energy (Q, in Joules) required to cool the stainless steel shell from saturated temperature to final temperature.

    Parameters
    ----------
    m_shell: float, Mass of stainless steel shell in kg [kg]
    T_sat : float, Saturated temperature in Kelvin [K]
    T_final : float, Final temperature in Kelvin [K]

    Returns
    -------
    float, Heat energy required to cool the stainless steel shell in Joules [J]
    """
    if T_final > T_sat:
        raise ValueError("Final temperature must be less than or equal to saturated temperature.")

    Q_Shell = m_shell * Cp_Shell*(T_sat-T_final) # J

    return Q_Shell

def q_pa(m_pa_kg,T_sat,T_final):
    """
    Calculates the heat energy (Q, in Joules) required to cool solid Form I paracetamol from saturated temperature to final temperature
    
    Parameters
    ----------
    m_pa_kg : float, Mass of paracetamol in kg [kg]
    T_sat : float, Saturated temperature in Kelvin [K]
    T_final : float , Final temperature in Kelvin [K]

    Returns
    -------
    float, Heat energy required to cool solid Form I paracetamol in Joules [J]
    """
    if T_final > T_sat:
        raise ValueError("Final temperature must be less than or equal to saturated temperature.")
    

    n_PA = m_pa_kg / (M_PA/1000) # mols
    int_Cp_dT = XU_A*(T_sat-T_final)+XU_B/2*(T_sat**2-T_final**2) # J/mol, integral of Cp dT from T_final to T_sat
    Q_PA = n_PA * int_Cp_dT

    return Q_PA # J

def q_ml_correction(m_water, T_sat, T_final):
    """
    Calculates the extra heat energy (Q, in Joules) in the mother liquor (n_ML * Cp* *(T_sat-T_final)), where Cp* = R*B is Fujiwara's fitted Cp* (225.485 J/mol.K), 
    ultimately corrects q_pa which uses solid cp for all paracetamol (06, Path Consistency) through Kirchhoff and Hess's law.
    Warns when T_final < 293.15 K
    Parameters
    ----------
    m_water : float, Mass of water in kg [kg]
    T_sat : float, Saturated temperature in Kelvin [K]
    T_final : float, Final temperature in Kelvin [K]

    Returns
    -------
    float, Heat energy required to account for the mother liquor correction in Joules [J]
    """
    if T_final > T_sat:
        raise ValueError("Final temperature must be less than or equal to saturated temperature.")
    m_ML = mother_liquor(m_water, T_final) # kg, mass of paracetamol in mother liquor at final temperature
    n_ML = m_ML / (M_PA/1000) # mol, moles of paracetamol in mother liquor at final temperature

    Cp_star = R * B # J/mol.K, Fujiwara's fitted Cp* (225.485 J/mol.K)
    Q_ML = n_ML * Cp_star * (T_sat-T_final) # J, extra sensible heat of PA dissolved throughout. 

    return Q_ML

def q_cryst(m_water, T_sat, T_final):
    """
    Crystallisation heat energy (Q, in Joules) released by the crystallisation of paracetamol from saturated temperature cooled to final temperature, 
    ΔH is taken at T_sat because it pairs with the  solid Cp in q_pa (Route A 06. p6). Seed is excluded from product (added, not produced).
    Warns via product module when T_final < 293.15 K
    
    Parameters
    ----------
    m_water : float, Mass of water in kg [kg]
    T_sat : float, Saturated temperature in Kelvin [K]
    T_final : float, Final temperature in Kelvin [K]

    Returns
    -------
    float, Heat energy released by the crystallisation of paracetamol in Joules [J]
    """
    n_cryst = product(m_water, T_sat, T_final) / (M_PA/1000) # mol, moles of paracetamol (seed excluded, 03 p.2)
    Q_Cryst = n_cryst*delta_H(T_sat) # J, enthalpy of crystallisation at T_sat 

    return Q_Cryst

def q_jacket(m_water, m_pa_kg, m_shell, T_sat, T_final):
    """
    Calculates the total heat energy (Q, in Joules) that must be removed by the jacket to cool the batch from saturated temperature 
    to final temperature, by summing the heat energy of water, stainless steel shell, paracetamol, mother liquor correction, and crystallisation.
    Route A (06 Path Consistency):  ΔH at T_sat paired with solid Cp + ML correction.
    Warns when T_final < 293.15 K (20 °C) due to q_ml_correction and q_cryst.

    Parameters
    ----------
    m_water : float, Mass of water in kg [kg]
    m_pa_kg : float, Mass of paracetamol in kg [kg]
    m_shell : float, Mass of stainless steel shell in kg [kg]
    T_sat : float, Saturated temperature in Kelvin [K]
    T_final : float, Final temperature in Kelvin [K]

    Returns
    -------
    float, Total heat energy that must be removed by the jacket in Joules [J]
    """
    Q_Jacket = ((q_water(m_water, T_sat, T_final)) +
    (q_shell(m_shell, T_sat, T_final)) + 
    (q_pa(m_pa_kg, T_sat, T_final)) + 
    (q_ml_correction(m_water, T_sat, T_final)) + 
    (q_cryst(m_water, T_sat, T_final))
    )
    
    return Q_Jacket
