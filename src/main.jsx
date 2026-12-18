import React,{useState,useEffect} from 'react';
import {createRoot} from 'react-dom/client';
import {PhotoPair} from './ResidentTools';
import {Report} from './Report';
import {ThemeSwitch} from './Appearance';
import {Staff} from './Staff';
import {api} from './shared';

function readTracking(id){
  let receipt;
  try{receipt=localStorage.getItem('civic-receipt-'+id.toUpperCase())}catch{}
  return api('track/'+encodeURIComponent(id),receipt?{headers:{'X-Civic-Receipt':receipt}}:{});
}
function Track({initial}){
  const [id,setId]=useState(initial),[report,setReport]=useState(null),[message,say]=useState('');
  const [answer,setAnswer]=useState(''),[questionBusy,setQuestionBusy]=useState(false);
  const request=React.useRef(0);
  async function lookup(value){
    const token=++request.current;setAnswer('');
    setReport(null);say('Finding report…');
    try{const data=await readTracking(value.trim());if(request.current===token){setReport(data);say('')}}catch(e){if(request.current===token)say(e.message)}
  }
  useEffect(()=>{if(initial)lookup(initial)},[initial]);
  useEffect(()=>{
    if(!report?.id)return;
    let live=true,inflight=false;
    const load=async()=>{if(document.hidden||inflight)return;inflight=true;try{const data=await readTracking(report.id);if(live){setReport(data);say('')}}catch(e){if(live){say(e.message);if(e.status===404)setReport(null)}}finally{inflight=false}};
    const timer=setInterval(load,4000);document.addEventListener('visibilitychange',load);
    return ()=>{live=false;clearInterval(timer);document.removeEventListener('visibilitychange',load)};
  },[report?.id]);
  async function reply(){
    setQuestionBusy(true);
    try{await api('track/'+report.id+'/answer',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({answer,receipt:localStorage.getItem('civic-receipt-'+report.id)})});setReport({...report,answered:true});setAnswer('');say('Answer sent to municipal staff.')}catch(e){say(e.message)}finally{setQuestionBusy(false)}
  }
  return <><h1>Track a report</h1><section><form onSubmit={e=>{e.preventDefault();lookup(id)}}>
    <label>Tracking ID<input required placeholder="CL-…" value={id} onChange={e=>setId(e.target.value)}/></label><button>Check progress →</button>
  </form><p role="status">{message}</p></section>{report&&<section><small>{report.demo?'Demo report · ':''}{report.id}</small>
    <h2>{report.category}</h2><span className="tag">{report.status}</span><p>{report.department||'Awaiting department assignment'}</p>
    {report.followup&&!report.answered&&report.status!=='Resolved'&&<section><h3>Optional follow-up</h3><label>{report.followup}<textarea maxLength="500" value={answer} onChange={e=>setAnswer(e.target.value)}/></label><button disabled={questionBusy||!answer.trim()} onClick={reply}>Send answer</button></section>}
    <h3>Public timeline</h3><ol className="timeline">{report.timeline.map((e,i)=><li key={i}><small>{new Date(e.at).toLocaleString()}</small><p>{e.body}</p></li>)}</ol>
    {report.resolution&&<p><b>Resolution</b> · {report.resolution}</p>}{report.public_pair?<PhotoPair before={'/api/track/'+report.id+'/before'} after={'/api/track/'+report.id+'/completion'}/>:report.has_photo&&<img src={'/api/track/'+report.id+'/completion'} alt="Completed municipal work"/>}</section>}</>
}

function CitizenPortal(){
  const [page,go]=useState('Home'),[id,setId]=useState('');
  function navigate(p){go(p);window.scrollTo(0,0)}
  function track(value){setId(value);navigate('Track')}
  return <><header><button className="brand" onClick={()=>navigate('Home')}><span className="logo" aria-hidden="true">◉</span>CivicLens</button>
    <nav>{['Report','Track'].map(p=><button key={p} aria-current={page===p} onClick={()=>{if(p==='Track')setId('');navigate(p)}}>{p}</button>)}<ThemeSwitch compact/></nav></header>
    <main>{page==='Home'?<><div className="resident-intro"><small>Citizen services</small><h1>Report a neighbourhood issue</h1><p>Send a photograph and location to the municipal team responsible for the repair.</p></div>
      <div className="resident-tools"><button className="resident-action" onClick={()=>navigate('Report')}><span><b>File a report</b><small>Roads, streetlights, drainage and waste</small></span><span aria-hidden="true">→</span></button>
      <button className="resident-action" onClick={()=>track('')}><span><b>Check a report</b><small>Follow the response with your tracking ID</small></span><span aria-hidden="true">→</span></button></div></>:
    page==='Report'?<Report track={track}/>:<Track initial={id}/>}</main></>
}
function MunicipalPortal(){
  return <><header><strong className="brand"><span className="logo" aria-hidden="true">◉</span>CivicLens</strong><span className="portalname">Municipal workspace</span><ThemeSwitch/></header><main className="wide"><Staff/></main></>;
}
const citizen = window.location.pathname.replace(/\/$/, '') === '/citizen';
document.title = citizen ? 'CivicLens · Citizen reporting' : 'CivicLens · Municipal workspace';
if(citizen && 'serviceWorker' in navigator)navigator.serviceWorker.register('/citizen-worker.js',{scope:'/citizen'}).catch(()=>{});
createRoot(document.getElementById('root')).render(citizen ? <CitizenPortal/> : <MunicipalPortal/>);
