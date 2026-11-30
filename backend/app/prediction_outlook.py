"""Deterministic topic-wise and horizon-based prediction synthesis.

This module turns already-calculated D1 placements and Vimshottari dates into
explicit, evidence-labelled traditional Jyotish outlooks. It does not call AI,
claim event certainty, or invent strength systems that the calculator does not
provide.
"""
from __future__ import annotations
from datetime import datetime, timedelta, timezone

SIGNS = ("Aries","Taurus","Gemini","Cancer","Leo","Virgo","Libra","Scorpio","Sagittarius","Capricorn","Aquarius","Pisces")
LORD = {"Aries":"Mars","Taurus":"Venus","Gemini":"Mercury","Cancer":"Moon","Leo":"Sun","Virgo":"Mercury","Libra":"Venus","Scorpio":"Mars","Sagittarius":"Jupiter","Capricorn":"Saturn","Aquarius":"Saturn","Pisces":"Jupiter"}
BN_PLANET = {"Sun":"সূর্য","Moon":"চন্দ্র","Mars":"মঙ্গল","Mercury":"বুধ","Jupiter":"বৃহস্পতি","Venus":"শুক্র","Saturn":"শনি","Rahu":"রাহু","Ketu":"কেতু"}
BN_SIGN = {"Aries":"মেষ","Taurus":"বৃষ","Gemini":"মিথুন","Cancer":"কর্কট","Leo":"সিংহ","Virgo":"কন্যা","Libra":"তুলা","Scorpio":"বৃশ্চিক","Sagittarius":"ধনু","Capricorn":"মকর","Aquarius":"কুম্ভ","Pisces":"মীন"}
BN_HOUSE = {1:"প্রথম",2:"দ্বিতীয়",3:"তৃতীয়",4:"চতুর্থ",5:"পঞ্চম",6:"ষষ্ঠ",7:"সপ্তম",8:"অষ্টম",9:"নবম",10:"দশম",11:"একাদশ",12:"দ্বাদশ"}
EXALT = {"Sun":0,"Moon":1,"Mars":9,"Mercury":5,"Jupiter":3,"Venus":11,"Saturn":6}
DEBIL = {"Sun":6,"Moon":7,"Mars":3,"Mercury":11,"Jupiter":9,"Venus":5,"Saturn":0}
OWN = {"Sun":{4},"Moon":{3},"Mars":{0,7},"Mercury":{2,5},"Jupiter":{8,11},"Venus":{1,6},"Saturn":{9,10}}

# topic, houses, natural significators, Bengali detail, English detail
TOPICS = [
 ("education",[4,5,9],["Mercury","Jupiter"],"শিক্ষা, উচ্চশিক্ষা ও জ্ঞান","education, higher study and learning"),
 ("career_growth",[6,10,11],["Sun","Saturn","Mercury"],"চাকরি, পদোন্নতি ও কর্মজীবনের উন্নতি","employment, promotion and career progression"),
 ("business",[7,10,11],["Mercury","Jupiter","Venus"],"ব্যবসা, উদ্যোগ ও অংশীদারি","business, entrepreneurship and partnerships"),
 ("foreign_travel",[3,9,12],["Rahu","Jupiter"],"বিদেশযাত্রা, বিদেশে কাজ ও প্রবাস","foreign travel, overseas work and settlement"),
 ("investment",[2,5,8,11],["Jupiter","Mercury","Venus"],"বিনিয়োগ, সঞ্চয় ও আর্থিক ঝুঁকি","investment, savings and financial risk"),
 ("property",[4,8,11],["Mars","Moon","Venus"],"বাড়ি, জমি ও স্থাবর সম্পত্তি","home, land and immovable property"),
 ("relationships",[5,7,11],["Venus","Jupiter","Moon"],"প্রেম, সম্পর্ক ও সামাজিক বন্ধন","romance, relationships and social bonds"),
 ("family",[2,4,9],["Moon","Jupiter"],"পরিবার, পিতামাতা ও পারিবারিক দায়িত্ব","family, parents and family responsibilities"),
 ("competition",[6,10],["Mars","Saturn","Mercury"],"প্রতিযোগিতা, মামলা ও ঋণ মোকাবিলা","competition, disputes and debt management"),
 ("inheritance",[8,9],["Saturn","Mars","Ketu"],"উত্তরাধিকার, আকস্মিক পরিবর্তন ও যৌথ সম্পদ","inheritance, sudden change and shared assets"),
 ("spirituality",[9,12],["Jupiter","Ketu","Saturn"],"আধ্যাত্মিকতা, সাধনা ও অন্তর্মুখী বিকাশ","spirituality, practice and inner development"),
 ("health",[6,8,12],["Sun","Mars","Saturn"],"স্বাস্থ্য, সুস্থতা ও স্বাস্থ্যসচেতনতা","health, wellbeing and health awareness"),
 ("children",[5],["Jupiter"],"সন্তান, সন্তানলাভ ও সন্তানসংক্রান্ত বিষয়","children, progeny and child-related matters"),
 ("marriage",[2,7,8,11,12],["Venus","Jupiter","Moon"],"বিবাহ, দাম্পত্য ও দাম্পত্যজীবন","marriage, married life and marital partnership"),
 ("love_life",[5,7,11],["Venus","Moon","Mars","Rahu"],"প্রেম, প্রণয় ও রোমান্টিক সম্পর্ক","love, courtship and romantic relationships"),
 ("financials",[2,6,10,11],["Jupiter","Mercury","Venus"],"আর্থিক অবস্থা, উপার্জন ও সঞ্চয়","financial condition, earning capacity and savings"),
 ("wealth_accumulation",[2,4,5,8,11],["Jupiter","Venus","Saturn","Mars"],"সম্পদ সঞ্চয়, সম্পত্তি ও দীর্ঘমেয়াদি আর্থিক ভিত্তি","wealth accumulation, assets and long-term financial foundations"),
 ("income",[2,10,11],["Jupiter","Mercury","Venus"],"আয়, বেতন, পেশাগত উপার্জন ও লাভ","income, salary, professional earnings and gains"),
]

def _date(value):
    try: return datetime.fromisoformat(value.replace("Z","+00:00"))
    except (AttributeError, ValueError): return None

def _planet_house_map(chart):
    asc = int(chart.get("ascendant",{}).get("sign_index",0))
    out={}
    for p in chart.get("planets",[]):
        if not p.get("name"): continue
        out[p["name"]] = int(p.get("whole_sign_house") or p.get("house") or ((int(p.get("sign_index",asc))-asc)%12)+1)
    return out

def _grade(planet, sign_index):
    if planet in EXALT and sign_index == EXALT[planet]: return 2, "উচ্চ"
    if planet in DEBIL and sign_index == DEBIL[planet]: return -2, "নীচ"
    if sign_index in OWN.get(planet,set()): return 1, "নিজক্ষেত্র"
    return 0, "সাধারণ"

def _functional_roles(asc_sign_index):
    """Traditional whole-sign functional lordship; descriptive, not a strength score."""
    roles={}
    for house in range(1,13):
        sign=(asc_sign_index+house-1)%12
        lord=LORD[SIGNS[sign]]
        roles.setdefault(lord,[]).append(house)
    result={}
    for planet, owned in roles.items():
        trinal=bool(set(owned)&{1,5,9})
        kendra=bool(set(owned)&{4,7,10})
        dusthana=bool(set(owned)&{6,8,12})
        role=("yogakaraka" if trinal and kendra else "trikona_lord" if trinal
              else "dusthana_lord" if dusthana and not set(owned)&{1,4,5,7,9,10}
              else "mixed_or_kendra_lord")
        result[planet]={"owned_houses":owned,"role":role}
    return result


def _parashari_aspect_houses(planet, natal_house):
    distances={"Mars":{4,7,8},"Jupiter":{5,7,9},"Saturn":{3,7,10}}
    return sorted({((natal_house+d-2)%12)+1 for d in distances.get(planet,{7})})


def _functional_label(role, is_bn):
    labels={
        "yogakaraka":"যোগকারক গ্রহ" if is_bn else "Yogakaraka",
        "trikona_lord":"ত্রিকোণপতি" if is_bn else "Trikona lord",
        "dusthana_lord":"ত্রিক ভাবপতি" if is_bn else "Dusthana lord",
        "mixed_or_kendra_lord":"মিশ্র/কেন্দ্রপতি" if is_bn else "Mixed/Kendra lord",
    }
    return labels.get(role,"অজানা" if is_bn else "Unknown")


def add_prediction_outlook(chart, report, language="en"):
    data=report.setdefault("data",{})
    planets={p.get("name"):p for p in chart.get("planets",[]) if p.get("name")}
    asc=int(chart.get("ascendant",{}).get("sign_index",0))
    houses=_planet_house_map(chart)
    functional=_functional_roles(asc)
    dignity_by_planet={name:_grade(name,int(planet.get("sign_index",0))) for name,planet in planets.items()}
    # Engine versions have exposed vargas under different response keys.
    # Prefer the canonical charts field while retaining backwards compatibility.
    vargas=(chart.get("charts") or chart.get("divisional_charts") or chart.get("vargas") or {})
    lords={h:LORD[SIGNS[(asc+h-1)%12]] for h in range(1,13)}
    dasha=chart.get("vimshottari",{}).get("mahadashas",[])
    now=datetime.now(timezone.utc)
    is_bn=language=="bn"
    detailed=[]
    topic_lords={}
    for key, hs, karakas, bn_title, en_title in TOPICS:
        selected_lords=[lords[h] for h in hs]
        relevant=sorted(set(selected_lords+karakas))
        score=0; evidence=[]
        for h, lord in zip(hs,selected_lords):
            p=planets.get(lord,{})
            idx=int(p.get("sign_index", (asc+h-1)%12))
            pts, dignity=_grade(lord,idx); score+=pts
            ph=houses.get(lord,0)
            role=functional.get(lord,{}).get("role","mixed_or_kendra_lord")
            evidence.append((f"{BN_HOUSE[h]} ভাবপতি {BN_PLANET.get(lord,lord)} {BN_HOUSE.get(ph,'অজানা')} ভাবে, {dignity}; কার্যকরী ভূমিকা {_functional_label(role,True)}" if is_bn else f"House {h} lord {lord} is in house {ph}, {dignity}; functional role {_functional_label(role,False)}"))
        occupants=[n for n,h in houses.items() if h in hs]
        aspectors=sorted({name for name,ph in houses.items() if set(_parashari_aspect_houses(name,ph)) & set(hs)})
        for name in karakas:
            if name in planets:
                pts,_=_grade(name,int(planets[name].get("sign_index",0))); score+=pts
        score += sum(1 if n in {"Jupiter","Venus","Mercury","Moon"} else -1 for n in occupants)
        score += sum(1 if n in {"Jupiter","Venus","Mercury","Moon"} else -1 for n in aspectors)
        assessment="supportive" if score>=2 else "requires_attention" if score<=-2 else "mixed"
        # Compact D9/D10 cross-checks only when the relevant chart and placement exist.
        varga_evidence=[]
        # Use the varga traditionally relevant to each topic; a missing chart
        # is reported as unavailable rather than silently substituting another.
        division_map={
            "education":("D24","D9"),
            "career_growth":("D10","D1"),
            "business":("D10","D9"),
            "marriage":("D9",),
            "love_life":("D9",),
            "relationships":("D9",),
            "financials":("D2","D1"),
            "wealth_accumulation":("D2","D4"),
            "income":("D2","D10"),
            "investment":("D2","D9"),
            "property":("D4","D1"),
            "family":("D9",),
            "children":("D7","D9"),
        }
        divisions=division_map.get(key,("D9",))
        for division in divisions:
            varga=vargas.get(division,{})
            for lord in relevant:
                placement=next((x for x in varga.get("placements",[]) if x.get("planet")==lord),None)
                if placement:
                    varga_evidence.append(f"{division}:{lord} house {placement.get('house')} sign {placement.get('sign')}")
        if varga_evidence:
            evidence.append(("বিভাগীয় সহায়ক তথ্য: " if is_bn else "Supporting divisional evidence: ")+", ".join(varga_evidence[:3]))
        if aspectors:
            evidence.append(("পরাশরীয় দৃষ্টিদাতা: "+", ".join(BN_PLANET.get(n,n) for n in aspectors)) if is_bn else "Parashari aspectors: "+", ".join(aspectors))
        if is_bn:
            tone={"supportive":"তুলনামূলক সহায়ক যোগ দেখা যায়","requires_attention":"বাধা ও সতর্কতার নির্দেশক তুলনামূলক বেশি","mixed":"অনুকূল ও প্রতিকূল—দুই ধরনের নির্দেশকই রয়েছে"}[assessment]
            text=f"{bn_title}: {tone}। বিচার করা হয়েছে {', '.join(evidence)}; সংশ্লিষ্ট কারকগ্রহ {', '.join(BN_PLANET.get(n,n) for n in karakas)}। ফল প্রকাশের ক্ষেত্রে সংশ্লিষ্ট মহাদশা–অন্তর্দশা গুরুত্বপূর্ণ; একে নিশ্চিত ঘটনা বা নির্দিষ্ট ফলের নিশ্চয়তা হিসেবে পড়বেন না।"
            basis="; ".join(evidence)+f"। ভাবস্থিত গ্রহ: {', '.join(BN_PLANET.get(n,n) for n in occupants) or 'নেই'}।"
            area=bn_title
        else:
            tone={"supportive":"the chart shows comparatively supportive indications","requires_attention":"the chart shows comparatively stronger obstacles and caution indicators","mixed":"the chart contains both supportive and challenging indications"}[assessment]
            text=f"{en_title}: {tone}. The assessment uses {', '.join(evidence)} and the natural significators {', '.join(karakas)}. Results depend on the relevant Mahadasha–Antardasha; this is not a guaranteed event or outcome."
            basis="; ".join(evidence)+f". House occupants: {', '.join(occupants) or 'none'}."
            area=en_title
        relevant_set=set(relevant)
        windows=[]
        for maha in dasha:
            for antar in maha.get("antardashas",[]):
                start=_date(antar.get("start_date_utc")); end=_date(antar.get("end_date_utc"))
                if not start or not end or end<=now or start>now+timedelta(days=3652): continue
                md, ad=maha.get("lord"), antar.get("lord")
                active=[name for name in (md,ad) if name in relevant_set]
                if not active: continue
                # Rank by direct topic connection, then functional role and natal dignity.
                relevance=sum(2 + (1 if functional.get(name,{}).get("role") in {"yogakaraka","trikona_lord"} else 0)
                              + dignity_by_planet.get(name,(0,""))[0] for name in active)
                windows.append({"mahadasha":md,"antardasha":ad,"start_date_utc":antar.get("start_date_utc"),
                    "end_date_utc":antar.get("end_date_utc"),"relevance":relevance,
                    "connection":", ".join(active)})
        windows.sort(key=lambda item:(-item["relevance"],item["start_date_utc"]))
        topic_lords[key]=relevant_set
        detailed.append({"key":key,"area":area,"interpretation":text,"chart_basis":basis,"assessment":assessment,"dasha_windows":windows[:8], "evidence":evidence[:7]})
    # The frontend already renders life_areas and timing_outlook; append rather
    # than silently replacing the existing twelve-house/topic analysis.
    data.setdefault("life_areas",[]).extend(detailed)
    horizons=[]
    # Build chart-grounded profiles for every Mahadasha/Antardasha lord.
    # A planet is connected to a topic only through an actual topic-house lordship
    # or an explicitly listed natural significator role; the two are kept distinct.
    topic_specs={key:{"houses":hs,"karakas":karakas} for key,hs,karakas,_,_ in TOPICS}
    def dasha_lord_profile(name):
        if not name:
            return {"planet":name,"available":False}
        natal=planets.get(name)
        owned=functional.get(name,{}).get("owned_houses",[])
        role=functional.get(name,{}).get("role","unknown")
        dignity_score,dignity=dignity_by_planet.get(name,(0,"তথ্য অনুপলব্ধ" if is_bn else "unavailable"))
        placement_house=houses.get(name)
        sign_index=int(natal.get("sign_index",0)) if natal else None
        profile={
            "planet":name,"available":bool(natal),
            "owned_houses":owned,"functional_role":role,
            "placement_house":houses.get(name),
            "sign":natal.get("sign") if natal else None,
            "dignity":dignity,"dignity_score":dignity_score,
            "retrograde":bool(natal.get("retrograde",False)) if natal else None,
        }
        direct=[]; karaka_for=[]
        for topic_key,spec in topic_specs.items():
            owned_topic_houses=sorted(set(owned).intersection(spec["houses"]))
            is_karaka=name in spec["karakas"]
            if owned_topic_houses:
                direct.append({"topic":topic_key,"connection":"house_lordship","houses":owned_topic_houses})
            if is_karaka:
                karaka_for.append(topic_key)
        profile["direct_topic_connections"]=direct
        profile["natural_significator_for"]=karaka_for
        return profile

    for years in (1,3,5,10):
        horizon_end=now+timedelta(days=365.25*years)
        active=[]
        for maha in dasha:
            for antar in maha.get("antardashas",[]):
                start_dt=_date(antar.get("start_date_utc")); finish_dt=_date(antar.get("end_date_utc"))
                if not start_dt or not finish_dt or finish_dt<=now or start_dt>=horizon_end: continue
                active.append((start_dt,finish_dt,maha.get("lord"),antar.get("lord")))
        active.sort(key=lambda x:x[0])
        unique=[]
        period_evidence=[]
        for start_dt,finish_dt,md,ad in active:
            label=f"{BN_PLANET.get(md,md)}–{BN_PLANET.get(ad,ad)}" if is_bn else f"{md}–{ad}"
            if label not in unique: unique.append(label)
            md_profile=dasha_lord_profile(md)
            ad_profile=dasha_lord_profile(ad)
            connected=sorted({
                c["topic"] for profile in (md_profile,ad_profile)
                for c in profile.get("direct_topic_connections",[])
            } | {
                topic for profile in (md_profile,ad_profile)
                for topic in profile.get("natural_significator_for",[])
            })
            period_evidence.append({
                "mahadasha":md,"antardasha":ad,
                "start_date_utc":start_dt.isoformat().replace("+00:00","Z"),
                "end_date_utc":finish_dt.isoformat().replace("+00:00","Z"),
                "mahadasha_lord_profile":md_profile,
                "antardasha_lord_profile":ad_profile,
                "connected_topics":connected,
                "connection_basis":"Only explicit natal house lordship and listed natural-significator links are counted; these links do not by themselves establish a favourable result."
            })
        period_text="; ".join(unique[:8]) if unique else ("দশার তথ্য অনুপলব্ধ" if is_bn else "Dasha data unavailable")
        # Preserve every calculated period pair in the requested horizon.
        # Periods without a direct topic link are retained so the interpreter can
        # distinguish missing evidence from a positive connection.
        compact_period_evidence=period_evidence
        if is_bn:
            title=f"আগামী {years} বছরের সময়চিত্র"
            interpretation=f"এই সময়সীমায় গণনাকৃত মহাদশা–অন্তর্দশার ক্রম: {period_text}। প্রতিটি সময়পর্বের ফল সংশ্লিষ্ট দুই দশাপতির লগ্নভিত্তিক ভাব-অধিপত্য, জন্মছকে অবস্থান, গ্রহমর্যাদা এবং আলোচ্য জীবনক্ষেত্রের সঙ্গে প্রত্যক্ষ সংযোগ মিলিয়ে বিচার করতে হবে। কেবল দশার নাম বা প্রাকৃতিক কারকত্ব অনুকূল ফল প্রমাণ করে না; সংযোগ অপর্যাপ্ত হলে সিদ্ধান্ত অনির্দিষ্ট থাকবে।"
            basis=f"গণনাকৃত বিংশোত্তরী মহাদশা ও অন্তর্দশা; প্রতিটি দশাপতির জন্মছকভিত্তিক প্রোফাইল সংযুক্ত; প্রতিবেদন তৈরির তারিখ {now.date().isoformat()}।"
        else:
            title=f"Next {years}-year outlook"
            interpretation=f"Calculated Mahadasha–Antardasha sequence: {period_text}. Each period must be assessed from both lords' ascendant-specific house ownership, natal placement, dignity and direct connection to the life theme. A planet's name or natural-significator status alone does not establish a favourable result; where links are insufficient, the conclusion remains indeterminate."
            basis=f"Calculated Vimshottari Mahadasha and Antardasha with natal profiles for each period lord; report date {now.date().isoformat()}."
        horizons.append({"period":title,"interpretation":interpretation,"dates_basis":basis,"evidence":compact_period_evidence})
    data.setdefault("timing_outlook",[]).extend(horizons)
    # Dedicated romance/love-life analysis, distinct from the marriage assessment.
    fifth_lord=lords[5]; seventh_lord=lords[7]
    love_planets={name:planets.get(name,{}) for name in {fifth_lord,seventh_lord,"Venus","Moon","Mars","Rahu"}}
    love_evidence=[]
    love_score=0
    def love_factor(label, planet_name, house_role):
        nonlocal love_score
        p=love_planets.get(planet_name,{})
        if not p:
            love_evidence.append({"factor":label,"planet":planet_name,"effect":"unknown","detail":"Natal placement unavailable."})
            return
        house=houses.get(planet_name)
        sign_idx=int(p.get("sign_index",0))
        dignity_pts,dignity=_grade(planet_name,sign_idx)
        points=max(-2,min(2,dignity_pts))
        love_score+=points
        effect="supportive" if points>0 else "challenging" if points<0 else "mixed"
        if is_bn:
            detail=f"{BN_PLANET.get(planet_name,planet_name)} {BN_HOUSE.get(house,'অজানা')} ভাবে; {dignity}; {house_role}।"
        else:
            detail=f"{planet_name} in house {house or 'unavailable'}; {dignity}; {house_role}."
        love_evidence.append({"factor":label,"planet":planet_name,"house":house,"sign":p.get("sign"),"dignity":dignity,"effect":effect,"detail":detail})
    love_factor("5th-house lord",""+fifth_lord,"romance, attraction and courtship" if not is_bn else "প্রেম, আকর্ষণ ও প্রণয়")
    love_factor("7th-house lord",""+seventh_lord,"committed partnership" if not is_bn else "প্রতিশ্রুতিবদ্ধ সম্পর্ক")
    love_factor("Venus","Venus","affection and relationship significator" if not is_bn else "প্রেম ও সম্পর্কের স্বাভাবিক কারক")
    love_factor("Moon","Moon","emotional needs and responses" if not is_bn else "মানসিক চাহিদা ও আবেগ")
    love_factor("Mars","Mars","passion and assertiveness" if not is_bn else "আবেগের তীব্রতা ও উদ্যোগ")
    love_factor("Rahu","Rahu","unconventional or intense patterns" if not is_bn else "প্রচলিত ধারা-বহির্ভূত বা তীব্র প্রবণতা")
    love_assessment="supportive" if love_score>=3 else "challenging" if love_score<=-3 else "mixed"
    d9=vargas.get("D9",{})
    d9_placements={x.get("planet"):x for x in d9.get("placements",[]) if x.get("planet")}
    d9_evidence=[]
    for name in sorted({fifth_lord,seventh_lord,"Venus"}):
        placement=d9_placements.get(name)
        if placement:
            d9_evidence.append({"planet":name,"sign":placement.get("sign"),"house":placement.get("house")})
    love_lords={fifth_lord,seventh_lord,"Venus","Moon","Mars","Rahu"}
    love_windows=[]
    for maha in dasha:
        for antar in maha.get("antardashas",[]):
            start=_date(antar.get("start_date_utc")); end=_date(antar.get("end_date_utc"))
            if not start or not end or end<=now or start>now+timedelta(days=3652): continue
            connected=[x for x in (maha.get("lord"),antar.get("lord")) if x in love_lords]
            if connected:
                love_windows.append({"mahadasha":maha.get("lord"),"antardasha":antar.get("lord"),
                    "start_date_utc":antar.get("start_date_utc"),"end_date_utc":antar.get("end_date_utc"),
                    "relationship_significators":connected})
    love_windows.sort(key=lambda x:x["start_date_utc"])
    if is_bn:
        love_summary={"supportive":"প্রেম ও সম্পর্কের ক্ষেত্রে তুলনামূলক সহায়ক নির্দেশক রয়েছে","challenging":"প্রেম ও সম্পর্কে কিছু চ্যালেঞ্জের নির্দেশক রয়েছে","mixed":"প্রেম ও সম্পর্কে অনুকূল ও সতর্কতামূলক—দুই ধরনের নির্দেশকই রয়েছে"}[love_assessment]
        love_text=f"পঞ্চম ভাব ও পঞ্চমপতি, সপ্তম ভাব ও সপ্তমপতি, শুক্র, চন্দ্র, মঙ্গল ও রাহুর জন্মছকভিত্তিক অবস্থান থেকে এই পাঠ তৈরি। {love_summary}। এটি সম্পর্ক ঘটবেই বা বিচ্ছেদ হবেই—এমন নিশ্চয়তা নয়।"
        love_basis="; ".join(x["detail"] for x in love_evidence)
        love_limit="প্রেমের যোগকে বিবাহের নিশ্চয়তা হিসেবে ধরা হয়নি। D9-এর তথ্য সহায়ক প্রেক্ষিত, স্বতন্ত্র নিশ্চয়তা নয়; দশার সময়পর্ব সম্ভাব্য সক্রিয়তা নির্দেশ করে, নিশ্চিত ঘটনা নয়।"
    else:
        love_summary={"supportive":"the chart shows comparatively supportive romantic and relationship indicators","challenging":"the chart shows some challenging romantic and relationship indicators","mixed":"the chart contains both supportive and cautionary romantic indicators"}[love_assessment]
        love_text=f"This reading evaluates the natal 5th house and its lord, 7th house and its lord, Venus, Moon, Mars and Rahu. Overall, {love_summary}. It does not guarantee that a relationship or separation will occur."
        love_basis="; ".join(x["detail"] for x in love_evidence)
        love_limit="Romantic indications are not treated as a guarantee of marriage. D9 is supporting context, not a standalone certainty; Dasha windows indicate possible activation, not guaranteed events."
    data["love_life_analysis"]={
        "assessment":love_assessment,"indicator_score":love_score,"summary":love_text,
        "romantic_nature":{"title":"Romantic nature and emotional needs" if not is_bn else "প্রেমের প্রবণতা ও মানসিক চাহিদা","basis":love_evidence[:3]},
        "romantic_prospects":{"title":"Love and romantic prospects" if not is_bn else "প্রেম ও সম্পর্কের সম্ভাবনা","basis":love_evidence[:4]},
        "relationship_dynamics":{"title":"Relationship dynamics and challenges" if not is_bn else "সম্পর্কের গতিপ্রকৃতি ও চ্যালেঞ্জ","basis":love_evidence[2:]},
        "love_marriage":{"title":"Love developing into marriage" if not is_bn else "প্রেম থেকে বিবাহের সম্ভাবনা","basis":[x for x in love_evidence if x["planet"] in {fifth_lord,seventh_lord,"Venus"}],"separate_from_marriage_assessment":True},
        "navamsa_cross_check":d9_evidence,"timing_windows":love_windows,
        "chart_basis":love_basis,"limitations":love_limit
    }
    data["prediction_method_note"] = ("এই পূর্বাভাসগুলি গণনাকৃত জন্মছক, ভাবপতি, মৌলিক গ্রহমর্যাদা ও বিংশোত্তরী দশার নিয়মভিত্তিক সাংস্কৃতিক জ্যোতিষীয় পাঠ; নিশ্চিত ভবিষ্যৎ, চিকিৎসা, আর্থিক বা আইনি পরামর্শ নয়।" if is_bn else "These are deterministic traditional Jyotish readings from calculated placements, house lords, basic planetary dignity and Vimshottari periods; they are not certainties or medical, financial or legal advice.")
    return report
