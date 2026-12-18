import React,{useEffect,useState} from 'react';
import {api,Choices,json,priorities,statuses} from './shared';
import {PhotoPair} from './ResidentTools';
import {StaffAssist} from './StaffAssist';
import {DeleteReport} from './DeleteReport';
import {MapView} from './MapView';

export function Case({row,meta,refresh,close}){
  const [detail,setDetail]=useState(null),[msg,say]=useState(''),[busy,setBusy]=useState(false);
  const [dep,setDep]=useState(row.department_id||''),[person,setPerson]=useState(row.assignee||''),[status,setStatus]=useState(row.status);
  useEffect(()=>{setDep(row.department_id||'');setPerson(row.assignee||'');setStatus(row.status)},[row.department_id,row.assignee,row.status]);
  const [tab,setTab]=useState('Evidence'),[publicNote,setPublicNote]=useState('');
  async function load(){setDetail(await api('reports/'+row.id))}
  useEffect(()=>{let live=true;api('reports/'+row.id).then(d=>{if(live)setDetail(d)}).catch(e=>{if(live)say(e.message)});return ()=>{live=false}},[row.id,row.version,row.analysis_pending]);
  async function action(fn){setBusy(true);try{await fn();await load();await refresh();say('Changes saved.')}catch(e){say(e.message)}finally{setBusy(false)}}
  async function save(e){e.preventDefault();const form=e.currentTarget,data=new FormData(form);
    data.set('version',detail.version);data.set('department_id',dep);data.set('assignee',person);
    if(data.get('priority')===detail.priority && !data.has('confirm_priority'))data.delete('priority');
    await action(async()=>{await api('reports/'+row.id,{method:'PATCH',body:data});setPublicNote('');form.elements.internal_note.value='';});
  }
  if(!detail)return <section role="status">{msg||'Loading incident…'}</section>;
  const d=detail,eligible=meta.officers.filter(o=>o.active&&String(o.department_id)===String(dep));
  const next=statuses[statuses.indexOf(d.status)+1];
  return <section className="case"><div className="case-tools"><button className="textbtn" onClick={close}>← Back to register</button><button className="printcase secondary" onClick={()=>window.print()}>Print case sheet</button>{meta.user.role==='admin'&&<DeleteReport report={d} afterDelete={async()=>{close();await refresh()}}/>}</div><small>{d.demo?'Demo report · ':''}{d.id}</small><h2>{d.category}</h2>
    <div className="actions"><span className={'tag '+d.priority}>{d.priority} priority</span><span className="tag">{d.status}</span></div>
    <div className="casetabs" aria-label="Case sections">{['Evidence','Actions','Nearby reports','History'].map(t=><button type="button" aria-pressed={tab===t} key={t} onClick={()=>setTab(t)}>{t}</button>)}</div>
    <div className="case-evidence" hidden={tab!=='Evidence'}><img className="evidence" src={'/api/reports/'+d.id+'/photo'} alt="Submitted incident evidence"/>
    <p><b>Citizen account</b> · {d.note||'No additional note.'}</p><p>Reported impact · {d.impact}</p>
    {d.citizen_answer&&<p><b>Citizen reported</b> · {d.followup} — {d.citizen_answer}</p>}
    {d.has_completion&&<div><h3>Repair evidence</h3><PhotoPair before={'/api/reports/'+d.id+'/photo'} after={'/api/reports/'+d.id+'/completion'}/>
    <p><b>AI repair comparison</b> · {d.repair_pending?'Review pending':d.repair_review||'No comparison yet.'}</p>
    {!d.repair_pending&&<button type="button" className="secondary" disabled={busy} onClick={()=>action(()=>api('reports/'+d.id+'/assist',json('POST',{kind:'repair'})))}>Compare repair photos</button>}</div>}
    <div className="reporter-card"><h3>Reported by</h3>{d.reporter?.name?<><strong>{d.reporter.name}</strong><div className="actions">
      {d.reporter.phone&&<a href={'tel:'+d.reporter.phone.replace(/[^+0-9]/g,'')}>{d.reporter.phone}</a>}
      {d.reporter.email&&<a href={'mailto:'+d.reporter.email}>{d.reporter.email}</a>}
      </div></>:<p>No reporter details supplied.</p>}</div>
    <aside className="recommendation"><strong>{d.analysis}{!d.analysis_pending&&d.suggested_priority?' · '+d.suggested_priority:''}</strong><p>{d.description}</p>
    <p>{d.analysis_pending?'Initial priority comes from the reported impact.':d.priority_reason}</p>
    {!d.analysis_pending&&d.analysis?.startsWith('Impact rule')&&<button disabled={busy} onClick={()=>action(()=>api('reports/'+d.id+'/retry',{method:'POST'}))}>Retry AI review</button>}</aside>
    <MapView lat={d.lat} lon={d.lon}/><small>Issue pin · {d.lat}, {d.lon} · {d.capture_lat==null ? "Manual or legacy location" : d.lat===d.capture_lat && d.lon===d.capture_lon ? "Photo GPS" : "Manually adjusted"}</small><small>{d.capture_lat==null?'Location manually marked or unavailable on older report':'Photo GPS · '+d.capture_lat+', '+d.capture_lon+(d.capture_accuracy==null?'':' · ±'+Math.round(d.capture_accuracy)+' m')}{d.capture_time&&' · '+new Date(d.capture_time).toLocaleString()}</small>
    </div><div hidden={tab!=='Actions'}><h3>Case actions</h3>{d.suggested_team&&<aside className="recommendation"><b>AI suggests {d.suggested_team}</b><p>{d.team_reason}</p>{meta.user.role==='admin'&&meta.departments.some(team=>team.name===d.suggested_team)&&<button type="button" onClick={()=>{setDep(String(meta.departments.find(team=>team.name===d.suggested_team).id));setPerson('')}}>Use suggested department</button>}</aside>}
    <StaffAssist id={d.id} onUse={setPublicNote}/><form onSubmit={save}><div className="grid"><label>Department<select value={dep} disabled={meta.user.role!=='admin'} onChange={e=>{setDep(e.target.value);setPerson('')}}><option value="">Unassigned</option>{meta.departments.map(x=><option value={x.id} key={x.id}>{x.name}</option>)}</select></label>
    <label>Assigned officer<select value={person} onChange={e=>setPerson(e.target.value)}><option value="">Unassigned</option>{eligible.map(o=><option value={o.id} key={o.id}>{o.username}</option>)}</select></label>
    <Choices label="Operational priority" name="priority" options={priorities} key={d.priority} defaultValue={d.priority}/>
    <Choices label="Status" name="status" value={status} onChange={e=>setStatus(e.target.value)} options={[d.status,next||(d.status==='Resolved'?'Under review':null)].filter(Boolean)}/></div>
    <label>{status==='Resolved'&&d.status!=='Resolved'?'Public resolution summary':d.status==='Resolved'&&status!==d.status?'Public reopening reason':'Public update'}<textarea value={publicNote} onChange={e=>setPublicNote(e.target.value)} name="public_note" required={status!==d.status&&(status==='Resolved'||d.status==='Resolved')} maxLength="2000"/></label>
    {status==='Resolved'&&d.status!==status&&<><label>Public completion photo (optional)<input type="file" name="completion" accept="image/jpeg,image/png,image/webp"/></label><label><input type="checkbox" name="approve_pair" value="yes"/> I reviewed both photos and approve showing the original alongside the completion photo on public tracking.</label></>}
    <label><input type="checkbox" name="confirm_priority"/> Confirm this priority as the officer’s decision</label><label>Internal note<textarea name="internal_note" maxLength="2000"/></label><button disabled={busy}>Save case update</button></form>
    </div><p role="status">{msg}</p><div hidden={tab!=='Nearby reports'}><h3>Nearby matching reports</h3><small>Same category within 150 m and seven days. Ranked by photo appearance when available.</small>
    {!d.duplicates.length&&!d.links.length&&<p>No nearby matches.</p>}{d.duplicates.filter(m=>!d.links.includes(m.id)).map(m=><article className="nearby-match" key={m.id}><b>{m.id}</b> · {m.meters} m <small>{m.embedding_distance!=null?"Visual feature match":m.content_distance!=null?"AI visual features":m.visual_distance!=null?"Appearance match":"Location match"}</small>
      <div className="match-photos"><img src={'/api/reports/'+d.id+'/photo'} alt="Current report"/><img src={'/api/reports/'+m.id+'/photo'} alt={'Nearby report '+m.id}/></div>
      <StaffAssist id={d.id} related={m.id}/><button disabled={busy} className="secondary" onClick={()=>action(()=>api('reports/'+d.id+'/link',json('POST',{id:m.id})))}>Confirm duplicate link</button></article>)}{d.links.map(id=><p key={id}>Linked · {id}</p>)}
    </div><div className="case-history" hidden={tab!=='History'}><h3>Case history</h3><ol className="timeline">{d.history.map((h,i)=><li key={i}><small>{h.public?'Public':'Internal'} · {h.actor||'System'} · {new Date(h.at).toLocaleString()}</small><p>{h.body}</p></li>)}</ol></div></section>
}
