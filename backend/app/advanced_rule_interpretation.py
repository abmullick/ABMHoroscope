"""Extended deterministic Parashari interpretation rules.

Uses calculated natal placements, whole-sign house lordships, classical
Parashari graha drishti, basic sign dignity, Vimshottari periods and current
sidereal transits. It deliberately does not invent Shadbala/Ashtakavarga scores.
"""
from __future__ import annotations
from datetime import datetime, timezone
from typing import Any
import swisseph as swe

from .rule_interpretation import (
    PLANET_BN, SIGN_BN, HOUSE_BN, SIGN_LORD, _sentence, _house_for_planet,
)

PLANET_IDS = {"Sun":swe.SUN,"Moon":swe.MOON,"Mars":swe.MARS,"Mercury":swe.MERCURY,
              "Jupiter":swe.JUPITER,"Venus":swe.VENUS,"Saturn":swe.SATURN,
              "Rahu":swe.MEAN_NODE}
OWN = {"Sun":{4},"Moon":{3},"Mars":{0,7},"Mercury":{2,5},"Jupiter":{8,11},
       "Venus":{1,6},"Saturn":{9,10}}
EXALT = {"Sun":0,"Moon":1,"Mars":9,"Mercury":5,"Jupiter":3,"Venus":11,"Saturn":6}
DEBIL = {"Sun":6,"Moon":7,"Mars":3,"Mercury":11,"Jupiter":9,"Venus":5,"Saturn":0}
NATURAL_BENEFIC = {"Jupiter","Venus","Mercury","Moon"}
NATURAL_MALEFIC = {"Saturn","Mars","Sun","Rahu","Ketu"}
SPECIAL_ASPECTS = {"Mars":{4,7,8},"Jupiter":{5,7,9},"Saturn":{3,7,10}}
TOPICS = [
 ("ব্যক্তিত্ব ও স্বভাব",1,("Sun","Moon","Mercury"),"personality"),
 ("কর্মজীবন ও পেশা",10,("Sun","Saturn","Mercury"),"career"),
 ("অর্থ ও সঞ্চয়",2,("Jupiter","Venus","Mercury"),"wealth"),
 ("আয় ও লাভ",11,("Jupiter","Mercury","Venus"),"income"),
 ("বিবাহ ও সম্পর্ক",7,("Venus","Jupiter","Moon"),"marriage"),
 ("স্বাস্থ্য ও সুস্থতা",6,("Sun","Moon","Saturn"),"health"),
 ("সন্তান ও সৃজনশীলতা",5,("Jupiter","Moon","Venus"),"children"),
 ("গৃহ ও সম্পত্তি",4,("Moon","Mars","Venus"),"property"),
 ("ভাগ্য ও উচ্চশিক্ষা",9,("Jupiter","Sun","Mercury"),"fortune"),
 ("ব্যয় ও আধ্যাত্মিকতা",12,("Jupiter","Ketu","Saturn"),"spirituality"),
 ("প্রতিযোগিতা ও ঋণ",6,("Mars","Saturn","Mercury"),"competition"),
 ("পরিবর্তন ও উত্তরাধিকার",8,("Saturn","Mars","Ketu"),"transformation"),
]

def _aspect_targets(planet: str, house: int) -> list[int]:
    distances = SPECIAL_ASPECTS.get(planet,{7})
    return [((house + d - 2) % 12) + 1 for d in distances]

def _dignity(name: str, sign_index: int) -> tuple[str,int]:
    if name in EXALT and sign_index == EXALT[name]: return "উচ্চ",2
    if name in DEBIL and sign_index == DEBIL[name]: return "নীচ", -2
    if sign_index in OWN.get(name,set()): return "নিজক্ষেত্র",1
    return "সাধারণ",0

def _transits(chart:dict[str,Any], now:datetime)->dict[str,Any]:
    asc=chart["ascendant"]; asc_idx=int(asc["sign_index"])
    natal={p["name"]:p for p in chart["planets"]}
    jd=swe.julday(now.year,now.month,now.day,now.hour+now.minute/60+now.second/3600)
    positions={}
    for name,pid in PLANET_IDS.items():
        values,_=swe.calc_ut(jd,pid,swe.FLG_SWIEPH|swe.FLG_SIDEREAL|swe.FLG_SPEED)
        lon=float(values[0])%360
        idx=int(lon//30)
        positions[name]={"sign_index":idx,"sign":SIGN_BN.get(("Aries","Taurus","Gemini","Cancer","Leo","Virgo","Libra","Scorpio","Sagittarius","Capricorn","Aquarius","Pisces")[idx]),"degree":round(lon%30,3),"house":((idx-asc_idx)%12)+1,"retrograde":float(values[3])<0}
    rahu_idx=positions["Rahu"]["sign_index"]
    ketu_idx=(rahu_idx+6)%12
    positions["Ketu"]={"sign_index":ketu_idx,"sign":SIGN_BN[("Aries","Taurus","Gemini","Cancer","Leo","Virgo","Libra","Scorpio","Sagittarius","Capricorn","Aquarius","Pisces")[ketu_idx]],"degree":positions["Rahu"]["degree"],"house":((ketu_idx-asc_idx)%12)+1,"retrograde":True}
    support={}
    for name,data in positions.items():
        h=data["house"]
        if name=="Jupiter": support[name]=h in {2,5,7,9,11}
        elif name=="Saturn": support[name]=h in {3,6,10,11}
        elif name=="Mars": support[name]=h in {3,6,10,11}
        else: support[name]=False
    return {"as_of_utc":now.isoformat().replace("+00:00","Z"),"system":"Lahiri sidereal; sign-based gochara",
            "positions":positions,"traditional_support_flags":support,
            "method_note":"Transit flags are classical sign/house heuristics, not event guarantees. Exact aspects, retrograde station windows and transit-to-natal degree triggers are not scored here."}

def _period_candidates(chart, topic_lord_set:set[str], now:datetime)->list[dict[str,Any]]:
    periods=chart.get("vimshottari",{}).get("mahadashas",[])
    out=[]
    for maha in periods:
        for antar in maha.get("antardashas",[]):
            try:
                start=datetime.fromisoformat(antar["start_date_utc"].replace("Z","+00:00"))
                end=datetime.fromisoformat(antar["end_date_utc"].replace("Z","+00:00"))
            except (KeyError,ValueError): continue
            if end<=now or start>now.replace(year=now.year+5): continue
            score=(2 if maha["lord"] in topic_lord_set else 0)+(2 if antar["lord"] in topic_lord_set else 0)
            if score:
                out.append({"mahadasha":maha["lord"],"antardasha":antar["lord"],
                            "start_date_utc":antar["start_date_utc"],"end_date_utc":antar["end_date_utc"],
                            "traditional_relevance_score":score})
    return sorted(out,key=lambda x:(x["start_date_utc"],-x["traditional_relevance_score"]))[:8]

def generate_complete_report(chart:dict[str,Any],language:str="en")->dict[str,Any]:
    if language not in {"en","bn","both"}: raise ValueError("invalid report language")
    if not isinstance(chart,dict): raise ValueError("chart must be an object")
    planets={p["name"]:p for p in chart.get("planets",[]) if p.get("name")}
    houses={int(h["house"]):h for h in chart.get("houses",[]) if h.get("house")}
    if len(planets)<9 or set(houses)!=set(range(1,13)) or not chart.get("ascendant",{}).get("sign_index") is not None:
        raise ValueError("chart is missing essential placements")
    asc_idx=int(chart["ascendant"]["sign_index"])
    now=datetime.now(timezone.utc)
    transits=_transits(chart,now)
    functional={}
    house_lords={}
    for hn in range(1,13):
        sign_idx=(asc_idx+hn-1)%12
        sign=("Aries","Taurus","Gemini","Cancer","Leo","Virgo","Libra","Scorpio","Sagittarius","Capricorn","Aquarius","Pisces")[sign_idx]
        lord=SIGN_LORD[sign]
        house_lords[hn]=lord
        functional.setdefault(lord,[]).append(hn)
    functional_roles={}
    for name,owned in functional.items():
        trinal=bool(set(owned)&{1,5,9})
        dusthana=bool(set(owned)&{6,8,12})
        functional_roles[name]={"owned_houses":owned,"role":"yogakaraka" if trinal and set(owned)&{4,7,10} else "trikona_lord" if trinal else "dusthana_lord" if dusthana and not set(owned)&{1,4,5,7,9,10} else "mixed_or_kendra_lord"}
    placements={}
    for name,p in planets.items():
        idx=int(p.get("sign_index",0))
        dignity,score=_dignity(name,idx)
        house=_house_for_planet(p,houses)
        placements[name]={"house":house,"sign_index":idx,"sign":p.get("sign"),"dignity":dignity,"dignity_score":score,
                          "retrograde":bool(p.get("retrograde",False)),"functional_role":functional_roles.get(name,{})}
    aspects=[]
    for source,p in placements.items():
        for target in _aspect_targets(source,p["house"]):
            aspects.append({"planet":source,"from_house":p["house"],"to_house":target,
                            "target_lord":house_lords[target],"kind":"parashari_sign_aspect"})
    by_target={h:[] for h in range(1,13)}
    for a in aspects: by_target[a["to_house"]].append(a["planet"])
    planet_rows=[]
    for name,p in placements.items():
        sign=p["sign"]; house=p["house"]; dignity=p["dignity"]
        en=f"{name}: {sign}, house {house}; dignity {dignity}; functional role {p['functional_role'].get('role','mixed')}; aspects houses {', '.join(map(str,_aspect_targets(name,house)))}."
        bn=f"{PLANET_BN.get(name,name)} {SIGN_BN.get(sign,sign)} রাশিতে {HOUSE_BN[house]} ভাবে; অবস্থানগত মর্যাদা {dignity}; লগ্ন অনুযায়ী কার্যকরী ভূমিকা {p['functional_role'].get('role','মিশ্র')}; দৃষ্টি পড়ে {', '.join(HOUSE_BN[x] for x in _aspect_targets(name,house))} ভাবে।"
        planet_rows.append({"planet":PLANET_BN.get(name,name) if language=="bn" else name,"placement":f"{SIGN_BN.get(sign,sign)} · {HOUSE_BN[house]} ভাব" if language=="bn" else f"{sign} · House {house}","interpretation":_sentence(en,bn,language),"dignity":dignity,"functional_role":p["functional_role"]})
    life=[]
    for title,hn,karakas,key in TOPICS:
        lord=house_lords[hn]; lordp=placements[lord]
        occupants=[n for n,p in placements.items() if p["house"]==hn]
        aspecting=by_target[hn]
        rel=[n for n in karakas if n in placements]
        factors=[placements[n]["dignity_score"] for n in set([lord]+occupants+aspecting+rel)]
        raw=sum(factors)
        quality="mixed" if raw==0 else "supportive" if raw>0 else "requires_attention"
        transit_flags=transits["traditional_support_flags"]
        transit_note=[]
        if hn==10 and transit_flags.get("Saturn"): transit_note.append("Saturn transit through a traditionally supportive work house")
        if hn in {2,5,7,9,11} and transit_flags.get("Jupiter"): transit_note.append("Jupiter transit through a traditionally supportive house")
        period_lords={lord,*karakas}
        windows=_period_candidates(chart,period_lords,now)
        basis_en=f"House {hn} lord {lord} is in house {lordp['house']} ({lordp['sign']}, {lordp['dignity']}); occupants: {', '.join(occupants) or 'none'}; Parashari aspecting planets: {', '.join(aspecting) or 'none'}; karakas reviewed: {', '.join(rel)}. Indicative balance: {quality}."
        basis_bn=f"{HOUSE_BN[hn]} ভাবের অধিপতি {PLANET_BN.get(lord,lord)} {HOUSE_BN[lordp['house']]} ভাবে ({SIGN_BN.get(lordp['sign'],lordp['sign'])}, {lordp['dignity']}); ভাবস্থিত গ্রহ {', '.join(PLANET_BN.get(x,x) for x in occupants) or 'নেই'}; পরাশরীয় দৃষ্টিদাতা {', '.join(PLANET_BN.get(x,x) for x in aspecting) or 'নেই'}; কারকগ্রহ {', '.join(PLANET_BN.get(x,x) for x in rel)}। সামগ্রিক ইঙ্গিত {quality}।"
        en=f"{title}: interpreted from the house, its lord, occupants, Parashari aspects and natural significators ({', '.join(rel)}). The result is {quality}; it is not a guaranteed event prediction."
        bn=f"{title}: সংশ্লিষ্ট ভাব, ভাবপতি, ভাবস্থিত গ্রহ, পরাশরীয় দৃষ্টি ও কারকগ্রহ ({', '.join(PLANET_BN.get(x,x) for x in rel)}) একত্রে বিচার করা হয়েছে। ফলের সামগ্রিক প্রবণতা {quality}; এটি নিশ্চিত ভবিষ্যদ্বাণী নয়।"
        life.append({"area":_sentence(title,title,language),"interpretation":_sentence(en,bn,language),"chart_basis":_sentence(basis_en,basis_bn,language),"assessment":quality,"dasha_windows":windows,"transit_context":transit_note})

    # Explicit synthesis for the six requested life themes. These deliberately
    # combine the exact houses and karakas requested, rather than judging one
    # house in isolation.
    requested_specs = [
        ("ব্যক্তিত্ব ও স্বভাব",[1],["Moon"],"personality"),
        ("কর্মজীবন",[10],["Saturn","Sun"],"career"),
        ("অর্থ ও সম্পদ",[2,11],["Jupiter"],"wealth"),
        ("বিবাহ",[7],["Venus","Jupiter"],"marriage"),
        ("স্বাস্থ্য",[6,8,12],[],"health"),
        ("সন্তান",[5],["Jupiter"],"children"),
    ]
    requested_topics=[]
    for title, topic_houses, karaka_names, key in requested_specs:
        topic_lords=[house_lords[h] for h in topic_houses]
        occupants=[n for n,p in placements.items() if p["house"] in topic_houses]
        aspectors=sorted({n for h in topic_houses for n in by_target[h]})
        reviewed=sorted(set(topic_lords+karaka_names+occupants+aspectors))
        score=sum(placements[n]["dignity_score"] for n in reviewed if n in placements)
        assessment="mixed" if score==0 else "supportive" if score>0 else "requires_attention"
        basis=[]
        for h,lord in zip(topic_houses,topic_lords):
            lp=placements[lord]
            basis.append(f"{HOUSE_BN[h]} ভাবের অধিপতি {PLANET_BN.get(lord,lord)} {HOUSE_BN[lp['house']]} ভাবে, {lp['dignity']} অবস্থায়")
        karaka_bn=", ".join(PLANET_BN.get(n,n) for n in karaka_names) or "নির্দিষ্ট প্রাকৃতিক কারক নির্ধারিত নয়"
        basis_bn="; ".join(basis)+f"। ভাবস্থিত গ্রহ: {', '.join(PLANET_BN.get(n,n) for n in occupants) or 'নেই'}; দৃষ্টিদাতা: {', '.join(PLANET_BN.get(n,n) for n in aspectors) or 'নেই'}; কারক: {karaka_bn}।"
        basis_en="; ".join(f"House {h} lord {lord} in house {placements[lord]['house']} ({placements[lord]['dignity']})" for h,lord in zip(topic_houses,topic_lords))+f". Occupants: {', '.join(occupants) or 'none'}; aspectors: {', '.join(aspectors) or 'none'}; karakas: {', '.join(karaka_names) or 'none'}."
        relevant_lords=set(topic_lords+karaka_names)
        windows=_period_candidates(chart,relevant_lords,now)
        # Combined dasha-gochara heuristic: a candidate receives extra weight
        # only when its period lords connect to the natal topic and a relevant
        # Jupiter/Saturn transit currently activates one of the topic houses.
        transit_hits=[]
        for graha, pos in transits["positions"].items():
            if graha in {"Jupiter","Saturn"} and pos["house"] in topic_houses:
                transit_hits.append(graha)
        for window in windows:
            start_dt=datetime.fromisoformat(window["start_date_utc"].replace("Z","+00:00"))
            end_dt=datetime.fromisoformat(window["end_date_utc"].replace("Z","+00:00"))
            sample_start=max(start_dt,now)
            sample_dt=sample_start+(end_dt-sample_start)/2 if end_dt>sample_start else sample_start
            future_snapshot=_transits(chart,sample_dt)
            future_hits=[]
            for graha in ("Jupiter","Saturn"):
                pos=future_snapshot["positions"][graha]
                transit_house=pos["house"]
                aspect_houses={((transit_house+d-2)%12)+1 for d in SPECIAL_ASPECTS[graha]}
                if transit_house in topic_houses or aspect_houses.intersection(topic_houses):
                    future_hits.append(graha)
            window["transit_support"] = future_hits
            window["transit_snapshot"] = {
                "sample_date_utc":sample_dt.isoformat().replace("+00:00","Z"),
                "Jupiter":future_snapshot["positions"]["Jupiter"],
                "Saturn":future_snapshot["positions"]["Saturn"],
            }
            window["combined_relevance_score"] = window["traditional_relevance_score"] + len(future_hits)
            window["combined_basis"] = "Natal Vimshottari lord connection" + (("; Jupiter/Saturn transit aspect or occupancy at period midpoint: "+", ".join(future_hits)) if future_hits else "; no Jupiter/Saturn transit occupancy/aspect on the relevant houses at period midpoint")
        requested_topics.append({
            "key":key,"area":_sentence(title,title,language),
            "houses":topic_houses,"house_lords":topic_lords,
            "karakas":karaka_names,"assessment":assessment,
            "interpretation":_sentence(
                f"{title}: combined assessment from houses {', '.join(map(str,topic_houses))}, their lords, occupants, Parashari aspects and karakas {', '.join(karaka_names) or 'not separately specified'}. Indicative balance: {assessment}.",
                f"{title}: {', '.join(HOUSE_BN[h] for h in topic_houses)} ভাব, ভাবপতি, ভাবস্থিত গ্রহ, পরাশরীয় দৃষ্টি এবং কারকগ্রহ একত্রে বিচার করা হয়েছে। সামগ্রিক ইঙ্গিত: {assessment}।",
                language),
            "chart_basis":_sentence(basis_en,basis_bn,language),
            "dasha_windows":windows,
            "current_transit_activation":transit_hits,
        })
    life.extend(requested_topics)

    # D9 and D10 cross-checks where the chart calculator supplies them.
    varga={}
    for key,div,label in (("D9",9,"নবাংশ"),("D10",10,"দশাংশ")):
        v=chart.get("charts",{}).get(key,{})
        varga[key]={"label":label if language=="bn" else key,"ascendant":v.get("ascendant_sign"),"placements":v.get("placements",[]),
                    "note":"Supporting varga evidence only; do not replace D1 house judgement."}
    # Traditional yogas only when their exact rule is directly met.
    yogas=[]
    for name,p in placements.items():
        if name in {"Mars","Jupiter","Saturn"}:
            for target in _aspect_targets(name,p["house"]):
                if target==10 and name in {"Jupiter","Saturn","Mars"}:
                    yogas.append({"name":"দশম ভাবে গ্রহদৃষ্টি" if language=="bn" else "Aspect on the tenth house","planet":name,"basis":f"{name} aspects house 10 from house {p['house']}","interpretation":"A career-related influence to be judged with the tenth lord and D10; not a standalone Raja Yoga."})
    dasha=chart.get("vimshottari",{})
    current=dasha.get("current",{})
    md=current.get("mahadasha"); ad=current.get("antardasha"); pd=current.get("pratyantardasha")
    current_dasha={"mahadasha":md,"antardasha":ad,"pratyantardasha":pd,"as_of_utc":current.get("as_of_utc")}
    timing=[]
    for item in life:
        for w in item["dasha_windows"][:3]:
            timing.append({"area":item["area"],**w,"basis":"Natal house lord/significator Vimshottari period; transit context is shown separately, not treated as a verified trigger."})
    timing.sort(key=lambda x:x["start_date_utc"])
    return {"stage":"full_report","provider":"ABM Rule Engine","model":"deterministic-v2","data":{
      "executive_summary":_sentence(f"Ascendant {chart['ascendant'].get('sign')}; Moon sign {planets['Moon'].get('sign')}; current Vimshottari {md}/{ad}. The report weighs natal house lords, dignity, Parashari aspects, divisional support, dasha and current transits.",f"লগ্ন {SIGN_BN.get(chart['ascendant'].get('sign'),chart['ascendant'].get('sign'))}; জন্মরাশি {SIGN_BN.get(planets['Moon'].get('sign'),planets['Moon'].get('sign'))}; চলমান বিমশোত্তরী দশা {PLANET_BN.get(md,md)}/{PLANET_BN.get(ad,ad)}। প্রতিবেদনে ভাবপতি, গ্রহের মর্যাদা, পরাশরীয় দৃষ্টি, বিভাগীয় চক্র, দশা ও বর্তমান গোচর বিবেচিত হয়েছে।",language),
      "chart_foundation":{"ascendant":chart["ascendant"],"moon":planets["Moon"],"house_lords":house_lords,"functional_roles":functional_roles},
      "nakshatra_analysis":_sentence(f"Birth Nakshatra {chart.get('nakshatra',{}).get('name')}, pada {chart.get('nakshatra',{}).get('pada')}.",f"জন্মনক্ষত্র {chart.get('nakshatra',{}).get('name')} এবং পদ {chart.get('nakshatra',{}).get('pada')}।",language),
      "personality_and_temperament":next(x["interpretation"] for x in requested_topics if x["key"]=="personality"),
      "divisional_chart_analysis":varga,
      "strengths_and_challenges":[{"planet":PLANET_BN.get(n,n) if language=="bn" else n,"dignity":p["dignity"],"functional_role":p["functional_role"],"assessment":_sentence(f"{n}: {p['dignity']}; functional role {p['functional_role'].get('role')}.",f"{PLANET_BN.get(n,n)}: {p['dignity']}; কার্যকরী ভূমিকা {p['functional_role'].get('role')}.",language)} for n,p in placements.items()],
      "planetary_analysis":planet_rows,
      "house_analysis":[{"house":f"{HOUSE_BN[h]} ভাব" if language=="bn" else f"House {h}","sign":houses[h].get("sign"),"lord":PLANET_BN.get(house_lords[h],house_lords[h]) if language=="bn" else house_lords[h],"occupants":houses[h].get("planets",[]),"aspected_by":by_target[h],"interpretation":_sentence(f"House lord {house_lords[h]} is placed in house {placements[house_lords[h]]['house']} with {placements[house_lords[h]]['dignity']} dignity; aspected by {', '.join(by_target[h]) or 'none'}.",f"ভাবপতি {PLANET_BN.get(house_lords[h],house_lords[h])} অবস্থান করছে {HOUSE_BN[placements[house_lords[h]]['house']]} ভাবে; মর্যাদা {placements[house_lords[h]]['dignity']}; দৃষ্টিদাতা {', '.join(PLANET_BN.get(x,x) for x in by_target[h]) or 'নেই'}.",language)} for h in range(1,13)],
      "life_areas":life,"requested_topic_analysis":requested_topics,"yoga_observations":[x["interpretation"] for x in yogas],
      "dasha_analysis":_sentence(f"Current Mahadasha {md}; Antardasha {ad}; Pratyantardasha {pd}. Period lords must be read through natal functional lordship, dignity and house connections.",f"চলমান মহাদশা {PLANET_BN.get(md,md)}; অন্তর্দশা {PLANET_BN.get(ad,ad)}; প্রত্যন্তরদশা {PLANET_BN.get(pd,pd)}। দশাপতিদের কার্যকরী অধিপত্য, মর্যাদা ও ভাব-সংযোগ মিলিয়ে ফল বিচার করা হয়েছে।",language),
      "current_dasha":current_dasha,"transit_analysis":transits,"timing_outlook":timing,"combined_dasha_transit_analysis":[{"area":x["area"],"dasha_windows":x["dasha_windows"],"current_transit_activation":x["current_transit_activation"]} for x in requested_topics],
      "overall_synthesis":_sentence("The integrated reading combines natal promise and timing periods. Shadbala and Ashtakavarga are not calculated in this release, so no numerical strength score is claimed.", "সমন্বিত বিচারে জন্মছকের যোগ্যতা ও সময়কাল একত্রে দেখা হয়েছে। এই সংস্করণে ষড়বল ও অষ্টকবর্গ গণনা করা হয়নি, তাই কোনো সংখ্যাগত গ্রহবল দাবি করা হচ্ছে না।",language),
      "practical_guidance":[_sentence("Treat the indications as traditional cultural interpretation, not certainty or a substitute for professional advice.", "এই ইঙ্গিতগুলিকে প্রচলিত জ্যোতিষীয় সাংস্কৃতিক ব্যাখ্যা হিসেবে নিন; নিশ্চিত ভবিষ্যৎ বা পেশাগত পরামর্শের বিকল্প হিসেবে নয়।",language)],
      "limitations":_sentence("This deterministic release implements whole-sign lordship, basic dignity, Parashari sign-based aspects, Vimshottari period relevance and current sidereal sign transits. It does not yet implement mathematically complete Shadbala, Ashtakavarga bindus, divisional-chart dignity synthesis, transit-to-natal degree orb scoring, or independently validated event prediction. Astrology is not an empirically established forecasting method.", "এই নিয়মভিত্তিক সংস্করণে রাশিভিত্তিক ভাবাধিপত্য, গ্রহের মৌলিক মর্যাদা, পরাশরীয় রাশিদৃষ্টি, বিমশোত্তরী দশার প্রাসঙ্গিকতা এবং বর্তমান নিরয়ণ গোচর যুক্ত হয়েছে। পূর্ণাঙ্গ ষড়বল, অষ্টকবর্গ, বিভাগীয় চক্রের সমন্বিত মর্যাদা, গোচর-জন্মগ্রহের ডিগ্রি-অরব বিচার এবং স্বাধীনভাবে যাচাইকৃত ঘটনাপূর্বাভাস এখনও যুক্ত হয়নি। জ্যোতিষ বৈজ্ঞানিকভাবে প্রতিষ্ঠিত ভবিষ্যৎ-নির্ধারণ পদ্ধতি নয়।",language)
    }}
