import { useEffect, useMemo, useState } from "react";
import {
  Sparkles, CalendarDays, MapPin, Moon, Sun, Download, LoaderCircle,
  ChevronDown, ChevronUp, Orbit, ChartNoAxesCombined, Clock3, Settings2,
  Info, ShieldCheck, Activity, Telescope
} from "lucide-react";

const API = import.meta.env.VITE_API_BASE_URL || "https://abm-horoscope-api.onrender.com";

type Placement = { planet: string; sign: string; house: number };
type DivisionalChart = { name: string; division: number; ascendant_sign: string; placements: Placement[] };
type Antardasha = { lord: string; duration_years: number; start_date_utc: string; end_date_utc: string };
type Mahadasha = {
  lord: string; duration_years: number; remaining_at_birth_years: number | null;
  start_date_utc: string; end_date_utc: string; antardashas: Antardasha[];
};
type Horoscope = {
  birth: { name: string; place_name: string; birth_datetime: string; birth_datetime_utc: string };
  settings: { ayanamsa: string; node_type: string; dasha_year_days: number };
  ascendant: { sign: string; degree_in_sign: number; nakshatra: { name: string; pada: number } };
  nakshatra: { name: string; pada: number };
  planets: Array<{
    name: string; sign: string; degree_in_sign: number; retrograde: boolean;
    daily_motion_degrees: number | null; nakshatra: { name: string; pada: number };
  }>;
  charts: Record<string, DivisionalChart>;
  vimshottari: { starting_lord: string; balance_at_birth_years: number; mahadashas: Mahadasha[]; note: string };
  engine_version: string;
  ayanamsa_degrees: number;
  julian_day_ut: number;
};
type Place = { label: string; lat: number; lon: number };

const dateLabel = (value?: string) => value
  ? new Date(value).toLocaleDateString(undefined, { day: "2-digit", month: "short", year: "numeric", timeZone: "UTC" })
  : "—";

export default function App() {
  const [name, setName] = useState("");
  const [date, setDate] = useState("");
  const [time, setTime] = useState("");
  const [offset, setOffset] = useState("+05:30");
  const [place, setPlace] = useState("");
  const [lat, setLat] = useState("");
  const [lon, setLon] = useState("");
  const [nodeType, setNodeType] = useState<"" | "mean" | "true">("");
  const [dashaYearDays, setDashaYearDays] = useState("");
  const [result, setResult] = useState<Horoscope | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [chart, setChart] = useState("D1");
  const [selectedDasha, setSelectedDasha] = useState(0);
  const [showSettings, setShowSettings] = useState(false);
  const [geocoding, setGeocoding] = useState(false);
  const [geoError, setGeoError] = useState("");
  const [places, setPlaces] = useState<Place[]>([]);
  const [placeSelected, setPlaceSelected] = useState(false);
  const [apiStatus, setApiStatus] = useState<"checking" | "online" | "offline">("checking");
  const [apiVersion, setApiVersion] = useState("");

  useEffect(() => {
    const controller = new AbortController();
    fetch(`${API.replace(/\/$/, "")}/api/v1/metadata`, { signal: controller.signal })
      .then(response => { if (!response.ok) throw new Error("API unavailable"); return response.json(); })
      .then(data => { setApiStatus("online"); setApiVersion(data.engine_version || ""); })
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
      const response = await fetch(`${API.replace(/\/$/, "")}/api/v1/horoscope`, {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          name: name || "Guest", birth_datetime: iso, latitude: Number(lat), longitude: Number(lon),
          place_name: place,
          // Core chart generation always supplies stable engine defaults.
          node_type: nodeType || "mean",
          dasha_year_days: Number(dashaYearDays || "365.25")
        })
      });
      const payload = await response.json();
      if (!response.ok) throw new Error(payload.detail || "Calculation request failed");
      setResult(payload); setChart("D1"); setSelectedDasha(0);
    } catch (e) { setError(e instanceof Error ? e.message : "Unable to reach the calculation service"); }
    finally { setBusy(false); }
  }

  function downloadJson() {
    if (!result) return;
    const blob = new Blob([JSON.stringify(result, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob); const a = document.createElement("a");
    a.href = url; a.download = "abm-horoscope.json"; a.click(); URL.revokeObjectURL(url);
  }

  const chartKeys = useMemo(() => result ? Object.keys(result.charts).sort((a, b) => Number(a.slice(1)) - Number(b.slice(1))) : [], [result]);
  const activeChart = result ? result.charts[chart] || result.charts.D1 : undefined;
  const activeDasha = result?.vimshottari.mahadashas[selectedDasha];

  return <main className="shell">
    <header className="topbar">
      <a className="brand" href="#"><span className="brand-mark">ॐ</span><span>ABM <b>HOROSCOPE</b><small>VEDIC ASTROLOGY</small></span></a>
      <div className="top-status"><span className={`status-dot ${apiStatus}`}/><span>{apiStatus === "online" ? "CALCULATION ENGINE ONLINE" : apiStatus === "checking" ? "CONNECTING TO ENGINE" : "ENGINE UNAVAILABLE"}</span></div>
    </header>

    <section className="hero">
      <div className="eyebrow"><Sparkles size={14}/> ANCIENT WISDOM · PRECISION CALCULATIONS</div>
      <h1>Your cosmic blueprint,<br/><em>beautifully revealed.</em></h1>
      <p>A comprehensive Parashari chart workspace, calculated with Swiss Ephemeris.</p>
    </section>

    <section className="workspace">
      <aside className="form-panel">
        <div className="section-kicker">01 / BIRTH DETAILS</div>
        <h2>Build your birth chart</h2>
        <label>Name <input value={name} onChange={e=>setName(e.target.value)} placeholder="Person's name"/></label>
        <div className="two">
          <label><CalendarDays size={14}/> Date of birth <input type="date" value={date} onChange={e=>setDate(e.target.value)}/></label>
          <label>Birth time <input type="time" value={time} onChange={e=>setTime(e.target.value)}/></label>
        </div>
        <label>UTC offset at birth <input value={offset} onChange={e=>setOffset(e.target.value)} placeholder="+05:30"/></label>
        <label><MapPin size={14}/> Birthplace <input value={place} onChange={e=>{setPlace(e.target.value);setPlaceSelected(false);setLat("");setLon("");setPlaces([]);setGeoError("");}} placeholder="Start typing a city or place…"/></label>
        {geocoding && <div className="geo-hint"><LoaderCircle className="spin" size={13}/> Finding matching places…</div>}
        {places.length > 0 && <div className="place-results"><span>SELECT THE CORRECT LOCATION</span>{places.map((item,index)=><button type="button" key={`${item.label}-${index}`} onClick={()=>choosePlace(item)}><b>{item.label}</b><small>{item.lat.toFixed(4)}, {item.lon.toFixed(4)}</small></button>)}</div>}
        {geoError && <div className="geo-error">{geoError}</div>}
        {placeSelected && <div className="geo-hint selected"><MapPin size={13}/> Coordinates selected · {lat}, {lon}</div>}
        <div className="two">
          <label>Latitude <input value={lat} onChange={e=>setLat(e.target.value)} inputMode="decimal"/></label>
          <label>Longitude <input value={lon} onChange={e=>setLon(e.target.value)} inputMode="decimal"/></label>
        </div>
        <button className="settings-toggle" type="button" onClick={()=>setShowSettings(!showSettings)}><Settings2 size={15}/> Advanced options <span className="optional-tag">OPTIONAL</span> {showSettings ? <ChevronUp size={14}/> : <ChevronDown size={14}/>}</button>
        {showSettings && <div className="settings-panel">
          <label>Rahu / Ketu calculation
            <select value={nodeType} onChange={e=>setNodeType(e.target.value as "mean" | "true")}>
              <option value="">Use engine default</option><option value="mean">Mean lunar node</option><option value="true">True lunar node</option>
            </select>
          </label>
          <label>Vimshottari Dasha year
            <select value={dashaYearDays} onChange={e=>setDashaYearDays(e.target.value)}>
              <option value="">Use engine default</option><option value="365.25">365.25 days</option><option value="360">360 days</option>
            </select>
          </label>
          <p>You can leave both settings on “Use engine default”. The standard calculation uses Mean lunar node and a 365.25-day Dasha year. These choices are not required to generate a chart.</p>
        </div>}
        <button className="primary" onClick={generate} disabled={busy}>
          {busy ? <LoaderCircle className="spin" size={17}/> : <Sparkles size={17}/>}
          {busy ? "Calculating horoscope…" : "Generate horoscope"}
        </button>
        {error && <div className="error">{error}</div>}
        <div className="privacy"><ShieldCheck size={13}/> Birth details are processed in memory and are not saved by this application.</div>
      </aside>

      <section className="results">
        {!result ? <div className="empty-state"><div className="orbit"><Sun size={34}/><Moon size={19}/></div><h2>Your chart awaits</h2><p>Generate your chart to explore planetary placements, 12 divisional charts and Vimshottari Dasha timelines.</p><div className="capability-chips"><span>D1–D27 Vargas</span><span>Mahadasha</span><span>Antardasha</span></div></div> :
        <>
          <div className="result-head"><div><div className="section-kicker">02 / YOUR HOROSCOPE</div><h2>{result.birth.name || "Birth chart"}</h2><p>{result.birth.place_name} · {new Date(result.birth.birth_datetime).toLocaleString()}</p></div><button className="icon-button" onClick={downloadJson}><Download size={16}/> Export JSON</button></div>

          <div className="summary-grid">
            <div className="metric"><span><Orbit size={12}/> ASCENDANT</span><strong>{result.ascendant.sign}</strong><small>{result.ascendant.degree_in_sign.toFixed(2)}° · {result.ascendant.nakshatra.name}</small></div>
            <div className="metric"><span><Moon size={12}/> JANMA NAKSHATRA</span><strong>{result.nakshatra.name}</strong><small>Pada {result.nakshatra.pada}</small></div>
            <div className="metric"><span><Activity size={12}/> ENGINE</span><strong>v{result.engine_version}</strong><small>Swiss Ephemeris · Lahiri</small></div>
          </div>

          <div className="chart-card">
            <div className="chart-head"><div><div className="section-kicker">VARGA EXPLORER</div><h3>Divisional chart placements</h3></div><span className="chart-count">{chartKeys.length} charts available</span></div>
            <div className="varga-tabs">{chartKeys.map(key=><button key={key} className={chart===key?"active":""} onClick={()=>setChart(key)}>{key}</button>)}</div>
            {activeChart && <><div className="varga-summary"><span>{activeChart.name} · Ascendant {activeChart.ascendant_sign}</span><span>Whole-sign houses</span></div><div className="placements">{activeChart.placements.map(p=><div className="placement" key={p.planet}><b>{p.planet}</b><span>{p.sign}</span><small>House {p.house}</small></div>)}</div></>}
          </div>

          <div className="chart-card">
            <div className="section-kicker">GRAHA POSITIONS</div><h3>Planetary details</h3>
            <div className="planet-table"><div className="planet-row planet-header"><b>Planet</b><b>Sign</b><b>Degree</b><b>Nakshatra</b><b>Motion</b></div>
              {result.planets.map(p=><div className="planet-row" key={p.name}><b>{p.name}</b><span>{p.sign}</span><span>{p.degree_in_sign.toFixed(2)}°</span><span>{p.nakshatra.name} · {p.nakshatra.pada}</span><small>{p.retrograde?"Retrograde":"Direct"}</small></div>)}
            </div>
          </div>

          <div className="chart-card">
            <div className="section-kicker">VIMSHOTTARI TIMELINE</div><h3>Mahadasha & Antardasha</h3>
            <p className="dasha-intro">Birth balance: {result.vimshottari.balance_at_birth_years.toFixed(2)} years · Starting lord: {result.vimshottari.starting_lord}</p>
            <div className="dasha-list">{result.vimshottari.mahadashas.map((d,i)=><button type="button" className={selectedDasha===i?"dasha selected":"dasha"} key={d.lord} onClick={()=>setSelectedDasha(i)}><span>{String(i+1).padStart(2,"0")}</span><b>{d.lord}</b><small>{d.duration_years.toFixed(2)} years</small><small>{dateLabel(d.start_date_utc)} – {dateLabel(d.end_date_utc)}</small></button>)}</div>
            {activeDasha && <div className="antardasha-panel"><div className="antardasha-title"><div><span className="section-kicker">SUB-PERIODS</span><h4>{activeDasha.lord} Mahadasha</h4></div><span>{activeDasha.antardashas.length} Antardashas</span></div>
              <div className="antardasha-list">{activeDasha.antardashas.map((sub,i)=><div className="antardasha-row" key={`${activeDasha.lord}-${sub.lord}`}><span>{String(i+1).padStart(2,"0")}</span><b>{activeDasha.lord} – {sub.lord}</b><small>{sub.duration_years.toFixed(2)} years</small><small>{dateLabel(sub.start_date_utc)} – {dateLabel(sub.end_date_utc)}</small></div>)}</div>
            </div>}
            <p className="disclaimer">{result.vimshottari.note}</p>
          </div>

          <div className="chart-card calculation-meta">
            <div className="section-kicker">CALCULATION RECORD</div><h3>Technical details</h3>
            <div className="meta-grid"><div><span>Ayanamsa</span><b>{result.settings.ayanamsa} · {result.ayanamsa_degrees.toFixed(6)}°</b></div><div><span>Lunar nodes</span><b>{result.settings.node_type}</b></div><div><span>Dasha year</span><b>{result.settings.dasha_year_days} days</b></div><div><span>Julian day UT</span><b>{result.julian_day_ut.toFixed(5)}</b></div></div>
          </div>
        </>}
      </section>
    </section>
    <footer><span>ABM HOROSCOPE</span><span>Traditional Jyotish calculations · For informational and cultural use</span></footer>
  </main>;
}
