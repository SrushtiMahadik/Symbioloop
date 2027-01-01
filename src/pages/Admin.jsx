import React, { useEffect, useState } from "react";
import { apiBase } from "../api";

const KEY = "symbioloop.admin_token";

async function call(path, method = "GET", body) {
  const headers = { "Content-Type": "application/json" };
  const token = sessionStorage.getItem(KEY);
  if (token) headers.Authorization = `Bearer ${token}`;
  const res = await fetch(`${apiBase}/api/admin${path}`, { method, headers, body: body && JSON.stringify(body) });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) { const e = new Error(data.detail || `Request failed (${res.status})`); e.status = res.status; throw e; }
  return data;
}

const TABS = ["Dashboard", "Users", "Exchanges", "Activity log"];

export default function Admin() {
  const [signedIn, setSignedIn] = useState(Boolean(sessionStorage.getItem(KEY)));
  const [data, setData] = useState(null);
  const [tab, setTab] = useState(TABS[0]);
  const [error, setError] = useState("");

  const logout = () => { sessionStorage.removeItem(KEY); setSignedIn(false); setData(null); };
  const fail = e => { if (e.status === 401) logout(); setError(e.message); };
  const load = () => call("/overview").then(d => { setData(d); setError(""); }).catch(fail);
  useEffect(() => { if (signedIn) load(); }, [signedIn]);
  const act = (path, method, body) => call(path, method, body).then(load).catch(fail);

  const login = async e => {
    e.preventDefault();
    const f = new FormData(e.currentTarget);
    try {
      const r = await call("/login", "POST", { email: f.get("email"), password: f.get("password") });
      sessionStorage.setItem(KEY, r.access_token); setError(""); setSignedIn(true);
    } catch (err) { setError(err.message); }
  };

  if (!signedIn) return <div className="admin-page"><form className="admin-login" onSubmit={login}>
    <h2>SymbioLoop Admin</h2>
    <label>Email<input name="email" type="email" required /></label>
    <label>Password<input name="password" type="password" required /></label>
    {error && <div className="form-msg error" role="alert">{error}</div>}
    <button className="primary">Sign in</button>
  </form></div>;

  const max = data ? Math.max(1, ...Object.values(data.exchanges_by_status)) : 1;
  return <div className="admin-page">
    <header><h2>SymbioLoop Admin</h2><button className="outline-btn" onClick={load}>Refresh</button><button className="outline-btn" onClick={logout}>Logout</button></header>
    <nav>{TABS.map(t => <button key={t} className={t === tab ? "primary" : "outline-btn"} onClick={() => setTab(t)}>{t}</button>)}</nav>
    {error && <div className="form-msg error" role="alert">{error}</div>}
    {!data ? <p>Loading…</p> : <>
      {tab === "Dashboard" && <>
        <div className="admin-stats">{Object.entries(data.stats).map(([k, v]) => <div key={k}><b>{v}</b><span>{k === "reused_kg" ? "kg reused" : k}</span></div>)}</div>
        <div className="admin-box"><h3>Exchanges by status</h3>{Object.entries(data.exchanges_by_status).map(([k, v]) => <div className="admin-bar" key={k}><span>{k}</span><i><em style={{ width: `${(v / max) * 100}%` }} /></i><b>{v}</b></div>)}</div>
      </>}
      {tab === "Users" && <div className="admin-box"><table><thead><tr><th>Company</th><th>Email</th><th>Category</th><th>Role</th><th>Status</th><th></th></tr></thead><tbody>
        {data.users.map(u => <tr key={u.id}><td>{u.name}</td><td>{u.email}</td><td>{u.industry_type}</td>
          <td>{[u.listings > 0 && "Supplier", u.requirements > 0 && "Buyer"].filter(Boolean).join(" + ") || "None yet"}</td>
          <td>{u.is_active ? "Active" : "Blocked"}</td>
          <td><button className="outline-btn" onClick={() => window.confirm(`${u.is_active ? "Block" : "Unblock"} ${u.name}?`) && act(`/users/${u.id}`, "PATCH", { is_active: !u.is_active })}>{u.is_active ? "Block" : "Unblock"}</button></td></tr>)}
      </tbody></table></div>}
      {tab === "Exchanges" && <div className="admin-box"><table><thead><tr><th>ID</th><th>Supplier</th><th>Buyer</th><th>Qty (kg)</th><th>Status</th><th></th></tr></thead><tbody>
        {data.exchanges.map(x => <tr key={x.id}><td>{x.code}</td><td>{x.supplier}</td><td>{x.buyer}</td><td>{x.quantity_kg}</td><td>{x.status}</td>
          <td>{["Requested", "Accepted"].includes(x.status) && <button className="outline-btn" onClick={() => window.confirm(`Cancel ${x.code}?`) && act(`/exchanges/${x.id}/cancel`, "POST")}>Cancel</button>}</td></tr>)}
      </tbody></table></div>}
      {tab === "Activity log" && <div className="admin-box"><table><thead><tr><th>Time</th><th>Action</th><th>Detail</th></tr></thead><tbody>
        {data.logs.map(l => <tr key={l.id}><td>{new Date(l.created_at).toLocaleString()}</td><td>{l.action}</td><td>{l.detail}</td></tr>)}
      </tbody></table></div>}
    </>}
  </div>;
}
