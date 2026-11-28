import { useEffect, useState } from "react";
import { Sparkles, Compass, CalendarDays, MapPin, Moon, Sun, Download, LoaderCircle } from "lucide-react";

const API = import.meta.env.VITE_API_BASE_URL || "";

type Horoscope = {
  birth: { name: string; place_name: string; birth_datetime: string };
  ascendant: { sign: string; degree_in_sign: number; nakshatra: { name: string; pada: number } };
  nakshatra: { name: string; pada: number };
  planets: Array<{ name: string; sign: string; degree_in_sign: number; retrograde: boolean; nakshatra: { name: string; pada: number } }>;
  charts: { D1: { placements: Array<{ planet: string; sign: string; house: number }> }; D9: { placements: Array<{ planet: string; sign: string; house: number }> } };
  vimshottari: { starting_lord: string; balance_at_birth_years: number; mahadashas: Array<{ lord: string; duration_years: number }> };
  engine_version: string;
};

export default function App() {
  const [name, setName] = useState("");
  const [date, setDate] = useState("");
  const [time, setTime] = useState("");
  const [offset, setOffset] = useState("+05:30");
  const [place, setPlace] = useState("");
  const [lat, setLat] = useState("");
  const [lon, setLon] = useState("");
  const [api, setApi] = useState(API);
  const [result, setResult] = useState<Horoscope | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [chart, setChart] = useState<"D1" | "D9">("D1");
  const [geocoding, setGeocoding] = useState(false);
  const [geoError, setGeoError] = useState("");
  const [places, setPlaces] = useState<Array<{ label: string; lat: number; lon: number }>>([]);
  const [placeSelected, setPlaceSelected] = useState(false);

  useEffect(() => {
    const query = place.trim();
    if (placeSelected || query.length < 2) {
      setPlaces([]);
      setGeocoding(false);
      setGeoError("");
      return;
    }

    const controller = new AbortController();
    const timer = window.setTimeout(async () => {
      setGeocoding(true);
      setGeoError("");
      try {
        const response = await fetch(`https://photon.komoot.io/api/?q=${encodeURIComponent(query)}&limit=6`, { signal: controller.signal });
        if (!response.ok) throw new Error("Location search is temporarily unavailable.");
        const data = await response.json();
        const matches = (data.features || []).map((feature: any) => {
          const p = feature.properties || {};
          const coordinates = feature.geometry?.coordinates || [];
          const label = [p.name, p.city, p.state, p.country].filter((value, index, values) => value && values.indexOf(value) === index).join(", ");
          return { label, lon: Number(coordinates[0]), lat: Number(coordinates[1]) };
        }).filter((item: { label: string; lat: number; lon: number }) => item.label && Number.isFinite(item.lat) && Number.isFinite(item.lon));
        setPlaces(matches);
        if (!matches.length) setGeoError("No matching places found. Try adding a state or country.");
      } catch (e) {
        if (e instanceof Error && e.name !== "AbortError") setGeoError(e.message || "Unable to search for this birthplace.");
      } finally {
        if (!controller.signal.aborted) setGeocoding(false);
      }
    }, 350);

    return () => {
      window.clearTimeout(timer);
      controller.abort();
    };
  }, [place, placeSelected]);


  function choosePlace(item: { label: string; lat: number; lon: number }) {
    setPlace(item.label); setLat(item.lat.toFixed(6)); setLon(item.lon.toFixed(6)); setPlaces([]); setGeoError(""); setPlaceSelected(true);
  }

  async function generate() {
    if (!api.trim()) { setError("Enter the deployed ABM Horoscope API URL before generating a chart."); return; }
    if (!date || !time || !lat.trim() || !lon.trim()) {
      setError("Enter birth date, birth time, latitude and longitude.");
      return;
    }
    if (!Number.isFinite(Number(lat)) || !Number.isFinite(Number(lon))) {
      setError("Latitude and longitude must be valid numbers.");
      return;
    }
    setBusy(true); setError(""); setResult(null);
    try {
      const iso = new Date(`${date}T${time}:00${offset}`).toISOString();
      const response = await fetch(`${api.replace(/\/$/, "")}/api/v1/horoscope`, {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ name: name || "Guest", birth_datetime: iso, latitude: Number(lat), longitude: Number(lon), place_name: place })
      });
      if (!response.ok) throw new Error((await response.json()).detail || "Calculation request failed");
      setResult(await response.json());
    } catch (e) { setError(e instanceof Error ? e.message : "Unable to reach the calculation service"); }
    finally { setBusy(false); }
  }

  function downloadJson() {
    if (!result) return;
    const blob = new Blob([JSON.stringify(result, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob); const a = document.createElement("a");
    a.href = url; a.download = "abm-horoscope.json"; a.click(); URL.revokeObjectURL(url);
  }

  return <main className="shell">
    <header className="topbar">
      <a className="brand" href="#"><span className="brand-mark">ॐ</span><span>ABM <b>HOROSCOPE</b><small>VEDIC ASTROLOGY</small></span></a>
      <span className="top-note"><span className="live-dot" /> PARASHARI · LAHIRI</span>
    </header>
    <section className="hero">
      <div className="eyebrow"><Sparkles size={14}/> ANCIENT WISDOM · PRECISE CALCULATIONS</div>
      <h1>Your cosmic blueprint,<br/><em>beautifully revealed.</em></h1>
      <p>Generate a Vedic birth chart using your birth date, exact time and birthplace.</p>
    </section>
    <section className="workspace">
      <aside className="form-panel">
        <div className="section-kicker">01 / BIRTH DETAILS</div>
        <h2>Birth information</h2>
        <label>Name <input value={name} onChange={e=>setName(e.target.value)} placeholder="Person's name"/></label>
        <div className="two">
          <label><CalendarDays size={14}/> Date of birth <input type="date" value={date} onChange={e=>setDate(e.target.value)}/></label>
          <label>Birth time <input type="time" value={time} onChange={e=>setTime(e.target.value)}/></label>
        </div>
        <label>UTC offset at birth <input value={offset} onChange={e=>setOffset(e.target.value)} placeholder="+05:30"/></label>
        <label><MapPin size={14}/> Birthplace <input value={place} onChange={e=>{setPlace(e.target.value);setPlaceSelected(false);setLat("");setLon("");setPlaces([]);setGeoError("");}} placeholder="Start typing a city or place…"/></label>
        {geocoding && <div className="geo-hint"><LoaderCircle className="spin" size={13}/> Searching places…</div>}
        {places.length > 0 && <div className="place-results"><span>Suggested places · select one</span>{places.map((item,index)=><button type="button" key={`${item.label}-${index}`} onClick={()=>choosePlace(item)}><b>{item.label}</b><small>{item.lat.toFixed(4)}, {item.lon.toFixed(4)}</small></button>)}</div>}
        {geoError && <div className="geo-error">{geoError}</div>}
        {placeSelected && <div className="geo-hint"><MapPin size={13}/> Coordinates selected</div>}
        <div className="two">
          <label>Latitude <input value={lat} onChange={e=>setLat(e.target.value)} inputMode="decimal"/></label>
          <label>Longitude <input value={lon} onChange={e=>setLon(e.target.value)} inputMode="decimal"/></label>
        </div>
        <label>API endpoint <input value={api} onChange={e=>setApi(e.target.value)} placeholder="https://your-abm-horoscope-api.onrender.com" /></label>
        <button className="primary" onClick={generate} disabled={busy}>
          {busy ? <LoaderCircle className="spin" size={17}/> : <Sparkles size={17}/>}
          {busy ? "Calculating horoscope…" : "Generate horoscope"}
        </button>
        {error && <div className="error">{error}</div>}
        <p className="privacy">Your birth details are processed in memory and are not saved by this application. Location search uses OpenStreetMap data via Photon.</p>
      </aside>
      <section className="results">
        {!result ? <div className="empty-state"><div className="orbit"><Sun size={34}/><Moon size={19}/></div><h2>Your chart awaits</h2><p>Enter birth details to calculate the Rashi chart, Navamsa and Vimshottari Mahadasha.</p></div> :
        <>
          <div className="result-head"><div><div className="section-kicker">02 / YOUR HOROSCOPE</div><h2>{result.birth.name || "Birth chart"}</h2><p>{result.birth.place_name} · {new Date(result.birth.birth_datetime).toLocaleString()}</p></div><button className="icon-button" onClick={downloadJson}><Download size={16}/> Export JSON</button></div>
          <div className="summary-grid">
            <div className="metric"><span>ASCENDANT</span><strong>{result.ascendant.sign}</strong><small>{result.ascendant.degree_in_sign.toFixed(2)}°</small></div>
            <div className="metric"><span>JANMA NAKSHATRA</span><strong>{result.nakshatra.name}</strong><small>Pada {result.nakshatra.pada}</small></div>
            <div className="metric"><span>ENGINE VERSION</span><strong>{result.engine_version}</strong><small>Calculation metadata</small></div>
          </div>
          <div className="chart-card">
            <div className="chart-head"><div><div className="section-kicker">RASHI & NAVAMSA</div><h3>Planetary placements</h3></div><div className="tabs"><button className={chart==="D1"?"active":""} onClick={()=>setChart("D1")}>D1 Rashi</button><button className={chart==="D9"?"active":""} onClick={()=>setChart("D9")}>D9 Navamsa</button></div></div>
            <div className="placements">{result.charts[chart].placements.map(p=><div className="placement" key={p.planet}><b>{p.planet}</b><span>{p.sign}</span><small>House {p.house}</small></div>)}</div>
          </div>
          <div className="chart-card"><div className="section-kicker">GRAHA POSITIONS</div><h3>Planetary details</h3><div className="planet-table">{result.planets.map(p=><div className="planet-row" key={p.name}><b>{p.name}</b><span>{p.sign}</span><span>{p.degree_in_sign.toFixed(2)}°</span><span>{p.nakshatra.name} · {p.nakshatra.pada}</span><small>{p.retrograde?"R":"—"}</small></div>)}</div></div>
          <div className="chart-card"><div className="section-kicker">VIMSHOTTARI</div><h3>Mahadasha sequence</h3><div className="dasha-list">{result.vimshottari.mahadashas.map((d,i)=><div className="dasha" key={d.lord}><span>{String(i+1).padStart(2,"0")}</span><b>{d.lord}</b><small>{d.duration_years.toFixed(2)} years</small></div>)}</div><p className="disclaimer">{result.vimshottari.note}</p></div>
        </>}
      </section>
    </section>
    <footer><span>ABM HOROSCOPE</span><span>Traditional Jyotish calculations · For informational and cultural use</span></footer>
  </main>;
}
