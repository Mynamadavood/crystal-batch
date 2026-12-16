"""
Hydraulic calculations for the slurry transfer line on selected 1/2" and 3/4" pipes.
Hand calculations: validation/07_hydraulics_hand.pdf (page refs in each docstring).

"""

import numpy as np

EPS_STEEL = 4.6e-5  # m, commercial steel absolute roughness, Sinnott (2005), Chemical Engineering Design 4th ed., Table 5.2, p.203 (07 p.8)
G = 9.81  # m/s², standard gravity
# --- velocity(Q,D) ----------------------------------------------

def velocity(Q,D):
    """
    Calculates the mean flow velocity of the slurry in the pipe based on the volumetric flow rate, Q (m³/s) and the inner diameter of the pipe, D (m).
    The velocity is calculated using the formula: u = 4Q/(πD²)
    Hand calc: 07 p.6 (1/2", 2.056 m/s), p.7 (3/4", 1.162 m/s).

    Parameters
    ----------
    Q : float, Volumetric flow rate in cubic meters per second [m³/s]
    D : float, Inner diameter of the pipe in meters [m]

    Returns
    -------
    float, Velocity of the slurry in the pipe in meters per second [m/s]
    """
    if Q < 0 or D <= 0:
        raise ValueError("Volumetric flow rate must be non-negative and diameter must be positive.")

    u = 4*Q/(np.pi*D**2)

    return u

# --- Reynolds_number(rho,u,D,mu) ----------------------------------------------
def reynolds(rho,u,D,mu):
    """
    Calculates the Reynolds number for the slurry flow, to determine flow pattern. 
    Based on pipe diameter, D (m), slurry density, rho (kg/m³), mean flow velocity, u (m/s) and dynamic viscosity, mu (Pa.s).
    The Reynolds number is calculated using the formula: Re = ρuD/μ
    Hand calc: 07 p.9 (1/2", 2.86e4), p.25 (3/4", 2.15e4).

    Parameters
    ----------
    rho : float, Density of the slurry in kilograms per cubic meter [kg/m³]
    u : float, Mean flow velocity of the slurry in meters per second [m/s]
    D : float, Inner diameter of the pipe in meters [m]
    mu : float, Dynamic viscosity of the slurry in Pascal-seconds [Pa.s]

    Returns
    -------
    float, Reynolds number (dimensionless)
    """
    if rho <= 0 or u < 0 or D <= 0 or mu <= 0:
        raise ValueError("Density, diameter and viscosity must be positive, and velocity must be non-negative.")

    Re = rho*u*D/mu


    return Re

#--- friction_factor(Re,D,eps) ----------------------------------------------
def friction_factor(Re,D,eps):
    """
    Calculates the Darcy-Weisbach friction factor for the slurry flow in the pipe, based on the Reynolds number, Re (dimensionless), inner diameter of the pipe, D (m), and absolute roughness of the pipe, eps (m).
    Utilises the Colebrook-White equation for turbulent flow (Re > 4000) and the Haaland equation as a check for f.
    Colebrook-White equation: 1/sqrt(f) = -2.0*log10((eps/(3.7*D)) + (2.51/(Re*sqrt(f)))), Colebrook (1939) J. ICE 11, 133–156
    Haaland equation: 1/sqrt(f) = -1.8*log10((eps/(3.7*D))^1.11 + (6.9/Re)),  Haaland (1983) J. Fluids Eng. 105, 89–90.
    Hand calc: 07 p.10 (1/2", f = 0.0300), p.26 (3/4", f = 0.0298).

    Parameters
    ----------
    Re : float, Reynolds number (dimensionless)
    D : float, Inner diameter of the pipe (m)
    eps : float, Absolute roughness of the pipe (m)

    Returns
    -------
    float, Darcy-Weisbach friction factor (dimensionless)
    """
    if Re <= 0 or D <= 0 or eps < 0:
        raise ValueError("Reynolds number and diameter must be positive, and roughness must be non-negative.")
    if Re < 4000:
        raise ValueError("Reynolds number must be greater than 4000 for turbulent flow.")

    # Haaland start for x = 1/sqrt(f)

    x = -1.8 * np.log10((eps/(3.7*D))**1.11 + (6.9/Re))

    for _ in range(50):
        x_new = -2.0*np.log10((eps/(3.7*D)) + (2.51*x/Re))
        if abs(x_new - x) < 1e-6:
            return 1/(x_new**2)
        x = x_new
    raise RuntimeError("Friction factor did not converge after 50 iterations.")



#--- pressure_drop(Q, D, L, dz, sum_K, rho, mu, eps, g) ----------------------------------------------
def pressure_drop(Q, D, L, dz, sum_K, rho, mu, eps=EPS_STEEL, g=G):
    """
    Calculates the total pressure drop in the slurry transfer line by summing the friction, static and fittings terms. 
    The pressure drop is calculated using the Darcy-Weisbach equation for frictional losses, the hydrostatic pressure for static losses, and the K method for fittings losses.

    Friction Term: ΔP_friction = f * (L/D) * (ρu²/2)
    Static Term: ΔP_static = ρgΔz
    Fittings Term: ΔP_fittings = K * (ρu²/2), where K is the sum of the loss coefficients for the fittings in the pipe.
    Hand calc: 07 p.11–14 (1/2", 70.7 kPa), p.27–28 (3/4", 32.75 kPa); ΣK = 5.0 from Sinnott Table 5.3 (07 p.11).

    Parameters
    ----------
    Q : float, Volumetric flow rate of the slurry in cubic meters per second [m³/s]
    D : float, Inner diameter of the pipe in meters [m]
    L : float, Length of the pipe in meters [m]
    dz : float, Change in elevation of the pipe in meters [m]
    sum_K : float, Sum of the loss coefficients for the fittings [dimensionless]
    rho : float, Density of the slurry in kilograms per cubic meter [kg/m³]
    mu : float, Dynamic viscosity of the slurry in Pascal-seconds [Pa.s]
    eps : float, Absolute roughness of the pipe in meters [m]
    g : float, Acceleration due to gravity in meters per second squared [m/s²]

    Returns
    -------
    dict, "total", "friction", "static", and "fittings" pressure drops in the slurry transfer line in Pascals [Pa]

    """
    if L <= 0 or sum_K < 0:
        raise ValueError("Pipe length must be positive and sum of loss coefficients must be non-negative.")
    u = velocity(Q,D)
    Re = reynolds(rho,u,D,mu)
    f = friction_factor(Re,D,eps)

    q = 0.5 * rho * u ** 2
    delta_P_friction = f * (L/D) * q

    delta_P_static = rho * g * dz

    delta_P_fittings = sum_K * q

    return {
        "friction": delta_P_friction,
        "static": delta_P_static,
        "fittings": delta_P_fittings,
        "total" : delta_P_friction + delta_P_static + delta_P_fittings
    }


#--- head_loss(delta_P, rho, g) ----------------------------------------------
def head_loss(delta_P, rho, g=G):
    """
    Calculates the head loss in the slurry transfer line based on the total pressure drop, density of the slurry and acceleration due to gravity.
    Head loss is calculated using the formula: h = ΔP/(ρg)
    Hand calc: 07 p.15 (1/2", 7.18 m), p.29 (3/4", 3.32 m).

    Parameters
    ----------
    delta_P : float, Total pressure drop in the slurry transfer line in Pascals [Pa]
    rho : float, Density of the slurry in kilograms per cubic meter [kg/m³]
    g : float, Acceleration due to gravity in meters per second squared [m/s²]
    
    Returns
    -------
    float, Head loss in the slurry transfer line in meters [m]
    """

    if  rho <= 0 or g <= 0:
        raise ValueError("Density and gravity must be positive.")

    h = delta_P/(rho*g)

    return h

#--- durand_velocity(D, S_RATIO, F_L) ----------------------------------------------
def durand_velocity(D, S_RATIO, F_L):
    """
    Calculates the Durand velocity for the slurry flow in the pipe based on the inner diameter of the pipe, D (m), the S ratio (dimensionless) and the Froude number, F_L (dimensionless).
    Durand Velocity is calculated using the formula:  V_D = F_L * sqrt(2g * D * (S_RATIO - 1))
    Hand calc: 07 p.21–22 (F_L = 1.55: 1/2" 0.459, 3/4" 0.529 m/s), p.36 (pipe-size corrected F_L = 1.815: 0.620 m/s).
    
    Parameters
    ----------
    D : float, Inner diameter of the pipe in meters [m]
    S_RATIO : float, S ratio (dimensionless)
    F_L : float, Durand Coefficient (dimensionless)

    Returns
    -------
    float, Durand velocity in meters per second [m/s]
    """

    if D <= 0 or S_RATIO <= 1.0 or F_L <= 0:
        raise ValueError("Diameter and Durand Coefficient must be positive. S ratio must be greater than 1.0.")

    V_D = F_L * (2 * G * D * (S_RATIO - 1)) ** 0.5

    return V_D