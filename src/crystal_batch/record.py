"""
Generates a HTML record of the batch crystallisation process by calling functions from the balance module, and other relevant modules. The HTML record includes charge, product, mother liquor, and recovery numbers.
Uses python -m crystal_batch.record --profile cubic --out examples/batch_record_cubic.html.
Verification from hand calculations in validation/03_mass_balance_hand.pdf p.1-2, at 50->15 °C.
"""
import argparse, datetime
import numpy as np
from pathlib import Path
from .balance import dissolved, mother_liquor, product, recovery
from . import profiles, hydraulics, energy

# CONSTANTS
M_WATER = 350.0  # kg, mass of water in the batch, 03 p.1.
M_SEED = 0.5  # kg, mass of seed added to the batch, 03 p.1.
M_SHELL = 89.76 #kg, Wetted 316L shell 04 p.6
M_PA_KG = 12.54 # kg (12.04 dissolved + 0.5 seed), mass of paracetamol in the batch, 04 p.2
A_JACKET = 2.244 # m², wetted area at 70% fill, H/D = 1.2 assumed (04 p.6; 08 J2: full coverage assumed) 
U_ASSUMED = 300.0  #  W/m²K, jacketed vessel, water–aqueous (Sinnott 2005, Table 12.1, p.654; range 200–500, 08 p.11)
UA = A_JACKET * U_ASSUMED  # 673.2, W/K, jacket conductance, 08 p.11
T_SAT = 323.15  # K, saturated temperature (50 °C)
T_FINAL = 288.15  # K, final temperature (15 °C) - 15 °C is below the Fujiwara fit range, so it warns (05 p.1 / test_balance.py)
DOC_NO = "BR-PA-001" # illustrative batch-record number (not a controlled document)
DOC_VERSION = "0.1" #draft ; bump when the record layout or numbers change
BATCH_ID = "PA-2026-001"            # illustrative batch ID
PRODUCT_FORM = "Paracetamol (Form I)"    # product name; Form I per Xu et al. (2006) data used in energy.py
VESSEL = 500 # 500L jacketed vessel,316L, (04 p.6, H/D = 1.2)
PIPE_ID = 0.02096 # m, 3/4" pipe ID Sch 40S, (ASME B36.19M, 2004)
Q_TRANSFER = 4.01e-4 # m³/s , 07 p.4
L_LINE = 10.0 # m, line length, Hydraulics.md §12 A3
DZ_LINE = 2.0 # m, vertical rise, Hydraulics.md §12 A3
SUM_K = 5.0 # Dimensionless, fittings loss coefficients, Sinnott Table 5.3 (07 p.11).
RHO_SLURRY = 1004.46 # kg/m³, Hydraulics.md §1d
MU_SLURRY = 1.1376E-3 # Pa·s, NIST, water at 15 °C
F_L = 1.815 # corrected Durand coefficient, Durand & Condolios (1952) via Miedema (2016) §6.27.3; 07 p.36.
S_RATIO = 1282 / 999.1 # ρ_s/ρ_w: Espeau 2005 (1282) / NIST water 15 °C (999.1); Hydraulics.md A2.
N2_MARGIN = 1.5 # Design margin A12, 07 p.39

PAGE =  """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>Batch Record</title>
</head>
<body>
{body}
</body>
</html>"""

PROFILES = ["linear", "cubic", "natural"]  # profile options for the HTML record

# --- _duty_curve(profile)------------------------------------------------------
def _duty_curve(profile):
    """
    Generates the duty curve of the jacketed vessel based off chosen profile. 
    Sampling at 1 s increments for 6 hours (21601 points), fine grid as np.gradient is inaccurate on 13-point setpoint grid; callers slice every 1800 s.

    Returns
    -------
    tuple (t, q_dot): t in s (21601 points, 1 s increments), q_dot in W
    
    """
    fn = getattr(profiles, f"{profile}_T")

    t = np.arange(0, profiles.BATCH_TIME_S + 1, 1)  # seconds, 6 hours at 1 s increments

    q_dot = profiles.duty(t, fn, M_WATER, M_PA_KG, M_SHELL, T_SAT, T_FINAL)  # W, duty curve

    return t, q_dot



# --- _charge() ------------------------------------------------------
def _charge():
    """
    Charge section of the HTML record : water, seed and PA dissolved at T_sat (03 p.1).

    """
    charge = dissolved(M_WATER, T_SAT)  # kg, 03 p.1
    return f"""
    <section>
    <h2>Charge</h2>
    <p>Water: {M_WATER:.1f} kg</p>
    <p>Seed: {M_SEED:.1f} kg</p>
    <p>PA dissolved: {charge:.3f} kg</p>
    </section>
    """

# --- yield() ------------------------------------------------------
def _yield():
    """
    Yield section of the HTML record : mother liquor, product, and recovery.

    """
    ml = mother_liquor(M_WATER, T_FINAL)  # kg, 05 p.1
    prod = product(M_WATER, T_SAT, T_FINAL)  # kg, 03 p.2
    recov = recovery(M_WATER, T_SAT, T_FINAL)  # fraction, 03 p.2

    return f"""
    <section>
    <h2>Yield</h2>
    <p>Mother Liquor: {ml:.3f} kg</p>
    <p>Product Mass: {prod:.3f} kg</p>
    <p>Recovery: {recov:.1%}</p>
    </section>
    """

# --- header() ------------------------------------------------------
def _header(profile):
    """
    Header section of the HTML record : product, batch ID, profile, document number, version, and timestamp.

    Parameters
    ----------
    profile : str, Profile option for the HTML record. Must be one of "linear", "cubic", or "natural".
    """
    date = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    return f"""
    <header>
    <h1>Batch Record</h1>
    <p>Document Number: {DOC_NO}</p>
    <p>Version: {DOC_VERSION}</p>
    <p>Date: {date}</p>
    <p>Batch ID: {BATCH_ID}</p>
    <p>Product Form: {PRODUCT_FORM}</p>
    <p>Profile: {profile}</p>
    </header>
    """
# --- _footer() ------------------------------------------------------
def _footer():
    """
    Footer section of the HTML record : Disclaimer 

    """
    return f"""
    <footer>
   <p>Illustrative training document — not a controlled GMP record.</p>
    </footer>
    """

# --- _equipment() ------------------------------------------------------
def _equipment():
    """
    Equipment section of the HTML record including: Vessel volume, Jacket area, overall U, transfer line and method
    """
    return f"""
    <section>
    <h2>Equipment</h2>
    <p>Vessel: {VESSEL:.0f} L jacketed, 316L stainless.</p>
    <p>Jacket Area: {A_JACKET:.3f} m²</p>
    <p>Overall Heat Transfer Coefficient: {U_ASSUMED:.0f} W/m²K (assumed)</p>
    <p>Transfer line: ¾" Sch 40S, ID {PIPE_ID*1000:.2f} mm</p>
    <p>Transfer Method: N₂ Pressure Transfer</p>
    </section>

    """

# --- _setpoints(profile, t, q_dot) ------------------------------------------------------
def _setpoints(profile, t, q_dot):
    """
    Setpoint table: time (h), T (°C), duty Q̇ (W), jacket capacity UA·(T − T_cool) (W), PASS/FAIL, operator sign-off. 13 rows, 0–6 h every 0.5 h.
    """
    t_s = t[::1800] # s, 30 minute sampling
    q_s = q_dot[::1800] # W: duty, same 30 minute sampling

    fn = getattr(profiles, f"{profile}_T")

    T_s = np.array([fn(t_i, T_SAT, T_FINAL) for t_i in t_s]) #K, set point at each time sampled.
    
    cap_s = UA * (T_s - profiles.T_COOLANT)

    rows = []

    for t_i, T_i, q_i, cap_i in zip(t_s,T_s,q_s,cap_s):
        status = "PASS" if q_i <= cap_i else "FAIL"
        rows.append(f"<tr><td>{t_i/3600:.1f}</td><td>{T_i - 273.15:.1f}</td><td>{q_i:.0f}</td><td>{cap_i:.0f}</td><td>{status}</td><td></td></tr>")
    table_rows = "".join(rows)

    note = "<p>Final 18 min exceed jacket capacity at U = 300 W/m²K; constrained cubic recommended (+8.5 minute penalty); see validation 08 p.15-18.</p>" if profile == "cubic" else ""

    return f"""
    <section>
    <h2>Setpoints</h2>
    <table>
    <tr><th>Time (h)</th><th>T setpoint (°C)</th><th>Duty Q̇ (W)</th><th>Capacity UA·(T − T_cool) (W)</th><th>PASS/FAIL</th><th>Operator / Time</th></tr>
    {table_rows}
    </table>
    {note}
    </section>
    """

# --- _transfer() ------------------------------------------------------
def _transfer():
    """
    Hydraulic transfer section of HTML:  ¾" line ΔP, N₂ overpressure, velocity vs Durand (07 p.27–28, 36, 39)
    """
    dp = hydraulics.pressure_drop(Q_TRANSFER, PIPE_ID, L_LINE, DZ_LINE, SUM_K, RHO_SLURRY, MU_SLURRY)
    dp_total = dp["total"] # Pa
    p_n2 = dp_total * N2_MARGIN / 1e5 # converting Pa to barg

    u = hydraulics.velocity(Q_TRANSFER, PIPE_ID)
    v_d = hydraulics.durand_velocity(PIPE_ID, S_RATIO, F_L) 

    margin = u/v_d  

    return f"""
    <section>
    <h2>Transfer</h2>
    <p>Total pressure drop: {dp_total/1e3:.1f} kPa</p>
    <p> N₂ overpressure (1.5 × ΔP): {p_n2:.2f} barg</p>
    <p>Pipe velocity: {u:.3f} m/s</p>
    <p>Durand velocity: {v_d:.3f} m/s</p>
    <p>Deposition margin: {margin:.2f}×</p>
    </section>
    """

# --- _duties(t, q_dot) ------------------------------------------------------
def _duties(t, q_dot):
    """
    Jacket duty section of HTML: Jacket duty total from energy.q_jacket (04 p.9-10) and peak from duty curve with its time.
    """ 
    q_total = energy.q_jacket(M_WATER, M_PA_KG, M_SHELL, T_SAT, T_FINAL) #J, jacket duty (04, p.9-10.)
    i = np.argmax(q_dot) # index, where on the duty curve it lies.
    q_peak = q_dot[i] #W, peak duty
    t_peak = t[i] / 3600 # t in hours, time of peak duty 6.0 for cubic.

    return f"""
    <section>
    <h2>Jacket Duty</h2>
    <p>Total jacket duty: {q_total / 1e6:.2f} MJ</p>
    <p>Peak duty: {q_peak:.0f} W at {t_peak:.2f} h</p>
    </section>
    """


# --- generate(profile) ------------------------------------------------------
def generate(profile):
    """
    Generates a HTML record of the batch crystalisation process by calling functions from the balance module.
    
    Parameters
    ----------
    profile : str, Profile option for the HTML record. Must be one of "linear", "cubic", or "natural".

    Returns
    -------
    str, Self-contained HTML batch record.
    """

    if profile not in PROFILES:
        raise ValueError(f"Invalid profile option {profile!r}. Must be one of {PROFILES}.")

    t, q_dot = _duty_curve(profile)

    # Generate HTML content
    sections = [_header(profile), _charge(), _yield(), _equipment(), _setpoints(profile, t, q_dot), _duties(t, q_dot), _transfer(),
                _footer()]
    return PAGE.format(body="\n".join(sections))

#--- main() ------------------------------------------------------
def main():
    """
    Main function to generate the HTML batch record based on command-line arguments.
    """
    parser = argparse.ArgumentParser(description="Generate a HTML batch record for paracetamol crystallisation.")
    parser.add_argument("--profile", type=str, choices=PROFILES, default="cubic",
                        help="Profile option for the HTML record. Must be one of 'linear', 'cubic', or 'natural'. Default is 'cubic'.")
    parser.add_argument("--out", type=str, default="batch_record.html",
                        help="Output file path for the generated HTML record. Default is 'batch_record.html'.")

    args = parser.parse_args()

    # Generate the HTML record
    html_content = generate(args.profile)

    # Write to the specified output file
    output_path = Path(args.out)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(html_content, encoding="utf-8")
    print(f"Batch record generated and saved to {output_path.resolve()}")
if __name__ == "__main__":
    main()

