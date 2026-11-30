"""Frontend schema adapter for the deterministic Jyotish report."""
from .advanced_rule_interpretation import generate_complete_report as _generate
from .prediction_outlook import add_prediction_outlook
from .rule_interpretation import PLANET_BN, SIGN_BN, HOUSE_BN


def generate_complete_report(chart, language="en"):
    report = _generate(chart, language)
    data = report["data"]
    asc = chart.get("ascendant", {})
    moon = next((p for p in chart.get("planets", []) if p.get("name") == "Moon"), {})
    data["chart_foundation"] = (
        f"লগ্ন {SIGN_BN.get(asc.get('sign'), asc.get('sign'))}; জন্মরাশি "
        f"{SIGN_BN.get(moon.get('sign'), moon.get('sign'))}।"
        if language == "bn" else
        f"Ascendant {asc.get('sign')}; Moon sign {moon.get('sign')}."
    )
    d9 = chart.get("charts", {}).get("D9", {})
    d10 = chart.get("charts", {}).get("D10", {})
    data["divisional_chart_analysis"] = (
        f"নবাংশ লগ্ন {SIGN_BN.get(d9.get('ascendant_sign'), d9.get('ascendant_sign'))}; "
        f"দশমাংশ লগ্ন {SIGN_BN.get(d10.get('ascendant_sign'), d10.get('ascendant_sign'))}। "
        "পূর্ণ বিভাগীয় গ্রহবল এখনও নির্ণীত হয়নি।"
        if language == "bn" else
        f"Navamsha ascendant {d9.get('ascendant_sign')}; Dashamsha ascendant {d10.get('ascendant_sign')}. "
        "Complete varga dignity synthesis is not yet scored."
    )
    for item in data.get("strengths_and_challenges", []):
        item["theme"] = item.get("planet", item.get("theme", "Planet"))
        item["interpretation"] = item.get("assessment", item.get("interpretation", ""))
        item["supporting_factors"] = item.get("dignity", "")
        item["balancing_factors"] = item.get("functional_role", {}).get("role", "mixed") if isinstance(item.get("functional_role"), dict) else item.get("functional_role", "")
    data["yoga_observations"] = [x.get("interpretation", str(x)) if isinstance(x, dict) else x for x in data.get("yoga_observations", [])]
    for item in data.get("timing_outlook", []):
        md = item.get("mahadasha", "")
        ad = item.get("antardasha", "")
        item["period"] = f"{PLANET_BN.get(md, md)} / {PLANET_BN.get(ad, ad)}" if language == "bn" else f"{md} / {ad}"
        snapshot = item.get("transit_snapshot", {})
        jupiter = snapshot.get("Jupiter", {})
        saturn = snapshot.get("Saturn", {})
        if language == "bn":
            j_text = f"বৃহস্পতি {SIGN_BN.get(jupiter.get('sign'), jupiter.get('sign'))} রাশিতে, {HOUSE_BN.get(jupiter.get('house'), jupiter.get('house'))} ভাবে" if jupiter else ""
            s_text = f"শনি {SIGN_BN.get(saturn.get('sign'), saturn.get('sign'))} রাশিতে, {HOUSE_BN.get(saturn.get('house'), saturn.get('house'))} ভাবে" if saturn else ""
            basis = item.get("combined_basis", item.get("basis", "দশা ও গোচরের প্রাথমিক সমন্বিত বিচার"))
            item["interpretation"] = f"{item.get('area','')} — {basis}। {j_text}; {s_text}। এটি সম্ভাব্য সময়পর্ব, নিশ্চিত ঘটনা নয়।"
        else:
            basis = item.get("combined_basis", item.get("basis", "Traditional period activation; not a guaranteed event."))
            item["interpretation"] = f"{item.get('area','')} — {basis}. Jupiter: {jupiter.get('sign')} sign, house {jupiter.get('house')}; Saturn: {saturn.get('sign')} sign, house {saturn.get('house')}. Candidate timing only, not a guaranteed event."
        item["dates_basis"] = f"{item.get('start_date_utc','')} – {item.get('end_date_utc','')}"
    data["requested_topic_analysis"] = data.get("requested_topic_analysis", [])
    data["combined_dasha_transit_analysis"] = data.get("combined_dasha_transit_analysis", [])
    transit = data.get("transit_analysis", {})
    positions = transit.get("positions", {})
    if positions:
        if language == "bn":
            trans_text = ", ".join(f"{PLANET_BN.get(name,name)}: {pos.get('sign')} রাশি / {HOUSE_BN.get(pos.get('house'),pos.get('house'))} ভাব" for name, pos in positions.items())
            data["dasha_analysis"] += "\nবর্তমান গোচর: " + trans_text
        else:
            trans_text = ", ".join(f"{name}: {pos.get('sign')} / house {pos.get('house')}" for name, pos in positions.items())
            data["dasha_analysis"] += "\nCurrent sidereal transits: " + trans_text
    # Keep the expanded topic-wise outlook as the single canonical life-area list.
    # The legacy one-house summaries are already represented in house_analysis;
    # retaining them in life_areas would duplicate career, wealth, marriage,
    # health, children and property interpretations.
    data.pop("life_areas", None)
    data["life_areas"] = []
    # Explicit predictions are rule-derived and available before optional AI.
    report = add_prediction_outlook(chart, report, language)

    # Consolidate the older six-topic summaries into the canonical sections.
    # They remain available as supporting evidence, not as duplicate top-level
    # report sections. Marriage remains its own dedicated analysis.
    legacy_topics = data.pop("requested_topic_analysis", [])
    topic_targets = {
        "career": "career_growth",
        "wealth": "wealth_accumulation",
        "health": "health",
        "children": "children",
    }
    canonical = {item.get("key"): item for item in data.get("life_areas", [])}
    for legacy in legacy_topics:
        key = legacy.get("key") if isinstance(legacy, dict) else None
        if key == "marriage":
            data["marriage_analysis"] = legacy
        elif key == "personality":
            data["personality_and_temperament"] = legacy.get(
                "interpretation", data.get("personality_and_temperament", "")
            )
        elif key in topic_targets:
            target = canonical.get(topic_targets[key])
            if target is not None:
                target.setdefault("supporting_analysis", []).append(legacy)

    return report
