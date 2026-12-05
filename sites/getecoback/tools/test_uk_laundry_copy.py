from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_uk_opportunities import localize_laundry_copy
html = (Path(__file__).resolve().parents[1] / "site/en/guide/dehumidifier-drying-clothes-cost.html").read_text()
gbp, eur = chr(163), chr(8364)
assert eur not in html
assert "EUR 0." not in html
for old in ["6.0 ct", "9.0 ct", "15.0 ct"]: assert old not in html
for expected in [f"costs {gbp}0.70 at {gbp}0.35/kWh", f"{gbp}0.35/kWh = {gbp}0.45", f"<strong>{gbp}0.30/kWh</strong>", f"<td>6.0p</td><td>{gbp}0.36</td><td>{gbp}4.32</td>", f"<td>9.0p</td><td>{gbp}0.54</td><td>{gbp}6.48</td>", f"<td>15.0p</td><td>{gbp}0.90</td><td>{gbp}10.80</td>", f"The {gbp}0.30 used above is a round number"]: assert expected in html, expected
assert html.count(f"costs {gbp}0.70 at {gbp}0.35/kWh") == 2
assert localize_laundry_copy(html) == html
print("test_uk_laundry_copy: OK")
