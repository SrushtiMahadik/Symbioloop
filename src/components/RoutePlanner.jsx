import React, { useEffect, useState } from "react";
import { Truck } from "lucide-react";
import Card from "./Card";
import { api } from "../api";

export default function RoutePlanner() {
  const [data, setData] = useState(null);
  const [picked, setPicked] = useState([]);
  const [cost, setCost] = useState("18");
  const [plan, setPlan] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => { api("/api/route/stops").then(setData).catch(e => setError(e.message)); }, []);

  const toggle = id => { setPlan(null); setPicked(p => (p.includes(id) ? p.filter(x => x !== id) : [...p, id])); };

  const submit = async e => {
    e.preventDefault();
    setError(""); setPlan(null);
    try {
      setPlan(await api("/api/route/plan", { method: "POST", body: JSON.stringify({ stop_ids: picked, cost_per_km: Number(cost) }) }));
    } catch (err) { setError(err.message); }
  };

  const point = p => `${p.latitude},${p.longitude}`;
  const mapsUrl = plan && `https://www.google.com/maps/dir/?api=1&origin=${point(plan.start)}&destination=${point(plan.start)}&waypoints=${encodeURIComponent(plan.order.map(point).join("|"))}`;

  return <Card title="Plan a pickup route" icon={Truck}>
    {error && <div className="form-msg error" role="alert">{error}</div>}
    {data && !data.has_location && <p className="empty-note">Add your latitude and longitude in My Profile to plan a route.</p>}
    {data?.has_location && !data.stops.length && <p className="empty-note">No matched companies with a location yet.</p>}
    {data?.has_location && data.stops.length > 0 && <form onSubmit={submit}>
      <p className="muted">Choose up to {data.max_stops} companies to visit. The route starts and ends at your company.</p>
      <div className="route-stops">{data.stops.map(s => <label key={s.id}>
        <input type="checkbox" checked={picked.includes(s.id)} onChange={() => toggle(s.id)} /> {s.name} <small>{s.location}</small>
      </label>)}</div>
      <label className="route-cost">Cost per km (₹) <input type="number" min="0" step="any" value={cost} onChange={e => { setCost(e.target.value); setPlan(null); }} /></label>
      <button className="primary small" disabled={!picked.length}>Find shortest route</button>
    </form>}
    {plan && <div className="route-result">
      <ol>{plan.order.map(s => <li key={s.id}>{s.name}</li>)}</ol>
      <p><b>{plan.total_km} km</b> round trip (straight-line) · estimated cost <b>₹{plan.estimated_cost.toLocaleString()}</b></p>
      <p className="muted">In the order you ticked them: {plan.unoptimised_km} km.</p>
      <a href={mapsUrl} target="_blank" rel="noreferrer">Open this order in Google Maps</a>
    </div>}
  </Card>;
}
