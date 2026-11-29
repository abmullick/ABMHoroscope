"""Frontend schema adapter for the deterministic Jyotish report."""
from .advanced_rule_interpretation import generate_complete_report as _generate
from .rule_interpretation import PLANET_BN, SIGN_BN, HOUSE_BN

def generate_complete_report(chart, language="en"):
    report = _generate(chart, language)
    data = report["data"]
    foundation = data["chart_foundation"]
    asc = chart.get("ascendant", {})
    moon = next((p for p in chart.get("planets", []) if p.get("name") == "Moon"), {})
    asc_lord = data["chart_foundation"]["functional_roles"]
    data["chart_foundation"] = (
        f"লগ্ন {SIGN_BN.get(asc.get('sign'), asc.get('sign'))}; জন্মরাশি "
        f"{SIGN_BN.get(moon.get('sign'), moon.get('sign'))}।"
        if language == "bn" else
        f"Ascendant {asc.get('sign')}; Moon sign {moon.get('sign')}."
    )
    d9 = chart.get("charts", {}).get("D9", {})
    d10 = chart.get("charts", {}).get("D10", {})
    data["divisional_chart_analysis"] = (
        f"নবাংশ লগ্ন {d9.get('ascendant_sign')}; দশমাংশ লগ্ন {d10.get('ascendant_sign')}। পূর্ণ বিভাগীয় গ্রহবল এখনও নির্ণীত হয়নি."
        if language == "bn" else
        f"Navamsha ascendant {d9.get('ascendant_sign')}; Dashamsha ascendant {d10.get('ascendant_sign')}. Complete varga dignity synthesis is not yet scored."
    )
    for item in data.get("strengths_and_challenges", []):
        item["theme"] = item.get("planet", item.get("theme", "Planet"))
        item["interpretation"] = item.get("assessment", item.get("interpretation", ""))
        item["supporting_factors"] = item.get("dignity", "")
        item["balancing_factors"] = item.get("functional_role", {}).get("role", "mixed") if isinstance(item.get("functional_role"), dict) else item.get("functional_role", "")
    data["yoga_observations"] = [x.get("interpretation", str(x)) if isinstance(x, dict) else x for x in data.get("yoga_observations", [])]
    for item in data.get("timing_outlook", []):
        item.setdefault("period", f"{item.get('mahadasha','')} / {item.get('antardasha','')}")
        item.setdefault("interpretation", item.get("basis", "Traditional period activation; not a guaranteed event."))
        item.setdefault("dates_basis", f"{item.get('start_date_utc','')} – {item.get('end_date_utc','')}")
    data["requested_topic_analysis"] = data.get("requested_topic_analysis", [])
    data["combined_dasha_transit_analysis"] = data.get("combined_dasha_transit_analysis", [])
    transit = data.get("transit_analysis", {})
    positions = transit.get("positions", {})
    if positions:
        trans_text = ", ".join(f"{name}: {pos.get('sign')} / house {pos.get('house')}" for name, pos in positions.items())
        data["dasha_analysis"] += ("\nবর্তমান গোচর: " if language == "bn" else "\nCurrent sidereal transits: ") + trans_text
    return report
