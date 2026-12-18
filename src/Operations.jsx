import React from 'react';
import {MapView} from './MapView';

export function Summary({rows}){
  const cards=[
    ['Total reports',rows?.length,'all'],
    ['Awaiting review',rows?.filter(r=>['Submitted','Under review'].includes(r.status)).length,'review'],
    ['Urgent open',rows?.filter(r=>r.priority==='Urgent'&&r.status!=='Resolved').length,'urgent'],
    ['Resolved',rows?.filter(r=>r.status==='Resolved').length,'closed']
  ];
  return <div className="summary">{cards.map(([label,value,tone])=><div key={label} className={'summary-cell '+tone}><small>{label}</small><strong>{value??'—'}</strong></div>)}</div>
}
export function IncidentPanel({rows,select,expanded}){
  return <section className={'atlas panel '+(expanded?'expanded':'')}><div className="paneltitle"><h2>Incident map</h2><small>{rows?rows.filter(r=>Number.isFinite(r.lat)&&Number.isFinite(r.lon)).length+' located':'Loading…'}</small></div>
    <MapView rows={rows||[]} onSelect={select}/><div className="legend" aria-label="Priority legend">{['Normal','High','Urgent'].map(p=><span key={p}><i className={p}/>{p}</span>)}</div></section>
}
export function ReportList({rows,select}){
  return <section className="register panel"><div className="paneltitle"><h2>Report register</h2><small>{rows?rows.length+' matching':'Loading…'}</small></div>
  {rows&&rows.length===0?<p className="empty">No matching reports. Try clearing a filter.</p>:<div className="registerrows">{rows?.map(r=><button className="reportrow" key={r.id} onClick={()=>select(r.id)}>
    <span className={'priorityline '+r.priority}/><span className="rowbody"><span className="rowtop"><b>{r.category}</b><span className={'tag '+r.priority}>{r.priority}</span></span>
    <span className="rowstatus">{r.status} · {r.department||'Unassigned'}</span><small>{r.demo?'Demo · ':''}{r.id} · {new Date(r.created).toLocaleDateString(undefined,{month:'short',day:'numeric'})}</small></span><span aria-hidden="true">›</span></button>)}</div>}</section>
}
