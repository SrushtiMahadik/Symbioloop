import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Handshake, RefreshCw, Clock, CheckCircle2, XCircle, Ban } from "lucide-react";
import AppShell from "../components/AppShell";
import Card from "../components/Card";
import PageTitle from "../components/PageTitle";
import { api, getUser } from "../api";

const ACTIVE_STATUSES = ["Requested", "Accepted"];
const HISTORY_STATUSES = ["Rejected", "Cancelled", "Completed"];

const ACTION_META = {
  Accepted: { label: "Accept", cls: "primary" },
  Rejected: { label: "Reject", cls: "outline-btn danger-btn" },
  Completed: { label: "Mark completed", cls: "primary" },
  Cancelled: { label: "Cancel", cls: "outline-btn" },
};

const formatDate = value => (value ? new Date(value).toLocaleDateString("en-GB", { day: "2-digit", month: "short", year: "numeric" }) : "");
const formatDateTime = value => (value ? new Date(value).toLocaleString() : "");

function buildTimeline(ex) {
  const byStatus = {};
  (ex.history || []).forEach(entry => {
    if (!byStatus[entry.status]) byStatus[entry.status] = entry;
  });
  const requestedDate = byStatus.Requested?.created_at || ex.created_at;

  if (ex.status === "Rejected") {
    return [
      { key: "Requested", label: "Requested", state: "done", date: requestedDate },
      { key: "Rejected", label: "Rejected", state: "rejected", date: byStatus.Rejected?.created_at || ex.updated_at },
    ];
  }

  if (ex.status === "Cancelled") {
    const steps = [{ key: "Requested", label: "Requested", state: "done", date: requestedDate }];
    if (byStatus.Accepted) {
      steps.push({ key: "Accepted", label: "Accepted", state: "done", date: byStatus.Accepted.created_at });
    }
    steps.push({ key: "Cancelled", label: "Cancelled", state: "cancelled", date: byStatus.Cancelled?.created_at || ex.updated_at });
    return steps;
  }

  const order = ["Requested", "Accepted", "Completed"];
  const idx = order.indexOf(ex.status);
  return order.map((status, i) => ({
    key: status,
    label: status,
    state: i < idx || (status === "Completed" && ex.status === "Completed") ? "done" : i === idx ? "current" : "pending",
    date: status === "Requested" ? requestedDate : byStatus[status]?.created_at || "",
  }));
}

function StatusIcon({ status }) {
  if (status === "Completed") return <CheckCircle2 size={14} />;
  if (status === "Rejected") return <XCircle size={14} />;
  if (status === "Cancelled") return <Ban size={14} />;
  return <Clock size={14} />;
}

export default function Exchanges() {
  const [items, setItems] = useState([]);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(true);
  const [tab, setTab] = useState("active");
  const [updatingId, setUpdatingId] = useState(null);
  const user = getUser();

  const load = async () => {
    setBusy(true);
    setError("");
    try {
      setItems(await api("/api/exchanges"));
    } catch (e) {
      setError(e.message);
    } finally {
      setBusy(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const update = async (id, status) => {
    setError("");
    setUpdatingId(id);
    try {
      await api(`/api/exchanges/${id}`, { method: "PATCH", body: JSON.stringify({ status }) });
      await load();
      window.dispatchEvent(new Event("symbioloop-notifications-changed"));
    } catch (e) {
      setError(e.message);
    } finally {
      setUpdatingId(null);
    }
  };

  const activeItems = items.filter(ex => ACTIVE_STATUSES.includes(ex.status));
  const historyItems = items.filter(ex => HISTORY_STATUSES.includes(ex.status));
  const visible = tab === "active" ? activeItems : historyItems;

  return (
    <AppShell>
      <PageTitle
        title="Resource Exchange"
        subtitle="Create and track exchange requests between registered industries."
        action={
          <button className="primary small" onClick={load}>
            <RefreshCw size={15} /> Refresh
          </button>
        }
      />

      {error && <div className="form-msg error" role="alert">{error}</div>}

      <div className="ex-tabs" role="tablist" aria-label="Exchange filter">
        <button
          role="tab"
          aria-selected={tab === "active"}
          className={"ex-tab" + (tab === "active" ? " active" : "")}
          onClick={() => setTab("active")}
        >
          Active <span>{activeItems.length}</span>
        </button>
        <button
          role="tab"
          aria-selected={tab === "history"}
          className={"ex-tab" + (tab === "history" ? " active" : "")}
          onClick={() => setTab("history")}
        >
          History <span>{historyItems.length}</span>
        </button>
      </div>

      {busy && <p className="empty-note">Loading exchanges…</p>}

      {!busy && !visible.length && !error && (
        <Card title={tab === "active" ? "No active exchanges" : "No past exchanges"} icon={Handshake}>
          <p className="empty-note">
            {tab === "active"
              ? <>Create an exchange request from the <Link to="/matches">Find Matches</Link> page. Completed, rejected, and cancelled exchanges appear in the History tab.</>
              : "Completed, rejected, and cancelled exchanges will appear here."}
          </p>
        </Card>
      )}

      {visible.map(ex => {
        const code = ex.exchange_code || `EX-${new Date(ex.created_at).getFullYear()}-${String(ex.id).padStart(4, "0")}`;
        const isBuyer = user?.id === ex.buyer_id;
        const isSender = user?.id === ex.requested_by_id;
        const senderName =
          ex.requested_by_id === ex.supplier_id
            ? ex.supplier?.name || "Supplier"
            : ex.buyer?.name || "Buyer";
        const steps = buildTimeline(ex);
        const actions = ex.allowed_actions || [];
        const history = ex.history || [];

        return (
          <Card key={ex.id} title={`${code} · ${ex.material_type || "Exchange"}`} icon={Handshake}>
            <div className="ex-meta-row">
              <span className={`ex-status ${ex.status.toLowerCase()}`}>
                <StatusIcon status={ex.status} /> {ex.status}
              </span>
              {user?.id && (
                <span className="ex-role">
                  You are {isBuyer ? "Buyer" : "Supplier"} · Request sent by {isSender ? "you" : senderName}
                </span>
              )}
            </div>

            <div className="ex-timeline" style={{ gridTemplateColumns: `repeat(${steps.length}, 1fr)` }}>
              {steps.map(step => (
                <div key={step.key} className={`ex-step ${step.state}`}>
                  <b>{step.label}</b>
                  <small>{step.date ? formatDate(step.date) : "Pending"}</small>
                </div>
              ))}
            </div>

            <div className="exchange-details">
              <div>
                <b>Supplier</b>
                <span>{ex.supplier?.name || `Industry ${ex.supplier_id}`}{ex.supplier?.location ? ` · ${ex.supplier.location}` : ""}</span>
              </div>
              <div>
                <b>Buyer</b>
                <span>{ex.buyer?.name || `Industry ${ex.buyer_id}`}{ex.buyer?.location ? ` · ${ex.buyer.location}` : ""}</span>
              </div>
              <div>
                <b>Material</b>
                <span>{ex.material_type || "—"}</span>
              </div>
              <div>
                <b>Quantity</b>
                <span>{ex.quantity_kg} kg</span>
              </div>
              <div>
                <b>Requested</b>
                <span>{formatDateTime(ex.created_at)}</span>
              </div>
              <div>
                <b>Estimated transport cost</b>
                <span>₹{Number(ex.estimated_transport_cost || 0).toLocaleString()}</span>
              </div>
            </div>

            <div className="ex-history">
              <h4>Status history</h4>
              {history.length ? (
                <ul>
                  {history.map(h => (
                    <li key={h.id}>
                      <span className={`ex-hist-dot ${h.status.toLowerCase()}`} />
                      <b>{h.status}</b>
                      <span>by {h.changed_by_name}</span>
                      <time>{formatDateTime(h.created_at)}</time>
                    </li>
                  ))}
                </ul>
              ) : (
                <p className="empty-note">No detailed status history recorded for this older exchange.</p>
              )}
            </div>

            {actions.length > 0 && (
              <div className="btn-row ex-actions">
                {actions.map(action => {
                  const meta = ACTION_META[action];
                  if (!meta) return null;
                  return (
                    <button
                      key={action}
                      className={meta.cls}
                      disabled={updatingId === ex.id}
                      onClick={() => update(ex.id, action)}
                    >
                      {meta.label}
                    </button>
                  );
                })}
              </div>
            )}
          </Card>
        );
      })}
    </AppShell>
  );
}
