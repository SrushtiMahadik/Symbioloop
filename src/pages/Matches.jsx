import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Sparkles, BrainCircuit, CircleDot, MapPin, Handshake } from "lucide-react";
import AppShell from "../components/AppShell";
import Card from "../components/Card";
import PageTitle from "../components/PageTitle";
import { api, getUser } from "../api";

export default function Matches() {
  const [items, setItems] = useState([]);
  const [otherWastes, setOtherWastes] = useState([]);
  const [myReqs, setMyReqs] = useState([]);
  const [busy, setBusy] = useState(true);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState(null);
  const user = getUser();

  const load = async () => {
    setBusy(true);
    setError("");
    try {
      const [matchList, wastes, reqs] = await Promise.all([
        api("/api/matches"),
        api("/api/waste?status=Available"),
        api("/api/requirements?status=Open"),
      ]);
      setItems(matchList || []);
      setOtherWastes((wastes || []).filter(w => w.owner_id !== user?.id && w.quantity_kg > 0));
      setMyReqs((reqs || []).filter(r => r.owner_id === user?.id && r.quantity_kg > 0));
    } catch (e) {
      setError(e.message);
    } finally {
      setBusy(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const connect = async m => {
    setNotice(null);
    try {
      const ex = await api("/api/exchanges", {
        method: "POST",
        body: JSON.stringify({
          waste_id: m.waste_id,
          requirement_id: m.requirement_id,
          quantity_kg: m.suggested_quantity_kg,
          notes: "Exchange request created from SymbioLoop match recommendations.",
        }),
      });
      setNotice({ type: "ok", text: `Exchange request ${ex.exchange_code || ""} created. `, link: true });
      window.dispatchEvent(new Event("symbioloop-notifications-changed"));
    } catch (e) {
      setNotice({ type: "error", text: e.message });
    }
  };

  return (
    <AppShell>
      <PageTitle
        title="AI Match Results"
        subtitle="Explainable rule-based recommendations from current industry listings."
        action={
          <button className="primary small" onClick={load}>
            <Sparkles size={16} /> Refresh matches
          </button>
        }
      />
      <div className="ai-banner">
        <BrainCircuit />
        <div>
          <b>Compatibility matching</b>
          <p>Material and minimum quality must match. Ranked out of 100: quantity fit 40, price 30, straight-line distance 30.</p>
        </div>
        <span>Rule-based</span>
      </div>

      {notice && (
        <div className={`form-msg ${notice.type}`} role={notice.type === "error" ? "alert" : "status"}>
          {notice.text}
          {notice.link && <Link to="/exchanges">Open Exchanges to track it.</Link>}
        </div>
      )}
      {error && (
        <div className="form-msg error" role="alert">
          {error}. Please log in and ensure the backend is running.
        </div>
      )}
      {busy && <p className="empty-note">Loading matches…</p>}

      {!busy && !items.length && !error && (
        <>
          <Card title="No compatible matches yet">
            <p className="empty-note">
              {myReqs.length === 0
                ? "Add an open material requirement with the polymer and minimum quality you need so SymbioLoop can match you with available waste listings and enable Request Exchange."
                : "Your open requirements do not match another company's available waste listing yet (check polymer type and minimum quality %)."}
            </p>
            <div className="btn-row" style={{ justifyContent: "flex-start", marginTop: 12 }}>
              <Link className="primary small" to="/requirement">Add Requirement</Link>
              <Link className="outline-btn" to="/waste">Add Waste</Link>
            </div>
          </Card>

          {otherWastes.length > 0 && (
            <Card title="Available materials from other industries" icon={Handshake}>
              <p className="empty-note" style={{ marginBottom: 10 }}>
                To request one of these, add an open requirement matching its material type (or &quot;Any&quot; polymer) with minimum quality at or below the listing&apos;s quality.
              </p>
              <div className="req-list">
                {otherWastes.map(w => (
                  <div className="avail-row" key={w.id}>
                    <div>
                      <b>{w.material_type}</b>
                      <small>{w.location || "Location not provided"} · Quality {w.quality_percent}%</small>
                    </div>
                    <span>{w.quantity_kg} kg</span>
                    <em>{w.status}</em>
                  </div>
                ))}
              </div>
            </Card>
          )}
        </>
      )}

      <div className="grid-two">
        {items.map((m, i) => (
          <Card key={`${m.waste_id}-${m.requirement_id}`} title={`${i + 1}. ${m.material_type}`} icon={Handshake}>
            <div className="selected-material">
              <div className="rubber-preview">
                <CircleDot size={26} />
              </div>
              <div>
                <b>{m.supplier?.name} → {m.buyer?.name}</b>
                <small>
                  <MapPin size={13} /> {m.supplier?.location || "Location not provided"} → {m.buyer?.location || "Location not provided"}
                </small>
              </div>
            </div>
            <div className="big-score">
              <span>Match score</span>
              <b>{m.compatibility_score} / {m.max_score}</b>
              <i>
                <em style={{ width: `${(m.compatibility_score / m.max_score) * 100}%` }} />
              </i>
            </div>
            {Object.entries(m.score_breakdown || {}).map(([key, part]) => (
              <div className="score-part" key={key}>
                <span>{part.label}<small>{part.display}</small></span>
                <b>{part.points} / {part.weight}</b>
              </div>
            ))}
            {m.distance_km != null && (
              <p>
                <b>Estimated transport:</b> ₹{Math.round(m.distance_km * 18).toLocaleString()} (₹18/km, straight-line){" "}
                <a target="_blank" rel="noreferrer" href={`https://www.google.com/maps/dir/?api=1&origin=${m.supplier.latitude},${m.supplier.longitude}&destination=${m.buyer.latitude},${m.buyer.longitude}`}>View road route</a>
              </p>
            )}
            <p><b>Material:</b> {m.material_type}</p>
            <p><b>Suggested quantity:</b> {m.suggested_quantity_kg} kg</p>
            <p><b>Quality:</b> {m.quality_percent}% · <b>Available:</b> {m.available_kg} kg · <b>Required:</b> {m.required_kg} kg</p>
            <ul className="checks">
              {m.reasons?.map((r, j) => (
                <li key={j}>{r}</li>
              ))}
            </ul>
            <small className="muted">Score is a transparent rule-based estimate, not a trained AI model.</small>
            <button className="primary wide" onClick={() => connect(m)}>Request Exchange</button>
          </Card>
        ))}
      </div>
    </AppShell>
  );
}
