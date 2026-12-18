import React,{useState} from 'react';

export const views=[
  {label:'All reports',accept:()=>true},
  {label:'Unassigned',accept:r=>!r.assignee&&r.status!=='Resolved'},
  {label:'Urgent open',accept:r=>r.priority==='Urgent'&&r.status!=='Resolved'},
  {label:'Resolved',accept:r=>r.status==='Resolved'}
];

export function Register({rows,select}){
  const [sort,setSort]=useState('Priority');
  const ordered=Array.from(rows||[]);
  if(sort==='Newest first'||sort==='Oldest first'){
    const direction=sort==='Newest first'?-1:1;
    ordered.sort((a,b)=>direction*(Date.parse(a.created)-Date.parse(b.created)));
  }
  return <section className="ledger"><div className="ledger-title"><h2>Case register</h2><label>Sort <select value={sort} onChange={e=>setSort(e.target.value)}>{['Priority','Newest first','Oldest first'].map(s=><option key={s}>{s}</option>)}</select></label></div>
    <div className="ledger-scroll"><table><thead><tr><th>Incident</th><th>Priority</th><th>Status / team</th><th>Received</th></tr></thead>
    <tbody>{ordered.map(r=><tr key={r.id} onClick={()=>select(r.id)}>
      <td><div className="incidentcell"><img loading="lazy" src={'/api/reports/'+r.id+'/photo'} alt=""/><div><button className="case-name" onClick={e=>{e.stopPropagation();select(r.id)}}>{r.category}</button><small>{r.demo?'Demo · ':''}{r.id}</small></div></div></td>
      <td><span className={'prioritytext '+r.priority}>{r.priority}</span></td><td>{r.status}<small>{r.department||'Unassigned'}</small></td>
      <td><time dateTime={new Date(r.created).toISOString()}>{new Date(r.created).toLocaleDateString(undefined,{month:'short',day:'numeric'})}</time></td>
    </tr>)}</tbody></table>{!ordered.length&&<p className="empty">{rows?'No reports match this view.':'Loading reports…'}</p>}</div></section>
}
