"""
Generates a HTML record of the batch crystallisation process by calling functions from the balance module, and other relevant modules. The HTML record includes charge, product, mother liquor, and recovery numbers.
Uses python -m crystal_batch.record --profile cubic --out examples/batch_record_cubic.html.
Verification from hand calculations in validation/03_mass_balance_hand.pdf p.1-2, at 50->15 °C.
"""
import argparse, datetime
from pathlib import Path
from .balance import dissolved, mother_liquor, product, recovery

# CONSTANTS
M_WATER = 350.0  # kg, mass of water in the batch, 03 p.1.
M_SEED = 0.5  # kg, mass of seed added to the batch, 03 p.1.
A_JACKET = 2.244 # m², wetted area at 70% fill, H/D = 1.2 assumed (04 p.6; 08 J2: full coverage assumed) 
U_ASSUMED = 300.0  #  W/m²K, jacketed vessel, water–aqueous (Sinnott 2005, Table 12.1, p.654; range 200–500, 08 p.11)
T_SAT = 323.15  # K, saturated temperature (50 °C)
T_FINAL = 288.15  # K, final temperature (15 °C) - 15 °C is below the Fujiwara fit range, so it warns (05 p.1 / test_balance.py)
DOC_NO = "BR-PA-001" # illustrative batch-record number (not a controlled document)
DOC_VERSION = "0.1" #draft ; bump when the record layout or numbers change
BATCH_ID = "PA-2026-001"            # illustrative batch ID
PRODUCT_FORM = "Paracetamol (Form I)"    # product name; Form I per Xu et al. (2006) data used in energy.py
VESSEL = 500 # 500L jacketed vessel,316L, (04 p.6, H/D = 1.2)
PIPE_ID = 0.02096 # m, 3/4" pipe ID Sch 40S, (ASME B36.19M, 2004)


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

    # Generate HTML content
    sections = [_header(profile), _charge(), _yield(), _equipment(), _footer()]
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

