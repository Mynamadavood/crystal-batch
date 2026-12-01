"""
The three cooling profiles for the Jacket Duty (Q(T)): Linear, Natural and Cubic.

"""

import numpy as np


BATCH_TIME_S = 21600 # s (6 hr), default batch time
T_COOLANT = 283.15  # K (10 °C), chilled water coolant temperature


# --- linear_T(t, T_sat, T_final,t_batch) ----------------------------------------------
def linear_T(t,T_sat,T_final,t_batch=BATCH_TIME_S):
    """Models the linear cooling profile of the batch with a chosen batch time, and the saturated and final temperatures. 
    The linear profile is defined as T(t) = T_SAT -t*(T_SAT-T_FINAL)/(BATCH_TIME_S)

    Parameters
    ----------
    t: float, Time in seconds [s]
    T_sat : float, Saturated temperature in Kelvin [K]
    T_final : float, Final temperature in Kelvin [K]
    t_batch : float, Batch time in seconds [s]

    Returns
    -------
    float, Temperature at time t in Kelvin [K]
    """
    if t < 0 or t > t_batch:
        raise ValueError("Time must be between 0 and the batch time (t_batch).")

    T_linear = T_sat - t * ((T_sat-T_final)/t_batch)

    return T_linear


# --- cubic_T(t, T_sat, T_final,t_batch) ----------------------------------------------
def cubic_T(t,T_sat,T_final,t_batch=BATCH_TIME_S):
    """Models the cubic cooling profile of the batch with a chosen batch time, and the saturated and final temperatures. 
    The cubic profile is defined as T(t) = T_SAT - (T_SAT-T_FINAL) * (t/t_batch) ** 3
    
    Parameters
    ----------
    t:float, Time in seconds [s]
    T_sat : float, Saturated temperature in Kelvin [K]
    T_final : float, Final temperature in Kelvin [K]
    t_batch : float, Batch time in seconds [s]

    Returns
    -------
    float, Temperature at time t in Kelvin [K]
    """
    if t < 0 or t > t_batch: 
        raise ValueError("Time must be between 0 and the batch time (t_batch).")

    T_cubic = T_sat - (T_sat-T_final) * (t/t_batch) ** 3

    return T_cubic

# --- natural_T(t, T_sat, T_final,t_batch,T_coolant) ----------------------------------------------
def natural_T(t,T_sat,T_final,t_batch=BATCH_TIME_S,T_coolant=T_COOLANT):
    """Models the natural cooling profile of the batch with a chosen coolant temperature, batch time and the saturated and final temperatures.
    The natural profile is defined as T(t) = T_COOLANT + (T_SAT-T_COOLANT) * exp(-t/tau), where tau is the time constant: tau = t_batch / ln((T_SAT - T_COOLANT / T_FINAL - T_COOLANT))
    
    Parameters
    ----------
    t: float, Time in seconds [s]
    T_sat : float, Saturated temperature in Kelvin [K]
    T_final : float, Final temperature in Kelvin [K]
    t_batch : float, Batch time in seconds [s]
    T_coolant : float, Coolant temperature in Kelvin [K]

    Returns
    -------
    float, Temperature at time t in Kelvin [K]
    """
    if t< 0 or t > t_batch:
        raise ValueError("Time must be between 0 and the batch time (t_batch).")
    
    # Calculate the time constant
    if T_coolant >= T_final:
        raise ValueError("Coolant temperature must be less than final temperature.")

    tau = t_batch / np.log((T_sat - T_coolant) / (T_final - T_coolant))

    T_natural = T_coolant + (T_sat - T_coolant) * np.exp(-t/tau)

    return T_natural