import React, { useEffect, useState } from "react";
import { ClipboardCheck } from "lucide-react";
import AppShell from "../components/AppShell";
import Card from "../components/Card";
import PageTitle from "../components/PageTitle";
import { api } from "../api";

export default function Quality() {
  const [grades, setGrades] = useState([]);
  const [grade, setGrade] = useState("");
  const [values, setValues] = useState({});
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    api("/api/quality/grades").then(d => { setGrades(d); setGrade(d[0]?.grade || ""); }).catch(e => setError(e.message));
  }, []);

  const parameters = grades.find(g => g.grade === grade)?.parameters || [];

  const submit = async e => {
    e.preventDefault();
    setError(""); setResult(null);
    try {
      setResult(await api("/api/quality/check", { method: "POST", body: JSON.stringify({ grade, values }) }));
    } catch (err) { setError(err.message); }
  };

  return <AppShell>
    <PageTitle title="NBR Grade Quality Check" subtitle="Compare test results with certificate limits. For virgin NBR grades, not rubber scrap." />
    <Card title="Test results" icon={ClipboardCheck}>
      <form className="form-grid" onSubmit={submit} noValidate>
        <label>Grade<select value={grade} onChange={e => { setGrade(e.target.value); setValues({}); setResult(null); }}>
          {grades.map(g => <option key={g.grade}>{g.grade}</option>)}
        </select></label>
        {parameters.map(p => <label key={p.name}>{p.name} ({p.unit}), limit {p.min} to {p.max}
          <input type="number" step="any" min="0" value={values[p.name] ?? ""} onChange={e => { setValues({ ...values, [p.name]: e.target.value }); setResult(null); }} />
        </label>)}
        {error && <div className="form-msg error" role="alert">{error}</div>}
        <button className="primary">Check quality</button>
      </form>
    </Card>
    {result && <Card title={result.overall}>
      <div className="quality-table"><table>
        <thead><tr><th>Test</th><th>Value</th><th>Limit</th><th>Result</th></tr></thead>
        <tbody>{result.results.map(r => <tr key={r.name}>
          <td>{r.name}</td><td>{r.value ?? "-"} {r.unit}</td><td>{r.min} to {r.max}</td>
          <td className={r.status === "Pass" ? "q-pass" : r.status === "Fail" ? "q-fail" : ""}>{r.status}</td>
        </tr>)}</tbody>
      </table></div>
      <p><b>Pattern check (machine learning):</b> {result.pattern_check.message}</p>
      <small className="muted">{result.note}</small>
    </Card>}
  </AppShell>;
}
