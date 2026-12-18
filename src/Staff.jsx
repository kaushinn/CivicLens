import React,{useCallback,useEffect,useRef,useState} from 'react';
import {api,json,categories,statuses,priorities} from './shared';
import {Register,views} from './Register';
import {IncidentPanel} from './Operations';
import {Case} from './Case';

function Admin({meta,reload}){
  const [msg,say]=useState(''),[off,choose]=useState(''),[dep,pick]=useState('');
  const officer=meta.officers.find(o=>String(o.id)===off),dept=meta.departments.find(d=>String(d.id)===dep);
  async function save(e,path){
    e.preventDefault();const f=e.currentTarget,data=Object.fromEntries(new FormData(f));
    if(path==='officers')data.active=data.active==='on';
    try{await api(path,json('POST',data));await reload();f.reset();choose('');pick('');say('Saved.')}catch(err){say(err.message)}
  }
  return <><h2>Teams & accounts</h2><section><h3>Departments</h3>
    <label>Manage department<select value={dep} onChange={e=>pick(e.target.value)}><option value="">New department</option>{meta.departments.map(d=><option key={d.id} value={d.id}>{d.name}</option>)}</select></label>
    <form key={'dep'+dep} onSubmit={e=>save(e,'departments')}><input type="hidden" name="id" value={dep}/><label>Department name<input required name="name" maxLength="80" defaultValue={dept?.name}/></label><button>Save department</button></form></section>
    <section><h3>Officer accounts</h3><label>Manage officer<select value={off} onChange={e=>choose(e.target.value)}><option value="">New officer</option>{meta.officers.map(o=><option key={o.id} value={o.id}>{o.username}{!o.active?' (inactive)':''}</option>)}</select></label>
    <form key={'off'+off} onSubmit={e=>save(e,'officers')}><input type="hidden" name="id" value={off}/><label>Username<input name="username" required defaultValue={officer?.username} maxLength="80"/></label>
    <label>Department<select name="department_id" defaultValue={officer?.department_id}>{meta.departments.map(d=><option key={d.id} value={d.id}>{d.name}</option>)}</select></label>
    <label>{off?'Reset password (optional)':'Initial password'}<input name="password" type="password" required={!off} minLength="10" autoComplete="new-password"/></label>
    <label><input type="checkbox" name="active" defaultChecked={officer?.active??true}/> Active account</label><button>Save account</button></form></section><p role="status">{msg}</p></>
}

function Filters({value,change,meta}){
  const field=(key,v)=>change({...value,[key]:v});
  return <div className="filters">
    {[['category','Category',categories],['priority','Priority',priorities],['status','Status',statuses]].map(([key,label,values])=><label key={key}>{label}<select value={value[key]||''} onChange={e=>field(key,e.target.value)}><option value="">All</option>{values.map(v=><option key={v}>{v}</option>)}</select></label>)}
    <label>Department<select value={value.department_id||''} onChange={e=>field('department_id',e.target.value)}><option value="">All</option>{meta.departments.map(d=><option key={d.id} value={d.id}>{d.name}</option>)}</select></label>
    {[['from','From'],['to','Through']].map(([key,label])=><label key={key}>{label}<input type="date" value={value[key]||''} onChange={e=>field(key,e.target.value)}/></label>)}</div>
}

function Analytics({stats,query}){
  if(!stats)return <p role="status">Loading analytics…</p>;
  const days=[...new Set([...Object.keys(stats.submitted),...Object.keys(stats.resolved)])].sort();
  return <><div className="metrics">{[['Open reports',stats.open],['Urgent unresolved',stats.urgent],['Median resolution',stats.median_hours==null?'—':stats.median_hours+' h']].map(([k,v])=><div key={k}><small>{k}</small><strong>{v}</strong></div>)}</div>
    <p>Counts use reports received in the selected period. Median time runs from submission to final resolution for closed reports with a recorded closure time.</p>
    <div className="grid">{[['Department',stats.departments],['Category',stats.categories]].map(([label,values])=><section key={label}><h3>Reports by {label.toLowerCase()}</h3>{Object.keys(values).length===0?<p>No reports in this period.</p>:Object.entries(values).map(([k,v])=><div className="statrow" key={k}><span>{k}</span><b>{v}</b></div>)}</section>)}</div>
    <section><h3>Daily activity</h3><small>Submissions and closure events on each UTC date. Reopened cases can have multiple closure events.</small><table><thead><tr><th>Date</th><th>Submitted</th><th>Resolved</th></tr></thead><tbody>{days.map(day=><tr key={day}><td>{day}</td><td>{stats.submitted[day]||0}</td><td>{stats.resolved[day]||0}</td></tr>)}</tbody></table>{!days.length&&<p>No activity in this period.</p>}</section>
    <a className="buttonlink" href={'/api/export?'+query}>↓ Export filtered reports (CSV)</a></>
}

export function Staff(){
  const [meta,setMeta]=useState(null),[ready,setReady]=useState(false),[msg,say]=useState(''),[page,go]=useState('Queue');
  const [filters,setFilters]=useState({}),[rows,setRows]=useState(null),[stats,setStats]=useState(null),[id,select]=useState('');
  const [view,setView]=useState('All reports');
  const visible=rows?.filter(views.find(v=>v.label===view).accept);
  const query=new URLSearchParams(Object.entries(filters).filter(([,v])=>v)).toString();
  const token=useRef(0);
  async function identity(){setMeta(await api('workspace'))}
  useEffect(()=>{identity().catch(e=>{if(e.status!==401)say(e.message)}).finally(()=>setReady(true))},[]);
  const refresh=useCallback(async()=>{
    const active=++token.current;
    try{
      const [list,summary]=await Promise.all([api('reports?'+query),page==='Analytics'?api('analytics?'+query):null]);
      if(active===token.current){setRows(list);setStats(summary);say('')}
    }catch(e){if(active===token.current){say(e.message);if(e.status===401)setMeta(null)}}
  },[query,page]);
  useEffect(()=>{if(!meta)return;setRows(null);setStats(null);refresh();return ()=>{token.current++}},[meta,refresh]);
  useEffect(()=>{if(meta && page!=='Teams'){const t=setInterval(()=>{if(!document.hidden)refresh()},4000);return ()=>clearInterval(t)}},[meta,refresh,page]);
  async function login(e){e.preventDefault();try{await api('login',json('POST',Object.fromEntries(new FormData(e.currentTarget))));await identity();say('')}catch(err){say(err.message)}}
  async function logout(){try{await api('logout',{method:'POST'});setMeta(null);select('');go('Queue');setRows(null);say('')}catch(e){say(e.message)}}
  if(!ready)return <p role="status">Opening workspace…</p>;
  if(!meta)return <section className="login"><h1>Municipal sign-in</h1><p>Access your department’s reports and assignments.</p><form onSubmit={login}><label>Username<input name="username" required autoComplete="username"/></label><label>Password<input type="password" name="password" autoComplete="current-password" required/></label><button>Sign in →</button></form><p role="status">{msg}</p></section>;
  const selected=rows?.find(r=>r.id===id);
  return <div className="workspace bureau"><aside className="sidebar"><span className="staffprofile"><span className="avatar">{meta.user.username.slice(0,1).toUpperCase()}</span><span><b>{meta.user.username}</b><small>{meta.user.role==='admin'?'Administrator':'Department officer'}</small></span></span>
    {['Queue','Map','Analytics',...(meta.user.role==='admin'?['Teams']:[])].map((p,i)=><button key={p} aria-current={page===p} onClick={()=>{go(p);select('')}}><span aria-hidden="true">{['▤','⌖','▥','⚙'][i]}</span>{p==='Queue'?'Casework':p==='Teams'?'Directory':p}</button>)}<button onClick={logout}>↗　Sign out</button></aside>
    <div className="surface"><div className="pagetitle"><h1>{page==='Teams'?'Administration':page==='Queue'?'Casework register':page==='Map'?'Incident map':'Service analytics'}</h1>{page!=='Teams'&&<button className="secondary" onClick={refresh}>↻ Refresh</button>}</div><p role="status">{msg}</p>
    {page==='Teams'?<Admin meta={meta} reload={identity}/>:<>
      {(page==='Queue'||page==='Map')&&!selected&&<div className="viewtabs" aria-label="Report views">{views.map(v=><button key={v.label} aria-pressed={view===v.label} onClick={()=>setView(v.label)}>{v.label}<span>{rows?rows.filter(v.accept).length:'…'}</span></button>)}</div>}
      {!selected&&<div className="deskbar"><label className="quicksearch"><span>Find reports</span><input type="search" placeholder="Tracking ID, incident or citizen note" value={filters.q||''} onChange={e=>setFilters({...filters,q:e.target.value})}/></label><a className="exportlink" href={'/api/export?'+query+'&view='+encodeURIComponent(page==='Analytics'?'All reports':view)}>Export CSV</a></div>}
      <details className="filterbox"><summary>Advanced filters{Object.values(filters).filter(Boolean).length>0?' · '+Object.values(filters).filter(Boolean).length+' active':''}</summary>
        <Filters value={filters} change={setFilters} meta={meta}/><button className="textbtn" onClick={()=>setFilters({})}>Clear filters</button></details>
      {page==='Analytics'?<Analytics stats={stats} query={query}/>:selected?
        <Case key={selected.id} row={selected} meta={meta} refresh={refresh} close={()=>select('')}/>:
        <div className={'operationgrid '+(page==='Map'?'mapfocus':'')}>
          <Register rows={visible} select={select}/>
          <IncidentPanel rows={visible} select={select} expanded={page==='Map'}/>
        </div>}
    </>}</div></div>
}
