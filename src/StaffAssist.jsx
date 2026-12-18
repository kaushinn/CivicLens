import React,{useEffect,useState} from 'react';
import {api,json} from './shared';

export function StaffAssist({id,related,onUse}){
  const [input,setInput]=useState(''),[result,setResult]=useState(''),[job,setJob]=useState(null),[waiting,setWaiting]=useState(false),[error,setError]=useState('');
  const root='reports/'+id+'/assist';
  useEffect(()=>{
    if(!job)return;
    let live=true,timer;
    async function poll(){
      try{
        const data=await api(root+'/'+job);
        if(!live)return;
        if(data.result){setResult(data.result);setWaiting(false);setJob(null);return}
        timer=setTimeout(poll,2200);
      }catch(e){if(live){setError(e.message);setWaiting(false);setJob(null)}}
    }
    poll();return ()=>{live=false;clearTimeout(timer)};
  },[job,root]);
  async function start(){
    setWaiting(true);setResult('');setError('');
    try{const response=await api(root,json('POST',{kind:related?'match':'draft',related,action:input}));setJob(response.id)}
    catch(e){setError(e.message);setWaiting(false)}
  }
  return <div className="staff-assist">{!related&&<label>Officer’s action for a public draft<textarea value={input} maxLength="1500" onChange={e=>setInput(e.target.value)} placeholder="What did the crew actually do?"/></label>}
    <button className="secondary" type="button" onClick={start} disabled={waiting||(!related&&!input.trim())}>{related?'Compare with local AI':'Draft public update'}</button>
    <small role="status">{waiting?'Queued for local AI…':error}</small>{result&&<><p>{result}</p>{onUse&&!result.startsWith('AI unavailable')&&<button type="button" className="secondary" onClick={()=>onUse(result)}>Use in public update</button>}</>}</div>
}
