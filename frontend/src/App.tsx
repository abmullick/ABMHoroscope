import { useEffect, useMemo, useState } from "react";
import {
  Sparkles, CalendarDays, MapPin, Moon, Sun, Download, LoaderCircle,
  ChevronDown, ChevronUp, Orbit, ChartNoAxesCombined, Clock3, Settings2,
  Info, ShieldCheck, Activity, Telescope, Menu, X, BookOpen, LogOut, HelpCircle, Search
} from "lucide-react";

const API = import.meta.env.VITE_API_BASE_URL || "https://abm-horoscope-api.onrender.com";

type Placement = { planet: string; sign: string; sign_index: number; house: number };
type DivisionalChart = { name: string; division: number; ascendant_sign: string; ascendant_sign_index: number; placements: Placement[] };
type Pratyantardasha = { lord: string; duration_years: number; start_date_utc: string; end_date_utc: string };
type Antardasha = { lord: string; duration_years: number; start_date_utc: string; end_date_utc: string; pratyantardashas: Pratyantardasha[] };
type Mahadasha = {
  lord: string; duration_years: number; remaining_at_birth_years: number | null;
  start_date_utc: string; end_date_utc: string; antardashas: Antardasha[];
};
type Horoscope = {
  birth: { name: string; place_name: string; birth_datetime: string; birth_datetime_utc: string };
  settings: { ayanamsa: string; node_type: string; dasha_year_days: number };
  bengali_calendar: { method: string; month: string; day: number; bangabda_year: number; calculation_scope: string; boundary_rule: string };
  ascendant: { sign: string; degree_in_sign: number; nakshatra: { name: string; pada: number } };
  nakshatra: { name: string; pada: number };
  panchanga: { tithi: { number:number; name:string; paksha:string; elapsed_fraction:number }; yoga:{index:number;name:string}; karana:{index:number;name:string}; sunrise_local:string|null; sunset_local:string|null; ishtakaal_ghati:number|null; ishtakaal_pala:number|null };
  planets: Array<{
    name: string; sign: string; longitude: number; degree_in_sign: number; retrograde: boolean;
    daily_motion_degrees: number | null; nakshatra: { name: string; pada: number; longitude_within_nakshatra_degrees: number };
  }>;
  charts: Record<string, DivisionalChart>;
  bhava_chalit: { method: string; method_label: string; boundary_convention: string; houses: Array<{house:number;start_longitude:number;end_longitude:number;span_degrees:number;madhya_longitude:number;madhya_sign_index:number;madhya_sign:string;madhya_degree_in_sign:number;planets:string[]}>; placements: Array<{planet:string;longitude:number;sign_index:number;sign:string;degree_in_sign:number;retrograde:boolean;bhava_house:number;whole_sign_house:number;shifted:boolean}> };
  vimshottari: { starting_lord: string; balance_at_birth_years: number; elapsed_fraction_percent: number; mahadashas: Mahadasha[]; current: {as_of_utc:string;mahadasha:string|null;antardasha:string|null;pratyantardasha:string|null;mahadasha_end_utc:string|null}; dasha_sandhi: Array<{from_lord:string;to_lord:string;transition_date_utc:string}>; note: string };
  remedies: {method:string;status:string;remedies:Array<{priority:number;category:string;planet:string;issue:string;chart_basis:string;recommended_focus:string;gemstone:string|null;plant_root:string|null;mantra:string;simple_alternative:string;caution:string;confidence:string}>;overall_note:string};
  predictions?: {life_areas:Array<{key:string;area:string;interpretation:string;chart_basis:string;assessment:string;dasha_windows:Array<{mahadasha:string;antardasha:string;start_date_utc:string;end_date_utc:string}>}>;timing_outlook:Array<{period:string;interpretation:string;dates_basis:string}>;method_note:string};
  love_life_analysis: {
    assessment: "supportive" | "mixed" | "challenging";
    indicator_score: number;
    summary: string;
    romantic_nature: {title:string;basis:Array<{factor:string;planet:string;effect:string;detail:string}>};
    romantic_prospects: {title:string;basis:Array<{factor:string;planet:string;effect:string;detail:string}>};
    relationship_dynamics: {title:string;basis:Array<{factor:string;planet:string;effect:string;detail:string}>};
    love_marriage: {title:string;basis:Array<{factor:string;planet:string;effect:string;detail:string}>;separate_from_marriage_assessment:boolean};
    navamsa_cross_check:Array<{planet:string;sign?:string;house?:number}>;
    timing_windows:Array<{mahadasha:string;antardasha:string;start_date_utc:string;end_date_utc:string;relationship_significators:string[]}>;
    chart_basis:string;
    limitations:string;
  };
  marriage_analysis: {
    score: number; assessment: "supportive" | "mixed" | "challenging";
    seventh_house: { sign_index: number; lord: string; occupants: string[] };
    seventh_lord: { planet: string; sign: string; house: number; degree_in_sign: number };
    venus: { sign: string; house: number };
    navamsa: { seventh_sign: string; seventh_lord: string; seventh_lord_house: number; seventh_house_occupants: string[] };
    evidence: Array<{ factor: string; effect: "supportive" | "challenging" | "mixed"; detail: string }>;
    timing_windows: Array<{ mahadasha: string; antardasha: string; start_date_utc: string; end_date_utc: string; duration_years: number; significators: string[] }>;
    timing_basis: string; limitations: string;
  };
  engine_version: string;
  ayanamsa_degrees: number;
  julian_day_ut: number;
};
type Place = { label: string; lat: number; lon: number };
type AIInterpretation = {
  provider: string; model: string; language: ReportLanguage;
  topic_interpretations: Array<{key:string;interpretation:string}>;
  horizon_interpretations: Array<{period:string;interpretation:string}>;
  source: "prediction_outlook.py"; source_is_immutable: true;
};
type ReportLanguage = 'en' | 'bn' | 'both';
const localDateInputValue=()=>{
  const now=new Date();
  return `${now.getFullYear()}-${String(now.getMonth()+1).padStart(2,"0")}-${String(now.getDate()).padStart(2,"0")}`;
};
const REPORT_BN: Record<string,string> = {
"BIRTH DETAILS":"জন্মের বিবরণ","Build your birth chart":"জন্মছক তৈরি করুন","Date of birth":"জন্মতারিখ","Birth time":"জন্মসময়","UTC offset at birth":"জন্মসময়ের UTC পার্থক্য","Birthplace":"জন্মস্থান","Advanced options":"উন্নত বিকল্প","OPTIONAL":"ঐচ্ছিক","Rahu / Ketu calculation":"রাহু / কেতু গণনা","Use engine default":"ইঞ্জিনের পূর্বনির্ধারিত মান","Mean lunar node":"মধ্যম চন্দ্রনোড","True lunar node":"প্রকৃত চন্দ্রনোড","Vimshottari Dasha year":"বিংশোত্তরী দশাবর্ষ","Generate horoscope":"জন্মপত্রিকা তৈরি করুন","Calculating horoscope…":"জন্মপত্রিকা গণনা হচ্ছে…","Export JSON":"JSON ফাইল ডাউনলোড","02 / YOUR HOROSCOPE":"০২ / আপনার জন্মপত্রিকা","ASCENDANT":"লগ্ন","JANMA NAKSHATRA":"জন্মনক্ষত্র","VARGA EXPLORER":"বর্গচক্র অনুসন্ধান","Divisional chart placements":"বিভাগীয় চক্রে গ্রহের অবস্থান","GRAHA POSITIONS":"গ্রহের অবস্থান","Planetary details":"গ্রহের বিস্তারিত","Planet":"গ্রহ","Sign":"রাশি","Degree":"ডিগ্রি","Nakshatra":"নক্ষত্র","Motion":"গতি","Retrograde":"বক্রী","Direct":"মার্গী","Panchanga":"পঞ্জিকা","Tithi":"তিথি","Paksha":"পক্ষ","Yoga":"যোগ","Karana":"করণ","Sunrise":"সূর্যোদয়","Sunset":"সূর্যাস্ত","Ishtakaal":"ইষ্টকাল","Shukla":"শুক্লপক্ষ","Krishna":"কৃষ্ণপক্ষ","VIMSHOTTARI TIMELINE":"বিংশোত্তরী দশার সময়রেখা","Mahadasha & Antardasha":"মহাদশা ও অন্তর্দশা","SUB-PERIODS":"অন্তর্দশা","CALCULATION RECORD":"গণনার নথি","Technical details":"গণনার বিবরণ","Ayanamsa":"অয়নাংশ","Lunar nodes":"চন্দ্রনোড","Dasha year":"দশাবর্ষ","Julian day UT":"জুলিয়ান দিবস (UT)","Your chart awaits":"আপনার জন্মছকের অপেক্ষায়","Generate your chart to explore planetary placements, 12 divisional charts and Vimshottari Dasha timelines.":"গ্রহের অবস্থান, বারোটি বিভাগীয় ছক এবং বিংশোত্তরী দশার সময়রেখা দেখতে আপনার জন্মছক তৈরি করুন।","Ascendant":"লগ্ন","House":"ভাব","Pada":"পদ","Name":"নাম","Latitude":"অক্ষাংশ","Longitude":"দ্রাঘিমাংশ","Coordinates selected ·":"নির্বাচিত স্থানাঙ্ক ·","Finding matching places…":"স্থান খোঁজা হচ্ছে…","SELECT THE CORRECT LOCATION":"সঠিক জন্মস্থানটি নির্বাচন করুন","Start typing a city or place…":"শহর বা স্থানের নাম লিখুন…","Birth balance":"জন্মকালীন অবশিষ্ট দশা","Starting lord":"দশাপতি","Mahadasha":"মহাদশা","Antardasha":"অন্তর্দশা","Antardashas":"টি অন্তর্দশা","years":"বছর","days":"দিন","mean":"মধ্যম","true":"প্রকৃত","Whole-sign houses":"পূর্ণরাশি ভাবপদ্ধতি","Eastern Indian · Bengali style":"পূর্ব ভারতীয় পদ্ধতি · বাংলা রীতি","Eastern Indian · Bengali Style":"পূর্ব ভারতীয় পদ্ধতি · বাংলা রীতি","Advanced divisional charts · অন্যান্য বিভাগীয় চক্র":"উন্নত বিভাগীয় চক্র","ANCIENT WISDOM · PRECISION CALCULATIONS":"প্রাচীন জ্যোতিষজ্ঞান · নির্ভুল জ্যোতির্বৈজ্ঞানিক গণনা","Your Cosmic Story,":"আপনার মহাজাগতিক কাহিনি,","Unveiled.":"উন্মোচিত।","Ancient Wisdom. A Deeper Understanding of You.":"প্রাচীন জ্যোতিষজ্ঞান। নিজেকে আরও গভীরভাবে জানার এক নতুন দিশা।","A journey through your stars, planetary alignments and life’s possibilities.":"আপনার নক্ষত্র, গ্রহের অবস্থান ও জীবনের নানা সম্ভাবনাকে ঘিরে এক অন্তর্যাত্রা।","REPORT LANGUAGE / প্রতিবেদনের ভাষা":"প্রতিবেদনের ভাষা","Birth details are processed in memory and are not saved by this application.":"জন্মতথ্য সাময়িকভাবে প্রক্রিয়া করা হয়; এই অ্যাপ সেগুলি সংরক্ষণ করে না।","Generate your chart to explore planetary placements, divisional charts, comprehensive life-area analyses, traditional remedies, and combined Vimshottari Dasha–transit outlooks.":"গ্রহের অবস্থান, বিভাগীয় ছক, জীবনের বিভিন্ন গুরুত্বপূর্ণ ক্ষেত্রের বিশদ বিশ্লেষণ, প্রথাগত প্রতিকার এবং বিংশোত্তরী দশা ও গোচরের সম্মিলিত সময়ভিত্তিক বিশ্লেষণ দেখতে জন্মছক তৈরি করুন।","LAGNA · লগ্ন":"লগ্ন","JANMA RASHI · জন্মরাশি":"জন্মরাশি","JANMA NAKSHATRA · জন্মনক্ষত্র":"জন্মনক্ষত্র","চন্দ্রের অবস্থান অনুযায়ী · Moon sign":"চন্দ্রের অবস্থান অনুযায়ী","PRIMARY BIRTH CHART · মূল জন্মছক":"প্রধান জন্মছক · মূল জন্মছক","D1–D27 Vargas":"D1–D27 বিভাগীয় চক্র","COMPREHENSIVE HOROSCOPE · REPORT 4.0":"পূর্ণাঙ্গ জন্মপত্রিকা · প্রতিবেদন ৪.০","Bengali":"বাংলা","English + Bengali":"বাংলা ও ইংরেজি","Horoscope insights and calculations":"জন্মপত্রিকা বিশ্লেষণ ও গণনা","Person's name":"জাতক/জাতিকার নাম","Birth chart":"জন্মছক","ENGINE":"গণনাযন্ত্র","VEDIC ASTROLOGY":"বৈদিক জ্যোতিষ","CALCULATION ENGINE ONLINE":"গণনাযন্ত্র সচল","CONNECTING TO ENGINE":"গণনাযন্ত্রের সঙ্গে সংযোগ হচ্ছে","ENGINE UNAVAILABLE":"গণনাযন্ত্র অনুপলব্ধ","No matching places found. Try adding a state or country.":"কোনও স্থান মেলেনি। রাজ্য বা দেশের নাম যোগ করে দেখুন।","Location search is temporarily unavailable.":"এই মুহূর্তে স্থান অনুসন্ধান করা যাচ্ছে না।","Unable to search for this birthplace.":"জন্মস্থান খোঁজা যাচ্ছে না।","Complete the birth date, birth time and select a birthplace from the suggestions.":"জন্মতারিখ, জন্মসময় পূরণ করুন এবং তালিকা থেকে জন্মস্থান নির্বাচন করুন।","Latitude and longitude must be valid numbers.":"অক্ষাংশ ও দ্রাঘিমাংশের মান সঠিক সংখ্যা হতে হবে।","Enter the birth-time UTC offset in ±HH:MM format.":"জন্মসময়ের UTC পার্থক্য ±HH:MM বিন্যাসে লিখুন।","Calculation request failed":"গণনার অনুরোধ ব্যর্থ হয়েছে","Unable to reach the calculation service":"গণনা পরিষেবার সঙ্গে সংযোগ করা যাচ্ছে না","Privacy":"গোপনীয়তা","Chart style":"কুণ্ডলীর ধরন","North Indian · Diamond style":"উত্তর ভারতীয় পদ্ধতি · হীরকাকৃতি","North Indian":"উত্তর ভারতীয়","Eastern Indian · Bengali style":"পূর্ব ভারতীয় পদ্ধতি · বাংলা রীতি","Eastern Indian · Bengali Style":"পূর্ব ভারতীয় পদ্ধতি · বাংলা রীতি","lahiri":"লাহিড়ী","English":"ইংরেজি","English + Bengali":"বাংলা ও ইংরেজি","VEDIC ASTROLOGY":"বৈদিক জ্যোতিষ","REPORT LANGUAGE / প্রতিবেদনের ভাষা":"প্রতিবেদনের ভাষা","CALCULATION ENGINE ONLINE":"গণনাযন্ত্র সচল","CONNECTING TO ENGINE":"গণনাযন্ত্রের সঙ্গে সংযোগ হচ্ছে","ENGINE UNAVAILABLE":"গণনাযন্ত্র অনুপলব্ধ","You can leave the other settings on their defaults. Surya Siddhanta mode uses a documented classical solar mean-motion and manda model; its traditional local sunrise edge cases are not yet fully validated.":"অন্য বিকল্পগুলি পূর্বনির্ধারিত অবস্থায় রাখতে পারেন। সূর্যসিদ্ধান্ত পদ্ধতিতে ধ্রুপদি সূর্যগতির গড় মান ও মন্দফল-ভিত্তিক মডেল ব্যবহার করা হয়; স্থানীয় সূর্যোদয়ের কিছু বিশেষ পরিস্থিতির যাচাই এখনও সম্পূর্ণ হয়নি।","Swiss Ephemeris · Lahiri":"সুইস এফিমেরিস · লাহিড়ী অয়নাংশ","days per Dasha year.":"দিনের দশাবর্ষ।","CURRENT":"বর্তমান","COMPLETED":"সমাপ্ত","UPCOMING":"আসন্ন","NOW":"এখন","No Dasha periods match this filter.":"এই বাছাইয়ে কোনো দশার সময়কাল মেলেনি।"
};
const MARRIAGE_BN: Record<string,string> = {
  "Seventh lord in own sign":"সপ্তমেশ স্বরাশিতে",
  "Seventh lord exalted":"সপ্তমেশ উচ্চরাশিতে",
  "Seventh lord debilitated":"সপ্তমেশ নীচরাশিতে",
  "Seventh lord in a kendra/trikona":"সপ্তমেশ কেন্দ্র বা ত্রিকোণ ভাবে",
  "Planet occupying seventh house":"সপ্তম ভাবে অবস্থানকারী গ্রহ",
  "Planetary aspect on seventh house":"সপ্তম ভাবের উপর গ্রহদৃষ্টি",
  "Venus in own/exalted sign":"শুক্র স্বরাশি বা উচ্চরাশিতে",
  "Venus debilitated":"শুক্র নীচরাশিতে",
  "Navamsa seventh lord in kendra/trikona":"নবাংশে সপ্তমেশ কেন্দ্র বা ত্রিকোণ ভাবে",
  "Navamsa seventh lord placement":"নবাংশে সপ্তমেশের অবস্থান",
  "Benefic influence in Navamsa seventh house":"নবাংশের সপ্তম ভাবে শুভগ্রহের প্রভাব",
  "Malefic influence in Navamsa seventh house":"নবাংশের সপ্তম ভাবে পাপগ্রহের প্রভাব"
};
const ASTRO_BN: Record<string,string> = {
"Sun":"সূর্য","Moon":"চন্দ্র","Mars":"মঙ্গল","Mercury":"বুধ","Jupiter":"বৃহস্পতি","Venus":"শুক্র","Saturn":"শনি","Rahu":"রাহু","Ketu":"কেতু",
"Aries":"মেষ","Taurus":"বৃষ","Gemini":"মিথুন","Cancer":"কর্কট","Leo":"সিংহ","Virgo":"কন্যা","Libra":"তুলা","Scorpio":"বৃশ্চিক","Sagittarius":"ধনু","Capricorn":"মকর","Aquarius":"কুম্ভ","Pisces":"মীন",
"Ashwini":"অশ্বিনী","Bharani":"ভরণী","Krittika":"কৃত্তিকা","Rohini":"রোহিণী","Mrigashira":"মৃগশিরা","Ardra":"আর্দ্রা","Punarvasu":"পুনর্বসু","Pushya":"পুষ্যা","Ashlesha":"অশ্লেষা","Magha":"মঘা","Purva Phalguni":"পূর্বফাল্গুনী","Uttara Phalguni":"উত্তরফাল্গুনী","Hasta":"হস্তা","Chitra":"চিত্রা","Swati":"স্বাতী","Vishakha":"বিশাখা","Anuradha":"অনুরাধা","Jyeshtha":"জ্যেষ্ঠা","Mula":"মূলা","Purva Ashadha":"পূর্বাষাঢ়া","Uttara Ashadha":"উত্তরাষাঢ়া","Shravana":"শ্রবণা","Dhanishta":"ধনিষ্ঠা","Shatabhisha":"শতভিষা","Purva Bhadrapada":"পূর্বভাদ্রপদ","Uttara Bhadrapada":"উত্তরভাদ্রপদ","Revati":"রেবতী",
"Vishkambha":"বিষ্কম্ভ","Priti":"প্রীতি","Ayushman":"আয়ুষ্মান","Saubhagya":"সৌভাগ্য","Shobhana":"শোভন","Atiganda":"অতিগণ্ড","Sukarma":"সুকর্মা","Dhriti":"ধৃতি","Shula":"শূল","Ganda":"গণ্ড","Vriddhi":"বৃদ্ধি","Dhruva":"ধ্রুব","Vyaghata":"ব্যাঘাত","Harshana":"হর্ষণ","Vajra":"বজ্র","Siddhi":"সিদ্ধি","Vyatipata":"ব্যতীপাত","Variyana":"বরীয়ান","Parigha":"পরিঘ","Shiva":"শিব","Sadhya":"সাধ্য","Shubha":"শুভ","Shukla":"শুক্ল","Brahma":"ব্রহ্ম","Indra":"ইন্দ্র","Vaidhriti":"বৈধৃতি",
"Kimstughna":"কিংস্তুঘ্ন","Bava":"বব","Balava":"বালব","Kaulava":"কৌলব","Taitila":"তৈতিল","Garaja":"গরজ","Vanija":"বণিজ","Vishti":"বিষ্টি","Shakuni":"শকুনি","Chatushpada":"চতুষ্পদ","Naga":"নাগ"
};
const T=(v:string,l:ReportLanguage)=>l==='en'?v:l==='bn'?(REPORT_BN[v]||ASTRO_BN[v]||v):(REPORT_BN[v]?v+' / '+REPORT_BN[v]:ASTRO_BN[v]?v+' / '+ASTRO_BN[v]:v);
const reportUi=(en:string,bn:string,l:ReportLanguage)=>l==='bn'?bn:l==='both'?en+' / '+bn:en;
const DIVISION_BN: Record<string,string> = {
  D1:"রাশি", D2:"হোরা", D3:"দ্রেক্কাণ", D4:"চতুর্থাংশ", D7:"সপ্তাংশ",
  D9:"নবাংশ", D10:"দশাংশ", D12:"দ্বাদশাংশ", D16:"ষোড়শাংশ",
  D20:"বিংশাংশ", D24:"চতুর্বিংশাংশ", D27:"সপ্তবিংশাংশ", D30:"ত্রিংশাংশ",
  D40:"খবেদাংশ", D45:"অক্ষবেদাংশ", D60:"ষষ্ট্যংশ"
};
const calendarText=(value:string,l:ReportLanguage)=>{
 const translations:Record<string,string>={
  "Swiss Ephemeris Lahiri sidereal Sun":"সুইস এফিমেরিসে লাহিড়ী অয়নাংশ অনুসারে সূর্যের অবস্থান",
  "Surya Siddhanta mean motion with Calendar Reform Committee solar manda equation; approximate traditional model":"সূর্যসিদ্ধান্তের গড় গতি ও পঞ্জিকা সংস্কার কমিটির সৌর মন্দফল সমীকরণ; আনুমানিক ঐতিহ্যগত মডেল",
  "month begins on the local civil day after solar ingress; sunrise-near ingress exceptions require traditional panjika validation":"সূর্যের রাশিপরিবর্তনের পরের স্থানীয় দিন থেকে মাস শুরু হয়; সূর্যোদয়ের কাছাকাছি পরিবর্তনের বিশেষ ক্ষেত্রে প্রচলিত পঞ্জিকা দিয়ে যাচাই প্রয়োজন।"
 };
 const bn=translations[value]||value;
 return l==="en"?value:l==="both"&&bn!==value?value+" / "+bn:bn;
};
const divisionLabel=(key:string,l:ReportLanguage)=>{
  const bn=DIVISION_BN[key] || key;
  return l==="bn"?bn:l==="both"?bn+" · "+key:key;
};
const REMEDY_BN: Record<string,string> = {

"High for current period calculation; traditional association only for gemstone/root":"চলমান দশা গণনার ক্ষেত্রে উচ্চ নির্ভরযোগ্যতা; রত্ন ও বৃক্ষমূলের ক্ষেত্রে কেবল ঐতিহ্যগত সংযোগ",
"High for calculated house placement; interpretive significance requires further review":"ভাবের অবস্থান গণনায় উচ্চ নির্ভরযোগ্যতা; তাৎপর্য নির্ধারণে আরও বিচার প্রয়োজন",
"Recommended focus:":"প্রস্তাবিত করণীয়:","Gemstone:":"রত্নের প্রচলিত সংযোগ:","Plant root:":"বৃক্ষমূলের প্রচলিত সংযোগ:","Mantra:":"মন্ত্র:","Simple alternative:":"সহজ বিকল্প:","Caution:":"সতর্কতা:",
"Ruby":"চুনি","Natural pearl":"মুক্তা","Red coral":"প্রবাল","Emerald":"পান্না","Yellow sapphire":"পোখরাজ","Diamond":"হীরা","Blue sapphire":"নীলম","Hessonite garnet":"গোমেদ","Cat's eye chrysoberyl":"বৈদূর্য / লহসুনিয়া",
"traditional association only":"কেবল প্রচলিত ঐতিহ্যগত সংযোগ","not a prescription to wear":"ধারণের নির্দেশ নয়",
"Aegle marmelos":"Aegle marmelos","Manilkara hexandra":"Manilkara hexandra","Hemidesmus indicus":"Hemidesmus indicus","Argyreia speciosa":"Argyreia speciosa","Curcuma longa":"Curcuma longa","Chrysopogon zizanioides":"Chrysopogon zizanioides","Prosopis cineraria":"Prosopis cineraria","Cynodon dactylon":"Cynodon dactylon","Desmostachya bipinnata":"Desmostachya bipinnata",
"শুধু চলমান দশার অধিপতি বলে এই রত্ন ধারণ করবেন না।":"শুধু চলমান দশার অধিপতি বলে এই রত্ন ধারণ করবেন না।",
"House occupancy alone is not proof of affliction.":"শুধু ভাবে অবস্থান করলেই গ্রহদোষ প্রমাণিত হয় না।",
"This is timing context, not an affliction.":"এটি সময়কাল নির্দেশ করে, কোনো গ্রহদোষ নয়।",
"Jyotish remedies are cultural beliefs":"জ্যোতিষীয় প্রতিকার সাংস্কৃতিক বিশ্বাস",
"Current Vimshottari Mahadasha:":"চলমান বিংশোত্তরী মহাদশা:","Current Vimshottari Antardasha:":"চলমান বিংশোত্তরী অন্তর্দশা:",
"মহাদশার প্রেক্ষিত:":"মহাদশার প্রেক্ষিত:","অন্তর্দশার প্রেক্ষিত:":"অন্তর্দশার প্রেক্ষিত:","Mahadasha":"মহাদশা","Antardasha":"অন্তর্দশা",
"Review the ":"পর্যালোচনা করুন: ","কোনো গ্রহকে শক্তিশালী করার প্রতিকার বিবেচনার আগে":"কোনো গ্রহকে শক্তিশালী করার প্রতিকার বিবেচনার আগে",
"এই সময়ে সংযত ও বাস্তবসম্মত সিদ্ধান্ত নিন।":"এই সময়ে সংযত ও বাস্তবসম্মত সিদ্ধান্ত নিন।",
"A brief daily reflection and one constructive action; no gemstone or root is required.":"প্রতিদিন অল্প সময় আত্মসমীক্ষা ও একটি গঠনমূলক কাজ; কোনো রত্ন বা মূল ধারণ আবশ্যক নয়।",
"qualified practitioner":"যোগ্য জ্যোতিষ-পরামর্শদাতা"
};

const remedyText=(value:string|undefined,l:ReportLanguage)=>{
 if(!value)return "";
 if(l==="en")return value;
 let out=value;
 const planet=(v:string)=>ASTRO_BN[v]||v;
 const sign=(v:string)=>ASTRO_BN[v]||v;
 const periodName=(v:string)=>v==="Mahadasha"?"মহাদশা":"অন্তর্দশা";
 // Translate complete rule-engine sentences first, so no English fragments leak through.
 let m=out.match(/^(Mahadasha|Antardasha) focus: ([A-Za-z]+)$/);
 if(m)out=periodName(m[1])+": "+planet(m[2]);
 m=out.match(/^Bhava (\d+) placement to review$/);
 if(m)out="ভাব "+m[1]+"-এর অবস্থান পর্যালোচনা";
 m=out.match(/^Current Vimshottari (Mahadasha|Antardasha): ([A-Za-z]+); sign ([A-Za-z]+)(?:, Sripati Bhava (\d+))?\. This is timing context, not an affliction\.$/);
 if(m)out="চলমান বিংশোত্তরী "+periodName(m[1])+": "+planet(m[2])+"; রাশি "+sign(m[3])+(m[4]?" · শ্রীপতি ভাব "+m[4]:"")+"। এটি সময়কাল নির্দেশ করে, কোনো গ্রহদোষ নয়।";
 m=out.match(/^([A-Za-z]+) is placed in Sripati Bhava (\d+); sign ([A-Za-z]+)\. House occupancy alone is not proof of affliction\.$/);
 if(m)out=planet(m[1])+" শ্রীপতি ভাব "+m[2]+"-এ অবস্থান করছে; রাশি "+sign(m[3])+"। শুধু ভাবে অবস্থান করলেই গ্রহদোষ প্রমাণিত হয় না।";
 const exact:Record<string,string>={
 "Review the mahadasha lord's functional role, dignity, aspects and Navamsha before considering any strengthening remedy. Use this period for measured, practical decisions.":"কোনো গ্রহকে শক্তিশালী করার প্রতিকার বিবেচনার আগে মহাদশার অধিপতির কার্যকরী শুভাশুভ ভূমিকা, গ্রহবল, দৃষ্টি ও নবাংশ বিচার করুন। এই সময়ে সংযত ও বাস্তবসম্মত সিদ্ধান্ত নিন।",
 "Review the antardasha lord's functional role, dignity, aspects and Navamsha before considering any strengthening remedy. Use this period for measured, practical decisions.":"কোনো গ্রহকে শক্তিশালী করার প্রতিকার বিবেচনার আগে অন্তর্দশার অধিপতির কার্যকরী শুভাশুভ ভূমিকা, গ্রহবল, দৃষ্টি ও নবাংশ বিচার করুন। এই সময়ে সংযত ও বাস্তবসম্মত সিদ্ধান্ত নিন।",
 "Review the house lord, planetary dignity, aspects, functional role and Navamsha before selecting any remedial measure.":"কোনো প্রতিকার বেছে নেওয়ার আগে সংশ্লিষ্ট ভাবের অধিপতি, গ্রহের বল, দৃষ্টি, কার্যকরী শুভাশুভ ভূমিকা ও নবাংশ বিচার করুন।",
 "A brief daily reflection and one constructive action; no gemstone or root is required.":"প্রতিদিন কিছুক্ষণ আত্মসমীক্ষা ও একটি গঠনমূলক কাজ করুন; কোনো রত্ন বা বৃক্ষমূল ধারণের প্রয়োজন নেই।",
 "Optional no-cost reflective or charitable practice; no specific ritual is required.":"ইচ্ছা করলে বিনা খরচে আত্মসমীক্ষা বা জনহিতকর কাজ করতে পারেন; বিশেষ কোনো আচার পালনের প্রয়োজন নেই।",
 "Do not wear this gemstone solely because its planet rules the current period. Confirm functional beneficence, strength, affliction and divisional-chart support with a qualified practitioner. Plant identification and ritual practice vary by region; never ingest or apply a root medicinally based on this display.":"শুধু চলমান দশার অধিপতি বলে এই রত্ন ধারণ করবেন না। রত্ন ধারণের আগে গ্রহটির কার্যকরী শুভাশুভ ভূমিকা, বল, পীড়িত অবস্থা ও বিভাগীয় চক্রে তার সমর্থন অভিজ্ঞ জ্যোতিষীর কাছে যাচাই করুন। অঞ্চলভেদে উদ্ভিদের পরিচয় ও আচারপদ্ধতি ভিন্ন হতে পারে। এই তথ্যের ভিত্তিতে কোনো বৃক্ষমূল খাবেন না বা শরীরে প্রয়োগ করবেন না।",
 "Do not strengthen this planet with a gemstone solely because it occupies this house.":"শুধু এই ভাবে অবস্থান করছে বলে রত্ন ধারণের মাধ্যমে গ্রহটিকে শক্তিশালী করার চেষ্টা করবেন না।"
 };
 if(exact[out])out=exact[out];
 const mantraNames:Record<string,string>={
  Sun:"ওঁ সূর্যায় নমঃ",Moon:"ওঁ সোমায় নমঃ",Mars:"ওঁ অঙ্গারকায় নমঃ",
  Mercury:"ওঁ বুধায় নমঃ",Jupiter:"ওঁ বৃহস্পতয়ে নমঃ",Venus:"ওঁ শুক্রায় নমঃ",
  Saturn:"ওঁ শনৈশ্চরায় নমঃ",Rahu:"ওঁ রাহবে নমঃ",Ketu:"ওঁ কেতবে নমঃ",
  "सूर्य":"ওঁ সূর্যায় নমঃ","चंद्र":"ওঁ সোমায় নমঃ","चन्द्र":"ওঁ সোমায় নমঃ",
  "मंगल":"ওঁ অঙ্গারকায় নমঃ","बुध":"ওঁ বুধায় নমঃ","गुरु":"ওঁ বৃহস্পতয়ে নমঃ",
  "बृहस्पति":"ওঁ বৃহস্পতয়ে নমঃ","शुक्र":"ওঁ শুক্রায় নমঃ","शनि":"ওঁ শনৈশ্চরায় নমঃ",
  "राहु":"ওঁ রাহবে নমঃ","केतु":"ওঁ কেতবে নমঃ",
  "সূর্য":"ওঁ সূর্যায় নমঃ","চন্দ্র":"ওঁ সোমায় নমঃ","মঙ্গল":"ওঁ অঙ্গারকায় নমঃ",
  "বুধ":"ওঁ বুধায় নমঃ","বৃহস্পতি":"ওঁ বৃহস্পতয়ে নমঃ","শুক্র":"ওঁ শুক্রায় নমঃ",
  "শনি":"ওঁ শনৈশ্চরায় নমঃ","রাহু":"ওঁ রাহবে নমঃ","কেতু":"ওঁ কেতবে নমঃ"
 };
 const mantra=out.match(/^Om\\s+(.+?)\\s+Namah(?:\\s*\\((.*?)\\))?$/i);
 if(mantra){
  const invocation=mantraNames[mantra[1]]||("ওঁ "+mantra[1]+" নমঃ");
  const note=mantra[2];
  const noteBn=note==="optional traditional nama-mantra; pronunciation and lineage practice may vary"
   ?"ঐচ্ছিক প্রচলিত নামমন্ত্র; উচ্চারণ ও পরম্পরাভেদে পদ্ধতি ভিন্ন হতে পারে"
   :note==="optional traditional nama-mantra"?"ঐচ্ছিক প্রচলিত নামমন্ত্র"
   :note?note.replace(/optional/g,"ঐচ্ছিক").replace(/traditional/g,"প্রচলিত").replace(/pronunciation/g,"উচ্চারণ").replace(/lineage/g,"পরম্পরা").replace(/practice/g,"পদ্ধতি").replace(/may vary/g,"ভিন্ন হতে পারে"): "";
  out=invocation+(noteBn?" ("+noteBn+")":"");
 }
 const gemstone=out.match(/^(.+?) \\(traditional association only; not a prescription to wear\\)$/);
 if(gemstone)out=gemstone[1]+" (কেবল প্রচলিত ঐতিহ্যগত সংযোগ; ধারণের নির্দেশ নয়)";
 const root=out.match(/^(.+?) \\(([A-Z][A-Za-z]+(?: [a-z]+)+); traditional association only\\)$/);
 if(root)out=root[1]+" (বৈজ্ঞানিক নাম: "+root[2]+"; কেবল প্রচলিত ঐতিহ্যগত সংযোগ)";
 for(const [en,bn] of Object.entries(ASTRO_BN))out=out.replace(new RegExp("\\b"+en+"\\b","g"),bn);
 for(const [en,bn] of Object.entries(REMEDY_BN))if(out.includes(en))out=out.replaceAll(en,bn);
 out=out

  .replace(/Mahadasha focus:/g,"মহাদশার প্রেক্ষিত:")
  .replace(/Antardasha focus:/g,"অন্তর্দশার প্রেক্ষিত:")
  .replace(/sign ([A-Za-z]+)/g,(_m,p)=>"রাশি "+sign(p))
  .replace(/Sripati Bhava (\d+)/g,"শ্রীপতি ভাব $1")
  .replace(/Bhava (\d+)/g,"ভাব $1")
  .replace(/Navamsha/g,"নবাংশ")
  .replace(/functional role/g,"কার্যকরী ভূমিকা")
  .replace(/dignity/g,"গ্রহবল")
  .replace(/aspects/g,"দৃষ্টি");
 return l==="both"?value+" / "+out:out;
};


const A=(v:string,l:ReportLanguage)=>{const bn=ASTRO_BN[v]||REPORT_BN[v]||v;return l==='en'?v:l==='bn'?bn:(bn===v?v:v+' / '+bn);};



const formatDMS = (value:number) => {
  const totalSeconds=Math.round((value % 30)*3600);
  const degrees=Math.floor(totalSeconds/3600);
  const minutes=Math.floor((totalSeconds%3600)/60);
  const seconds=totalSeconds%60;
  return `${degrees}° ${String(minutes).padStart(2,"0")}′ ${String(seconds).padStart(2,"0")}″`;
};
const formatZodiacDMS = (value:number) => {
  const totalSeconds=Math.round((value % 360)*3600);
  const degrees=Math.floor(totalSeconds/3600);
  const minutes=Math.floor((totalSeconds%3600)/60);
  const seconds=totalSeconds%60;
  return `${degrees}° ${String(minutes).padStart(2,"0")}′ ${String(seconds).padStart(2,"0")}″`;
};

const dateLabel = (value?: string, language: ReportLanguage = "en") => {
 if(!value)return "—";
 const options:Intl.DateTimeFormatOptions={day:"2-digit",month:"short",year:"numeric",timeZone:"UTC"};
 const en=new Date(value).toLocaleDateString("en-GB",options);
 const bn=new Date(value).toLocaleDateString("bn-BD",options);
 return language==="bn"?bn:language==="both"?en+" / "+bn:en;
};

// Merge section arrays instead of shallow-replacing them. Each report stage
// contributes a different subset (three houses/planets); retries replace the
// matching entries without deleting results from previously completed stages.
function mergeReportData(existing: Record<string, any>, incoming: Record<string, any>) {
  const merged: Record<string, any> = { ...existing };
  const identityFields: Record<string, string> = {
        planetary_analysis: "planet",
    life_areas: "area",
    strengths_and_challenges: "theme",
    timing_outlook: "period",
  };
  for (const [key, value] of Object.entries(incoming)) {
    if (!Array.isArray(value)) {
      merged[key] = value;
      continue;
    }
    const current = Array.isArray(merged[key]) ? [...merged[key]] : [];
    const identityField = identityFields[key];
    for (const item of value) {
      const identity = identityField && item && typeof item === "object"
        ? String(item[identityField] ?? "").trim().toLocaleLowerCase()
        : typeof item === "string" ? item.trim() : JSON.stringify(item);
      const index = current.findIndex((old: any) => {
        const oldIdentity = identityField && old && typeof old === "object"
          ? String(old[identityField] ?? "").trim().toLocaleLowerCase()
          : typeof old === "string" ? old.trim() : JSON.stringify(old);
        return identity !== "" && oldIdentity === identity;
      });
      if (index >= 0) current[index] = item;
      else current.push(item);
    }
    merged[key] = current;
  }
  return merged;
}

function renderMatchAI(content: string) {
  const lines = content.replace(/\r/g, "").split("\n");
  const blocks: Array<{ type: "paragraph" | "table"; lines: string[] }> = [];
  const isTableRow = (line: string) => /^\s*\|.*\|\s*$/.test(line);
  const isSeparator = (line: string) => /^\s*\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)+\|?\s*$/.test(line);
  const cells = (line: string) => line.trim().replace(/^\|/, "").replace(/\|$/, "").split("|").map(cell => cell.trim().replace(/^\*\*(.*?)\*\*$/g, "$1"));
  for (let i = 0; i < lines.length;) {
    if (isTableRow(lines[i]) && i + 1 < lines.length && isSeparator(lines[i + 1])) {
      const tableLines = [lines[i]];
      i += 2;
      while (i < lines.length && isTableRow(lines[i])) tableLines.push(lines[i++]);
      blocks.push({ type: "table", lines: tableLines });
      continue;
    }
    const paragraph: string[] = [];
    while (i < lines.length && lines[i].trim() && !(isTableRow(lines[i]) && i + 1 < lines.length && isSeparator(lines[i + 1]))) {
      paragraph.push(lines[i++].trim());
    }
    if (paragraph.length) blocks.push({ type: "paragraph", lines: paragraph });
    else i++;
  }
  return <div className="match-ai-content">
    {blocks.map((block, index) => {
      if (block.type === "paragraph") return <p className="match-ai-paragraph" key={index}>{block.lines.join(" ")}</p>;
      const headers = cells(block.lines[0]);
      const rows = block.lines.slice(1).map(cells);
      return <div className="match-ai-table-scroll" key={index}>
        <table className="match-ai-table">
          <thead><tr>{headers.map((header, i) => <th key={i}>{header}</th>)}</tr></thead>
          <tbody>{rows.map((row, rowIndex) => <tr key={rowIndex}>
            {headers.map((header, cellIndex) => <td key={cellIndex} data-label={header}>{row[cellIndex] || "—"}</td>)}
          </tr>)}</tbody>
        </table>
      </div>;
    })}
  </div>;
}

export default function App() {
  const [sessionToken,setSessionToken]=useState<string>(()=>sessionStorage.getItem("abm-horoscope-session")||"");
  const [loginUser,setLoginUser]=useState("");
  const [loginPassword,setLoginPassword]=useState("");
  const [loginError,setLoginError]=useState("");
  const [loginBusy,setLoginBusy]=useState(false);
  const [showPassword,setShowPassword]=useState(false);
  type MatchPersonForm = { name:string; date:string; time:string; offset:string; place:string; latitude:string; longitude:string };
  const emptyMatchPerson:MatchPersonForm={name:"",date:"",time:"",offset:"+05:30",place:"",latitude:"",longitude:""};
  const [matchPageOpen,setMatchPageOpen]=useState(false);
  const [matchA,setMatchA]=useState<MatchPersonForm>({...emptyMatchPerson});
  const [matchB,setMatchB]=useState<MatchPersonForm>({...emptyMatchPerson});
  const [matchAPlaces,setMatchAPlaces]=useState<Place[]>([]);
  const [matchBPlaces,setMatchBPlaces]=useState<Place[]>([]);
  const [matchAGeocoding,setMatchAGeocoding]=useState(false);
  const [matchBGeocoding,setMatchBGeocoding]=useState(false);
  const [matchAPlaceSelected,setMatchAPlaceSelected]=useState(false);
  const [matchBPlaceSelected,setMatchBPlaceSelected]=useState(false);
  const [matchBusy,setMatchBusy]=useState(false);
  const [matchConsent,setMatchConsent]=useState(false);
  const [matchError,setMatchError]=useState("");
  const [matchResult,setMatchResult]=useState<any>(null);
  const [matchAI,setMatchAI]=useState<Record<string,string>>({});
  const [matchAIBusy,setMatchAIBusy]=useState<string|null>(null);
  const [matchAIErrors,setMatchAIErrors]=useState<Record<string,string>>({});
  useEffect(()=>{
    if(!matchPageOpen)return;
    const previousOverflow=document.body.style.overflow;
    const previousFocus=document.activeElement instanceof HTMLElement?document.activeElement:null;
    document.body.style.overflow="hidden";
    const onKeyDown=(event:KeyboardEvent)=>{
      if(event.key==="Escape"){setMatchPageOpen(false);return;}
      if(event.key!=="Tab")return;
      const dialog=document.querySelector<HTMLElement>(".matchmaking-page");
      const focusable=dialog?Array.from(dialog.querySelectorAll<HTMLElement>('a[href],button:not([disabled]),input:not([disabled]),select:not([disabled]),textarea:not([disabled]),summary,[tabindex="0"]')).filter(el=>el.getClientRects().length):[];
      if(!focusable.length){event.preventDefault();return;}
      const first=focusable[0],last=focusable[focusable.length-1];
      if(event.shiftKey&&document.activeElement===first){event.preventDefault();last.focus();}
      else if(!event.shiftKey&&document.activeElement===last){event.preventDefault();first.focus();}
    };
    window.addEventListener("keydown",onKeyDown);
    const frame=window.requestAnimationFrame(()=>document.querySelector<HTMLElement>(".match-back-button")?.focus());
    return()=>{
      document.body.style.overflow=previousOverflow;
      window.removeEventListener("keydown",onKeyDown);
      window.cancelAnimationFrame(frame);
      previousFocus?.focus();
    };
  },[matchPageOpen]);

  const [reportLanguage,setReportLanguage]=useState<ReportLanguage>(()=>{const v=localStorage.getItem("abm-horoscope-report-language");return v==="bn"||v==="both"?v:"en";});
  useEffect(()=>{localStorage.setItem("abm-horoscope-report-language",reportLanguage);},[reportLanguage]);
  const t=(v:string)=>T(v,reportLanguage); const a=(v:string)=>A(v,reportLanguage);
  const [name, setName] = useState("Rabindranath Tagore");
  const [date, setDate] = useState("1861-05-07");
  const [time, setTime] = useState("02:27");
  const [offset, setOffset] = useState("+05:30");
  const [place, setPlace] = useState("Kolkata, West Bengal, India");
  const [lat, setLat] = useState("22.5726");
  const [lon, setLon] = useState("88.3639");
  const [nodeType, setNodeType] = useState<"" | "mean" | "true">("");
  const [dashaYearDays, setDashaYearDays] = useState("");
  const [calendarMethod, setCalendarMethod] = useState<"drik" | "surya_siddhanta">("drik");
  const [result, setResult] = useState<Horoscope | null>(null);
  const [calculationInput, setCalculationInput] = useState<Record<string, unknown> | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [chart, setChart] = useState("D1");
  const [kundliStyle, setKundliStyle] = useState<"east" | "north">(()=>{const v=localStorage.getItem("abm-horoscope-kundli-style");return v==="north"?"north":"east";});
  useEffect(()=>{localStorage.setItem("abm-horoscope-kundli-style",kundliStyle);},[kundliStyle]);
  const [selectedDasha, setSelectedDasha] = useState(0);
  const [selectedAntardasha, setSelectedAntardasha] = useState(0);
  const [dashaFilter, setDashaFilter] = useState<"all" | "past" | "current" | "upcoming">("all");
  const [dashaSearch, setDashaSearch] = useState("");
  const [showDashaExplorer, setShowDashaExplorer] = useState(false);
  const [showSettings, setShowSettings] = useState(false);
  const [menuOpen, setMenuOpen] = useState(false);
  const [infoPanel, setInfoPanel] = useState<"about" | "help" | null>(null);
   const [helpSearch, setHelpSearch] = useState("");
  const [geocoding, setGeocoding] = useState(false);
  const [geoError, setGeoError] = useState("");
  const [places, setPlaces] = useState<Place[]>([]);
  const [placeSelected, setPlaceSelected] = useState(true);
  const [apiStatus, setApiStatus] = useState<"checking" | "online" | "offline">("checking");
  const [apiVersion, setApiVersion] = useState("");
  const [aiEnabled, setAiEnabled] = useState(false);
  const [topicAI, setTopicAI] = useState<Record<string,string>>({});
  const [topicAIBusy, setTopicAIBusy] = useState<string | null>(null);
  const [topicAIErrors, setTopicAIErrors] = useState<Record<string,string>>({});
  const [horizonAI, setHorizonAI] = useState<Record<string,string>>({});
  const [horizonAIBusy, setHorizonAIBusy] = useState<string | null>(null);
  const [horizonAIErrors, setHorizonAIErrors] = useState<Record<string,string>>({});


  useEffect(() => {
    const query=matchA.place.trim();
    if(matchAPlaceSelected||query.length<2){setMatchAPlaces([]);setMatchAGeocoding(false);return;}
    const controller=new AbortController();
    const timer=window.setTimeout(async()=>{
      setMatchAGeocoding(true);
      try{
        const response=await fetch(`https://photon.komoot.io/api/?q=${encodeURIComponent(query)}&limit=6`,{signal:controller.signal});
        if(!response.ok)throw new Error("Location search unavailable");
        const data=await response.json();
        const matches=(data.features||[]).map((feature:any)=>{
          const p=feature.properties||{},coordinates=feature.geometry?.coordinates||[];
          return {label:[p.name,p.city,p.state,p.country].filter((v:string,i:number,a:string[])=>v&&a.indexOf(v)===i).join(", "),lon:Number(coordinates[0]),lat:Number(coordinates[1])};
        }).filter((item:Place)=>item.label&&Number.isFinite(item.lat)&&Number.isFinite(item.lon));
        setMatchAPlaces(matches);
      }catch(e){if(e instanceof Error&&e.name!=="AbortError")setMatchAPlaces([]);}
      finally{if(!controller.signal.aborted)setMatchAGeocoding(false);}
    },350);
    return()=>{window.clearTimeout(timer);controller.abort();};
  },[matchA.place,matchAPlaceSelected]);

  useEffect(() => {
    const query=matchB.place.trim();
    if(matchBPlaceSelected||query.length<2){setMatchBPlaces([]);setMatchBGeocoding(false);return;}
    const controller=new AbortController();
    const timer=window.setTimeout(async()=>{
      setMatchBGeocoding(true);
      try{
        const response=await fetch(`https://photon.komoot.io/api/?q=${encodeURIComponent(query)}&limit=6`,{signal:controller.signal});
        if(!response.ok)throw new Error("Location search unavailable");
        const data=await response.json();
        const matches=(data.features||[]).map((feature:any)=>{
          const p=feature.properties||{},coordinates=feature.geometry?.coordinates||[];
          return {label:[p.name,p.city,p.state,p.country].filter((v:string,i:number,a:string[])=>v&&a.indexOf(v)===i).join(", "),lon:Number(coordinates[0]),lat:Number(coordinates[1])};
        }).filter((item:Place)=>item.label&&Number.isFinite(item.lat)&&Number.isFinite(item.lon));
        setMatchBPlaces(matches);
      }catch(e){if(e instanceof Error&&e.name!=="AbortError")setMatchBPlaces([]);}
      finally{if(!controller.signal.aborted)setMatchBGeocoding(false);}
    },350);
    return()=>{window.clearTimeout(timer);controller.abort();};
  },[matchB.place,matchBPlaceSelected]);

  function chooseMatchPlace(item:Place,person:"a"|"b"){
    const update=person==="a"?setMatchA:setMatchB;
    update(v=>({...v,place:item.label,latitude:item.lat.toFixed(6),longitude:item.lon.toFixed(6)}));
    if(person==="a"){setMatchAPlaces([]);setMatchAPlaceSelected(true);}else{setMatchBPlaces([]);setMatchBPlaceSelected(true);}
  }

  useEffect(() => {
    const controller = new AbortController();
    fetch(`${API.replace(/\/$/, "")}/api/v1/metadata`, { signal: controller.signal })
      .then(response => { if (!response.ok) throw new Error("API unavailable"); return response.json(); })
      .then(data => { setApiStatus("online"); setApiVersion(data.engine_version || ""); setAiEnabled(Boolean(data.ai_interpretation_enabled)); })
      .catch(() => { if (!controller.signal.aborted) setApiStatus("offline"); });
    return () => controller.abort();
  }, []);

  useEffect(() => {
    const query = place.trim();
    if (placeSelected || query.length < 2) {
      setPlaces([]); setGeocoding(false); setGeoError("");
      return;
    }
    const controller = new AbortController();
    const timer = window.setTimeout(async () => {
      setGeocoding(true); setGeoError("");
      try {
        const response = await fetch(`https://photon.komoot.io/api/?q=${encodeURIComponent(query)}&limit=6`, { signal: controller.signal });
        if (!response.ok) throw new Error("Location search is temporarily unavailable.");
        const data = await response.json();
        const matches = (data.features || []).map((feature: any) => {
          const p = feature.properties || {};
          const coordinates = feature.geometry?.coordinates || [];
          const label = [p.name, p.city, p.state, p.country].filter((value, index, values) => value && values.indexOf(value) === index).join(", ");
          return { label, lon: Number(coordinates[0]), lat: Number(coordinates[1]) };
        }).filter((item: Place) => item.label && Number.isFinite(item.lat) && Number.isFinite(item.lon));
        setPlaces(matches);
        if (!matches.length) setGeoError("No matching places found. Try adding a state or country.");
      } catch (e) {
        if (e instanceof Error && e.name !== "AbortError") setGeoError(e.message || "Unable to search for this birthplace.");
      } finally { if (!controller.signal.aborted) setGeocoding(false); }
    }, 350);
  return () => { window.clearTimeout(timer); controller.abort(); };
  }, [place, placeSelected]);

  function choosePlace(item: Place) {
    setPlace(item.label); setLat(item.lat.toFixed(6)); setLon(item.lon.toFixed(6));
    setPlaces([]); setGeoError(""); setPlaceSelected(true);
  }

  async function submitLogin(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault(); setLoginBusy(true); setLoginError("");
    try {
      const response=await fetch(`${(API.endsWith("/") ? API.slice(0, -1) : API)}/api/v1/auth/login`,{
        method:"POST",headers:{"Content-Type":"application/json"},
        body:JSON.stringify({username:loginUser,password:loginPassword})
      });
      const payload=await response.json().catch(()=>({}));
      if(!response.ok) throw new Error(payload.detail||"Unable to sign in.");
      if(typeof payload.access_token!=="string") throw new Error("Invalid login response.");
      sessionStorage.setItem("abm-horoscope-session",payload.access_token);
      setSessionToken(payload.access_token); setLoginPassword("");
    } catch(e) { setLoginError(e instanceof Error?e.message:"Unable to sign in."); }
    finally { setLoginBusy(false); }
  }

  function logout() {
    sessionStorage.removeItem("abm-horoscope-session");
    setSessionToken(""); setResult(null); setTopicAI({}); setHorizonAI({});
  }

  async function generate() {
    if (!date || !time || !lat.trim() || !lon.trim()) {
      setError("Complete the birth date, birth time and select a birthplace from the suggestions."); return;
    }
    if (!Number.isFinite(Number(lat)) || !Number.isFinite(Number(lon))) {
      setError("Latitude and longitude must be valid numbers."); return;
    }
    if (!/^[+-](?:0\d|1[0-4]):[0-5]\d$/.test(offset) || Math.abs(Number(offset.slice(1, 3))) > 14) {
      setError("Enter the birth-time UTC offset in ±HH:MM format."); return;
    }
    setBusy(true); setError(""); setResult(null);
    try {
      const iso = new Date(`${date}T${time}:00${offset}`).toISOString();
      const requestInput = {
        name: name || "Guest", birth_datetime: iso, latitude: Number(lat), longitude: Number(lon),
        place_name: place, node_type: nodeType || "mean",
        dasha_year_days: Number(dashaYearDays || "365.25"),
        calendar_method: calendarMethod, language: reportLanguage
      };
      const response = await fetch(`${API.replace(/\/$/, "")}/api/v1/horoscope`, {
        method: "POST", headers: { "Content-Type": "application/json", Authorization: `Bearer ${sessionToken}` },
        body: JSON.stringify(requestInput)
      });
      const payload = await response.json();
      if (!response.ok) throw new Error(payload.detail || "Calculation request failed");
      setCalculationInput({
        submitted_request: requestInput,
        birth_form: { name, date, time, utc_offset: offset, place, latitude: lat, longitude: lon },
        calculation_preferences: { node_type: nodeType, dasha_year_days: dashaYearDays, calendar_method: calendarMethod, report_language: reportLanguage }
      });
      setResult(payload); setTopicAI({}); setTopicAIErrors({}); setHorizonAI({}); setHorizonAIErrors({}); setChart("D1"); setSelectedDasha(Math.max(0, payload.vimshottari.mahadashas.findIndex((d:Mahadasha)=>d.lord===payload.vimshottari.current?.mahadasha))); setSelectedAntardasha(0);
    } catch (e) { setError(e instanceof Error ? e.message : "Unable to reach the calculation service"); }
    finally { setBusy(false); }
  }


  async function runMatchMaking() {
    const validatePerson=(p:MatchPersonForm,label:string)=>{
      const personBn=label==="Person A"?"প্রথম ব্যক্তি":"দ্বিতীয় ব্যক্তি";
      if(!p.name.trim())return reportUi(`${label}: enter a full name.`,`${personBn}: পূর্ণ নাম লিখুন।`,reportLanguage);
      if(!p.date)return reportUi(`${label}: select a date of birth.`,`${personBn}: জন্মতারিখ নির্বাচন করুন।`,reportLanguage);
      if(p.date>localDateInputValue())return reportUi(`${label}: the date of birth cannot be in the future.`,`${personBn}: জন্মতারিখ ভবিষ্যতের হতে পারে না।`,reportLanguage);
      if(!p.time)return reportUi(`${label}: enter the exact birth time.`,`${personBn}: সঠিক জন্মসময় লিখুন।`,reportLanguage);
      if(!p.place.trim())return reportUi(`${label}: enter a birthplace.`,`${personBn}: জন্মস্থান লিখুন।`,reportLanguage);
      if(!p.latitude.trim()||!p.longitude.trim())return reportUi(`${label}: select a birthplace or enter both coordinates.`,`${personBn}: জন্মস্থান নির্বাচন করুন অথবা উভয় স্থানাঙ্ক লিখুন।`,reportLanguage);
      const latitude=Number(p.latitude),longitude=Number(p.longitude);
      if(!Number.isFinite(latitude)||latitude < -90||latitude > 90)return reportUi(`${label}: latitude must be between −90 and 90.`,`${personBn}: অক্ষাংশ −৯০ থেকে ৯০-এর মধ্যে হতে হবে।`,reportLanguage);
      if(!Number.isFinite(longitude)||longitude < -180||longitude > 180)return reportUi(`${label}: longitude must be between −180 and 180.`,`${personBn}: দ্রাঘিমাংশ −১৮০ থেকে ১৮০-এর মধ্যে হতে হবে।`,reportLanguage);
      const offset=p.offset.match(/^([+-])(\d{2}):(\d{2})$/);
      if(!offset||Number(offset[2])>14||Number(offset[3])>59||(Number(offset[2])===14&&Number(offset[3])!==0))return reportUi(`${label}: enter a valid UTC offset from −14:00 to +14:00.`,`${personBn}: −১৪:০০ থেকে +১৪:০০-এর মধ্যে সঠিক UTC পার্থক্য লিখুন।`,reportLanguage);
      return "";
    };
    const validationError=validatePerson(matchA,"Person A")||validatePerson(matchB,"Person B");
    if(validationError){setMatchError(validationError);return;}
    if(!matchConsent){setMatchError(reportUi("Please confirm that both people have agreed to share their birth details for this compatibility calculation.","সামঞ্জস্য গণনার জন্য দুজনেই তাঁদের জন্মতথ্য শেয়ার করতে সম্মত—এটি নিশ্চিত করুন।",reportLanguage));return;}
    setMatchBusy(true);setMatchError("");setMatchResult(null);setMatchAI({});setMatchAIErrors({});
    const toRequest=(p:MatchPersonForm)=>({name:p.name.trim(),birth_datetime:new Date(p.date+"T"+p.time+":00"+p.offset).toISOString(),latitude:Number(p.latitude),longitude:Number(p.longitude),place_name:p.place,node_type:nodeType||"mean",dasha_year_days:Number(dashaYearDays||"365.25"),calendar_method:calendarMethod,language:reportLanguage});
    try{
      const response=await fetch(`${(API.endsWith("/")?API.slice(0,-1):API)}/api/v1/matchmaking`,{method:"POST",headers:{"Content-Type":"application/json",Authorization:`Bearer ${sessionToken}`},body:JSON.stringify({person_a:toRequest(matchA),person_b:toRequest(matchB),language:reportLanguage})});
      const payload=await response.json();if(!response.ok)throw new Error(payload.detail||"Match-making calculation failed");setMatchResult(payload);
    }catch(e){setMatchError(e instanceof Error?e.message:"Unable to calculate compatibility");}
    finally{setMatchBusy(false);}
  }
  async function explainMatchSection(section:string){
    if(!matchResult)return;setMatchAIBusy(section);setMatchAIErrors(v=>({...v,[section]:""}));
    try{
      const response=await fetch(`${(API.endsWith("/")?API.slice(0,-1):API)}/api/v1/interpretation/matchmaking`,{method:"POST",headers:{"Content-Type":"application/json",Authorization:`Bearer ${sessionToken}`},body:JSON.stringify({match_report:matchResult,language:reportLanguage,section})});
      const payload=await response.json();if(!response.ok)throw new Error(payload.detail||"AI explanation unavailable");setMatchAI(v=>({...v,[section]:payload.interpretation||""}));
    }catch(e){setMatchAIErrors(v=>({...v,[section]:e instanceof Error?e.message:"AI explanation unavailable"}));}
    finally{setMatchAIBusy(null);}
  }
  async function explainOneTopic(topicKey: string) {
    if (!result?.predictions) return;
    const apiBase = API.endsWith("/") ? API.slice(0,-1) : API;
    setTopicAIBusy(topicKey);
    setTopicAIErrors(previous => ({...previous,[topicKey]:""}));
    try {
      const response = await fetch(`${apiBase}/api/v1/interpretation/predictions`, {
        method:"POST", headers:{"Content-Type":"application/json",Authorization:`Bearer ${sessionToken}`},
        body:JSON.stringify({predictions:result.predictions,language:reportLanguage,selected_topic_key:topicKey})
      });
      const payload = await response.json().catch(()=>({}));
      if (!response.ok) {
        const detail=String(payload.detail||"");
        if(detail.includes("provider_rate_limited")||detail.includes("provider_http_error_429"))
          throw new Error(reportUi("The explanation service is temporarily busy. Please try again shortly.","এই মুহূর্তে ব্যাখ্যা পরিষেবায় অতিরিক্ত চাপ রয়েছে। কিছুক্ষণ পরে আবার চেষ্টা করুন।",reportLanguage));
        throw new Error(reportUi("The explanation could not be generated right now. Please try again later.","এই মুহূর্তে ব্যাখ্যা তৈরি করা যায়নি। পরে আবার চেষ্টা করুন।",reportLanguage));
      }
      const items=payload.topic_interpretations;
      if(!Array.isArray(items)||items.length!==1||items[0]?.key!==topicKey||typeof items[0]?.interpretation!=="string")
        throw new Error(reportUi("The explanation did not match this topic. Please retry.","এই বিষয়ের সঙ্গে ব্যাখ্যার মিল পাওয়া যায়নি। আবার চেষ্টা করুন।",reportLanguage));
      setTopicAI(previous=>({...previous,[topicKey]:items[0].interpretation}));
    } catch(e) {
      setTopicAIErrors(previous=>({...previous,[topicKey]:e instanceof Error?e.message:reportUi("Unable to create the explanation.","ব্যাখ্যা তৈরি করা যায়নি।",reportLanguage)}));
    } finally { setTopicAIBusy(null); }
  }

  async function explainOneHorizon(period: string) {
    if (!result?.predictions) return;
    const apiBase = API.endsWith("/") ? API.slice(0,-1) : API;
    setHorizonAIBusy(period);
    setHorizonAIErrors(previous => ({...previous,[period]:""}));
    try {
      const response = await fetch(`${apiBase}/api/v1/interpretation/predictions`, {
        method:"POST", headers:{"Content-Type":"application/json",Authorization:`Bearer ${sessionToken}`},
        body:JSON.stringify({predictions:result.predictions,language:reportLanguage,selected_horizon_period:period})
      });
      const payload = await response.json().catch(()=>({}));
      if (!response.ok) {
        const detail=String(payload.detail||"");
        if(detail.includes("provider_rate_limited")||detail.includes("provider_http_error_429"))
          throw new Error(reportUi("The explanation service is temporarily busy. Please try again shortly.","এই মুহূর্তে ব্যাখ্যা পরিষেবায় অতিরিক্ত চাপ রয়েছে। কিছুক্ষণ পরে আবার চেষ্টা করুন।",reportLanguage));
        throw new Error(reportUi("The explanation could not be generated right now. Please try again later.","এই মুহূর্তে ব্যাখ্যা তৈরি করা যায়নি। পরে আবার চেষ্টা করুন।",reportLanguage));
      }
      const items=payload.horizon_interpretations;
      if(!Array.isArray(items)||items.length!==1||items[0]?.period!==period||typeof items[0]?.interpretation!=="string")
        throw new Error(reportUi("The explanation did not match this forecast period. Please retry.","এই সময়কালের সঙ্গে ব্যাখ্যার মিল পাওয়া যায়নি। আবার চেষ্টা করুন।",reportLanguage));
      setHorizonAI(previous=>({...previous,[period]:items[0].interpretation}));
    } catch(e) {
      setHorizonAIErrors(previous=>({...previous,[period]:e instanceof Error?e.message:reportUi("Unable to create the explanation.","ব্যাখ্যা তৈরি করা যায়নি।",reportLanguage)}));
    } finally { setHorizonAIBusy(null); }
  }

  function downloadJson() {
    if (!result) return;
    const exportPackage = {
      schema_version: "1.0",
      export_type: "abm_horoscope_complete_report",
      exported_at_utc: new Date().toISOString(),
      input_data: calculationInput,
      calculation_output: result,
      report_metadata: {
        product: "ABM Horoscope",
        report_language_at_calculation: calculationInput?.calculation_preferences && (calculationInput.calculation_preferences as Record<string, unknown>).report_language,
        current_display_language: reportLanguage,
        kundli_style: kundliStyle,
        calculation_engine_metadata: (result as unknown as Record<string, unknown>).calculation_metadata ?? null
      },
      export_manifest: {
        scope: "Current generated horoscope and its submitted inputs",
        calculation_result_included: true,
        submitted_inputs_included: calculationInput !== null,
        ai_interpretations_excluded: true,
        authentication_credentials_excluded: true
      }
    };
    const blob = new Blob([JSON.stringify(exportPackage, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob); const a = document.createElement("a");
    a.href = url; a.download = "abm-horoscope.json"; a.click(); URL.revokeObjectURL(url);
  }

  const chartKeys = useMemo(() => result ? Object.keys(result.charts).sort((a, b) => Number(a.slice(1)) - Number(b.slice(1))) : [], [result]);
  const activeChart = result ? result.charts[chart] || result.charts.D1 : undefined;
  const activeDasha = result?.vimshottari.mahadashas[selectedDasha];
  const activeAntardasha = activeDasha?.antardashas[selectedAntardasha];
  const dashaNow = result ? new Date(result.vimshottari.current.as_of_utc).getTime() : 0;
  const filteredMahadashas = result ? result.vimshottari.mahadashas.map((period,index)=>({period,index})).filter(({period})=>{
    const start=new Date(period.start_date_utc).getTime(), end=new Date(period.end_date_utc).getTime();
    const status=start<=dashaNow && dashaNow<end?"current":end<=dashaNow?"past":"upcoming";
    const matchesFilter=dashaFilter==="all"||status===dashaFilter;
    const matchesSearch=!dashaSearch.trim()||period.lord.toLowerCase().includes(dashaSearch.trim().toLowerCase())||period.antardashas.some(x=>x.lord.toLowerCase().includes(dashaSearch.trim().toLowerCase()));
    return matchesFilter&&matchesSearch;
  }) : [];
  const exactUtc=(value:string)=>{const en=new Date(value).toLocaleString("en-GB",{timeZone:"UTC",year:"numeric",month:"short",day:"2-digit",hour:"2-digit",minute:"2-digit",second:"2-digit",hour12:false})+" UTC";const bn=new Date(value).toLocaleString("bn-BD",{timeZone:"UTC",year:"numeric",month:"short",day:"2-digit",hour:"2-digit",minute:"2-digit",second:"2-digit",hour12:false})+" ইউটিসি";return reportLanguage==="bn"?bn:reportLanguage==="both"?en+" / "+bn:en;};
  const northCells = [{house:1,points:"200,0 300,100 200,200 100,100",x:200,y:72},{house:2,points:"0,0 100,100 200,0",x:100,y:28},{house:3,points:"0,0 0,200 100,100",x:28,y:100},{house:4,points:"0,200 100,100 200,200 100,300",x:100,y:200},{house:5,points:"0,200 0,400 100,300",x:28,y:300},{house:6,points:"0,400 100,300 200,400",x:100,y:372},{house:7,points:"100,300 200,200 300,300 200,400",x:200,y:328},{house:8,points:"200,400 300,300 400,400",x:300,y:372},{house:9,points:"300,300 400,200 400,400",x:372,y:300},{house:10,points:"200,200 300,100 400,200 300,300",x:300,y:200},{house:11,points:"300,100 400,0 400,200",x:372,y:100},{house:12,points:"200,0 300,100 400,0",x:300,y:28}];

  if (!sessionToken) return (
    <div className="login-screen">
      <div className="login-backdrop-orb login-orb-one" />
      <div className="login-backdrop-orb login-orb-two" />
      <form className="login-panel" onSubmit={submitLogin}>
        <div className="login-mark"><Sparkles size={25}/></div>
        <div className="login-eyebrow">ABM HOROSCOPE · PRIVATE ACCESS</div>
        <h1>Welcome back</h1>
        <p>Sign in to access your horoscope workspace.</p>
        <label htmlFor="login-username">Username</label>
        <input id="login-username" autoComplete="username" value={loginUser} onChange={e=>setLoginUser(e.target.value)} placeholder="Enter username" required autoFocus />
        <label htmlFor="login-password">Password</label>
        <div className="login-password-wrap">
          <input id="login-password" type={showPassword?"text":"password"} autoComplete="current-password" value={loginPassword} onChange={e=>setLoginPassword(e.target.value)} placeholder="Enter password" required />
          <button type="button" onClick={()=>setShowPassword(v=>!v)} aria-label={showPassword?"Hide password":"Show password"}>{showPassword?"Hide":"Show"}</button>
        </div>
        {loginError&&<div className="login-error" role="alert">{loginError}</div>}
        <button className="login-submit" type="submit" disabled={loginBusy}>{loginBusy?<><LoaderCircle size={16} className="spin"/> Signing in…</>:"Sign in"}</button>
        <div className="login-secure"><ShieldCheck size={14}/> Secure session · Automatically expires after 12 hours</div>
      </form>
    </div>
  );


  return <main className="shell">
    <header className="topbar">
      <a className="brand" href="#"><span className="brand-mark">ॐ</span><span className="brand-copy"><span className="brand-wordmark"><strong>ABM</strong> <b>Horoscope</b></span><small>{t("VEDIC ASTROLOGY")}</small></span></a>
      <button type="button" className="premium-match-trigger" aria-haspopup="dialog" aria-controls="matchmaking-dialog" aria-expanded={matchPageOpen} onClick={()=>setMatchPageOpen(true)}><span>✦</span>{reportUi("Premium Match Making","প্রিমিয়াম কুণ্ডলী মিলন",reportLanguage)}</button>
      <div className="report-language"><select id="report-language" value={reportLanguage} onChange={e=>{const next=e.target.value as ReportLanguage;setReportLanguage(next);}}><option value="en">{t("English")}</option><option value="bn">বাংলা</option><option value="both">{t("English + Bengali")}</option></select></div><div className="top-status"><span className={`status-dot ${apiStatus}`}/><span>{t(apiStatus === "online" ? "CALCULATION ENGINE ONLINE" : apiStatus === "checking" ? "CONNECTING TO ENGINE" : "ENGINE UNAVAILABLE")}</span></div>
      <div className="app-menu-wrap">
        <button className={`app-menu-trigger ${menuOpen?"is-open":""}`} type="button" aria-expanded={menuOpen} aria-label={reportLanguage==="bn"?"প্রধান মেনু":"Open main menu"} onClick={()=>setMenuOpen(v=>!v)}><Menu size={18}/><span>{reportLanguage==="bn"?"মেনু":"Menu"}</span><ChevronDown size={13}/></button>
        {menuOpen&&<div className="app-menu-popover">
          <div className="app-menu-caption">{reportLanguage==="bn"?"ABM HOROSCOPE":"WORKSPACE"}</div>
          <button type="button" onClick={()=>{setInfoPanel("about");setMenuOpen(false);}}><Info size={16}/><span><b>{reportLanguage==="bn"?"পরিচিতি":"About"}</b><small>{reportLanguage==="bn"?"অ্যাপ ও গণনাপদ্ধতি":"Application and methodology"}</small></span></button>
          <button type="button" onClick={()=>{setInfoPanel("help");setMenuOpen(false);}}><BookOpen size={16}/><span><b>{reportLanguage==="bn"?"বিস্তারিত সহায়িকা":"Detailed help"}</b><small>{reportLanguage==="bn"?"জন্মছক ও প্রতিবেদন ব্যবহারের নির্দেশিকা":"A guide to charts and reports"}</small></span></button>
          <div className="app-menu-divider"/>
          <button type="button" className="app-menu-logout" onClick={()=>{setMenuOpen(false);logout();}}><LogOut size={16}/><span><b>{reportLanguage==="bn"?"সাইন আউট":"Sign out"}</b><small>{reportLanguage==="bn"?"এই সেশন শেষ করুন":"End this session"}</small></span></button>
        </div>}
      </div>
    </header>


    {matchPageOpen&&<div className="matchmaking-page" role="dialog" aria-modal="true" aria-labelledby="matchmaking-title" tabIndex={-1} id="matchmaking-dialog">
      <div className="matchmaking-page-header">
        <button type="button" className="match-back-button" aria-label={reportUi("Close matchmaking and return to horoscope","কুণ্ডলী মিলন বন্ধ করে জন্মপত্রিকায় ফিরুন",reportLanguage)} onClick={()=>setMatchPageOpen(false)}>← {reportUi("Back to Horoscope","জন্মপত্রিকায় ফিরুন",reportLanguage)}</button>
        <span className="match-premium-label">✦ PREMIUM FEATURE</span>
      </div>
      <section className="matchmaking-hero">
        <span className="section-kicker">{reportUi("VEDIC COMPATIBILITY ANALYSIS","বৈদিক বিবাহ-সামঞ্জস্য বিচার",reportLanguage)}</span>
        <h1 id="matchmaking-title">{reportUi("Kundli Match Making","কুণ্ডলী মিলন",reportLanguage)}</h1>
        <p>{reportUi("Compare two independently calculated birth charts with Ashtakoota Guna Milan, Manglik checks and evidence-led relationship insights.","দুটি স্বতন্ত্র জন্মছকের ভিত্তিতে অষ্টকূট গুণমিলন, মাঙ্গলিক বিচার ও প্রমাণভিত্তিক সম্পর্কের সামঞ্জস্য বিশ্লেষণ।",reportLanguage)}</p>
        <div className="match-privacy-note"><ShieldCheck size={16}/>{reportUi("Birth details are processed for this request and are not stored by the application.","জন্মতথ্য শুধু এই অনুরোধের জন্য প্রক্রিয়া করা হয়; অ্যাপ সেগুলি সংরক্ষণ করে না।",reportLanguage)}</div>
      </section>
      <div className="match-people-grid">
        {([{label:reportUi("Person A","প্রথম ব্যক্তি",reportLanguage),form:matchA,set:setMatchA},{label:reportUi("Person B","দ্বিতীয় ব্যক্তি",reportLanguage),form:matchB,set:setMatchB}] as const).map((person,index)=><section className="match-person-card" key={index}>
          <div className="match-person-heading"><span>{index===0?"01":"02"}</span><h2>{person.label}</h2></div>
          <label>{reportUi("Full name","পূর্ণ নাম",reportLanguage)}<input value={person.form.name} onChange={e=>person.set(v=>({...v,name:e.target.value}))} placeholder={reportUi("Enter full name","পূর্ণ নাম লিখুন",reportLanguage)} autoComplete="name" required aria-required="true"/></label>
          <div className="match-form-two"><label>{reportUi("Date of birth","জন্মতারিখ",reportLanguage)}<input type="date" max={localDateInputValue()} value={person.form.date} onChange={e=>person.set(v=>({...v,date:e.target.value}))} required aria-required="true"/></label><label>{reportUi("Birth time","জন্মসময়",reportLanguage)}<input type="time" value={person.form.time} onChange={e=>person.set(v=>({...v,time:e.target.value}))} required aria-required="true"/></label></div>
          <div className="match-place-field"><label>{reportUi("Birthplace","জন্মস্থান",reportLanguage)}<input value={person.form.place} onChange={e=>{person.set(v=>({...v,place:e.target.value,latitude:"",longitude:""}));if(index===0)setMatchAPlaceSelected(false);else setMatchBPlaceSelected(false);}} placeholder={reportUi("Start typing a city or place…","শহর বা স্থানের নাম লিখুন…",reportLanguage)} autoComplete="off" required aria-required="true"/></label>{(index===0?matchAPlaces:matchBPlaces).length>0&&<div className="match-place-suggestions" role="listbox" aria-label={reportUi("Birthplace suggestions","জন্মস্থানের প্রস্তাবিত স্থান",reportLanguage)}>{(index===0?matchAPlaces:matchBPlaces).map((item,i)=><button type="button" role="option" aria-selected={person.form.place===item.label} key={item.label+i} onClick={()=>chooseMatchPlace(item,index===0?"a":"b")}><MapPin size={14}/><span>{item.label}</span></button>)}</div>}{(index===0?matchAGeocoding:matchBGeocoding)&&<small className="match-place-hint" role="status"><LoaderCircle size={12} className="spin"/>{reportUi("Finding matching places…","মিলযুক্ত স্থান খোঁজা হচ্ছে…",reportLanguage)}</small>}{person.form.latitude&&person.form.longitude&&<div className="match-coordinate-confirmation" role="status"><MapPin size={14}/><span><b>{reportUi("Birthplace coordinates confirmed","জন্মস্থানের স্থানাঙ্ক নিশ্চিত",reportLanguage)}</b><small>{reportUi("Latitude","অক্ষাংশ",reportLanguage)}: {person.form.latitude} · {reportUi("Longitude","দ্রাঘিমাংশ",reportLanguage)}: {person.form.longitude}</small></span></div>}</div>
          <div className="match-form-three"><label>{reportUi("UTC offset","UTC পার্থক্য",reportLanguage)}<input value={person.form.offset} onChange={e=>person.set(v=>({...v,offset:e.target.value}))} placeholder="+05:30" pattern="[+-][0-9]{2}:[0-9]{2}" title={reportUi("Use ±HH:MM, within −14:00 to +14:00.","±HH:MM বিন্যাসে −১৪:০০ থেকে +১৪:০০-এর মধ্যে লিখুন।",reportLanguage)} required aria-required="true"/></label><label>{reportUi("Latitude","অক্ষাংশ",reportLanguage)}<input type="number" inputMode="decimal" min="-90" max="90" step="any" value={person.form.latitude} onChange={e=>person.set(v=>({...v,latitude:e.target.value}))} placeholder="22.5726" required aria-required="true"/></label><label>{reportUi("Longitude","দ্রাঘিমাংশ",reportLanguage)}<input type="number" inputMode="decimal" min="-180" max="180" step="any" value={person.form.longitude} onChange={e=>person.set(v=>({...v,longitude:e.target.value}))} placeholder="88.3639" required aria-required="true"/></label></div>
        </section>)}
      </div>
      <div className="match-actions"><p>{reportUi("Use the UTC offset applicable on each person's date of birth. Confirm coordinates for the exact birthplace.","প্রত্যেকের জন্মতারিখে প্রযোজ্য UTC পার্থক্য ব্যবহার করুন। সঠিক জন্মস্থানের স্থানাঙ্ক যাচাই করুন।",reportLanguage)}</p><label className="match-consent"><input type="checkbox" checked={matchConsent} onChange={e=>setMatchConsent(e.target.checked)}/><span>{reportUi("Both people consent to sharing these birth details for this compatibility calculation.","এই সামঞ্জস্য গণনার জন্য দুজনেই তাঁদের জন্মতথ্য শেয়ার করতে সম্মত।",reportLanguage)}</span></label><button type="button" onClick={runMatchMaking} disabled={matchBusy||!sessionToken}>{matchBusy?<><LoaderCircle className="spin" size={17}/> {reportUi("Calculating both charts…","দুটি জন্মছক গণনা হচ্ছে…",reportLanguage)}</>:reportUi("Calculate compatibility","সামঞ্জস্য গণনা করুন",reportLanguage)}</button>{matchError&&<div className="error match-form-error" role="alert" aria-live="assertive">{matchError}</div>}</div>
      {matchResult&&<section className="match-results" aria-label={reportUi("Compatibility results","সামঞ্জস্যের ফলাফল",reportLanguage)}>
        <div className="match-score-card" aria-label={reportUi("Ashtakoota score","অষ্টকূট গুণমিলন স্কোর",reportLanguage)}><span className="section-kicker">ASHTAKOOTA · 36 POINTS</span><strong>{matchResult.total}<small>/36</small></strong><div className="match-score-track" role="progressbar" aria-label={reportUi("Traditional Guna Milan score out of 36","৩৬-এর মধ্যে প্রচলিত গুণমিলন স্কোর",reportLanguage)} aria-valuemin={0} aria-valuemax={36} aria-valuenow={Math.max(0,Math.min(36,Number(matchResult.total)||0))}><span style={{width:String(Math.max(0,Math.min(100,((Number(matchResult.total)||0)/36)*100)))+"%"}}/></div><h2>{reportUi("Traditional Guna Milan score","প্রচলিত গুণমিলন সূচক",reportLanguage)}</h2><p>{matchResult.traditional_band}</p></div>
        <section className="match-friendly-report"><h2>{reportUi("Compatibility overview","সামঞ্জস্যের সারাংশ",reportLanguage)}</h2><p>{reportUi("The score is a traditional matching indicator, not a scientific measure or a prediction of relationship success. Review the individual factors and both full charts.","এই স্কোর প্রচলিত জ্যোতিষীয় নির্দেশক; এটি বৈজ্ঞানিক পরিমাপ বা সম্পর্কের সাফল্যের ভবিষ্যদ্বাণী নয়। প্রতিটি বিষয় ও উভয়ের সম্পূর্ণ জন্মছক বিচার করুন।",reportLanguage)}</p><button type="button" onClick={()=>explainMatchSection("overall")} disabled={matchAIBusy!==null}>{matchAIBusy==="overall"?<LoaderCircle className="spin" size={15}/>:<Sparkles size={15}/>} {reportUi("Generate AI explanation","AI ব্যাখ্যা তৈরি করুন",reportLanguage)}</button>{matchAI.overall&&<div className="match-ai-copy">{renderMatchAI(matchAI.overall)}</div>}{matchAIErrors.overall&&<div className="error">{matchAIErrors.overall}</div>}</section>
        <div className="match-koota-grid">{matchResult.kootas.map((k:any)=><details className="match-technical-card" key={k.key}><summary><span><b>{k.name}</b><small>{k.a} ↔ {k.b}</small></span><strong>{k.score}<small>/{k.max}</small></strong><i>＋</i></summary><div><p>{k.basis}</p><p>{reportUi("Person A","প্রথম ব্যক্তি",reportLanguage)}: {k.a} · {reportUi("Person B","দ্বিতীয় ব্যক্তি",reportLanguage)}: {k.b}</p></div></details>)}</div>
        <details className="match-technical-card match-wide"><summary><span><b>{reportUi("Manglik / Kuja Dosha comparison","মাঙ্গলিক / কুজদোষ বিচার",reportLanguage)}</b><small>{reportUi("Mars positions from Ascendant, Moon and Venus","লগ্ন, চন্দ্র ও শুক্র থেকে মঙ্গলের অবস্থান",reportLanguage)}</small></span><i>＋</i></summary><div className="match-manglik-grid">{["person_a","person_b"].map((key,i)=>{const m=matchResult.manglik[key];return <article key={key}><b>{i===0?matchA.name:matchB.name}</b>{m.available?<><p>{reportUi("Manglik indicator","মাঙ্গলিক নির্দেশক",reportLanguage)}: {m.present?reportUi("Present from one or more reference points","এক বা একাধিক ভিত্তিতে উপস্থিত",reportLanguage):reportUi("Not indicated","নির্দেশিত নয়",reportLanguage)}</p>{Object.entries(m.houses_from).map(([k,v])=><small key={k}>{k}: House {String(v)} · {m.dosha_from[k]?"Flagged":"Not flagged"}</small>)}</>:<p>Unavailable</p>}</article>})}</div><button type="button" onClick={()=>explainMatchSection("manglik")} disabled={matchAIBusy!==null}><Sparkles size={14}/> {reportUi("Explain Manglik findings","মাঙ্গলিক বিচারের ব্যাখ্যা",reportLanguage)}</button>{matchAI.manglik&&<div className="match-ai-copy">{renderMatchAI(matchAI.manglik)}</div>}</details>
        <details className="match-technical-card match-wide"><summary><span><b>{reportUi("Full-chart marriage cross-check","সম্পূর্ণ জন্মছকে বিবাহ-সংক্রান্ত সহায়ক বিচার",reportLanguage)}</b><small>{reportUi("7th-house, Venus, Navamsa and current Dasha indicators for both charts","উভয়ের সপ্তম ভাব, শুক্র, নবাংশ ও চলমান দশার নির্দেশক",reportLanguage)}</small></span><i>＋</i></summary><div className="match-manglik-grid">{["person_a","person_b"].map((key,i)=>{const chart=matchResult.chart_details[key];const ma=chart.marriage_analysis;const current=chart.vimshottari?.current;return <article key={key}><b>{i===0?matchA.name:matchB.name}</b>{ma?<><p>{reportUi("7th-house lord","সপ্তমপতি",reportLanguage)}: {ma.seventh_lord.planet} · {ma.seventh_lord.sign} · {reportUi("House","ভাব",reportLanguage)} {ma.seventh_lord.house}</p><p>{reportUi("Venus","শুক্র",reportLanguage)}: {ma.venus.sign} · {reportUi("House","ভাব",reportLanguage)} {ma.venus.house}</p><p>{reportUi("Navamsa 7th lord","নবাংশের সপ্তমপতি",reportLanguage)}: {ma.navamsa.seventh_lord} · {reportUi("House","ভাব",reportLanguage)} {ma.navamsa.seventh_lord_house}</p></>:<p>{reportUi("Marriage indicators unavailable in chart response","জন্মছকে বিবাহের নির্দেশক অনুপলব্ধ",reportLanguage)}</p>}<p>{reportUi("Current Dasha","চলমান দশা",reportLanguage)}: {current?.mahadasha||"—"} → {current?.antardasha||"—"}</p></article>})}</div><p>{reportUi("These are individual chart indicators, not a substitute for full synastry or a guaranteed outcome.","এগুলি ব্যক্তিগত জন্মছকের নির্দেশক; পূর্ণাঙ্গ যুগ্ম বিচার বা নিশ্চিত ফলের বিকল্প নয়।",reportLanguage)}</p></details>
        <details className="match-technical-card match-wide"><summary><span><b>{reportUi("Traditional exceptions and limitations","প্রচলিত ব্যতিক্রম ও সীমাবদ্ধতা",reportLanguage)}</b><small>{reportUi("Review before interpreting the total score","মোট স্কোর ব্যাখ্যার আগে পর্যালোচনা করুন",reportLanguage)}</small></span><i>＋</i></summary><div><ul>{matchResult.traditional_exceptions_to_review.map((x:string,i:number)=><li key={i}>{x}</li>)}</ul><ul>{matchResult.limitations.map((x:string,i:number)=><li key={i}>{x}</li>)}</ul></div></details>
        <section className="match-friendly-report"><h2>{reportUi("Relationship insights","সম্পর্কের ব্যবহারিক ব্যাখ্যা",reportLanguage)}</h2><p>{reportUi("Generate an explanatory reading based only on the calculated compatibility evidence.","গণনাকৃত সামঞ্জস্যের প্রমাণের ভিত্তিতে ব্যাখ্যামূলক প্রতিবেদন তৈরি করুন।",reportLanguage)}</p><button type="button" onClick={()=>explainMatchSection("relationship")} disabled={matchAIBusy!==null}><Sparkles size={15}/> {reportUi("Generate relationship interpretation","সম্পর্কের ব্যাখ্যা তৈরি করুন",reportLanguage)}</button>{matchAI.relationship&&<div className="match-ai-copy">{renderMatchAI(matchAI.relationship)}</div>}</section>
      </section>}
    </div>}

        {infoPanel&&<div className="info-modal-backdrop" role="presentation" onMouseDown={e=>{if(e.target===e.currentTarget)setInfoPanel(null);}}>
      <section className="info-modal" role="dialog" aria-modal="true" aria-labelledby="info-modal-title">
        <header className="info-modal-header">
          <div><span className="info-modal-kicker">ABM HOROSCOPE · {infoPanel==="about"?(reportLanguage==="bn"?"পরিচিতি":"ABOUT"):(reportLanguage==="bn"?"সহায়িকা":"HELP CENTRE")}</span>
          <h2 id="info-modal-title">{infoPanel==="about"?(reportLanguage==="bn"?"ABM Horoscope সম্পর্কে":"About ABM Horoscope"):(reportLanguage==="bn"?"বিস্তারিত ব্যবহার নির্দেশিকা":"Detailed Help Guide")}</h2></div>
          <button type="button" className="info-modal-close" onClick={()=>setInfoPanel(null)} aria-label="Close"><X size={19}/></button>
        </header>
        {infoPanel==="about"?<div className="info-modal-content">
          <div className="about-emblem"><span>ॐ</span><div><b>ABM HOROSCOPE</b><small>{reportLanguage==="bn"?"বৈদিক জ্যোতিষ · গণনাভিত্তিক বিশ্লেষণ":"VEDIC ASTROLOGY · CALCULATION-LED INSIGHT"}</small></div></div>
          <p>{reportLanguage==="bn"?"ABM Horoscope একটি গণনাভিত্তিক বৈদিক জ্যোতিষ অ্যাপ্লিকেশন। জন্মতথ্য থেকে গ্রহের অবস্থান, লগ্ন, ভাব, বিভাগীয় ছক এবং বিংশোত্তরী দশা নির্ণয় করে প্রতিবেদন তৈরি করে।":"ABM Horoscope is a calculation-led Vedic astrology application. It derives planetary positions, ascendant, houses, divisional charts and Vimshottari Dasha from the supplied birth details."}</p>
          <section className="about-owner-feature" aria-label="Product ownership">
            <span>{reportLanguage==="bn"?"নির্মাতা · প্রতিষ্ঠাতা · পণ্যের স্বত্বাধিকারী":"CREATOR · FOUNDER · PRODUCT OWNER"}</span>
            <strong>Abhisek Basu Mullick</strong>
            <small>© {new Date().getFullYear()} Abhisek Basu Mullick. {reportLanguage==="bn"?"সর্বস্বত্ব সংরক্ষিত।":"All rights reserved."}</small>
          </section>
          <div className="about-facts"><div><small>{reportLanguage==="bn"?"গণনা ইঞ্জিন":"CALCULATION ENGINE"}</small><b>{apiVersion||"ABM Jyotish Engine"}</b></div><div><small>{reportLanguage==="bn"?"অয়নাংশ":"AYANAMSA"}</small><b>Lahiri</b></div><div><small>{reportLanguage==="bn"?"জ্যোতির্বৈজ্ঞানিক ভিত্তি":"EPHEMERIS"}</small><b>Swiss Ephemeris</b></div></div>
          <p className="info-modal-note">{reportLanguage==="bn"?"এটি ঐতিহ্যগত জ্যোতিষচর্চার তথ্যভিত্তিক উপস্থাপনা; নিশ্চিত ভবিষ্যদ্বাণী বা চিকিৎসা, আর্থিক কিংবা আইনি পরামর্শ নয়।":"Astrological interpretations are traditional and informational, not guaranteed predictions or medical, financial or legal advice."}</p>
        </div>:<div className="info-modal-content help-content">
          <div className="help-search-shell">
            <div className="help-search-box">
              <Search size={18} aria-hidden="true"/>
              <input value={helpSearch} onChange={e=>setHelpSearch(e.target.value)} placeholder={reportLanguage==="bn"?"সহায়িকায় বিষয় বা গণনার নাম খুঁজুন…":"Search a topic, calculation or module…"} aria-label={reportLanguage==="bn"?"সহায়িকা অনুসন্ধান":"Search help topics"}/>
              {helpSearch&&<button type="button" onClick={()=>setHelpSearch("")} aria-label={reportLanguage==="bn"?"অনুসন্ধান মুছুন":"Clear search"}><X size={16}/></button>}
            </div>
            {helpSearch.trim()&&<div className="help-search-results">
              {helpResults.map(item=><button type="button" key={item.index} onClick={()=>{const target=document.querySelectorAll(".help-content details")[item.index] as HTMLDetailsElement|null;if(target){target.open=true;target.scrollIntoView({behavior:"smooth",block:"start"});setHelpSearch("");}}}><span>{item.title}</span><small>{reportLanguage==="bn"?"এই অধ্যায়ে যান":"Open this module"}</small></button>)}
              {helpResults.length===0&&<p>{reportLanguage==="bn"?"কোনও মিল পাওয়া যায়নি। অন্য শব্দ দিয়ে খুঁজুন।":"No matching topic found. Try another keyword."}</p>}
            </div>}
          </div>
          <p className="help-intro">{reportLanguage==="bn"?"এই সহায়িকায় প্রতিটি গণনার ইনপুট, সূত্র, নিয়ম, সীমাবদ্ধতা ও প্রতিবেদন তৈরির ধাপ ব্যাখ্যা করা হয়েছে। প্রতিটি অধ্যায় আলাদা করে খুলুন; সব অধ্যায় প্রাথমিকভাবে বন্ধ থাকে।":"This guide documents the inputs, formulas, rules, limitations and report-generation steps. Each chapter is independent and starts collapsed; open only the section you need."}</p>

          <details><summary>{reportLanguage==="bn"?"১. জন্মতথ্য, সময় অঞ্চল ও জুলিয়ান দিবস":"1. Birth data, time zone and Julian Day"}</summary>
            <p>{reportLanguage==="bn"?"প্রথমে স্থানীয় জন্মতারিখ ও সময় নেওয়া হয়। UTC পার্থক্য প্রয়োগ করে সময়টিকে UTC-তে রূপান্তর করা হয়: UTC = স্থানীয় সময় − UTC offset। এরপর Swiss Ephemeris-এর julday পদ্ধতিতে UTC তারিখ ও দিনের ভগ্নাংশ থেকে Julian Day (UT) নির্ণয় করা হয়। গ্রহের অবস্থান ও দশার সব গণনা এই একই মুহূর্তের উপর নির্ভর করে। স্থানাঙ্কের জন্য নির্বাচিত জন্মস্থানের অক্ষাংশ ও দ্রাঘিমাংশ ব্যবহৃত হয়। ঐতিহাসিক সময় অঞ্চল বা daylight-saving ভুল হলে ফল বদলাতে পারে; তাই জন্মসময়ের UTC offset নিজে যাচাই করা জরুরি।":"The app accepts local birth date/time and converts it to UTC using: UTC = local time − UTC offset. Swiss Ephemeris julday then converts the UTC date and fractional day into Julian Day (UT). Planetary positions and Dasha calculations use this same instant. The selected birthplace supplies latitude and longitude. Historical time-zone or daylight-saving mistakes can change the result, so verify the offset applicable on the birth date."}</p>
          </details>

          <details><summary>{reportLanguage==="bn"?"২. অয়নাংশ, গ্রহের দ্রাঘিমাংশ ও রাশি":"2. Ayanamsa, planetary longitude and Rashi"}</summary>
            <p>{reportLanguage==="bn"?"ইঞ্জিন Swiss Ephemeris-এর geocentric planetary calculation ব্যবহার করে এবং sidereal mode হিসেবে Lahiri নির্ধারণ করে। গণনার সময় Swiss Ephemeris-কে sidereal ও speed flag দেওয়া হয়। প্রতিটি গ্রহের sidereal longitude ০°–৩৬০° পরিসরে স্বাভাবিকীকরণ করা হয়। রাশি সূচক = floor(longitude ÷ ৩০°); রাশির মধ্যে ডিগ্রি = longitude mod ৩০°। সূর্য, চন্দ্র, মঙ্গল, বুধ, বৃহস্পতি, শুক্র ও শনির অবস্থান এবং দৈনিক গতি নেওয়া হয়। দৈনিক গতি ঋণাত্মক হলে বক্রী হিসেবে চিহ্নিত হয়। অয়নাংশ হলো tropical ও sidereal reference-এর পার্থক্য; প্রতিবেদনেও ব্যবহৃত অয়নাংশের মান দেখানো হয়।":"The engine uses Swiss Ephemeris geocentric planetary calculations with Lahiri sidereal mode. It requests sidereal positions and speed. Each longitude is normalised to 0°–360°. Sign index = floor(longitude ÷ 30°); degree within sign = longitude modulo 30°. Positions and daily speed are calculated for Sun, Moon, Mars, Mercury, Jupiter, Venus and Saturn. Negative daily speed marks retrograde motion. Ayanamsa is the offset between tropical and sidereal reference frames; the calculated value is recorded in the report."}</p>
          </details>

          <details><summary>{reportLanguage==="bn"?"৩. রাহু-কেতু, লগ্ন ও দ্বাদশ ভাব":"3. Rahu–Ketu, Ascendant and the twelve houses"}</summary>
            <p>{reportLanguage==="bn"?"রাহুর জন্য নির্বাচিত বিকল্প অনুযায়ী Swiss Ephemeris-এর Mean Node অথবা True Node নেওয়া হয়। কেতুর দ্রাঘিমাংশ = রাহুর দ্রাঘিমাংশ + ১৮০° (mod ৩৬০°)। লগ্ন নির্ণয়ে Julian Day, অক্ষাংশ ও দ্রাঘিমাংশ দিয়ে Swiss Ephemeris-এর sidereal house calculation ব্যবহার করা হয়; লগ্নের দ্রাঘিমাংশ থেকে লগ্নরাশি ও ডিগ্রি নির্ধারিত হয়। রাশি-ভিত্তিক D1-এ প্রথম ভাব লগ্নরাশি, পরের ভাবগুলি রাশিচক্রের ক্রমানুসারে পরবর্তী রাশি। প্রতিটি রাশিতে থাকা গ্রহকে সংশ্লিষ্ট পূর্ণরাশি ভাবে দেখানো হয়।":"Rahu is calculated using either Swiss Ephemeris Mean Node or True Node, according to the selected setting. Ketu = Rahu longitude + 180° modulo 360°. The Ascendant is calculated by Swiss Ephemeris sidereal house calculation using Julian Day, latitude and longitude. Its longitude determines the rising sign and degree. In the whole-sign D1 chart, the Ascendant sign is the first house and subsequent signs define houses two through twelve. Planets are assigned to the house corresponding to their sign."}</p>
          </details>

          <details><summary>{reportLanguage==="bn"?"৪. ভাবচক্র বা শ্রীপতি ভাবচলিত":"4. Bhava Chalit / Sripati houses"}</summary>
            <p>{reportLanguage==="bn"?"ভাবচক্রের জন্য Swiss Ephemeris-এ Sripati (S) house cusps আলাদাভাবে চাওয়া হয়। পরপর cusp-এর মধ্যবর্তী arc-কে ১২টি ভাবের সীমানা ধরা হয়। প্রতিটি গ্রহের sidereal longitude যে [শুরু, শেষ) arc-এর মধ্যে পড়ে, তাকে সেই ভাব দেওয়া হয়। পাশাপাশি পূর্ণরাশি ভাবও রাখা হয়; দুই পদ্ধতিতে ভাব আলাদা হলে shifted হিসেবে চিহ্নিত হয়। ভাবমধ্য (madhya) হলো cusp arc-এর অর্ধেক দূরত্বে অবস্থিত দ্রাঘিমাংশ। তাই রাশিচক্রে গ্রহের রাশি অপরিবর্তিত থাকলেও ভাবচক্রে তার ভাব-অবস্থান বদলাতে পারে।":"The Bhava chart requests separate Sripati (S) house cusps from Swiss Ephemeris. The forward arc between each pair of consecutive cusps defines a house boundary. A planet is assigned to the house whose half-open interval [start, end) contains its sidereal longitude. The app also retains its whole-sign house; if the two differ, the placement is marked shifted. Bhava madhya is the midpoint of the cusp arc. A planet's sign therefore remains the same while its Bhava placement may differ from the whole-sign chart."}</p>
          </details>

          <details><summary>{reportLanguage==="bn"?"৫. নক্ষত্র, পদ ও পঞ্জিকার পাঁচ অঙ্গ":"5. Nakshatra, Pada and Panchanga"}</summary>
            <p>{reportLanguage==="bn"?"২৭টি নক্ষত্রের প্রত্যেকটির বিস্তার ৩৬০° ÷ ২৭ = ১৩°২০′। গ্রহ বা লগ্নের দ্রাঘিমাংশ থেকে নক্ষত্র সূচক ও নক্ষত্রের ভিতরের অতিক্রান্ত ডিগ্রি নির্ণয় হয়। প্রতিটি নক্ষত্রের চারটি পদ; এক পদের বিস্তার ৩°২০′। পঞ্চাঙ্গে তিথি নির্ণয় হয় চন্দ্র-সূর্য দ্রাঘিমার পার্থক্য (mod ৩৬০°) প্রতি ১২° ভাগ করে; ১৫ তিথি করে শুক্ল ও কৃষ্ণ পক্ষ। যোগ নির্ণয় হয় সূর্য ও চন্দ্রের দ্রাঘিমার যোগফলকে ১৩°২০′ করে ভাগ করে। করণ নির্ণয় হয় তিথির অর্ধাংশ, অর্থাৎ ৬° ব্যবধানে; চলমান সাত করণ ও চার স্থির করণের ক্রম ব্যবহার করা হয়। সূর্যোদয়/সূর্যাস্ত Swiss Ephemeris rise_trans থেকে স্থানীয় স্থানাঙ্কে গণনা হয়; সূর্যোদয়ের পর অতিবাহিত সময় ২৪ মিনিটে এক ঘটি ধরে ইষ্টকাল নির্ণয় হয়।":"Each of the 27 Nakshatras spans 360° ÷ 27 = 13°20′. Longitude determines the Nakshatra index and degrees elapsed within it. Each Nakshatra has four Padas of 3°20′ each. Panchanga Tithi uses the Moon–Sun elongation modulo 360°, divided into 12° units; the 30 tithis form the Shukla and Krishna halves. Yoga uses the sum of solar and lunar longitudes divided into 13°20′ units. Karana uses half-tithi intervals of 6°, following the seven repeating movable and four fixed Karana sequence. Sunrise and sunset are calculated for the coordinates using Swiss Ephemeris rise_trans. Ishtakaal measures elapsed time after sunrise, using 24 minutes per traditional Ghati."}</p>
          </details>

          <details><summary>{reportLanguage==="bn"?"৬. নবাংশ, দশমাংশ ও অন্যান্য বিভাগীয় ছক":"6. Navamsa, Dashamsha and divisional charts"}</summary>
            <p>{reportLanguage==="bn"?"প্রতিটি D-chart-এ রাশির ৩০° অংশকে D-এর সমান ভাগে ভাগ করা হয়। গ্রহের রাশির ভিতরের ডিগ্রি থেকে segment index নির্ণয় করে নির্দিষ্ট Parashari mapping অনুযায়ী বিভাগীয় রাশি দেওয়া হয়। D1, D2, D3, D4, D7, D9, D10, D12, D16, D20, D24 ও D27 সমর্থিত। mapping সব বিভাগের জন্য এক নয়: যেমন D9-এ চল রাশি থেকে একই রাশি, স্থির রাশি থেকে নবম রাশি এবং দ্বিস্বভাব রাশি থেকে পঞ্চম রাশি দিয়ে গণনা শুরু হয়; D10-এ বিজোড় রাশি থেকে একই রাশি এবং জোড় রাশি থেকে নবম রাশি দিয়ে শুরু হয়। প্রতিটি বিভাগীয় লগ্ন আলাদাভাবে রূপান্তরিত হয়, তারপর গ্রহের বিভাগীয় রাশি থেকে ঘর নির্ণয় হয়। D30 বর্তমানে অন্তর্ভুক্ত নয়।":"For each D-chart, a 30° sign is divided into D equal segments. The planet's degree within its natal sign determines a segment index, which is mapped to a divisional sign using the implemented Parashari rule for that division. Supported charts are D1, D2, D3, D4, D7, D9, D10, D12, D16, D20, D24 and D27. Mapping differs by division. For example, D9 starts from the same sign for movable signs, the ninth sign for fixed signs and the fifth sign for dual signs; D10 starts from the same sign for odd signs and the ninth sign for even signs. The divisional Ascendant is transformed separately; planetary houses are then counted from it. D30 is not currently implemented."}</p>
          </details>

          <details><summary>{reportLanguage==="bn"?"৭. বিংশোত্তরী মহাদশা, অন্তর্দশা ও প্রত্যন্তরদশা":"7. Vimshottari Mahadasha, Antardasha and Pratyantardasha"}</summary>
            <p>{reportLanguage==="bn"?"চন্দ্রের সুনির্দিষ্ট sidereal longitude থেকে জন্মনক্ষত্র ও নক্ষত্রে অতিক্রান্ত ভগ্নাংশ নির্ণয় হয়। প্রথম মহাদশাপতি = নক্ষত্র সূচক mod ৯ অনুযায়ী ক্রম: কেতু, শুক্র, সূর্য, চন্দ্র, মঙ্গল, রাহু, বৃহস্পতি, শনি, বুধ। পূর্ণ মহাদশার বছর যথাক্রমে ৭, ২০, ৬, ১০, ৭, ১৮, ১৬, ১৯, ১৭; মোট ১২০ বছর। জন্মে অতিবাহিত অংশ = মহাদশার পূর্ণ বছর × নক্ষত্রে অতিক্রান্ত ভগ্নাংশ; অবশিষ্ট = পূর্ণ বছর − অতিবাহিত অংশ। নির্বাচিত দশাবর্ষের দিনের মান দিয়ে Julian Day-তে সময় যোগ করে শুরু ও শেষ তারিখ তৈরি হয়। অন্তর্দশার দৈর্ঘ্য = মহাদশার বছর × অন্তর্দশাপতির বছর ÷ ১২০; প্রত্যন্তরদশার দৈর্ঘ্য একই অনুপাতে অন্তর্দশার দৈর্ঘ্য থেকে গণনা হয়।":"The Moon's exact sidereal longitude determines its birth Nakshatra and the fraction already traversed. The starting Mahadasha follows Nakshatra index modulo nine in the sequence Ketu, Venus, Sun, Moon, Mars, Rahu, Jupiter, Saturn, Mercury. Their full periods are 7, 20, 6, 10, 7, 18, 16, 19, 17 years respectively, totalling 120. Elapsed birth-period years = full period × fraction traversed; balance = full period − elapsed years. The configured number of days per Dasha year converts these durations into Julian Day boundaries and calendar dates. Antardasha duration = Mahadasha years × Antardasha-lord years ÷ 120. Pratyantardasha uses the same proportional rule applied to the Antardasha duration."}</p>
          </details>

          <details><summary>{reportLanguage==="bn"?"৮. বিষয়ভিত্তিক পূর্বাভাসের স্কোর ও বিচার":"8. Topic outlook scoring and assessment"}</summary>
            <p>{reportLanguage==="bn"?"এটি নির্ধারিত নিয়মের একটি সরল সূচক, পূর্ণাঙ্গ জ্যোতিষীয় শক্তিমাপ নয়। প্রতিটি বিষয়ের জন্য নির্দিষ্ট ভাব ও প্রাকৃতিক কারকগ্রহ তালিকাভুক্ত। ভাবপতিদের উচ্চরাশিতে +২, নিজক্ষেত্রে +১, নীচরাশিতে −২ এবং অন্য অবস্থায় ০ যোগ হয়। তালিকাভুক্ত কারকগ্রহের মর্যাদার একই পয়েন্ট যোগ হয়। সংশ্লিষ্ট ভাবের অধিবাসী ও পরাশরীয় দৃষ্টিদাতা গ্রহের প্রত্যেকের জন্য প্রাথমিক শুভগ্রহ (বৃহস্পতি, শুক্র, বুধ, চন্দ্র) +১ এবং অন্যদের −১ যোগ হয়। মোট স্কোর ≥২ হলে সহায়ক, ≤−২ হলে সতর্কতা/প্রতিকূল, অন্যথায় মিশ্র। দশা-উইন্ডোতে বিষয়-সংশ্লিষ্ট ভাবপতি ও কারকগ্রহের সঙ্গে মহাদশা/অন্তর্দশাপতির সরাসরি মিল দেখা হয়; যোগকারক/ত্রিকোণপতি ও মর্যাদার ভিত্তিতে কেবল ranking করা হয়। এটি ঘটনা নিশ্চিত করে না; সব divisional chart বা transit এই score-এ যুক্ত নয়।":"This is a simple deterministic indicator, not a comprehensive planetary-strength system. Each topic has configured houses and natural significators. House-lord dignity contributes +2 for exaltation, +1 for own sign, −2 for debilitation and 0 otherwise. The same dignity points are added for listed natural significators. Each occupant of a topic house and each Parashari aspector contributes +1 if Jupiter, Venus, Mercury or Moon, otherwise −1. Total score ≥2 is labelled supportive, ≤−2 cautionary, and between them mixed. Dasha windows match Mahadasha/Antardasha lords against the topic's house lords and significators; Yogakaraka/Trikona role and dignity affect ranking only. This does not guarantee events; divisional charts and transits are not part of this topic score."}</p>
          </details>

          <details><summary>{reportLanguage==="bn"?"৯. বিবাহ-বিচার ও নবাংশ যাচাই":"9. Marriage indicators and Navamsa cross-check"}</summary>
            <p>{reportLanguage==="bn"?"বিবাহ-বিচার আলাদা Parashari rule-based সূচক। D1-এর সপ্তম ভাব ও সপ্তমেশ, সপ্তম ভাবে গ্রহ, সপ্তম ভাবের উপর গ্রহদৃষ্টি এবং শুক্রের রাশি বিচার করা হয়। সপ্তমেশ নিজক্ষেত্রে +১২, উচ্চে +১৪, নীচে −১২; সপ্তমেশ কেন্দ্র/ত্রিকোণে থাকলে +৭। সপ্তম ভাবের শুভগ্রহ অধিবাসী +৭, অন্য অধিবাসী −৭; শুভগ্রহের দৃষ্টি +৬, সূর্য/মঙ্গল/শনি/রাহু/কেতুর দৃষ্টি −৫। শুক্র নিজ/উচ্চে +৬, নীচে −৬। নবাংশে সপ্তমেশ কেন্দ্র/ত্রিকোণে +৭; নবাংশ সপ্তমে শুভগ্রহ থাকলে +৫, মঙ্গল/শনি/রাহু/কেতু থাকলে −৫। স্কোর ০–১০০-তে সীমাবদ্ধ; ≥৬২ সহায়ক, ৪২–৬১ মিশ্র, ৪২-এর কম চ্যালেঞ্জিং। এটি ঐতিহ্যগত সূচক, বিবাহের নিশ্চয়তা বা সময়ের গ্যারান্টি নয়।":"Marriage analysis is a separate Parashari rule-based indicator. It evaluates the D1 seventh house and lord, occupants, aspects on the seventh house and Venus's sign. Seventh lord in own sign adds 12, exalted adds 14, debilitated subtracts 12; placement in a Kendra/Trikona adds 7. Benefic seventh-house occupants add 7, other occupants subtract 7; benefic aspects add 6, while Sun/Mars/Saturn/Rahu/Ketu aspects subtract 5. Venus in own/exalted sign adds 6; debilitated subtracts 6. In Navamsa, seventh lord in Kendra/Trikona adds 7; a benefic occupant of the D9 seventh adds 5 and Mars/Saturn/Rahu/Ketu there subtracts 5. The score is clamped to 0–100: ≥62 supportive, 42–61 mixed, below 42 challenging. This is a traditional indicator, not a guarantee of marriage or timing."}</p>
          </details>

          <details><summary>{reportLanguage==="bn"?"১০. AI ব্যাখ্যা কীভাবে তৈরি হয়":"10. How AI explanations are generated"}</summary>
            <p>{reportLanguage==="bn"?"AI-কে নতুন জন্মছক গণনা করতে দেওয়া হয় না। নির্ধারিত prediction engine থেকে নির্বাচিত বিষয়ের assessment, সংক্ষিপ্ত evidence এবং প্রাসঙ্গিক দশা-উইন্ডো পাঠানো হয়। পুনরাবৃত্তি কমাতে প্রতি বিষয়ে সর্বোচ্চ পাঁচটি evidence এবং তিনটি dasha window পাঠানো হয়। AI-কে প্রমাণের পারস্পরিক সমর্থন/সীমাবদ্ধতা ব্যাখ্যা করতে, মিশ্র ফল মিশ্র হিসেবেই রাখতে এবং অপ্রদত্ত যোগ, দৃষ্টি, বিভাগীয় অবস্থান বা ঘটনা না বানাতে বলা হয়। AI ব্যাখ্যা না চাইলে deterministic ফল অপরিবর্তিত থাকে। AI-র ভাষা সম্ভাবনামূলক; এটি গণনার বিকল্প নয়।":"AI does not calculate a new chart. It receives the deterministic assessment, compact evidence and relevant Dasha windows for the selected topic. To reduce repetition and tokens, at most five evidence items and three Dasha windows are sent per topic. The model is instructed to explain how supplied factors support or limit one another, preserve mixed assessments, and invent no yoga, aspect, divisional placement or event. Without an AI request, deterministic results remain unchanged. AI wording is interpretive and does not replace calculation."}</p>
          </details>

          <details><summary>{reportLanguage==="bn"?"১১. পাথর, বৃক্ষমূল ও অন্যান্য প্রতিকার কীভাবে বাছা হয়":"11. How gemstones, plant roots and remedies are selected"}</summary>
            <p>{reportLanguage==="bn"?"প্রতিকার তালিকা AI তৈরি করে না; fixed rules থেকে candidate দেখায়। প্রথমে বর্তমান মহাদশা ও অন্তর্দশার গ্রহকে ক্রমানুসারে timing context হিসেবে দেখায়। এরপর Sripati ভাবচক্রে ষষ্ঠ, অষ্টম বা দ্বাদশ ভাবে থাকা গ্রহকে পর্যালোচনার জন্য চিহ্নিত করে। তালিকা সর্বোচ্চ পাঁচটি এবং অগ্রাধিকার ক্রমানুসারে। গ্রহের সঙ্গে প্রচলিত পাথর, বৃক্ষমূল ও নামমন্ত্রের সাংস্কৃতিক association দেখানো হতে পারে; এটি ব্যক্তিগত prescription নয়। শুধু দশাপতি বা ৬/৮/১২ ভাবে অবস্থান করলেই গ্রহকে শক্তিশালী করা উচিত—এমন সিদ্ধান্ত এই অ্যাপ দেয় না। গাছের মূল কখনও খাওয়া বা ঔষধ হিসেবে ব্যবহার করবেন না।":"The remedies list is not generated by AI; fixed rules produce traditional reference candidates. It first lists current Mahadasha and Antardasha lords as timing context. It then flags planets placed in Sripati houses 6, 8 or 12 for review. The list is capped at five and ordered by rule priority. Traditional gemstone, plant-root and nama-mantra associations may be displayed, but these are not personalised prescriptions. The app does not conclude that a planet should be strengthened merely because it rules a current period or occupies house 6/8/12. Never ingest or use a plant root medicinally based on this display."}</p>
          </details>

          <details><summary>{reportLanguage==="bn"?"১২. স্বাস্থ্য-সংক্রান্ত সীমা ও নিরাপদ ব্যবহার":"12. Health-related limits and safe use"}</summary>
            <p>{reportLanguage==="bn"?"এই সংস্করণের deterministic বিষয়ভিত্তিক তালিকায় আলাদা স্বাস্থ্য-পূর্বাভাস বা রোগ নির্ণয়ের গণনা নেই। ষষ্ঠ, অষ্টম বা দ্বাদশ ভাবের উল্লেখ প্রতিকার অংশে কেবল ঐতিহ্যগত chart-placement review; এটি রোগ, উপসর্গ, আয়ু বা চিকিৎসার ফল নির্ণয় করে না। AI-ও চিকিৎসাগত সিদ্ধান্ত দিতে পারে না। স্বাস্থ্য সমস্যা হলে চিকিৎসকের পরামর্শ নিন; ওষুধ, পরীক্ষা বা চিকিৎসা জ্যোতিষীয় ব্যাখ্যার ভিত্তিতে শুরু, বন্ধ বা পরিবর্তন করবেন না।":"This version does not calculate a separate health forecast or diagnose disease in its deterministic topic list. References to houses 6, 8 or 12 in the remedies section are only traditional chart-placement review; they do not determine disease, symptoms, lifespan or treatment outcomes. AI cannot provide medical decisions either. Consult a qualified clinician for health concerns and never start, stop or change medication, tests or treatment based on astrology."}</p>
          </details>

          <details><summary>{reportLanguage==="bn"?"১৩. বাংলা পঞ্জিকা, প্রতিবেদন ভাষা ও গোপনীয়তা":"13. Bengali calendar, report language and privacy"}</summary>
            <p>{reportLanguage==="bn"?"বাংলা তারিখ নির্বাচিত calendar method অনুযায়ী গণনা হয়; method ও boundary rule গণনার নথিতে দেখানো হয়, কারণ ঐতিহ্যগত পঞ্জিকা-পদ্ধতিতে বছরের শুরু ও দিনসীমার নিয়ম আলাদা হতে পারে। প্রতিবেদনের ভাষা বাংলা, ইংরেজি অথবা উভয় করা যায়; ভাষা বদলালে গণনার মান বদলায় না। জন্মতথ্য গণনার অনুরোধে API-তে পাঠানো হয় এবং এই অ্যাপের নিজস্ব স্থায়ী জন্মতথ্য-ভাণ্ডার নেই।":"The Bengali solar date is calculated using the selected calendar method. The calculation record identifies the method and boundary rule because traditional calendar systems can differ in year-start and day-boundary conventions. Report language can be Bengali, English or both; changing language does not change astronomical calculations. Birth details are sent to the API for calculation; the application does not maintain its own persistent birth-data store."}</p>
          </details>

          <details><summary>{reportLanguage==="bn"?"১৪. নির্ভুলতা, সীমাবদ্ধতা ও গণনার নথি":"14. Accuracy, limitations and calculation record"}</summary>
            <p>{reportLanguage==="bn"?"ফল জন্মসময়, স্থানাঙ্ক, UTC offset, নির্বাচিত অয়নাংশ, node mode ও দশাবর্ষের উপর নির্ভর করে। বিভাগীয় ছক রাশির ডিগ্রিকে segment-এ ভাগ করে; জন্মসময়ে সামান্য ত্রুটিও segment boundary-র কাছে ফল বদলাতে পারে। এই অ্যাপের topic score একটি স্বচ্ছ সরলীকৃত rule-set, সর্বজনস্বীকৃত পূর্ণাঙ্গ শক্তিমাপ নয়। বিবাহ score-ও নির্দিষ্ট ওজনের নিয়ম-সূচক। প্রতিবেদন তৈরির সময় engine version, Julian Day UT, ayanamsa, house method ও settings-সহ calculation record সংরক্ষণ/দেখানো হয় যাতে ফল পুনরায় যাচাই করা যায়। জ্যোতিষীয় পাঠ ঐতিহ্যগত ও সাংস্কৃতিক; বৈজ্ঞানিকভাবে নিশ্চিত ভবিষ্যদ্বাণী নয়।":"Results depend on birth-time accuracy, coordinates, UTC offset, ayanamsa, node mode and Dasha-year length. Divisional charts partition sign degrees into segments, so small birth-time errors near a segment boundary may change a divisional placement. The topic score is a transparent simplified rule set, not a universally accepted comprehensive strength measure. The marriage score is also a weighted rule indicator. The calculation record exposes engine version, Julian Day UT, ayanamsa, house method and settings to support reproducibility. Astrological readings are traditional and cultural, not scientifically certain predictions."}</p>
          </details>

          <details><summary>{reportLanguage==="bn"?"১৫. জন্মতথ্য ফর্ম ও স্থান নির্বাচন":"15. Birth form and choosing the correct place"}</summary>
            <p>{reportLanguage==="bn"?"নামটি প্রতিবেদনে জাতক/জাতিকাকে চিহ্নিত করার জন্য। জন্মতারিখ ও স্থানীয় জন্মসময় সঠিকভাবে লিখুন। জন্মস্থান লিখতে শুরু করলে প্রস্তাবিত তালিকা থেকে নির্দিষ্ট শহর/স্থান নির্বাচন করুন; শুধু লেখা রেখে দিলে স্থানাঙ্ক নিশ্চিত হয় না। নির্বাচিত স্থান থেকেই অক্ষাংশ ও দ্রাঘিমাংশ পূরণ হয়। মানচিত্রের স্থানাঙ্ক ভুল হলে লগ্ন, ভাব ও সূর্যোদয়-সূর্যাস্তের ফলও বদলাতে পারে।":"The name identifies the subject in the report. Enter the local birth date and time accurately. When entering a birthplace, select the exact location from the suggestions; free text alone does not confirm coordinates. Latitude and longitude are populated from the selected place. Incorrect coordinates can change the Ascendant, houses and local sunrise/sunset calculations."}</p>
          </details>

          <details><summary>{reportLanguage==="bn"?"১৬. উন্নত বিকল্প: রাহু-কেতু ও দশাবর্ষ":"16. Advanced options: lunar nodes and Dasha year"}</summary>
            <p>{reportLanguage==="bn"?"রাহু-কেতুর জন্য Mean Node বা True Node নির্বাচন করা যায়। Mean Node গড় কক্ষপথগত অবস্থান ব্যবহার করে; True Node প্রকৃত নোডের পরিবর্তনশীল অবস্থান অনুসরণ করে। উভয় ক্ষেত্রেই কেতু রাহুর বিপরীত ১৮০°। বিংশোত্তরী দশাবর্ষের দৈর্ঘ্যও বিকল্পে নির্ধারিত হয়; ব্যবহৃত দিনের সংখ্যা গণনার নথিতে দেখানো হয়। গবেষণা বা নির্দিষ্ট পঞ্জিকা-পদ্ধতি অনুসরণ না করলে পূর্বনির্ধারিত সেটিংস অপরিবর্তিত রাখুন।":"Choose Mean Node or True Node for Rahu. Mean Node uses the averaged orbital node; True Node follows the oscillating true node. Ketu is always opposite Rahu by 180°. The Dasha-year length is also configurable and the selected number of days is recorded. Keep defaults unless you are matching a specific research convention or calendar."}</p>
          </details>

          <details><summary>{reportLanguage==="bn"?"১৭. জন্মছক, রাশি ও ভাব কীভাবে পড়বেন":"17. Reading the birth chart, Rashi and houses"}</summary>
            <p>{reportLanguage==="bn"?"D1 বা রাশিচক্রে লগ্ন থেকে ভাব গণনা করুন। প্রতিটি ঘরে রাশির নাম, গ্রহ ও ডিগ্রি দেখে গ্রহের অবস্থান বুঝুন। পূর্ণরাশি ভাবপদ্ধতিতে একটি রাশি একটি ভাব; ভাবচলিত ছকে শ্রীপতি cusp অনুযায়ী গ্রহের ভাব-অবস্থান বদলাতে পারে। তাই রাশিচক্র ও ভাবচলিতের ঘর নম্বর আলাদা হলে সেটি গণনাপদ্ধতির পার্থক্য, ডেটা নষ্ট হওয়া নয়।":"In D1, count houses from the Ascendant. Read each sign, planet and degree to understand placements. In whole-sign houses, one sign equals one house. In Bhava Chalit, Sripati cusps can place a planet in a different house. A difference between Rashi and Chalit house numbers is therefore a method distinction, not necessarily a data error."}</p>
          </details>

          <details><summary>{reportLanguage==="bn"?"১৮. গ্রহের তালিকা, দৃষ্টি ও বক্রী অবস্থা":"18. Planet table, aspects and retrograde status"}</summary>
            <p>{reportLanguage==="bn"?"গ্রহের তালিকায় রাশি, রাশির মধ্যে ডিগ্রি, নক্ষত্র, ভাব ও গতি পড়ুন। দৈনিক গতি ঋণাত্মক হলে গ্রহকে বক্রী দেখানো হয়। রাহু-কেতুর node mode উন্নত বিকল্পের সঙ্গে সম্পর্কিত। গ্রহের অবস্থান একটি জ্যোতির্বৈজ্ঞানিক গণনা; তার ফলের জ্যোতিষীয় অর্থ পৃথক ব্যাখ্যামূলক স্তর। এই প্রতিবেদনকে চিকিৎসা বা বাস্তব জীবনের সিদ্ধান্তের একমাত্র ভিত্তি করবেন না।":"Use the planet table to read sign, degree within sign, Nakshatra, house and motion. Negative daily speed is labelled retrograde. Rahu/Ketu node mode follows the advanced setting. Planetary placement is an astronomical calculation; its astrological meaning is a separate interpretive layer. Do not use the report as the sole basis for medical or major life decisions."}</p>
          </details>

          <details><summary>{reportLanguage==="bn"?"১৯. প্রতিবেদন তৈরি, ভাষা নির্বাচন ও ফল সংরক্ষণ":"19. Generating, translating and exporting a report"}</summary>
            <p>{reportLanguage==="bn"?"জন্মতথ্য যাচাই করে Generate horoscope চাপুন। গণনা শেষ হলে গ্রহের অবস্থান, ছক, দশা, বিষয়ভিত্তিক বিশ্লেষণ ও গণনার নথি দেখুন। ভাষা নির্বাচন কেবল লেখা ও লেবেল বদলায়, গ্রহের অবস্থান বা দশার তারিখ নয়। Export JSON ব্যবহার করলে গণনার কাঠামোবদ্ধ তথ্য আলাদা করে সংরক্ষণ ও অন্য টুলে যাচাই করতে পারবেন। সংবেদনশীল জন্মতথ্য শেয়ার করার আগে ফাইলের বিষয়বস্তু পরীক্ষা করুন।":"Verify the birth details and select Generate horoscope. When calculation completes, review planetary positions, charts, Dasha, topic assessments and the calculation record. Changing language changes labels and explanatory text, not planetary positions or Dasha dates. Export JSON provides structured calculation data for separate storage or validation. Review exported contents before sharing personal birth details."}</p>
          </details>

          <details><summary>{reportLanguage==="bn"?"২০. সমস্যা সমাধান ও ফল যাচাই":"20. Troubleshooting and validating results"}</summary>
            <p>{reportLanguage==="bn"?"লগ্ন বা ভাব প্রত্যাশার সঙ্গে না মিললে প্রথমে জন্মসময়, ঐ দিনের UTC offset, জন্মস্থানের নির্বাচিত স্থানাঙ্ক, অয়নাংশ, node mode এবং house method যাচাই করুন। দশার তারিখে অমিল হলে দশাবর্ষের দৈর্ঘ্য ও চন্দ্রের নক্ষত্রের সঠিক অবস্থান তুলনা করুন। বিভাগীয় ছকে অমিল হলে জন্মসময়ের নির্ভুলতা বিশেষভাবে পরীক্ষা করুন। গণনার নথিতে engine version ও ব্যবহৃত সেটিংস দেখে একই ইনপুটে পুনরায় পরীক্ষা করুন।":"If the Ascendant or houses differ from an expected chart, first verify birth time, historical UTC offset, selected birthplace coordinates, ayanamsa, node mode and house method. For Dasha date differences, compare the Dasha-year length and exact Moon Nakshatra position. For divisional-chart differences, check birth-time accuracy especially carefully. Use the engine version and settings in the calculation record to reproduce the result with identical inputs."}</p>
          </details>
        </div>}
        <footer className="info-modal-footer"><div className="info-modal-footer-brand"><span>ABM HOROSCOPE</span>{infoPanel==="about"&&<div className="info-modal-copyright"><strong>Abhisek Basu Mullick</strong><small>{reportLanguage==="bn"?"উন্নয়নকারী ও পণ্যের স্বত্বাধিকারী":"Developer & Product Owner"} · © {new Date().getFullYear()} {reportLanguage==="bn"?"সর্বস্বত্ব সংরক্ষিত":"All rights reserved"}</small></div>}</div><button type="button" onClick={()=>setInfoPanel(null)}>{reportLanguage==="bn"?"বন্ধ করুন":"Close"}</button></footer>
      </section>
    </div>}

    <section className="hero">
      <div className="eyebrow"><Sparkles size={14}/> {t("ANCIENT WISDOM · PRECISION CALCULATIONS")}</div>
      <h1>{t("Your Cosmic Story,")}<br/><em>{t("Unveiled.")}</em></h1>
      <h2 className="hero-subtitle">{t("Ancient Wisdom. A Deeper Understanding of You.")}</h2>
      <p>{t("A journey through your stars, planetary alignments and life’s possibilities.")}</p>
    </section>

    <section className="workspace">
      <aside className="form-panel">
        <div className="section-kicker">{t("BIRTH DETAILS")}</div>
        <h2>{t("Build your birth chart")}</h2>
        <label>{t("Name")} <input value={name} onChange={e=>setName(e.target.value)} placeholder={t("Person's name")}/></label>
        <div className="two">
          <label><CalendarDays size={14}/> {t("Date of birth")} <input type="date" value={date} onChange={e=>setDate(e.target.value)}/></label>
          <label>{t("Birth time")} <input type="time" value={time} onChange={e=>setTime(e.target.value)}/></label>
        </div>
        <label>{t("UTC offset at birth")} <input value={offset} onChange={e=>setOffset(e.target.value)} placeholder="+05:30"/></label>
        <label><MapPin size={14}/> {t("Birthplace")} <input value={place} onChange={e=>{setPlace(e.target.value);setPlaceSelected(false);setLat("");setLon("");setPlaces([]);setGeoError("");}} placeholder={t("Start typing a city or place…")}/></label>
        {geocoding && <div className="geo-hint"><LoaderCircle className="spin" size={13}/> {t("Finding matching places…")}</div>}
        {places.length > 0 && <div className="place-results"><span>{t("SELECT THE CORRECT LOCATION")}</span>{places.map((item,index)=><button type="button" key={`${item.label}-${index}`} onClick={()=>choosePlace(item)}><b>{item.label}</b><small>{item.lat.toFixed(4)}, {item.lon.toFixed(4)}</small></button>)}</div>}
        {geoError && <div className="geo-error">{geoError}</div>}
        {placeSelected && <div className="geo-hint selected"><MapPin size={13}/> {t("Coordinates selected ·")} {lat}, {lon}</div>}
        <div className="two">
          <label>{t("Latitude")} <input value={lat} onChange={e=>setLat(e.target.value)} inputMode="decimal"/></label>
          <label>{t("Longitude")} <input value={lon} onChange={e=>setLon(e.target.value)} inputMode="decimal"/></label>
        </div>
        <button className="settings-toggle" type="button" onClick={()=>setShowSettings(!showSettings)}><Settings2 size={15}/> {t("Advanced options")} <span className="optional-tag">{t("OPTIONAL")}</span> {showSettings ? <ChevronUp size={14}/> : <ChevronDown size={14}/>}</button>
        {showSettings && <div className="settings-panel">
          <label>{t("Rahu / Ketu calculation")}
            <select value={nodeType} onChange={e=>setNodeType(e.target.value as "mean" | "true")}>
              <option value="">{t("Use engine default")}</option><option value="mean">{t("Mean lunar node")}</option><option value="true">{t("True lunar node")}</option>
            </select>
          </label>
          <label>{t("Vimshottari Dasha year")}
            <select value={dashaYearDays} onChange={e=>setDashaYearDays(e.target.value)}>
              <option value="">{t("Use engine default")}</option><option value="365.25">365.25 days</option><option value="360">360 days</option>
            </select>
          </label>
          <label>{reportUi("Bengali calendar method","বাংলা পঞ্জিকা পদ্ধতি",reportLanguage)}<select value={calendarMethod} onChange={e=>setCalendarMethod(e.target.value as "drik" | "surya_siddhanta")}><option value="drik">দৃক্‌ সিদ্ধান্ত</option><option value="surya_siddhanta">সূর্য সিদ্ধান্ত (প্রায়োগিক মডেল)</option></select></label>
          <p>{t("You can leave the other settings on their defaults. Surya Siddhanta mode uses a documented classical solar mean-motion and manda model; its traditional local sunrise edge cases are not yet fully validated.")}</p>
        </div>}
        <button className="primary" onClick={generate} disabled={busy}>
          {busy ? <LoaderCircle className="spin" size={17}/> : <Sparkles size={17}/>}
          {busy ? t("Calculating horoscope…") : t("Generate horoscope")}
        </button>
        {error && <div className="error">{t(error)}</div>}
        <div className="privacy"><ShieldCheck size={13}/> {t("Birth details are processed in memory and are not saved by this application.")}</div>
      </aside>

      <section className="results">
        {!result ? <div className="empty-state"><div className="orbit"><Sun size={34}/><Moon size={19}/></div><h2>{t("Your chart awaits")}</h2><p>{t("Generate your chart to explore planetary placements, 12 divisional charts and Vimshottari Dasha timelines.")}</p><div className="capability-chips"><span>{reportUi("Six life areas","জীবনের ছয়টি ক্ষেত্র",reportLanguage)}</span><span>{reportUi("Dasha + transit","দশা + গোচর",reportLanguage)}</span><span>{reportUi("Gemstones + plant roots","রত্ন + বৃক্ষমূল",reportLanguage)}</span></div></div> :
        <>
          <div className="result-head"><div><div className="section-kicker">{t("02 / YOUR HOROSCOPE")}</div><h2>{result.birth.name || "Birth chart"}</h2><p>{result.birth.place_name} · {new Date(result.birth.birth_datetime).toLocaleString(reportLanguage==="bn"?"bn-BD":"en-GB")}</p></div><button className="icon-button" onClick={downloadJson}><Download size={16}/> {t("Export JSON")}</button></div>

          <div className="summary-grid">
            <div className="metric"><span><Orbit size={12}/> {t("LAGNA · লগ্ন")}</span><strong>{a(result.ascendant.sign)}</strong><small>{result.ascendant.degree_in_sign.toFixed(2)}° · {a(result.ascendant.nakshatra.name)}</small></div>
            <div className="metric"><span><Moon size={12}/> {t("JANMA RASHI · জন্মরাশি")}</span><strong>{a(result.planets.find(p=>p.name==="Moon")?.sign || "—")}</strong><small>{t("চন্দ্রের অবস্থান অনুযায়ী · Moon sign")}</small></div>
            <div className="metric"><span><Moon size={12}/> {t("JANMA NAKSHATRA · জন্মনক্ষত্র")}</span><strong>{a(result.nakshatra.name)}</strong><small>{t("Pada")} {result.nakshatra.pada}</small></div>
            <div className="metric"><span><Activity size={12}/> {t("ENGINE")}</span><strong>v{result.engine_version}</strong><small>{t("Swiss Ephemeris · Lahiri")}</small></div>
          </div>

          <section className="chart-card bengali-calendar-card">
            <div className="section-kicker">{reportUi("BENGALI DATE","বাংলা তারিখ",reportLanguage)}</div>
            <h3>{result.bengali_calendar.day} {a(result.bengali_calendar.month)} · {result.bengali_calendar.bangabda_year}</h3>
            <p>{result.bengali_calendar.method === "drik" ? "দৃক্‌ সিদ্ধান্ত" : "সূর্য সিদ্ধান্ত"}</p>
            <small>{calendarText(result.bengali_calendar.calculation_scope,reportLanguage)}</small>
            <small>{calendarText(result.bengali_calendar.boundary_rule,reportLanguage)}</small>
          </section>

          <section className="chart-card panchanga-card">
            <div className="section-kicker">{reportUi("BIRTH PANCHANGA","জন্ম পঞ্জিকা",reportLanguage)}</div>
            <h3>{reportUi("Panchanga at birth","জন্মমুহূর্তের পঞ্জিকা",reportLanguage)}</h3>
            <div className="panchanga-grid">
              <div className="metric"><span>{reportUi("Tithi","তিথি",reportLanguage)}</span><strong>{a(result.panchanga.tithi.paksha)} {result.panchanga.tithi.number}</strong><small>{reportUi("Lunar day","চান্দ্র দিন",reportLanguage)}</small></div>
              <div className="metric"><span>{reportUi("Paksha","পক্ষ",reportLanguage)}</span><strong>{a(result.panchanga.tithi.paksha)}</strong></div>
              <div className="metric"><span>{reportUi("Yoga","যোগ",reportLanguage)}</span><strong>{a(result.panchanga.yoga.name)}</strong><small>#{result.panchanga.yoga.index}</small></div>
              <div className="metric"><span>{reportUi("Karana","করণ",reportLanguage)}</span><strong>{a(result.panchanga.karana.name)}</strong></div>
              <div className="metric"><span>{reportUi("Sunrise","সূর্যোদয়",reportLanguage)}</span><strong>{result.panchanga.sunrise_local ? result.panchanga.sunrise_local.slice(11,16) : "—"}</strong></div>
              <div className="metric"><span>{reportUi("Sunset","সূর্যাস্ত",reportLanguage)}</span><strong>{result.panchanga.sunset_local ? result.panchanga.sunset_local.slice(11,16) : "—"}</strong></div>
              <div className="metric"><span>{reportUi("Ishtakaal","ইষ্টকাল",reportLanguage)}</span><strong>{result.panchanga.ishtakaal_ghati ?? "—"} {reportUi("ghati","ঘটি",reportLanguage)}</strong><small>{result.panchanga.ishtakaal_pala ?? "—"} {reportUi("pala","পল",reportLanguage)}</small></div>
            </div>
          </section>

          <div className="chart-card primary-kundli-card">
            <div className="chart-head"><div><div className="section-kicker">{t("PRIMARY BIRTH CHART · মূল জন্মছক")}</div><h3>{divisionLabel("D1",reportLanguage)} চক্র</h3><p className="chart-intro">এটাই আপনার মূল জন্মকুণ্ডলী। অন্যান্য বিভাগীয় চক্র প্রয়োজন অনুযায়ী খুলুন।</p></div><span className="chart-count">১২টি রাশি · ১২টি ভাব</span></div>
            <div className="varga-tabs primary-chart-tabs">
              <button className={chart==="D1"?"active":""} onClick={()=>setChart("D1")}>{divisionLabel("D1",reportLanguage)}</button>
              <button className={chart==="BHAVA"?"active":""} onClick={()=>setChart("BHAVA")}>{reportUi("Bhava Chalit","ভাবচক্র",reportLanguage)}</button>
              {["D9","D10"].filter(key=>chartKeys.includes(key)).map(key=><button key={key} className={chart===key?"active":""} onClick={()=>setChart(key)}>{divisionLabel(key,reportLanguage)}</button>)}
            </div>
            <details className="advanced-vargas">
              <summary>{t("Advanced divisional charts · অন্যান্য বিভাগীয় চক্র")}</summary>
              <div className="varga-tabs advanced-varga-tabs">{chartKeys.filter(key=>!["D1","D9","D10"].includes(key)).map(key=><button key={key} className={chart===key?"active":""} onClick={()=>setChart(key)}>{divisionLabel(key,reportLanguage)}</button>)}</div>
            </details>
            {chart==="BHAVA" && result ? <div className="bhava-chalit-view">
              <div className="varga-summary"><span>{reportUi("Bhava Chalit · Sripati Paddhati","ভাবচক্র · শ্রীপতি পদ্ধতি",reportLanguage)}</span><span>{reportUi("Bhava Madhya / Sandhi","ভাবমধ্য / ভাবসন্ধি",reportLanguage)}</span></div>
              <div className="kundli-style-tabs"><label className="kundli-style-label">{reportUi("Chart style","ছকের ধরন",reportLanguage)}<select value={kundliStyle} onChange={e=>setKundliStyle(e.target.value as "east" | "north")}><option value="east">{reportUi("Eastern Indian · Bengali style","পূর্ব ভারতীয় · বাংলা রীতি",reportLanguage)}</option><option value="north">{reportUi("North Indian · Diamond style","উত্তর ভারতীয় · হীরকাকৃতি",reportLanguage)}</option></select></label></div>
              {kundliStyle==="east" ? <div className="kundli-frame eastern-kundli bhava-kundli"><svg className="kundli-svg eastern-kundli-svg" viewBox="0 0 400 400" role="img" aria-label={reportUi("Bhava Chalit twelve-house chart","বারো ঘরের ভাবচক্র",reportLanguage)}>
                <rect x="1" y="1" width="398" height="398" fill="#182534" stroke="#c5a66d" strokeWidth="2"/>
                <path d="M133.33 0V133.33 M266.67 0V133.33 M133.33 266.67V400 M266.67 266.67V400 M0 133.33H133.33 M0 266.67H133.33 M266.67 133.33H400 M266.67 266.67H400 M133.33 133.33H266.67V266.67H133.33Z" stroke="#b89b65" strokeWidth="1.5" fill="none"/>
                <path d="M0 0L133.33 133.33 M400 0L266.67 133.33 M0 400L133.33 266.67 M400 400L266.67 266.67" stroke="#b89b65" strokeWidth="1.5" fill="none"/>
                {[{house:1,x:200,y:50},{house:2,x:91,y:42},{house:3,x:42,y:91},{house:4,x:65,y:200},{house:5,x:42,y:309},{house:6,x:91,y:358},{house:7,x:200,y:350},{house:8,x:309,y:358},{house:9,x:358,y:309},{house:10,x:335,y:200},{house:11,x:358,y:91},{house:12,x:309,y:42}].map(cell=>{
                  const h=result.bhava_chalit.houses.find(item=>item.house===cell.house)!;
                  const planets=h.planets.map(a).join(" · ")||"—";
                  return <g key={cell.house} className={"eastern-sign-cell "+(cell.house===1?"is-ascendant":"")}><text x={cell.x} y={cell.y-15} className="eastern-sign-number" textAnchor="middle">{reportUi("House","ভাব",reportLanguage)} {cell.house}</text><text x={cell.x} y={cell.y+1} className="bhava-sign-label" textAnchor="middle">{a(h.madhya_sign)}</text><text x={cell.x} y={cell.y+16} className="eastern-planets bhava-planet-label" textAnchor="middle">{planets}</text><text x={cell.x} y={cell.y+29} className="eastern-house-number" textAnchor="middle">{formatDMS(h.madhya_degree_in_sign)} · {h.span_degrees.toFixed(2)}°</text></g>;
                })}
                <text x="200" y="191" className="eastern-center-title" textAnchor="middle">{reportUi("Bhava Chalit","ভাবচক্র",reportLanguage)}</text><text x="200" y="211" className="eastern-center-subtitle" textAnchor="middle">{reportUi("Sripati Paddhati","শ্রীপতি পদ্ধতি",reportLanguage)}</text><text x="200" y="229" className="eastern-center-subtitle" textAnchor="middle">{reportUi("House Madhya","ভাবমধ্য",reportLanguage)}</text>
              </svg></div> :
              <div className="kundli-frame north-kundli bhava-kundli"><svg className="kundli-svg north-kundli-svg" viewBox="0 0 400 400" role="img" aria-label={reportUi("North Indian Bhava Chalit chart","উত্তর ভারতীয় ভাবচক্র",reportLanguage)}>
                <rect x="1" y="1" width="398" height="398" fill="#182534" stroke="#c5a66d" strokeWidth="2"/><path d="M0 0L400 400 M400 0L0 400 M0 200L200 0L400 200L200 400Z" fill="none" stroke="#b89b65" strokeWidth="1.5"/>
                {northCells.map(cell=>{const h=result.bhava_chalit.houses.find(item=>item.house===cell.house)!;const planets=h.planets.map(a).join(" · ")||"—";return <g key={cell.house} className={"north-house-cell "+(cell.house===1?"is-ascendant":"")}><text x={cell.x} y={cell.y-15} className="eastern-sign-number" textAnchor="middle">{reportUi("House","ভাব",reportLanguage)} {cell.house}</text><text x={cell.x} y={cell.y} className="bhava-sign-label" textAnchor="middle">{a(h.madhya_sign)}</text><text x={cell.x} y={cell.y+14} className="eastern-planets bhava-planet-label" textAnchor="middle">{planets}</text><text x={cell.x} y={cell.y+27} className="eastern-house-number" textAnchor="middle">{formatDMS(h.madhya_degree_in_sign)}</text></g>;})}
                <text x="200" y="193" className="eastern-center-title" textAnchor="middle">{reportUi("Bhava Chalit","ভাবচক্র",reportLanguage)}</text><text x="200" y="214" className="eastern-center-subtitle" textAnchor="middle">{reportUi("Sripati Paddhati","শ্রীপতি পদ্ধতি",reportLanguage)}</text>
              </svg></div>}
              <h4>{reportUi("Graha house positions","গ্রহের ভাবগত অবস্থান",reportLanguage)}</h4>
              <div className="placements">{result.bhava_chalit.placements.map(p=><div className="placement" key={p.planet}><b>{a(p.planet)}</b><span>{a(p.sign)}</span><small>{reportUi("Bhava","ভাব",reportLanguage)} {p.bhava_house} · {reportUi("Rashi","রাশি",reportLanguage)} {p.whole_sign_house}{p.shifted ? " · "+reportUi("Shifted","ভাব পরিবর্তন",reportLanguage) : ""}</small></div>)}</div>
              <p className="chart-intro">{reportUi("D1 sign placements remain unchanged. Bhava Chalit changes only house assignments using Sripati house boundaries.","D1 রাশিগত অবস্থান অপরিবর্তিত থাকে। শ্রীপতি ভাবসীমা অনুযায়ী শুধু গ্রহের ভাবগত অবস্থান নির্ধারিত হয়।",reportLanguage)}</p>
            </div> : activeChart && <><div className="varga-summary"><span>{divisionLabel(chart,reportLanguage)} · {t("Ascendant")} {a(activeChart.ascendant_sign)}</span><span>{t("Whole-sign houses")}</span></div>
<div className="kundli-style-tabs"><label className="kundli-style-label">{t("Chart style")}<select value={kundliStyle} onChange={e=>setKundliStyle(e.target.value as "east" | "north")}><option value="east">{t("Eastern Indian · Bengali style")}</option><option value="north">{t("North Indian · Diamond style")}</option></select></label></div>
{kundliStyle==="east" ? <div className="kundli-frame eastern-kundli"><svg className="kundli-svg eastern-kundli-svg" viewBox="0 0 400 400" role="img" aria-label={reportUi("Traditional Bengali East Indian Rashi Kundli","প্রচলিত পূর্ব ভারতীয় বাংলা রাশিচক্র",reportLanguage)}>
<rect x="1" y="1" width="398" height="398" fill="#182534" stroke="#c5a66d" strokeWidth="2"/>
<path d="M133.33 0V133.33 M266.67 0V133.33 M133.33 266.67V400 M266.67 266.67V400 M0 133.33H133.33 M0 266.67H133.33 M266.67 133.33H400 M266.67 266.67H400 M133.33 133.33H266.67V266.67H133.33Z" stroke="#b89b65" strokeWidth="1.5" fill="none"/>
<path d="M0 0L133.33 133.33 M400 0L266.67 133.33 M0 400L133.33 266.67 M400 400L266.67 266.67" stroke="#b89b65" strokeWidth="1.5" fill="none"/>
{[{sign:0,x:200,y:50},{sign:1,x:91,y:42},{sign:2,x:42,y:91},{sign:3,x:65,y:200},{sign:4,x:42,y:309},{sign:5,x:91,y:358},{sign:6,x:200,y:350},{sign:7,x:309,y:358},{sign:8,x:358,y:309},{sign:9,x:335,y:200},{sign:10,x:358,y:91},{sign:11,x:309,y:42}].map(cell=>{
const members=activeChart.placements.filter(p=>p.sign_index===cell.sign); const asc=activeChart.ascendant_sign_index===cell.sign; const house=((cell.sign-activeChart.ascendant_sign_index+12)%12)+1;
const labels=members.map(p=>{const code=({Sun:"Su",Moon:"Mo",Mars:"Ma",Mercury:"Me",Jupiter:"Ju",Venus:"Ve",Saturn:"Sa",Rahu:"Ra",Ketu:"Ke"} as Record<string,string>)[p.planet]||p.planet; const bengali=ASTRO_BN[p.planet]||p.planet; const label=reportLanguage==="en"?code:reportLanguage==="both"?code+"/"+bengali:bengali; return label+(p.planet!=="Rahu"&&p.planet!=="Ketu"&&p.retrograde?"℞":"");});
return <g key={cell.sign} className={"eastern-sign-cell "+(asc?"is-ascendant":"")}><text x={cell.x} y={cell.y-12} className="eastern-sign-number" textAnchor="middle">{cell.sign+1}</text>{asc&&<text x={cell.x} y={cell.y+2} className="eastern-lagna" textAnchor="middle">লগ্ন</text>}<text x={cell.x} y={cell.y+(asc?16:5)} className="eastern-planets" textAnchor="middle">{labels.join(" ")}</text><text x={cell.x} y={cell.y+26} className="eastern-house-number" textAnchor="middle">ভাব {house}</text></g>;
})}
<text x="200" y="191" className="eastern-center-title" textAnchor="middle">{divisionLabel(chart,reportLanguage)} · রাশিচক্র</text><text x="200" y="211" className="eastern-center-subtitle" textAnchor="middle">{t("Eastern Indian · Bengali Style")}</text><text x="200" y="229" className="eastern-center-subtitle" textAnchor="middle">লগ্ন · {a(activeChart.ascendant_sign)}</text></svg></div> :
<div className="kundli-frame north-kundli"><svg className="kundli-svg north-kundli-svg" viewBox="0 0 400 400" role="img" aria-label={reportUi("Traditional North Indian diamond Kundali","প্রচলিত উত্তর ভারতীয় হীরকাকৃতি কুণ্ডলী",reportLanguage)}><rect x="1" y="1" width="398" height="398" fill="#182534" stroke="#c5a66d" strokeWidth="2"/><path d="M0 0L400 400 M400 0L0 400 M0 200L200 0L400 200L200 400Z" fill="none" stroke="#b89b65" strokeWidth="1.5"/>
{northCells.map(cell=>{const sign=(activeChart.ascendant_sign_index+cell.house-1)%12; const members=activeChart.placements.filter(p=>p.sign_index===sign); const asc=cell.house===1;
const labels=members.map(p=>{const code=({Sun:"Su",Moon:"Mo",Mars:"Ma",Mercury:"Me",Jupiter:"Ju",Venus:"Ve",Saturn:"Sa",Rahu:"Ra",Ketu:"Ke"} as Record<string,string>)[p.planet]||p.planet; const bengali=ASTRO_BN[p.planet]||p.planet; const label=reportLanguage==="en"?code:reportLanguage==="both"?code+"/"+bengali:bengali; return label+(p.planet!=="Rahu"&&p.planet!=="Ketu"&&p.retrograde?"℞":"");});
return <g key={cell.house} className={"north-house-cell "+(asc?"is-ascendant":"")}><text x={cell.x} y={cell.y-12} className="eastern-sign-number" textAnchor="middle">{sign+1}</text>{asc&&<text x={cell.x} y={cell.y+1} className="eastern-lagna" textAnchor="middle">লগ্ন</text>}<text x={cell.x} y={cell.y+(asc?15:5)} className="eastern-planets" textAnchor="middle">{labels.join(" ")}</text><text x={cell.x} y={cell.y+27} className="eastern-house-number" textAnchor="middle">{reportLanguage==="en"?"House "+cell.house:reportLanguage==="both"?"ভাব "+cell.house+" · H"+cell.house:"ভাব "+cell.house}</text></g>;
})}
<text x="200" y="193" className="eastern-center-title" textAnchor="middle">{divisionLabel(chart,reportLanguage)} · {reportLanguage==="en"?"North Indian":reportLanguage==="both"?"উত্তর ভারতীয় · North Indian":"উত্তর ভারতীয়"}</text><text x="200" y="214" className="eastern-center-subtitle" textAnchor="middle">লগ্ন · {a(activeChart.ascendant_sign)}</text></svg></div>}<div className="placements">{activeChart.placements.map(p=><div className="placement" key={p.planet}><b>{a(p.planet)}</b><span>{a(p.sign)}</span><small>{t("House")} {p.house}</small></div>)}</div></>}
          </div>

          <div className="chart-card">
            <div className="section-kicker">{t("GRAHA POSITIONS")}</div><h3>{t("Planetary details")}</h3>
            <div className="planet-table"><div className="planet-row planet-header"><b>{t("Planet")}</b><b>{t("Sign")}</b><b>{t("Degree")}</b><b>{t("Nakshatra")}</b><b>{t("Motion")}</b></div>
              {result.planets.map(p=><div className="planet-row" key={p.name}><b>{a(p.name)}</b><span>{a(p.sign)}</span><span className="planet-degree"><strong>{formatDMS(p.degree_in_sign)}</strong><small>{reportUi("Absolute", "সম্পূর্ণ দ্রাঘিমা", reportLanguage)}: {formatZodiacDMS(p.longitude)}</small></span><span className="planet-nakshatra"><strong>{a(p.nakshatra.name)} · {t('Pada')} {p.nakshatra.pada}</strong><small>{formatDMS(p.nakshatra.longitude_within_nakshatra_degrees)} {reportUi("within nakshatra","নক্ষত্রের মধ্যে",reportLanguage)}</small></span><small>{p.retrograde?t("Retrograde"):t("Direct")}</small></div>)}
            </div>
          </div>

          <details className="chart-card dasha-workspace-accordion">
            <summary className="dasha-workspace-summary">
              <span className="dasha-workspace-summary-icon">◷</span>
              <span className="dasha-workspace-summary-copy">
                <span className="section-kicker">{t("VIMSHOTTARI TIMELINE")}</span>
                <b>{t("Mahadasha & Antardasha")}</b>
                <small>{reportUi("Explore all nine Mahadashas, their Antardashas and sub-periods","নয়টি মহাদশা, তাদের অন্তর্দশা ও উপ-সময়কাল দেখুন",reportLanguage)}</small>
              </span>
              <span className="dasha-workspace-summary-current">
                <small>{reportUi("CURRENTLY RUNNING","বর্তমান দশা",reportLanguage)}</small>
                <b>{a(result.vimshottari.current.mahadasha || "—")} → {a(result.vimshottari.current.antardasha || "—")}</b>
              </span>
              <span className="dasha-workspace-summary-chevron" aria-hidden="true">＋</span>
            </summary>
            <div className="dasha-workspace-content">

            <p className="dasha-intro">{t("Birth balance")}: {result.vimshottari.balance_at_birth_years.toFixed(2)} {t("years")} · {t("Starting lord")}: {a(result.vimshottari.starting_lord)} · {reportUi("Nakshatra elapsed","নক্ষত্রে অতিক্রান্ত",reportLanguage)}: {result.vimshottari.elapsed_fraction_percent.toFixed(3)}%</p>
            <div className="current-dasha"><span className="section-kicker">{reportUi("CURRENTLY RUNNING","বর্তমান দশা",reportLanguage)}</span><strong>{a(result.vimshottari.current.mahadasha || "—")} → {a(result.vimshottari.current.antardasha || "—")} → {a(result.vimshottari.current.pratyantardasha || "—")}</strong><small>{reportUi("As of","হিসাবে",reportLanguage)} {dateLabel(result.vimshottari.current.as_of_utc,reportLanguage)} · {reportUi("Mahadasha ends","মহাদশা শেষ",reportLanguage)}: {dateLabel(result.vimshottari.current.mahadasha_end_utc || undefined,reportLanguage)}</small></div>
            <div className="dasha-timeline">{result.vimshottari.mahadashas.map((d,i)=><button type="button" key={d.lord} className={`dasha-segment ${selectedDasha===i?"selected":""} ${result.vimshottari.current.mahadasha===d.lord?"running":""}`} style={{flexGrow:d.duration_years,flexBasis:0}} onClick={()=>{setSelectedDasha(i);setSelectedAntardasha(0);}}><b>{a(d.lord)}</b><small>{d.duration_years.toFixed(2)} {t("years")}</small></button>)}</div>
            <div className="dasha-list">{result.vimshottari.mahadashas.map((d,i)=><button type="button" className={selectedDasha===i?"dasha selected":"dasha"} key={d.lord} onClick={()=>setSelectedDasha(i)}><span>{String(i+1).padStart(2,"0")}</span><b>{a(d.lord)}</b><small>{d.duration_years.toFixed(2)} {t("years")}</small><small>{dateLabel(d.start_date_utc,reportLanguage)} – {dateLabel(d.end_date_utc,reportLanguage)}</small></button>)}</div>
            {activeDasha && <div className="antardasha-panel"><div className="antardasha-title"><div><span className="section-kicker">{t("SUB-PERIODS")}</span><h4>{a(activeDasha.lord)} {t("Mahadasha")}</h4></div><span>{activeDasha.antardashas.length} {t("Antardashas")}</span></div>
              <div className="antardasha-list">{activeDasha.antardashas.map((sub,i)=><button type="button" className={`antardasha-row selectable ${selectedAntardasha===i?"active":""}`} key={`${activeDasha.lord}-${sub.lord}`} onClick={()=>setSelectedAntardasha(i)}><span>{String(i+1).padStart(2,"0")}</span><b>{a(activeDasha.lord)} – {a(sub.lord)}</b><small>{sub.duration_years.toFixed(3)} {t("years")}</small><small>{dateLabel(sub.start_date_utc,reportLanguage)} – {dateLabel(sub.end_date_utc,reportLanguage)}</small></button>)}</div>
              {activeAntardasha && <div className="pratyantar-panel"><div className="section-kicker">{reportUi("PRATYANTARDASHA","প্রত্যন্তর দশা",reportLanguage)} · {a(activeAntardasha.lord)}</div>{activeAntardasha.pratyantardashas.map((p,i)=><div className="pratyantar-row" key={i}><b>{a(activeDasha.lord)} – {a(activeAntardasha.lord)} – {a(p.lord)}</b><small>{dateLabel(p.start_date_utc,reportLanguage)} – {dateLabel(p.end_date_utc,reportLanguage)}</small></div>)}</div>}
            </div>}
            <div className="dasha-sandhi"><span className="section-kicker">{reportUi("DASHA SANDHI · MAHADASHA TRANSITIONS","দশা-সন্ধি · মহাদশা পরিবর্তন",reportLanguage)}</span>{result.vimshottari.dasha_sandhi.map((s,i)=><div key={i}><b>{a(s.from_lord)} → {a(s.to_lord)}</b><small>{dateLabel(s.transition_date_utc,reportLanguage)}</small></div>)}</div>
            <p className="disclaimer">{reportUi("Periods use the configured Dasha-year length. Current periods are evaluated at report-generation time; astrological interpretations are not scientific predictions.","নির্বাচিত দশাবর্ষ অনুসারে সময়কাল গণনা করা হয়েছে। বর্তমান দশা প্রতিবেদন তৈরির সময় অনুযায়ী নির্ণীত; জ্যোতিষীয় ব্যাখ্যা বৈজ্ঞানিক ভবিষ্যদ্বাণী নয়।",reportLanguage)}</p>
            <section className="dasha-explorer">
              <button type="button" className="dasha-explorer-toggle" aria-expanded={showDashaExplorer} onClick={()=>setShowDashaExplorer(v=>!v)}>
                <span><b>{reportUi("DETAILED DASHA EXPLORER","বিস্তারিত দশা অনুসন্ধান",reportLanguage)}</b><small>{reportUi("All Mahadasha, Antardasha and Pratyantardasha periods","সমস্ত মহাদশা, অন্তর্দশা ও প্রত্যন্তর দশা",reportLanguage)}</small></span>
                <span>{showDashaExplorer?"−":"+"}</span>
              </button>
              {showDashaExplorer && <>
                <div className="dasha-explorer-tools">
                  <input aria-label={reportUi("Search Dasha lord","দশাপতি খুঁজুন",reportLanguage)} value={dashaSearch} onChange={e=>setDashaSearch(e.target.value)} placeholder={reportUi("Search any Dasha lord…","যেকোনো দশাপতি খুঁজুন…",reportLanguage)}/>
                  <div className="dasha-filter-tabs">
                    {(["all","past","current","upcoming"] as const).map(filter=><button type="button" key={filter} className={dashaFilter===filter?"active":""} onClick={()=>setDashaFilter(filter)}>{filter==="all"?reportUi("All","সব",reportLanguage):filter==="past"?reportUi("Past","অতীত",reportLanguage):filter==="current"?reportUi("Current","বর্তমান",reportLanguage):reportUi("Upcoming","আসন্ন",reportLanguage)}</button>)}
                  </div>
                </div>
                <p className="dasha-explorer-note">{reportUi("Exact period boundaries are shown in UTC. Dates are calculated using","প্রতিটি সময়সীমার সঠিক শুরু ও শেষ UTC-তে দেখানো হয়েছে। গণনায় ব্যবহৃত হয়েছে",reportLanguage)} {result.settings.dasha_year_days} {t("days per Dasha year.")}</p>
                <div className="dasha-explorer-list">
                  {filteredMahadashas.map(({period,index})=>{
                    const start=new Date(period.start_date_utc).getTime(),end=new Date(period.end_date_utc).getTime();
                    const status=start<=dashaNow&&dashaNow<end?"current":end<=dashaNow?"past":"upcoming";
                    return <article className={"dasha-explorer-item "+status} key={period.lord}>
                      <button type="button" className="dasha-explorer-heading" onClick={()=>{setSelectedDasha(index);setSelectedAntardasha(0);}}>
                        <span className="dasha-explorer-number">{String(index+1).padStart(2,"0")}</span>
                        <span className="dasha-explorer-name"><b>{a(period.lord)} {t("Mahadasha")}</b><small>{period.duration_years.toFixed(2)} {t("years")} · {reportUi(status==="current"?"CURRENT":status==="past"?"COMPLETED":"UPCOMING",status==="current"?"বর্তমান":status==="past"?"সমাপ্ত":"আসন্ন",reportLanguage)}</small></span>
                        <span className="dasha-explorer-range"><b>{exactUtc(period.start_date_utc)}</b><b>{exactUtc(period.end_date_utc)}</b></span>
                      </button>
                      <div className="dasha-explorer-nested">
                        {period.antardashas.map((antar,subIndex)=>{
                          const antarStart=new Date(antar.start_date_utc).getTime(),antarEnd=new Date(antar.end_date_utc).getTime();
                          const antarStatus=antarStart<=dashaNow&&dashaNow<antarEnd?"current":antarEnd<=dashaNow?"past":"upcoming";
                          return <details key={period.lord+"-"+antar.lord} open={period.lord===activeDasha?.lord&&selectedAntardasha===subIndex}>
                            <summary><span>{a(period.lord)} – {a(antar.lord)}</span><small>{antar.duration_years.toFixed(4)} {t("years")} · {exactUtc(antar.start_date_utc)} → {exactUtc(antar.end_date_utc)}</small>{antarStatus==="current"&&<em>{reportUi("NOW","এখন",reportLanguage)}</em>}</summary>
                            <div className="dasha-explorer-praty">
                              {antar.pratyantardashas.map(praty=>{
                                const pStart=new Date(praty.start_date_utc).getTime(),pEnd=new Date(praty.end_date_utc).getTime();
                                const pStatus=pStart<=dashaNow&&dashaNow<pEnd?"current":pEnd<=dashaNow?"past":"upcoming";
                                return <div key={praty.lord}><b>{a(period.lord)} – {a(antar.lord)} – {a(praty.lord)}</b><small>{exactUtc(praty.start_date_utc)} → {exactUtc(praty.end_date_utc)}</small>{pStatus==="current"&&<em>{reportUi("CURRENT","বর্তমান",reportLanguage)}</em>}</div>;
                              })}
                            </div>
                          </details>;
                        })}
                      </div>
                    </article>;
                  })}
                  {!filteredMahadashas.length&&<p className="dasha-explorer-empty">{reportUi("No Dasha periods match this filter.","এই ছাঁকনিতে কোনো দশার সময়কাল মেলেনি।",reportLanguage)}</p>}
                </div>
              </>}
            </section>
            </div>
          </details>


          <details className="chart-card love-life-card love-life-accordion">
            <summary className="love-life-main-summary">
              <span className="section-kicker">{reportUi("RULE-BASED · NO AI","নিয়মভিত্তিক গণনা · AI-বিহীন",reportLanguage)}</span>
              <span className="love-life-main-title">{reportUi("Love life & romantic relationships","প্রেমজীবন ও রোমান্টিক সম্পর্ক",reportLanguage)}</span>
              <span className="love-life-main-intro">{reportUi("A dedicated reading of romance, emotional needs, relationship dynamics and possible timing—separate from marriage prediction.","প্রেম, মানসিক চাহিদা, সম্পর্কের গতিপ্রকৃতি ও সম্ভাব্য সময়পর্বের স্বতন্ত্র বিচার—বিবাহ বিশ্লেষণ থেকে পৃথক।",reportLanguage)}</span>
              <span className="love-life-summary-strip">
                <span><small>{reportUi("Rule indicator","নিয়মভিত্তিক সূচক",reportLanguage)}</small><b>{result.love_life_analysis.indicator_score}</b></span>
                <span><small>{reportUi("Overall assessment","সামগ্রিক মূল্যায়ন",reportLanguage)}</small><b>{result.love_life_analysis.assessment==="supportive"?reportUi("Supportive","অনুকূল",reportLanguage):result.love_life_analysis.assessment==="challenging"?reportUi("Needs care","সতর্ক বিচার",reportLanguage):reportUi("Mixed","মিশ্র",reportLanguage)}</b></span>
              </span>
            </summary>
            <div className="love-life-accordion-body">
              <p>{result.love_life_analysis.summary}</p>
              {[
                result.love_life_analysis.romantic_nature,
                result.love_life_analysis.romantic_prospects,
                result.love_life_analysis.relationship_dynamics,
                result.love_life_analysis.love_marriage
              ].map((section,index)=><details className="love-life-subcard" key={index}>
                <summary><span className="love-life-subcard-icon">{["♡","✦","◇","∞"][index]}</span><span><b>{section.title}</b><small>{reportUi("Deterministic chart factors and evidence","জন্মছকের গণনাভিত্তিক নির্দেশক ও প্রমাণ",reportLanguage)}</small></span></summary>
                <div className="love-life-subcard-content">
                  {section.basis.map((item,i)=><article className="report-entry" key={i}><h5>{item.factor} · {a(item.planet)}</h5><p>{item.detail}</p></article>)}
                  {!section.basis.length&&<p>{reportUi("No additional placement evidence is available for this subsection.","এই উপবিভাগের জন্য অতিরিক্ত গ্রহস্থিতির তথ্য উপলব্ধ নয়।",reportLanguage)}</p>}
                </div>
              </details>)}
              <details className="love-life-subcard">
                <summary><span className="love-life-subcard-icon">◷</span><span><b>{reportUi("Potential relationship timing","সম্পর্কের সম্ভাব্য সময়পর্ব",reportLanguage)}</b><small>{reportUi("Relevant Vimshottari periods within the next ten years","আগামী দশ বছরের প্রাসঙ্গিক বিংশোত্তরী দশা",reportLanguage)}</small></span></summary>
                <div className="love-life-subcard-content">
                  {result.love_life_analysis.timing_windows.length?result.love_life_analysis.timing_windows.map((w,i)=><div className="love-life-timing-row" key={i}><b>{a(w.mahadasha)} – {a(w.antardasha)}</b><span>{dateLabel(w.start_date_utc,reportLanguage)} – {dateLabel(w.end_date_utc,reportLanguage)}</span><small>{reportUi("Relationship significators","সম্পর্কের কারক গ্রহ",reportLanguage)}: {w.relationship_significators.map(a).join(", ")}</small></div>):<p>{reportUi("No relevant future Dasha windows were identified in the calculated period.","গণনাকৃত সময়সীমায় প্রাসঙ্গিক ভবিষ্যৎ দশা-অন্তর্দশা পাওয়া যায়নি।",reportLanguage)}</p>}
                </div>
              </details>
              <div className="love-life-evidence"><b>{reportUi("Navamsa cross-check","নবাংশের সহায়ক বিচার",reportLanguage)}</b>{result.love_life_analysis.navamsa_cross_check.map((p,i)=><span key={i}>{a(p.planet)}: {p.sign? a(p.sign):"—"}{p.house? " · "+reportUi("House","ভাব",reportLanguage)+" "+p.house:""}</span>)}</div>
              <p className="disclaimer">{result.love_life_analysis.limitations}</p>
            </div>
          </details>

          <details className="chart-card marriage-card marriage-accordion">
            <summary className="marriage-main-summary">
              <span className="section-kicker">{reportUi("RULE-BASED · NO AI","নিয়মভিত্তিক গণনা · AI-বিহীন",reportLanguage)}</span>
              <span className="marriage-main-title">{reportUi("Marriage & marital life analysis","বিবাহ ও দাম্পত্য বিশ্লেষণ",reportLanguage)}</span>
              <span className="marriage-main-intro">{reportUi("A structured reading of marriage indicators from D1, D9 and Vimshottari Dasha. Open each card to explore the details.","D1, D9 ও বিংশোত্তরী দশার ভিত্তিতে বিবাহ ও দাম্পত্যের নির্দেশকগুলির সুসংগঠিত বিশ্লেষণ। বিস্তারিত জানতে প্রতিটি কার্ড খুলুন।",reportLanguage)}</span>
              <span className="marriage-summary-strip">
                <span><small>{reportUi("Rule indicator","নিয়মভিত্তিক সূচক",reportLanguage)}</small><b>{result.marriage_analysis.score}/100</b></span>
                <span><small>{reportUi("Overall assessment","সামগ্রিক মূল্যায়ন",reportLanguage)}</small><b>{result.marriage_analysis.assessment==="supportive"?reportUi("Supportive","অনুকূল",reportLanguage):result.marriage_analysis.assessment==="challenging"?reportUi("Needs care","সতর্ক বিচার",reportLanguage):reportUi("Mixed","মিশ্র",reportLanguage)}</b></span>
              </span>
            </summary>
            <div className="marriage-accordion-body">
              <details className="marriage-subcard">
                <summary><span className="marriage-subcard-icon">✦</span><span><b>{reportUi("Marriage prospects & overall assessment","বিবাহের সম্ভাবনা ও সামগ্রিক মূল্যায়ন",reportLanguage)}</b><small>{reportUi("Score, assessment and its interpretation","সূচক, মূল্যায়ন ও তার ব্যাখ্যা",reportLanguage)}</small></span></summary>
                <div className="marriage-subcard-content">
                  <div className="summary-grid marriage-summary">
                    <div className="metric"><span>{reportUi("Rule indicator score","নিয়মভিত্তিক সূচক",reportLanguage)}</span><strong>{result.marriage_analysis.score}/100</strong><small>{reportUi("Not a probability or guarantee","সম্ভাবনার শতাংশ বা নিশ্চয়তা নয়",reportLanguage)}</small></div>
                    <div className="metric"><span>{reportUi("Overall assessment","সামগ্রিক মূল্যায়ন",reportLanguage)}</span><strong>{result.marriage_analysis.assessment==="supportive"?reportUi("Supportive","অনুকূল",reportLanguage):result.marriage_analysis.assessment==="challenging"?reportUi("Needs careful assessment","সতর্ক বিচার প্রয়োজন",reportLanguage):reportUi("Mixed indicators","মিশ্র নির্দেশক",reportLanguage)}</strong><small>{reportUi("Traditional astrological factors","প্রচলিত জ্যোতিষীয় নির্দেশক",reportLanguage)}</small></div>
                  </div>
                  <p className="disclaimer">{reportUi("This score is a rule-based summary of selected traditional indicators, not a statistical prediction, compatibility percentage or guarantee of marriage.","এই সূচকটি নির্বাচিত প্রথাগত জ্যোতিষীয় নির্দেশকের নিয়মভিত্তিক সারাংশ; এটি পরিসংখ্যানভিত্তিক ভবিষ্যদ্বাণী, সামঞ্জস্যের শতাংশ বা বিবাহের নিশ্চয়তা নয়।",reportLanguage)}</p>
                </div>
              </details>
              <details className="marriage-subcard">
                <summary><span className="marriage-subcard-icon">☼</span><span><b>{reportUi("D1 & D9 chart foundations","D1 ও D9 ছকের বিচারভিত্তি",reportLanguage)}</b><small>{reportUi("Seventh house, its lord, Venus and Navamsa","সপ্তম ভাব, সপ্তমপতি, শুক্র ও নবাংশ",reportLanguage)}</small></span></summary>
                <div className="marriage-subcard-content">
                  <div className="meta-grid marriage-meta">
                    <div><span>{reportUi("D1 seventh house","D1-এর সপ্তম ভাব",reportLanguage)}</span><b>{a(result.marriage_analysis.seventh_house.lord)} · {a(result.marriage_analysis.seventh_lord.sign)}</b></div>
                    <div><span>{reportUi("D1 seventh lord placement","D1-এ সপ্তমপতির অবস্থান",reportLanguage)}</span><b>{a(result.marriage_analysis.seventh_lord.planet)} · {reportUi("House","ভাব",reportLanguage)} {result.marriage_analysis.seventh_lord.house}</b></div>
                    <div><span>{reportUi("Venus placement","শুক্রের অবস্থান",reportLanguage)}</span><b>{a(result.marriage_analysis.venus.sign)} · {reportUi("House","ভাব",reportLanguage)} {result.marriage_analysis.venus.house}</b></div>
                    <div><span>{reportUi("D9 seventh house","নবাংশের সপ্তম ভাব",reportLanguage)}</span><b>{a(result.marriage_analysis.navamsa.seventh_sign)} · {a(result.marriage_analysis.navamsa.seventh_lord)}</b></div>
                    <div><span>{reportUi("D9 seventh lord house","নবাংশে সপ্তমপতির ভাব",reportLanguage)}</span><b>{reportUi("House","ভাব",reportLanguage)} {result.marriage_analysis.navamsa.seventh_lord_house}</b></div>
                    <div><span>{reportUi("D9 seventh house occupants","নবাংশের সপ্তম ভাবের গ্রহ",reportLanguage)}</span><b>{result.marriage_analysis.navamsa.seventh_house_occupants.length?result.marriage_analysis.navamsa.seventh_house_occupants.map(a).join(", "):reportUi("No occupants","কোনও গ্রহ নেই",reportLanguage)}</b></div>
                  </div>
                </div>
              </details>
              <details className="marriage-subcard">
                <summary><span className="marriage-subcard-icon">♡</span><span><b>{reportUi("Supportive & challenging relationship indicators","দাম্পত্যের অনুকূল ও সতর্কতামূলক নির্দেশক",reportLanguage)}</b><small>{reportUi("Evidence from the deterministic Parashari ruleset","নির্দিষ্ট পারাশরীয় নিয়মে প্রাপ্ত বিচার",reportLanguage)}</small></span></summary>
                <div className="marriage-subcard-content">
                  <div className="marriage-evidence">{result.marriage_analysis.evidence.map((item,index)=><article className="report-entry" key={index}><h5>{reportUi(item.effect==="supportive"?"Supportive factor":item.effect==="challenging"?"Challenging factor":"Additional factor",item.effect==="supportive"?"অনুকূল নির্দেশক":item.effect==="challenging"?"প্রতিকূল নির্দেশক":"অন্যান্য নির্দেশক",reportLanguage)} · {a(item.detail.replace(/^House /,"ভাব "))}</h5><p>{reportUi(item.factor,MARRIAGE_BN[item.factor]||item.factor,reportLanguage)}</p></article>)}</div>
                  {!result.marriage_analysis.evidence.length&&<p>{reportUi("No additional evidence items were triggered by the current ruleset.","বর্তমান নিয়মে অতিরিক্ত কোনও নির্দেশক পাওয়া যায়নি।",reportLanguage)}</p>}
                </div>
              </details>
              <details className="marriage-subcard">
                <summary><span className="marriage-subcard-icon">◷</span><span><b>{reportUi("Potential marriage periods","বিবাহের সম্ভাব্য সময়পর্ব",reportLanguage)}</b><small>{reportUi("Vimshottari Mahadasha and Antardasha windows","বিংশোত্তরী মহাদশা ও অন্তর্দশার সময়",reportLanguage)}</small></span></summary>
                <div className="marriage-subcard-content">
                  {result.marriage_analysis.timing_windows.length ? <div className="antardasha-list">{result.marriage_analysis.timing_windows.map((item,index)=><div className="antardasha-row" key={index}><b>{a(item.mahadasha)} – {a(item.antardasha)}</b><small>{dateLabel(item.start_date_utc,reportLanguage)} – {dateLabel(item.end_date_utc,reportLanguage)}</small><small>{reportUi("Linked planets:","সংশ্লিষ্ট গ্রহ:",reportLanguage)} {item.significators.map(a).join(", ")}</small></div>)}</div> : <p>{reportUi("No matching marriage-significator Dasha periods were found in the calculated 120-year cycle.","গণনাকৃত ১২০ বছরের দশাচক্রে বিবাহ-কারক গ্রহের সঙ্গে মেলা কোনও সময়পর্ব পাওয়া যায়নি।",reportLanguage)}</p>}
                </div>
              </details>
              <details className="marriage-subcard">
                <summary><span className="marriage-subcard-icon">ⓘ</span><span><b>{reportUi("Method, cautions & limitations","পদ্ধতি, সতর্কতা ও সীমাবদ্ধতা",reportLanguage)}</b><small>{reportUi("What this analysis can and cannot establish","এই বিশ্লেষণ থেকে কী বোঝা যায়, কী যায় না",reportLanguage)}</small></span></summary>
                <div className="marriage-subcard-content">
                  <p>{reportUi("Calculated directly from D1, D9 and Vimshottari Dasha using fixed Parashari rules. This is not an AI-generated interpretation.","নির্দিষ্ট পারাশরীয় নিয়মে D1, D9 ও বিংশোত্তরী দশা থেকে সরাসরি গণনা করা হয়েছে। এটি AI-তৈরি ব্যাখ্যা নয়।",reportLanguage)}</p>
                  <p className="disclaimer">{reportUi("Timing windows are traditional Dasha-based candidate periods only. Transit confirmation is not included in this version, and no period guarantees marriage. A full partner compatibility assessment requires both individuals' verified birth details and a separate matching calculation.","সময়পর্বগুলি কেবল প্রচলিত দশাভিত্তিক সম্ভাব্য সময়। এই সংস্করণে গোচর-সমর্থন যুক্ত হয়নি এবং কোনও সময়পর্বই বিবাহের নিশ্চয়তা দেয় না। পূর্ণাঙ্গ পাত্র-পাত্রীর সামঞ্জস্য বিচার করতে উভয়ের যাচাইকৃত জন্মতথ্য এবং পৃথক মিলন-গণনা প্রয়োজন।",reportLanguage)}</p>
                </div>
              </details>
            </div>
          </details>


          <details className="chart-card remedies-card remedies-accordion">
            <summary className="remedies-summary">
              <span className="remedies-summary-icon">✦</span>
              <span className="remedies-summary-copy">
                <span className="section-kicker">{reportUi("PERSONALISED GUIDANCE · RULE-BASED","ব্যক্তিগত নির্দেশনা · নিয়মভিত্তিক",reportLanguage)}</span>
                <b>{reportUi("Personalised remedies, gemstones & plant roots","ব্যক্তিগত প্রতিকার, রত্ন ও বৃক্ষমূল ধারণ",reportLanguage)}</b>
                <small>{reportUi("Prioritised traditional suggestions based on the calculated chart","গণনাকৃত জন্মছকের ভিত্তিতে অগ্রাধিকার অনুযায়ী প্রথাগত পরামর্শ",reportLanguage)}</small>
              </span>
              <span className="remedies-summary-count">{result.remedies.remedies.length} <small>{reportUi("items","টি নির্দেশনা",reportLanguage)}</small></span>
              <span className="remedies-summary-chevron" aria-hidden="true">＋</span>
            </summary>
            <div className="remedies-content">
              {result.remedies.remedies.length ? result.remedies.remedies.map((item,index)=><article className="report-entry remedy-entry" key={item.priority+"-"+index}>
                <div className="remedy-priority">{reportUi("Priority","অগ্রাধিকার",reportLanguage)} {item.priority} · {remedyText(item.confidence,reportLanguage)}</div>
                <h5>{remedyText(item.issue,reportLanguage)}</h5><p>{remedyText(item.chart_basis,reportLanguage)}</p>
                <p><b>{reportUi("Recommended focus:","প্রস্তাবিত করণীয়:",reportLanguage)}</b> {remedyText(item.recommended_focus,reportLanguage)}</p>
                {item.gemstone && <p><b>{reportUi("Gemstone:","রত্নের প্রচলিত সংযোগ:",reportLanguage)}</b> {remedyText(item.gemstone,reportLanguage)}</p>}
                {item.plant_root && <p><b>{reportUi("Plant root:","বৃক্ষমূলের প্রচলিত সংযোগ:",reportLanguage)}</b> {remedyText(item.plant_root,reportLanguage)}</p>}
                {item.mantra && <p><b>{reportUi("Mantra:","মন্ত্র:",reportLanguage)}</b> {remedyText(item.mantra,reportLanguage)}</p>}
                {item.caution && <p className="remedy-caution"><b>{reportUi("Caution:","সতর্কতা:",reportLanguage)}</b> {remedyText(item.caution,reportLanguage)}</p>}
              </article>) : <p>{reportUi("No specific remedy was triggered by the current conservative ruleset.","বর্তমান সংযত নিয়মে নির্দিষ্ট কোনো প্রতিকার-সংকেত পাওয়া যায়নি।",reportLanguage)}</p>}
              {result.remedies.overall_note && <p className="disclaimer remedies-overall-note">{remedyText(result.remedies.overall_note,reportLanguage)}</p>}
            </div>
          </details>

          {result.predictions && <div className="chart-card prediction-outlook-card">
            <div className="section-kicker">{reportUi("CALCULATED PREDICTIONS","গণনাভিত্তিক পূর্বাভাস",reportLanguage)}</div>
            <h3>{reportUi("Detailed topic-wise predictions","বিষয়ভিত্তিক বিস্তারিত ভবিষ্যৎ বিশ্লেষণ",reportLanguage)}</h3>
            <p className="prediction-section-intro">{reportUi("Calculated from your birth chart and planetary periods.","জন্মছক ও গ্রহদশার গণনার ভিত্তিতে তৈরি।",reportLanguage)}</p>
            <div className="prediction-topic-grid">
              {result.predictions.life_areas.map((item,index)=>{
                const assessment=item.assessment==="supportive"?"supportive":item.assessment==="requires_attention"?"attention":"mixed";
                const assessmentLabel=assessment==="supportive"?reportUi("Supportive indications","অনুকূল নির্দেশক",reportLanguage):assessment==="attention"?reportUi("Needs attention","সতর্কতা প্রয়োজন",reportLanguage):reportUi("Mixed indications","মিশ্র নির্দেশক",reportLanguage);
                return <details className="prediction-topic-card" key={item.key||index}>
                  <summary><span className="prediction-topic-number">{String(index+1).padStart(2,"0")}</span><span className="prediction-topic-heading"><b>{item.area}</b><small className={"prediction-assessment "+assessment}>{assessmentLabel}</small></span><span className="prediction-topic-toggle">＋</span></summary>
                  <div className="prediction-topic-body"><p>{item.interpretation}</p><div className="prediction-evidence"><b>{reportUi("Astrological basis","জ্যোতিষীয় বিচারভিত্তি",reportLanguage)}</b><p>{item.chart_basis}</p></div>
                    {topicAI[item.key] ? <div className="prediction-evidence ai-explanation"><b>{reportUi("AI explanation","AI-এর সহজ ব্যাখ্যা",reportLanguage)}</b><p>{topicAI[item.key]}</p></div> : <button className="lookup-button topic-ai-button" type="button" onClick={()=>explainOneTopic(item.key)} disabled={!aiEnabled||topicAIBusy!==null}>{topicAIBusy===item.key ? <><LoaderCircle className="spin" size={14}/> {reportUi("Preparing explanation…","ব্যাখ্যা তৈরি হচ্ছে…",reportLanguage)}</> : <><Sparkles size={14}/> {reportUi("Explain this topic","এই বিষয়ের ব্যাখ্যা দেখুন",reportLanguage)}</>}</button>}
                    {topicAIErrors[item.key] && <div className="error">{topicAIErrors[item.key]}</div>}
                    {item.dasha_windows?.length ? <div className="prediction-dasha-windows"><b>{reportUi("Relevant Dasha windows","সংশ্লিষ্ট দশা-অন্তর্দশার সময়",reportLanguage)}</b>{item.dasha_windows.map((window,wIndex)=><div className="prediction-dasha-row" key={wIndex}><strong>{a(window.mahadasha)} – {a(window.antardasha)}</strong><span>{dateLabel(window.start_date_utc,reportLanguage)} – {dateLabel(window.end_date_utc,reportLanguage)}</span></div>)}</div> : <small className="prediction-no-window">{reportUi("No matching Dasha window was found in the available forecast range.","উপলব্ধ পূর্বাভাসের সময়সীমায় সংশ্লিষ্ট দশা-অন্তর্দশার সময় পাওয়া যায়নি।",reportLanguage)}</small>}
                  </div>
                </details>;
              })}
            </div>
            <h3>{reportUi("Your future timeline","আগামী দিনের সময়রেখা",reportLanguage)}</h3>
            <div className="prediction-horizon-track">{result.predictions.timing_outlook.map((item,index)=><article className="prediction-horizon-card" key={item.period}><div className="prediction-horizon-marker"><span>{[1,3,5,10][index]||index+1}</span><small>{reportUi("YEAR","বছর",reportLanguage)}</small></div><div className="prediction-horizon-content"><h5>{item.period}</h5><p>{item.interpretation}</p><small>{reportUi("Calculation basis","গণনার ভিত্তি",reportLanguage)} · {item.dates_basis}</small>
                {horizonAI[item.period] ? <div className="prediction-evidence ai-explanation"><b>{reportUi("AI explanation","AI-এর সহজ ব্যাখ্যা",reportLanguage)}</b><p>{horizonAI[item.period]}</p></div> : <button className="lookup-button topic-ai-button" type="button" onClick={()=>explainOneHorizon(item.period)} disabled={!aiEnabled||horizonAIBusy!==null||topicAIBusy!==null}>{horizonAIBusy===item.period ? <><LoaderCircle className="spin" size={14}/> {reportUi("Preparing explanation…","ব্যাখ্যা তৈরি হচ্ছে…",reportLanguage)}</> : <><Sparkles size={14}/> {reportUi("Explain this period","এই সময়কালের ব্যাখ্যা দেখুন",reportLanguage)}</>}</button>}
                {horizonAIErrors[item.period] && <div className="error">{horizonAIErrors[item.period]}</div>}
              </div></article>)}</div>
            <p className="disclaimer">{result.predictions.method_note}</p>
          </div>}
          
          <div className="chart-card calculation-meta">
            <div className="section-kicker">{t("CALCULATION RECORD")}</div><h3>{t("Technical details")}</h3>
            <div className="meta-grid"><div><span>{t("Ayanamsa")}</span><b>{t(result.settings.ayanamsa)} · {result.ayanamsa_degrees.toFixed(6)}°</b></div><div><span>{t("Lunar nodes")}</span><b>{t(result.settings.node_type)}</b></div><div><span>{t("Dasha year")}</span><b>{result.settings.dasha_year_days} {t("days")}</b></div><div><span>{t("Julian day UT")}</span><b>{result.julian_day_ut.toFixed(5)}</b></div></div>
          </div>
        </>}
      </section>
    </section>
    <footer className="app-footer"><span>ABM HOROSCOPE</span><span className="app-copyright">© {new Date().getFullYear()} Abhisek Basu Mullick · {reportLanguage==="bn"?"উন্নয়নকারী ও পণ্যের স্বত্বাধিকারী · সর্বস্বত্ব সংরক্ষিত":"Developer & Product Owner · All rights reserved"}</span></footer>
  </main>;
}
