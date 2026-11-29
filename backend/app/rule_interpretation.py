"""Deterministic, template-driven Jyotish interpretation.

This module never calls an LLM. It interprets only placements and periods
already calculated by the chart engine. Text is intentionally framed as
traditional astrological indications, not guaranteed events.
"""
from __future__ import annotations
from datetime import datetime, timezone
from typing import Any

PLANET_BN = {"Sun":"সূর্য","Moon":"চন্দ্র","Mars":"মঙ্গল","Mercury":"বুধ","Jupiter":"বৃহস্পতি","Venus":"শুক্র","Saturn":"শনি","Rahu":"রাহু","Ketu":"কেতু"}
SIGN_BN = {"Aries":"মেষ","Taurus":"বৃষ","Gemini":"মিথুন","Cancer":"কর্কট","Leo":"সিংহ","Virgo":"কন্যা","Libra":"তুলা","Scorpio":"বৃশ্চিক","Sagittarius":"ধনু","Capricorn":"মকর","Aquarius":"কুম্ভ","Pisces":"মীন"}
HOUSE_BN = {1:"প্রথম",2:"দ্বিতীয়",3:"তৃতীয়",4:"চতুর্থ",5:"পঞ্চম",6:"ষষ্ঠ",7:"সপ্তম",8:"অষ্টম",9:"নবম",10:"দশম",11:"একাদশ",12:"দ্বাদশ"}
SIGN_LORD = {"Aries":"Mars","Taurus":"Venus","Gemini":"Mercury","Cancer":"Moon","Leo":"Sun","Virgo":"Mercury","Libra":"Venus","Scorpio":"Mars","Sagittarius":"Jupiter","Capricorn":"Saturn","Aquarius":"Saturn","Pisces":"Jupiter"}
AREAS = {
 "career":("কর্মজীবন",10,("Sun","Saturn","Mercury","Jupiter")),
 "wealth":("অর্থ ও সম্পদ",2,("Jupiter","Venus","Mercury")),
 "gains":("আয় ও লাভ",11,("Jupiter","Mercury","Venus")),
 "marriage":("বিবাহ ও অংশীদারত্ব",7,("Venus","Jupiter")),
 "education":("শিক্ষা ও বিদ্যা",5,("Mercury","Jupiter")),
 "children":("সন্তান ও সৃজনশীলতা",5,("Jupiter",)),
 "health":("স্বাস্থ্য ও সুস্থতা",6,("Sun","Moon","Saturn")),
 "home":("গৃহ ও স্থাবর সম্পত্তি",4,("Moon","Mars","Venus")),
 "fortune":("ভাগ্য ও উচ্চশিক্ষা",9,("Jupiter","Sun")),
 "spirituality":("আধ্যাত্মিকতা",12,("Jupiter","Ketu")),
}
def _bn(v, lang):
    return PLANET_BN.get(v,SIGN_BN.get(v,v)) if lang=="bn" else v
def _sentence(en,bn,lang):
    return bn if lang=="bn" else (en+" / "+bn if lang=="both" else en)
def _houses(chart):
    return {int(h.get("house",0)):h for h in chart.get("houses",[]) if h.get("house")}
def _planets(chart):
    return {p.get("name"):p for p in chart.get("planets",[]) if p.get("name")}
def _house_for_planet(p, houses):
    if p.get("house") or p.get("whole_sign_house"):
        return int(p.get("house",p.get("whole_sign_house",0)) or 0)
    asc_sign_index = int(houses.get(1, {}).get("sign_index", 0))
    return ((int(p.get("sign_index", asc_sign_index)) - asc_sign_index) % 12) + 1
def generate_rule_report(chart:dict[str,Any], language:str="en")->dict[str,Any]:
    if language not in {"en","bn","both"}: raise ValueError("invalid report language")
    if not isinstance(chart,dict): raise ValueError("chart must be an object")
    planets=_planets(chart); houses=_houses(chart)
    if len(planets)<9 or len(houses)!=12 or not chart.get("ascendant"):
        raise ValueError("chart is missing essential placements")
    asc=chart["ascendant"]; asc_sign=asc.get("sign","")
    asc_lord=SIGN_LORD.get(asc_sign)
    moon=planets.get("Moon",{}); moon_sign=moon.get("sign","")
    nak=chart.get("nakshatra",{})
    def label(planet):
        return _bn(planet,language)
    def placement(p):
        return f'{label(p.get("name",""))} — { _bn(p.get("sign",""),language) if language!="en" else p.get("sign","")}, {HOUSE_BN.get(_house_for_planet(p,houses),str(_house_for_planet(p,houses)))+" ভাব" if language=="bn" else "house "+str(_house_for_planet(p,houses))}'
    overview_en=f"Ascendant: {asc_sign}; Moon sign: {moon_sign}; birth Nakshatra: {nak.get('name','not supplied')}. Traditional Jyotish interpretation uses these as the chart foundation."
    overview_bn=f"লগ্ন {SIGN_BN.get(asc_sign,asc_sign)}, জন্মরাশি {SIGN_BN.get(moon_sign,moon_sign)}, জন্মনক্ষত্র {nak.get('name','উল্লেখ নেই')}। প্রচলিত জ্যোতিষবিচারে এগুলিই জন্মছকের প্রাথমিক ভিত্তি।"
    planet_rows=[]
    for name,p in planets.items():
        h=_house_for_planet(p,houses)
        sign=p.get("sign","")
        en=f"{name} is placed in {sign}, house {h}. Its traditional themes are considered through sign dignity, house lordship, aspects and the running period; this placement alone is not a complete judgement."
        bn=f"{PLANET_BN.get(name,name)} {SIGN_BN.get(sign,sign)} রাশিতে {h} নম্বর ভাবে অবস্থান করছে। পূর্ণ বিচার করতে গ্রহের বল, ভাবাধিপত্য, দৃষ্টি ও চলমান দশা একত্রে বিবেচনা করতে হয়; শুধু অবস্থানই চূড়ান্ত সিদ্ধান্ত নয়।"
        planet_rows.append({"planet":label(name),"placement":placement(p),"interpretation":_sentence(en,bn,language)})
    house_rows=[]
    significations={1:"শরীর, স্বভাব ও ব্যক্তিত্ব",2:"পরিবার, বাক্‌ ও সঞ্চয়",3:"সাহস, উদ্যোগ ও সহোদর",4:"মা, গৃহ, শিক্ষা ও সম্পত্তি",5:"বিদ্যা, সন্তান ও সৃজনশীলতা",6:"ঋণ, রোগ, প্রতিযোগিতা ও সেবা",7:"বিবাহ, অংশীদারত্ব ও জনসম্পর্ক",8:"পরিবর্তন, উত্তরাধিকার ও গুপ্তবিদ্যা",9:"ভাগ্য, ধর্ম ও উচ্চশিক্ষা",10:"কর্ম, পেশা ও সামাজিক মর্যাদা",11:"আয়, লাভ ও আকাঙ্ক্ষাপূরণ",12:"ব্যয়, নিভৃতবাস ও আধ্যাত্মিকতা"}
    for n in range(1,13):
        h=houses[n]; sign=h.get("sign",""); occupants=h.get("planets",[])
        lord=SIGN_LORD.get(sign); lordp=planets.get(lord,{})
        en=f"{sign} occupies house {n}; occupants: {', '.join(occupants) if occupants else 'none listed'}; sign lord: {lord or 'not determined'}. Consider the lord's placement and condition before judging this house."
        bn=f"{SIGN_BN.get(sign,sign)} রাশি এই ভাবে অবস্থিত। গ্রহ: {', '.join(PLANET_BN.get(x,x) for x in occupants) if occupants else 'উল্লেখিত গ্রহ নেই'}। রাশিপতি {PLANET_BN.get(lord,lord or 'নির্ধারিত নয়')}। ভাবের ফল নির্ধারণে রাশিপতির অবস্থান ও শক্তি বিচার করা জরুরি।"
        house_rows.append({"house":f"{n} · {sign}" if language!="bn" else f"{HOUSE_BN[n]} ভাব · {SIGN_BN.get(sign,sign)}","signification":_sentence(str(n)+"th house: "+significations[n],HOUSE_BN[n]+" ভাব: "+significations[n],language),"interpretation":_sentence(en,bn,language),"chart_basis":_sentence(f"Sign {sign}; lord {lord}; occupants {', '.join(occupants) or 'none'}.",f"রাশি {SIGN_BN.get(sign,sign)}; অধিপতি {PLANET_BN.get(lord,lord or 'নির্ধারিত নয়')}; অবস্থানকারী গ্রহ {', '.join(PLANET_BN.get(x,x) for x in occupants) or 'নেই'}.",language)})
    life=[]
    for key,(title,hn,karakas) in AREAS.items():
        h=houses[hn]; sign=h.get("sign",""); lord=SIGN_LORD.get(sign); lp=planets.get(lord,{})
        occupants=h.get("planets",[])
        related=[planets[x] for x in karakas if x in planets]
        strongest=", ".join(PLANET_BN.get(x,x) if language=="bn" else x for x in occupants) or (PLANET_BN.get(lord,lord or "—") if language=="bn" else lord or "—")
        en=f"{title}: house {hn} is in {sign}, with {', '.join(occupants) if occupants else 'no listed occupant'}; its lord {lord} is in house {_house_for_planet(lp,houses) if lp else 'unknown'}. Traditional judgement also considers {', '.join(karakas)}. This is an indication for reflection, not a guaranteed outcome."
        bn=f"{title}: {HOUSE_BN[hn]} ভাবে {SIGN_BN.get(sign,sign)} রাশি; অবস্থানকারী গ্রহ {', '.join(PLANET_BN.get(x,x) for x in occupants) if occupants else 'উল্লেখিত গ্রহ নেই'}। ভাবপতি {PLANET_BN.get(lord,lord or 'নির্ধারিত নয়')} অবস্থান করছে {_house_for_planet(lp,houses) if lp else 'অজানা'} নম্বর ভাবে। সংশ্লিষ্ট কারকগ্রহ ও দশা মিলিয়ে বিচার করতে হবে। এটি সম্ভাব্য জ্যোতিষীয় ইঙ্গিত, নিশ্চিত ভবিষ্যদ্বাণী নয়।"
        life.append({"area":_sentence(title,title,language),"interpretation":_sentence(en,bn,language),"chart_basis":_sentence(f"House {hn}, sign {sign}, lord {lord}, occupants {', '.join(occupants) or 'none'}.",f"{HOUSE_BN[hn]} ভাব, {SIGN_BN.get(sign,sign)} রাশি, অধিপতি {PLANET_BN.get(lord,lord or 'নির্ধারিত নয়')}, গ্রহ {', '.join(PLANET_BN.get(x,x) for x in occupants) or 'নেই'}.",language)})
    dasha=chart.get("vimshottari",{}); current=dasha.get("current",{})
    md=current.get("mahadasha") or dasha.get("starting_lord")
    ad=current.get("antardasha")
    dasha_text=_sentence(f"Current Mahadasha: {md or 'not available'}; Antardasha: {ad or 'not available'}. A period is interpreted through the lords' natal placements, functional roles and house connections; the period name alone does not establish an event.",f"চলমান মহাদশা {PLANET_BN.get(md,md or 'উল্লেখ নেই')}, অন্তর্দশা {PLANET_BN.get(ad,ad or 'উল্লেখ নেই')}। দশার ফল নির্ণয়ে দশাপতিদের জন্মছকে অবস্থান, কার্যকরী ভূমিকা ও ভাব-সংযোগ বিচার করা হয়; শুধু দশার নাম কোনো ঘটনা নিশ্চিত করে না।",language)
    timing=[]
    for period in dasha.get("mahadashas",[])[:9]:
        lord=period.get("lord","")
        timing.append({"period":_sentence(lord,PLANET_BN.get(lord,lord),language),"interpretation":_sentence(f"Assess {lord} through its natal house, sign, lordship, aspects and the Antardasha operating within this period. No specific event is asserted from dates alone.",f"{PLANET_BN.get(lord,lord)}-এর দশা বিচার করতে জন্মছকে তার ভাব, রাশি, অধিপত্য, দৃষ্টি এবং অন্তর্দশাপতিকে একত্রে দেখতে হবে। শুধু তারিখের ভিত্তিতে নির্দিষ্ট ঘটনা বলা হচ্ছে না।",language),"dates_basis":f"{period.get('start_date_utc','')} – {period.get('end_date_utc','')}"})
    personality_en=f"The ascendant is {asc_sign} and its lord is {asc_lord}. The Moon is in {moon_sign}. Traditional temperament reading combines the ascendant, its lord, Moon, and planetary influences; no single placement defines the whole person."
    personality_bn=f"লগ্ন {SIGN_BN.get(asc_sign,asc_sign)} এবং লগ্নপতি {PLANET_BN.get(asc_lord,asc_lord or 'নির্ধারিত নয়')}। চন্দ্র {SIGN_BN.get(moon_sign,moon_sign)} রাশিতে। স্বভাব বিচারে লগ্ন, লগ্নপতি, চন্দ্র এবং অন্যান্য গ্রহের প্রভাব একত্রে দেখা হয়; একটি অবস্থান দিয়ে সম্পূর্ণ ব্যক্তিত্ব নির্ধারণ করা যায় না।"
    limitations=_sentence("This is a deterministic interpretation of calculated chart data using a limited set of traditional house/sign-lord rules. It does not yet calculate or certify Shadbala, Ashtakavarga, full Parashari aspects, yogas or transit-based event timing. Astrology is a cultural belief system, not an empirically established forecasting method.", "এটি গণনাকৃত জন্মছকের তথ্য ও সীমিত প্রচলিত ভাব-রাশিপতি নিয়মের ভিত্তিতে তৈরি একটি নিয়মভিত্তিক ব্যাখ্যা। এতে এখনও ষড়বল, অষ্টকবর্গ, পূর্ণ পরাশরীয় দৃষ্টি, যোগ বা গোচরভিত্তিক ঘটনাকাল গণনা ও যাচাই করা হয় না। জ্যোতিষ একটি সাংস্কৃতিক বিশ্বাসভিত্তিক পদ্ধতি; বৈজ্ঞানিকভাবে প্রতিষ্ঠিত ভবিষ্যৎ-নির্ধারণ পদ্ধতি নয়।",language)
    return {"stage":"full_report","provider":"ABM Rule Engine","model":"deterministic-v1","data":{"executive_summary":_sentence(overview_en,overview_bn,language),"chart_foundation":_sentence(f"Ascendant {asc_sign}; ascendant lord {asc_lord}; Moon sign {moon_sign}; Nakshatra {nak.get('name','not supplied')}.",f"লগ্ন {SIGN_BN.get(asc_sign,asc_sign)}; লগ্নপতি {PLANET_BN.get(asc_lord,asc_lord or 'নির্ধারিত নয়')}; জন্মরাশি {SIGN_BN.get(moon_sign,moon_sign)}; নক্ষত্র {nak.get('name','উল্লেখ নেই')}.",language),"nakshatra_analysis":_sentence(f"Birth Nakshatra: {nak.get('name','not supplied')}, pada {nak.get('pada','not supplied')}. Interpret its traditional symbolism together with the Moon's sign, house and strength.",f"জন্মনক্ষত্র {nak.get('name','উল্লেখ নেই')}, পদ {nak.get('pada','উল্লেখ নেই')}। নক্ষত্রের প্রচলিত তাৎপর্য চন্দ্রের রাশি, ভাব ও শক্তির সঙ্গে মিলিয়ে বিচার করতে হয়।",language),"personality_and_temperament":_sentence(personality_en,personality_bn,language),"divisional_chart_analysis":_sentence("Navamsha and Dashamsha should be read as supporting charts alongside the birth chart; this first rule-engine release does not yet perform a complete varga-strength synthesis.","নবাংশ ও দশাংশকে মূল জন্মছকের সহায়ক বিভাগীয় চক্র হিসেবে বিচার করা উচিত; এই প্রাথমিক নিয়মভিত্তিক সংস্করণে বিভাগীয় চক্রের পূর্ণাঙ্গ সমন্বিত বিচার এখনও করা হয় না।",language),"strengths_and_challenges":[],"planetary_analysis":planet_rows,"house_analysis":house_rows,"life_areas":life,"yoga_observations":[],"dasha_analysis":dasha_text,"timing_outlook":timing,"overall_synthesis":_sentence(overview_en+" Interpret each life area only after weighing its house, lord and relevant significators.",overview_bn+" প্রতিটি ক্ষেত্রের বিচার ভাব, ভাবপতি ও সংশ্লিষ্ট কারকগ্রহ মিলিয়ে করতে হবে।",language),"practical_guidance":[_sentence("Use this report as a reflective cultural reading; make important life decisions using practical evidence and qualified professional advice.","এই প্রতিবেদনকে আত্মসমীক্ষার সাংস্কৃতিক পাঠ হিসেবে নিন; গুরুত্বপূর্ণ সিদ্ধান্তে বাস্তব তথ্য ও সংশ্লিষ্ট পেশাদারের পরামর্শকে অগ্রাধিকার দিন।",language)],"limitations":limitations}}
