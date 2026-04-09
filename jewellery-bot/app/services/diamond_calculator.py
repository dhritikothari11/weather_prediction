"""
Diamond Price Calculator
Implements a simplified Rapaport-like price model.

Real Rapaport prices require a subscription. This model provides realistic
estimates using well-known price relationships and adjustments.

Formula:
  Base price = Rapaport_table[color][clarity] × carat
  Adjusted price = base_price × cut_multiplier × carat_size_multiplier
"""
from dataclasses import dataclass
from typing import Optional


# Simplified Rapaport price table ($/ct at 1ct reference point)
# Source: publicly known price ranges as of 2024
# Rows: Color (D→J), Cols: Clarity (FL→I1)
RAPAPORT_TABLE: dict[str, dict[str, float]] = {
    "D": {"FL": 12500, "IF": 11500, "VVS1": 10000, "VVS2": 9200, "VS1": 8000, "VS2": 7000, "SI1": 5500, "SI2": 4000, "I1": 2500},
    "E": {"FL": 11000, "IF": 10200, "VVS1": 9000,  "VVS2": 8200, "VS1": 7200, "VS2": 6200, "SI1": 5000, "SI2": 3600, "I1": 2200},
    "F": {"FL": 10000, "IF": 9200,  "VVS1": 8200,  "VVS2": 7500, "VS1": 6500, "VS2": 5600, "SI1": 4500, "SI2": 3200, "I1": 2000},
    "G": {"FL": 8500,  "IF": 7800,  "VVS1": 7000,  "VVS2": 6400, "VS1": 5600, "VS2": 4800, "SI1": 3800, "SI2": 2800, "I1": 1700},
    "H": {"FL": 7200,  "IF": 6600,  "VVS1": 5800,  "VVS2": 5200, "VS1": 4600, "VS2": 3900, "SI1": 3100, "SI2": 2300, "I1": 1400},
    "I": {"FL": 5800,  "IF": 5200,  "VVS1": 4600,  "VVS2": 4100, "VS1": 3600, "VS2": 3000, "SI1": 2400, "SI2": 1800, "I1": 1100},
    "J": {"FL": 4500,  "IF": 4000,  "VVS1": 3500,  "VVS2": 3100, "VS1": 2700, "VS2": 2200, "SI1": 1800, "SI2": 1300, "I1":  900},
}

# Cut grade multipliers
CUT_MULTIPLIERS = {
    "Excellent":  1.15,
    "Very Good":  1.05,
    "Good":       1.00,
    "Fair":       0.88,
    "Poor":       0.72,
}

# Carat size multipliers (larger stones are rarer, command a premium)
def carat_multiplier(carat: float) -> float:
    if carat < 0.5:   return 0.70
    if carat < 0.70:  return 0.80
    if carat < 0.90:  return 0.90
    if carat < 1.00:  return 0.95
    if carat < 1.25:  return 1.00
    if carat < 1.50:  return 1.10
    if carat < 2.00:  return 1.20
    if carat < 2.50:  return 1.35
    if carat < 3.00:  return 1.55
    return 1.75


class DiamondCalculator:

    def estimate(
        self,
        carat: float,
        cut: str,
        color: str,
        clarity: str,
    ) -> str:
        """Return formatted price estimate string."""
        color = color.upper()
        clarity = clarity.upper()
        cut = cut.title()

        # Validate inputs with fallbacks
        if color not in RAPAPORT_TABLE:
            color = "G"
        if clarity not in RAPAPORT_TABLE["D"]:
            clarity = "VS1"
        cut_mult = CUT_MULTIPLIERS.get(cut, 1.0)
        size_mult = carat_multiplier(carat)

        # Base price per carat from table
        price_per_carat = RAPAPORT_TABLE[color][clarity]

        # Apply carat weight (non-linear: price/ct × ct²⁰⁻³⁰ relationship)
        # Simplified: total = price_per_ct × carat × size_multiplier
        total_usd = price_per_carat * carat * cut_mult * size_mult

        # INR conversion (approximate, jewellers prefer INR)
        usd_to_inr = 84.0
        total_inr = total_usd * usd_to_inr

        # Grade descriptions for jeweller context
        clarity_desc = {
            "FL":   "Flawless — rarest grade",
            "IF":   "Internally Flawless",
            "VVS1": "Very Very Slightly Included 1",
            "VVS2": "Very Very Slightly Included 2",
            "VS1":  "Very Slightly Included 1",
            "VS2":  "Very Slightly Included 2",
            "SI1":  "Slightly Included 1 — visible under loupe",
            "SI2":  "Slightly Included 2 — may be visible to eye",
            "I1":   "Included — inclusions visible to naked eye",
        }.get(clarity, clarity)

        return (
            f"💎 *Diamond Price Estimate*\n"
            f"━━━━━━━━━━━━━━━━━━\n"
            f"⚖️ Carat:   {carat}ct\n"
            f"✂️ Cut:     {cut}\n"
            f"🎨 Color:   {color}\n"
            f"🔬 Clarity: {clarity}\n"
            f"   _{clarity_desc}_\n"
            f"━━━━━━━━━━━━━━━━━━\n"
            f"💵 Est. price:  *${total_usd:,.0f} USD*\n"
            f"🇮🇳 In INR:     *₹{total_inr:,.0f}*\n"
            f"━━━━━━━━━━━━━━━━━━\n"
            f"📌 _This is a Rapaport-based estimate._\n"
            f"_Actual market price may vary ±15–25%_\n"
            f"_based on fluorescence, shape & lab cert._"
        )
