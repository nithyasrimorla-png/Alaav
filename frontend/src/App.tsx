import { useEffect, useMemo, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { MapContainer, TileLayer, Marker, Popup, Polyline, CircleMarker } from "react-leaflet";
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer } from "recharts";
import { api } from "./api";
import type { Depot, Plan, Report, Team } from "./types";

const pages = ["Dashboard", "Command Map", "Plans", "Compare", "Reports", "Resources", "What-if", "Benchmark", "Audit"] as const;
type Page = typeof pages[number];

function useOperation() {
  const [operationId, setOperationId] = useState("");
  const queryClient = useQueryClient();
  useEffect(() => {
    api<{id:string}>("/operations", {method:"POST", body:JSON.stringify({name:"Delhi Cold-Wave Demo"})})
      .then(operation => api(`/operations/${operation.id}/seed`, {method:"POST"})
        .then(() => {setOperationId(operation.id); queryClient.invalidateQueries();}));
  }, [queryClient]);
  return operationId;
}

export default function App() {
  const [page, setPage] = useState<Page>("Dashboard");
  const operationId = useOperation();
  const [selectedPlan, setSelectedPlan] = useState<"alaav"|"nearest">("alaav");
  const state = useQuery({
    queryKey:["operation", operationId],
    enabled: !!operationId,
    refetchInterval:5000,
    queryFn:()=>api<any>(`/operations/${operationId}`)
  });
  const plan = useQuery({
    queryKey:["plan", operationId, selectedPlan],
    enabled:!!operationId,
    queryFn:()=>api<Plan>(`/operations/${operationId}/plan/latest`).catch(()=>api<Plan>(`/operations/${operationId}/plan`, {method:"POST", body:JSON.stringify({strategy:selectedPlan,seed:42})}))
  });
  const generate = useMutation({
    mutationFn:(strategy:"alaav"|"nearest")=>api<Plan>(`/operations/${operationId}/plan`, {method:"POST",body:JSON.stringify({strategy,seed:42})}),
    onSuccess:()=>plan.refetch()
  });
  if (!operationId) return <div className="loading">Initializing synthetic demo…</div>;
  const reports:Report[] = state.data?.reports || [];
  const depots:Depot[] = state.data?.depots || [];
  const teams:Team[] = state.data?.teams || [];
  return (
    <div className="app-shell">
      <div className="banner">Synthetic demo data. Decision support only. A human must confirm before any real-world dispatch.</div>
      <aside>
        <div className="brand"><span>◉</span><div><b>ALAAV</b><small>COLD-WAVE COMMAND</small></div></div>
        <nav>{pages.map(item=><button key={item} className={page===item?"active":""} onClick={()=>setPage(item)}>{item}</button>)}</nav>
        <div className="system">SYSTEM <b>ONLINE</b></div>
      </aside>
      <main>
        <header><div><small>OPERATION</small><h1>Delhi Night Relief</h1></div><span className="live">LIVE · 5s</span></header>
        {page==="Dashboard"&&<Dashboard reports={reports} depots={depots} teams={teams} plan={plan.data}/>}
        {page==="Command Map"&&<CommandMap reports={reports} depots={depots} plan={plan.data} selectedPlan={selectedPlan} setSelectedPlan={setSelectedPlan}/>}
        {page==="Plans"&&<Plans plan={plan.data} onGenerate={()=>generate.mutate(selectedPlan)} operationId={operationId}/>}
        {page==="Compare"&&<Compare operationId={operationId}/>}
        {page==="Reports"&&<Reports operationId={operationId} reports={reports}/>}
        {page==="Resources"&&<Resources depots={depots} teams={teams}/>}
        {page==="What-if"&&<WhatIf operationId={operationId} onGenerate={()=>generate.mutate("alaav")} />}
        {page==="Benchmark"&&<Benchmark />}
        {page==="Audit"&&<Audit operationId={operationId}/>}
      </main>
    </div>
  );
}

function Stat({label,value}: {label:string,value:string|number}) { return <div className="stat"><small>{label}</small><strong>{value}</strong></div>; }

function Dashboard({reports,depots,teams,plan}:{reports:Report[],depots:Depot[],teams:Team[],plan?:Plan}) {
  const people=reports.reduce((n,r)=>n+r.headcount,0);
  const stock=depots.reduce((n,d)=>n+d.kit_stock,0);
  const avg=reports.length?reports.reduce((n,r)=>n+r.headcount,0)/reports.length:0;
  const buckets=[{name:"Low",value:reports.filter(r=>r.headcount<15).length},{name:"Medium",value:reports.filter(r=>r.headcount>=15&&r.headcount<25).length},{name:"High",value:reports.filter(r=>r.headcount>=25).length}];
  return <section className="content">
    <div className="stats"><Stat label="OPEN REPORTS" value={reports.length}/><Stat label="PEOPLE IN NEED" value={people}/><Stat label="KITS" value={`${stock} / ${people}`}/><Stat label="TEAMS AVAILABLE" value={teams.filter(t=>t.status==="available").length}/><Stat label="CURRENT COVERAGE" value={`${plan?.metrics?.coverage_percent||0}%`}/><Stat label="AVG. HEADCOUNT" value={avg.toFixed(1)}/></div>
    <div className="grid"><div className="panel"><h3>Priority distribution</h3><ResponsiveContainer height={220}><BarChart data={buckets}><XAxis dataKey="name"/><YAxis/><Tooltip/><Bar dataKey="value" fill="#69b7ff"/></BarChart></ResponsiveContainer></div><div className="panel"><h3>Recent activity</h3><div className="activity">{reports.slice(-5).reverse().map(r=><div key={r.id}><i/><span>{r.place_name}</span><b>{r.headcount} people</b></div>)}</div></div></div>
  </section>
}

function CommandMap({reports,depots,plan,selectedPlan,setSelectedPlan}:{reports:Report[],depots:Depot[],plan?:Plan,selectedPlan:"alaav"|"nearest",setSelectedPlan:(v:"alaav"|"nearest")=>void}) {
  const colors=["#69b7ff","#ffb45b","#a78bfa","#43d7c1"];
  return <section className="content map-layout">
    <div className="map-tools"><b>Plan</b><button className={selectedPlan==="alaav"?"active":""} onClick={()=>setSelectedPlan("alaav")}>ALAAV</button><button className={selectedPlan==="nearest"?"active":""} onClick={()=>setSelectedPlan("nearest")}>Nearest</button></div>
    <MapContainer center={[28.6139,77.209]} zoom={11} className="map">
      <TileLayer attribution="&copy; OpenStreetMap contributors" url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"/>
      {reports.map(r=><CircleMarker key={r.id} center={[r.lat,r.lon]} radius={7+Math.min(r.headcount/10,8)} pathOptions={{color:r.shelter==="none"?"#ffb45b":"#69b7ff",fillOpacity:.75}}><Popup><b>{r.place_name}</b><br/>Need: {r.headcount}<br/>Shelter: {r.shelter}</Popup></CircleMarker>)}
      {depots.map(d=><Marker key={d.id} position={[d.lat,d.lon]}><Popup><b>{d.name}</b><br/>Stock: {d.kit_stock} kits</Popup></Marker>)}
      {plan?.routes.map((route,ri)=>{
        const depot=depots.find(d=>d.id===route.depot_id);
        const positions:[number,number][]=[
          [depot?.lat||28.6139,depot?.lon||77.209],
          ...route.stops.map(s=>[s.lat,s.lon] as [number,number])
        ];
        return <Polyline key={route.team_id} positions={positions} pathOptions={{color:colors[ri%colors.length],weight:4}}/>
      })}
    </MapContainer>
  </section>
}

function Plans({plan,onGenerate,operationId}:{plan?:Plan,onGenerate:()=>void,operationId:string}) {
  const approve=useMutation({mutationFn:(name:string)=>api(`/operations/${operationId}/plan/${plan?.version}/approve`,{method:"POST",body:JSON.stringify({approver:name})})});
  return <section className="content"><div className="toolbar"><h2>Dispatch plan</h2><button onClick={onGenerate}>Generate plan</button><button onClick={()=>approve.mutate(prompt("Approver name")||"Human reviewer")}>Approve plan</button></div>
    {plan?plan.routes.map(route=><div className="panel route" key={route.team_id}><h3>{route.team_name}</h3>{route.stops.map((stop,i)=><div className="stop" key={stop.report_id}><b>{i+1}</b><span><strong>{stop.place_name}</strong><small>{stop.kits} kits · ETA {stop.arrival_minute.toFixed(0)} min</small></span></div>)}</div>):<div className="empty">No plan yet.</div>}
  </section>
}

function Compare({operationId}:{operationId:string}) {
  const compare=useQuery({queryKey:["compare",operationId],queryFn:()=>api<any>(`/operations/${operationId}/compare`,{method:"POST",body:JSON.stringify({strategy:"alaav",seed:42,lambda:2})})});
  const a=compare.data?.alaav?.metrics,b=compare.data?.nearest?.metrics,d=compare.data?.deltas;
  return <section className="content"><h2>Strategy comparison</h2>{compare.data?<div className="compare"><div className="panel"><h3>ALAAV</h3><b>{a?.coverage_percent}% coverage</b><p>{a?.priority_weighted_kits} priority-weighted kits</p><p>{a?.total_travel_minutes} travel min</p></div><div className="panel"><h3>Nearest-first</h3><b>{b?.coverage_percent}% coverage</b><p>{b?.priority_weighted_kits} priority-weighted kits</p><p>{b?.total_travel_minutes} travel min</p></div><div className="panel trade"><h3>Trade-off</h3><p>Priority delta: {d?.priority_weighted_kits}</p><p>Travel delta: {d?.travel_minutes} min</p></div></div>:<div className="loading">Calculating…</div>}</section>
}

function Reports({operationId,reports}:{operationId:string,reports:Report[]}) {
  const [text,setText]=useState("12 people near Rohini, 5 children, no shelter");
  const [draft,setDraft]=useState<any>();
  const parse=async()=>setDraft(await api<any>("/reports/parse",{method:"POST",body:JSON.stringify({text})}));
  const confirm=async()=>{if(!draft)return;await api(`/operations/${operationId}/reports`,{method:"POST",body:JSON.stringify(draft.draft)});location.reload()};
  return <section className="content"><div className="grid"><div className="panel"><h3>Paste a message</h3><textarea value={text} onChange={e=>setText(e.target.value)} /><button onClick={parse}>Parse draft</button>{draft&&<div className="draft"><b>Parsed by: {draft.parsed_by}</b><p>{draft.draft.place_name} · {draft.draft.headcount||"count missing"} people</p><button onClick={confirm}>Confirm report</button></div>}</div><div className="panel"><h3>Open reports</h3>{reports.map(r=><div className="report-row" key={r.id}><b>{r.place_name}</b><span>{r.headcount} people</span></div>)}</div></div></section>
}
function Resources({depots,teams}:{depots:Depot[],teams:Team[]}) { return <section className="content"><div className="grid"><div className="panel"><h3>Depots</h3>{depots.map(d=><div className="resource" key={d.id}><b>{d.name}</b><span>{d.kit_stock} kits</span></div>)}</div><div className="panel"><h3>Teams</h3>{teams.map(t=><div className="resource" key={t.id}><b>{t.name}</b><span>{t.capacity_kits} capacity · {t.status}</span></div>)}</div></div></section> }
function WhatIf({operationId,onGenerate}:{operationId:string,onGenerate:()=>void}) { const [temp,setTemp]=useState(4);const [shift,setShift]=useState(240);const [lam,setLam]=useState(2);return <section className="content panel"><h2>What-if</h2><label>Temperature <b>{temp}°C</b><input type="range" min="-10" max="15" value={temp} onChange={e=>setTemp(+e.target.value)}/></label><label>Shift <b>{shift} min</b><input type="range" min="60" max="480" value={shift} onChange={e=>setShift(+e.target.value)}/></label><label>Lambda <b>{lam}</b><input type="range" min="0" max="5" step=".1" value={lam} onChange={e=>setLam(+e.target.value)}/></label><button onClick={onGenerate}>Live re-plan</button></section> }
function Benchmark(){ return <section className="content"><div className="panel"><h2>Benchmark</h2><p>No benchmark has been run yet. Use <code>python -m eval.run_benchmark --quick</code>.</p></div></section> }
function Audit({operationId}:{operationId:string}){const audit=useQuery({queryKey:["audit",operationId],queryFn:()=>api<any>(`/operations/${operationId}/audit`)});return <section className="content"><div className="panel"><h2>Audit log</h2>{audit.data?.events?.map((e:any)=><div className="activity" key={e.id}><i/><span>{e.what}</span><b>{e.who}</b></div>)||<p>No approval events.</p>}</div></section>}
