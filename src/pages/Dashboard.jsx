import React,{useEffect,useState} from "react";
import { Link } from "react-router-dom";
import { useAppState } from "../state/AppState";
import { Leaf, ClipboardList, Sparkles, Handshake, ArrowRight, BrainCircuit, TrendingUp } from "lucide-react";
import AppShell from "../components/AppShell";import Stat from "../components/Stat";import WasteList from "../components/WasteList";import Card from "../components/Card";import PageTitle from "../components/PageTitle";import {api,getUser} from "../api";
function Bars({rows}){const max=Math.max(1,...rows.map(r=>r[1]));if(!rows.length)return <p className="empty-note">No data yet.</p>;
 return <div>{rows.map(([name,value])=><div className="dash-bar" key={name}><span>{name}</span><i><em style={{width:`${value/max*100}%`}}/></i><b>{value}</b></div>)}</div>}
export default function Dashboard(){const {waste,connected,dataError}=useAppState();const [insights,setInsights]=useState(null);
 useEffect(()=>{if(connected)api("/api/dashboard/insights").then(setInsights).catch(e=>setError(e.message));},[connected,waste.length]);const [data,setData]=useState(null);const [error,setError]=useState("");
 useEffect(()=>{if(connected)api("/api/dashboard").then(setData).catch(e=>setError(e.message));},[connected,waste.length]);const user=data?.industry||getUser();
 return <AppShell><PageTitle title={`Welcome${user?.name?`, ${user.name}`:" to SymbioLoop"}`} subtitle="Your rubber resource exchange overview." action={<Link className="primary small" to="/matches"><Sparkles size={16}/> Find Matches</Link>}/>
 {(error||dataError)&&<div className="form-msg error">{error||dataError}</div>}
 <div className="stats"><Stat icon={ClipboardList} value={data?.total_waste_listings??waste.length} label="Platform Waste Listings" accent="green"/><Stat icon={Sparkles} value={data?.compatible_matches??"—"} label="Compatible Matches" accent="blue"/><Stat icon={Handshake} value={data?.total_exchanges??"—"} label="Exchange Records" accent="orange"/><Stat icon={Leaf} value={`${data?.completed_exchange_kg??0} kg`} label="Waste Reused (Completed)" accent="teal"/></div>
 {insights&&<><Card title="Recommended next steps" icon={Sparkles}>{insights.recommendations.length?<ol className="reco-list">{insights.recommendations.map(r=><li key={r.text}>{r.text} <Link to={r.link}>Open</Link></li>)}</ol>:<p className="empty-note">Nothing needs your attention right now.</p>}<p className="muted">Rule-based suggestions from your platform data.</p></Card>
 <div className="grid-two"><Card title="Your exchanges by status" icon={Handshake}><Bars rows={Object.entries(insights.exchanges_by_status)}/></Card><Card title="Platform shortages (kg)" icon={TrendingUp}><Bars rows={insights.shortages.map(r=>[r.material,r.shortage_kg])}/></Card></div></>}
 <div className="grid-two"><Card title="Your Waste Listings"><WasteList limit={5}/><Link className="viewall" to="/waste">Manage listings</Link></Card><Card title="About the results" icon={BrainCircuit}><p>Matching and recommendations use clear rules. Forecasting and the image classifier are prototypes, and transport cost is an estimate.</p><Link to="/assistant" className="outline-btn">Ask SymbioAI <ArrowRight size={15}/></Link></Card></div>
 </AppShell>;
}
