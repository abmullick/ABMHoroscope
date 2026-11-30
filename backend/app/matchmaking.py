"""Deterministic Ashtakoota compatibility and Manglik comparison.

Scoring convention: Muhurta Chintamani tables as transcribed at
thetelugucalendar.com/marriage-matching/method/ (accessed 2026-11-30).
The directional bride-row/groom-column convention is retained explicitly.
"""
from __future__ import annotations

NAKSHATRAS = ["Ashwini","Bharani","Krittika","Rohini","Mrigashira","Ardra","Punarvasu","Pushya","Ashlesha","Magha","Purva Phalguni","Uttara Phalguni","Hasta","Chitra","Swati","Vishakha","Anuradha","Jyeshtha","Mula","Purva Ashadha","Uttara Ashadha","Shravana","Dhanishta","Shatabhisha","Purva Bhadrapada","Uttara Bhadrapada","Revati"]
RASHIS = ["Aries","Taurus","Gemini","Cancer","Leo","Virgo","Libra","Scorpio","Sagittarius","Capricorn","Aquarius","Pisces"]
RASHI_LORDS = ["Mars","Venus","Mercury","Moon","Sun","Mercury","Venus","Mars","Jupiter","Saturn","Saturn","Jupiter"]
VARNA = [1,2,3,0,1,2,3,0,1,2,3,0]  # Brahmin=0, Kshatriya=1, Vaishya=2, Shudra=3
VASHYA = ["quadruped","quadruped","human","water","wild","human","human","insect","quadruped","water","water","water"]
GANA = ["Deva","Manushya","Rakshasa","Manushya","Deva","Manushya","Deva","Deva","Rakshasa","Rakshasa","Manushya","Manushya","Deva","Rakshasa","Deva","Rakshasa","Deva","Rakshasa","Rakshasa","Manushya","Manushya","Deva","Rakshasa","Rakshasa","Manushya","Manushya","Deva"]
NADI = ["Adi","Madhya","Antya","Antya","Madhya","Adi","Adi","Madhya","Antya","Antya","Madhya","Adi","Adi","Madhya","Antya","Antya","Madhya","Adi","Adi","Madhya","Antya","Antya","Madhya","Adi","Adi","Madhya","Antya"]
YONI = ["Horse","Elephant","Sheep","Serpent","Serpent","Dog","Cat","Sheep","Cat","Rat","Rat","Cow","Buffalo","Tiger","Buffalo","Tiger","Deer","Deer","Dog","Monkey","Mongoose","Monkey","Lion","Horse","Lion","Cow","Elephant"]
YONI_NAMES = ["Horse","Elephant","Sheep","Serpent","Dog","Cat","Rat","Cow","Buffalo","Tiger","Deer","Monkey","Mongoose","Lion"]
YONI_MATRIX = [
[4,2,3,2,2,3,3,3,0,1,3,2,2,1],
[2,4,3,2,2,3,3,3,3,2,2,2,2,0],
[3,3,4,3,2,3,1,3,3,1,3,0,3,1],
[2,2,3,4,2,2,1,1,2,2,2,2,0,2],
[2,2,2,2,4,1,1,2,2,1,0,2,2,1],
[2,2,3,2,1,4,0,2,2,1,2,2,2,2],
[2,2,2,1,1,0,4,2,2,2,2,2,2,1],
[3,2,3,1,2,2,2,4,3,0,3,2,3,1],
[0,3,3,2,2,2,2,3,4,1,2,2,2,3],
[1,2,1,2,1,1,2,0,1,4,2,1,2,2],
[3,2,3,2,0,2,2,3,2,1,4,2,2,2],
[2,3,0,2,2,2,2,2,2,1,2,4,2,3],
[2,2,3,0,2,2,2,3,2,2,2,2,4,2],
[1,0,1,2,1,2,1,1,3,2,2,2,2,4],
]
# bride rows, groom columns
GANA_MATRIX = [[6,5,1],[6,6,0],[0,0,6]]
MAITRI = [
[5,5,5,4,5,0,0],[5,5,4,1,4,.5,.5],[5,4,5,.5,5,3,.5],
[4,1,.5,5,.5,5,4],[5,4,5,.5,5,.5,3],[0,.5,3,5,.5,5,5],[0,.5,.5,4,3,5,5]
]
FRIEND = {"Sun":{"Moon","Mars","Jupiter"},"Moon":{"Sun","Mercury"},"Mars":{"Sun","Moon","Jupiter"},"Mercury":{"Sun","Venus"},"Jupiter":{"Sun","Moon","Mars"},"Venus":{"Mercury","Saturn"},"Saturn":{"Mercury","Venus"}}
ENEMY = {"Sun":{"Venus","Saturn"},"Moon":set(),"Mars":{"Mercury"},"Mercury":{"Moon"},"Jupiter":{"Mercury","Venus"},"Venus":{"Sun","Moon"},"Saturn":{"Sun","Moon","Mars"}}
def _relation(a,b):
    if a==b:return "same"
    if b in FRIEND.get(a,set()):return "friend"
    if b in ENEMY.get(a,set()):return "enemy"
    return "neutral"
def _maitri_points(a,b):
    x,y=_relation(a,b),_relation(b,a)
    pair={x,y}
    if pair=={"same"} or pair=={"friend"}:return 5
    if pair=={"friend","neutral"}:return 4
    if pair=={"neutral"}:return 3
    if pair=={"friend","enemy"}:return 1
    if pair=={"neutral","enemy"}:return .5
    return 0
def _tara(a,b):
    # Count inclusively from bride A to groom B, and in reverse.
    forward=(b-a)%27+1; reverse=(a-b)%27+1
    good=lambda n:n%9 not in {3,5,7}
    return (1.5 if good(forward) else 0)+(1.5 if good(reverse) else 0),forward,reverse
def _vashya_points(a,b):
    matrix={"human":{"human":2,"quadruped":.5,"water":.5,"insect":1,"wild":0},
            "quadruped":{"human":.5,"quadruped":2,"water":2,"insect":2,"wild":0},
            "water":{"human":.5,"quadruped":2,"water":2,"insect":2,"wild":0},
            "insect":{"human":1,"quadruped":2,"water":2,"insect":2,"wild":0},
            "wild":{"human":0,"quadruped":0,"water":0,"insect":0,"wild":2}}
    return matrix[a][b]
def _sign_index(planet):
    if planet.get("sign_index") is not None:return int(planet["sign_index"])
    return RASHIS.index(planet.get("sign")) if planet.get("sign") in RASHIS else 0

def _manglik(chart):
    asc=chart.get("ascendant",{}).get("sign_index")
    moon=next((p for p in chart.get("planets",[]) if p.get("name")=="Moon"),{})
    venus=next((p for p in chart.get("planets",[]) if p.get("name")=="Venus"),{})
    mars=next((p for p in chart.get("planets",[]) if p.get("name")=="Mars"),{})
    if not mars or asc is None:return {"available":False}
    mars_sign=_sign_index(mars)
    def house_from(sign):return (mars_sign-sign)%12+1
    moon_sign=_sign_index(moon) if moon else int(asc); venus_sign=_sign_index(venus) if venus else int(asc)
    positions={"Ascendant":house_from(int(asc)),"Moon":house_from(moon_sign),"Venus":house_from(venus_sign)}
    dosha={k:v in {1,2,4,7,8,12} for k,v in positions.items()}
    return {"available":True,"mars_sign":mars.get("sign"),"houses_from":positions,"dosha_from":dosha,"present":any(dosha.values()),
            "method":"Mars in houses 1, 2, 4, 7, 8 or 12 from Ascendant, Moon or Venus; cancellation rules are not applied automatically."}
def calculate_match(chart_a,chart_b):
    pa=next((p for p in chart_a.get("planets",[]) if p.get("name")=="Moon"),None)
    pb=next((p for p in chart_b.get("planets",[]) if p.get("name")=="Moon"),None)
    if not pa or not pb or not pa.get("nakshatra") or not pb.get("nakshatra"):
        raise ValueError("Moon sign and nakshatra are required for Ashtakoota matching")
    na=NAKSHATRAS.index(pa["nakshatra"]["name"]); nb=NAKSHATRAS.index(pb["nakshatra"]["name"])
    ra=_sign_index(pa); rb=_sign_index(pb)
    tara,ta,tb=_tara(na,nb)
    varna=1 if VARNA[rb]<=VARNA[ra] else 0
    vashya=_vashya_points(VASHYA[ra],VASHYA[rb])
    yoni=YONI_MATRIX[YONI_NAMES.index(YONI[na])][YONI_NAMES.index(YONI[nb])]
    graha=_maitri_points(RASHI_LORDS[ra],RASHI_LORDS[rb])
    gana=GANA_MATRIX[["Deva","Manushya","Rakshasa"].index(GANA[na])][["Deva","Manushya","Rakshasa"].index(GANA[nb])]
    d=(rb-ra)%12+1; reverse=(ra-rb)%12+1
    bhakoot=0 if (d,reverse) in {(2,12),(12,2),(5,9),(9,5),(6,8),(8,6)} else 7
    nadi=0 if NADI[na]==NADI[nb] else 8
    rows=[
      {"key":"varna","name":"Varna","max":1,"score":varna,"a":VARNA[ra],"b":VARNA[rb],"basis":"Moon-sign varna comparison; traditional directional rule."},
      {"key":"vashya","name":"Vashya","max":2,"score":vashya,"a":VASHYA[ra],"b":VASHYA[rb],"basis":"Moon-sign vashya classes; directional table."},
      {"key":"tara","name":"Tara / Dina","max":3,"score":tara,"a":ta,"b":tb,"basis":"Inclusive nakshatra counts in both directions; Vipat, Pratyari and Naidhana are unfavourable."},
      {"key":"yoni","name":"Yoni","max":4,"score":yoni,"a":YONI[na],"b":YONI[nb],"basis":"Nakshatra animal pairing from the selected traditional matrix."},
      {"key":"graha_maitri","name":"Graha Maitri","max":5,"score":graha,"a":RASHI_LORDS[ra],"b":RASHI_LORDS[rb],"basis":"Natural friendship of Moon-sign lords."},
      {"key":"gana","name":"Gana","max":6,"score":gana,"a":GANA[na],"b":GANA[nb],"basis":"Bride-row / groom-column nakshatra gana table."},
      {"key":"bhakoot","name":"Bhakoot / Rashi","max":7,"score":bhakoot,"a":RASHIS[ra],"b":RASHIS[rb],"basis":"2/12, 5/9 and 6/8 sign axes score zero."},
      {"key":"nadi","name":"Nadi","max":8,"score":nadi,"a":NADI[na],"b":NADI[nb],"basis":"Same Nadi scores zero; different Nadis score eight."},
    ]
    total=round(sum(x["score"] for x in rows),2)
    same_rashi=ra==rb; same_star=na==nb
    exceptions=[]
    if bhakoot==0 and RASHI_LORDS[ra]==RASHI_LORDS[rb] and nadi>0:exceptions.append("Bhakoot exception: same Moon-sign lord; traditional exception noted, no points restored.")
    if same_rashi and not same_star:exceptions.append("Same Moon sign with different nakshatras: traditional Nadi/Gana exception may apply.")
    if same_star and not same_rashi:exceptions.append("Same nakshatra in different Moon signs: traditional Nadi/Gana exception may apply.")
    if same_star and same_rashi and pa["nakshatra"].get("pada")!=pb["nakshatra"].get("pada"):exceptions.append("Same nakshatra and sign but different padas: a traditional exception is noted.")
    return {
      "method":"Ashtakoota / 36-point Guna Milan",
      "scoring_convention":"Muhurta Chintamani table convention; person A is the bride-row and person B is the groom-column for directional kootas.",
      "person_a":{"moon_sign":RASHIS[ra],"moon_sign_lord":RASHI_LORDS[ra],"nakshatra":pa["nakshatra"]["name"],"pada":pa["nakshatra"].get("pada"),"longitude":pa.get("longitude")},
      "person_b":{"moon_sign":RASHIS[rb],"moon_sign_lord":RASHI_LORDS[rb],"nakshatra":pb["nakshatra"]["name"],"pada":pb["nakshatra"].get("pada"),"longitude":pb.get("longitude")},
      "kootas":rows,"total":total,"maximum":36,
      "traditional_band":"traditionally acceptable threshold (18+)" if total>=18 else "below the commonly cited 18-point threshold",
      "nadi_dosha":nadi==0,"bhakoot_dosha":bhakoot==0,
      "traditional_exceptions_to_review":exceptions,
      "manglik":{"person_a":_manglik(chart_a),"person_b":_manglik(chart_b)},
      "limitations":["Traditional Jyotish compatibility model, not a scientific measure of relationship success.","Directional table convention is explicit; other lineages may differ, particularly in Vashya and Yoni.","Dosha cancellation is flagged for human review and does not automatically restore points.","Full 7th/8th-house, Navamsa and Dasha comparison is not replaced by the 36-point score."]
    }
