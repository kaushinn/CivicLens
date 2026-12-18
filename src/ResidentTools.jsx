import React,{useEffect,useRef,useState} from 'react';

let opening;
function database(){
  if(!opening)opening=new Promise((resolve,reject)=>{
    const request=indexedDB.open('civiclens-resident',1);
    request.onupgradeneeded=()=>request.result.createObjectStore('draft');
    request.onsuccess=()=>resolve(request.result);request.onerror=()=>reject(request.error);
  });
  return opening;
}
export async function draft(action,value){
  const db=await database();
  return new Promise((resolve,reject)=>{
    const tx=db.transaction('draft',action==='read'?'readonly':'readwrite');
    const store=tx.objectStore('draft');
    const request=action==='read'?store.get('current'):action==='save'?store.put(value,'current'):store.delete('current');
    tx.oncomplete=()=>resolve(request.result);tx.onabort=()=>reject(tx.error);
  });
}

export function VoiceNote({append}){
  const [lang,setLang]=useState('en-IN'),[running,setRunning]=useState(false),[msg,setMsg]=useState('');
  const engine=useRef(null);
  useEffect(()=>()=>{if(engine.current){engine.current.onresult=null;engine.current.onend=null;engine.current.onerror=null;engine.current.abort()}},[]);
  function listen(){
    if(running){engine.current.stop();return}
    const Speech=window.SpeechRecognition||window.webkitSpeechRecognition;
    if(!Speech){setMsg('Dictation is unavailable in this browser. Type your note or use keyboard dictation.');return}
    const recognition=new Speech();engine.current=recognition;recognition.lang=lang;
    recognition.onresult=e=>{append(e.results[0][0].transcript);setMsg('Review the transcript before submitting.')};
    recognition.onerror=e=>setMsg(e.error==='not-allowed'?'Microphone permission was denied. You can type your note.':'Dictation interrupted. Try again or type your note.');
    recognition.onend=()=>setRunning(false);
    try{recognition.start();setMsg('Listening…');setRunning(true)}catch{setMsg('Microphone unavailable.')}
  }
  return <div className="voice"><label>Dictation language<select value={lang} disabled={running} onChange={e=>setLang(e.target.value)}><option value="en-IN">English</option><option value="hi-IN">हिन्दी</option></select></label>
    <button type="button" className="secondary" onClick={listen}>{running?'Stop listening':'Dictate note'}</button><small>Uses your browser’s speech service.</small><small role="status">{msg}</small></div>
}

export function PhotoPair({before,after}){
  const [amount,setAmount]=useState(50);
  return <figure className="photo-pair"><div><img src={after} alt="After the repair"/><img className="pair-before" src={before} alt="Before the repair" style={{clipPath:'inset(0 '+(100-amount)+'% 0 0)'}}/><i style={{left:amount+'%'}}/></div>
    <label>Before / after comparison<input type="range" min="0" max="100" value={amount} aria-valuetext={amount+' percent before photo'} onChange={e=>setAmount(Number(e.target.value))}/></label><small>Move the slider right to reveal the original photo.</small></figure>
}
