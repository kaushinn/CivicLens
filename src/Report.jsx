import React,{useState,useEffect,useRef} from 'react';
import {api,Choices,categories,impacts} from './shared';
import {draft,VoiceNote} from './ResidentTools';
import {PlaceSearch} from './PlaceSearch';
import {MapView} from './MapView';
export function Report({track}){
  const [photo,setPhoto]=useState(null),[preview,setPreview]=useState(''),[stream,setStream]=useState(null);
  const [lat,setLat]=useState(''),[lon,setLon]=useState(''),[capture,setCapture]=useState(null);
  const [msg,setMsg]=useState(''),[busy,setBusy]=useState(false),[locating,setLocating]=useState(false),[id,setId]=useState('');
  const [step,setStep]=useState(1),[share,setShare]=useState(false);
  const [place,setPlace]=useState('');
  const key=useRef(crypto.randomUUID()),sending=useRef(false);
  const video=useRef(null),sequence=useRef(0);
  useEffect(()=>{if(stream&&video.current)video.current.srcObject=stream;return ()=>stream?.getTracks().forEach(t=>t.stop())},[stream]);
  useEffect(()=>{if(!photo){setPreview('');return}const url=URL.createObjectURL(photo);setPreview(url);return ()=>URL.revokeObjectURL(url)},[photo]);
  const [fields,setFields]=useState({category:categories[0],impact:impacts[0],note:'',reporter_name:'',reporter_phone:'',reporter_email:''});
  const [ready,setReady]=useState(false),[storage,setStorage]=useState(''),[online,setOnline]=useState(navigator.onLine);
  const received=useRef(false);
  const field=name=>({value:fields[name],onChange:e=>setFields({...fields,[name]:e.target.value})});
  useEffect(()=>{
    let live=true;
    draft('read').then(saved=>{
      if(!live||!saved)return;
      key.current=saved.key;setFields(saved.fields);setPhoto(saved.photo);setCapture(saved.capture);
      setLat(saved.lat);setLon(saved.lon);setPlace(saved.place);setShare(saved.share);setStep(saved.step);
      setStorage('Draft restored from this device.');
    }).catch(()=>{if(live)setStorage('Device storage unavailable.')}).finally(()=>{if(live)setReady(true)});
    const network=()=>setOnline(navigator.onLine);
    window.addEventListener('online',network);window.addEventListener('offline',network);
    return ()=>{live=false;window.removeEventListener('online',network);window.removeEventListener('offline',network)};
  },[]);
  useEffect(()=>{
    if(!ready||received.current||(!photo&&!fields.note))return;
    let live=true;
    draft('save',{key:key.current,photo,capture,lat,lon,fields,place,share,step}).then(()=>{
      if(live)setStorage('Saved on this device.');
    }).catch(()=>{if(live)setStorage('Could not save on this device. Keep this page open.')});
    return ()=>{live=false};
  },[ready,photo,capture,lat,lon,fields,place,share,step]);
  async function camera(){
    try{setStream(await navigator.mediaDevices.getUserMedia({video:{facingMode:{ideal:'environment'}},audio:false}));setMsg('')}
    catch{setMsg('Allow camera access on localhost or HTTPS, or choose an existing photo.')}
  }
  function snap(){
    const v=video.current;if(!v?.videoWidth)return;
    const canvas=document.createElement('canvas');canvas.width=v.videoWidth;canvas.height=v.videoHeight;
    canvas.getContext('2d').drawImage(v,0,0);
    const token=++sequence.current,time=new Date().toISOString();
    setPhoto(null);setPlace('');setCapture({time});setLat('');setLon('');setMsg('');setStream(null);
    canvas.toBlob(blob=>{if(token===sequence.current)setPhoto(blob)},'image/jpeg',.85);
    const fail=()=>{if(token===sequence.current){setLocating(false);setMsg('GPS unavailable. Choose the issue location on the map.')}};
    setLocating(true);
    if(!navigator.geolocation){fail();return}
    navigator.geolocation.getCurrentPosition(({coords})=>{
      if(token!==sequence.current)return;
      setCapture({time,lat:coords.latitude,lon:coords.longitude,accuracy:coords.accuracy});
      setLat(String(coords.latitude));setLon(String(coords.longitude));setLocating(false);
    },fail,{enableHighAccuracy:true,timeout:12000,maximumAge:0});
  }
  function upload(e){const file=e.target.files[0];
    if(file && (!['image/jpeg','image/png','image/webp'].includes(file.type)||file.size>9.9*1024*1024)){
      setMsg('Choose a JPG, PNG or WebP photo smaller than 10 MB.');e.target.value='';return
    }
    sequence.current++;setPlace('');setLocating(false);setStream(null);setCapture(null);setLat('');setLon('');setPhoto(e.target.files[0]||null);setMsg('Search for the place or tap its location on the map.')}
  async function submit(e){
    e.preventDefault();if(!photo){setMsg('Take or choose a photo first.');e.currentTarget.querySelector('input[type=file]').focus();return}
    if(lat===''||lon===''){setMsg('Choose a search result or tap the issue location on the map.');e.currentTarget.querySelector('input[type=search]')?.focus();return}
    if(step===1){setStream(null);setStep(2);setMsg('');window.scrollTo(0,0);return}
    if(sending.current)return; sending.current=true;setBusy(true);setMsg('');
    const data=new FormData(e.target);data.set('lat',lat);data.set('lon',lon);data.set('photo',photo,'report.jpg');data.set('request_key',key.current);
    if(capture){data.set('capture_time',capture.time);if(capture.lat!=null){data.set('accuracy',capture.accuracy);data.set('capture_lat',capture.lat);data.set('capture_lon',capture.lon)}}
    try{const r=await api('reports',{method:'POST',body:data});received.current=true;try{localStorage.setItem('civic-receipt-'+r.id,key.current)}catch{};setId(r.id);draft('clear').catch(()=>setMsg('Report saved. Device draft could not be cleared.'))}catch(err){setMsg(err.message)}finally{sending.current=false;setBusy(false)}
  }
  if(id)return <section><h2>Report received</h2><p>Save your tracking ID to check progress.</p><p><code>{id}</code></p><div className="actions"><button onClick={()=>track(id)}>Track this report →</button><button className="secondary" onClick={()=>navigator.clipboard.writeText(id).then(()=>setMsg("Copied."),()=>setMsg("Select and copy the ID above."))}>Copy ID</button></div><p role="status">{msg}</p></section>;
  if(!ready)return <p role="status">Opening your report…</p>;
  return <form onSubmit={submit}><div className="draft-state"><span role="status">{!online?'Offline · ':''}{storage}</span>{(photo||fields.note)&&<button type="button" className="textbtn" onClick={async()=>{if(window.confirm('Discard this device draft?')){await draft('clear');location.reload()}}}>Discard draft</button>}</div><div className="formheading"><small>New citizen report · Step {step} of 2</small><h1>{step===1?'Photo and location':'Details and review'}</h1><div className="stepmeter" aria-hidden="true"><i/><i className={step===2?'complete':''}/></div></div><div hidden={step!==1}><section><h2>Incident photo</h2><p>Take a photo at the scene to attach its GPS location.</p><div className="actions"><button type="button" onClick={stream?snap:camera}>{stream?'Capture photo':'Open camera'}</button></div>
  {stream&&<video ref={video} autoPlay playsInline muted/>}<label>Or choose a photo<input type="file" accept="image/jpeg,image/png,image/webp" onChange={upload}/></label><p role="status" className="msg">{msg}</p>{preview&&<img src={preview} alt="Selected incident"/>}</section>
  <section><h2>Issue location</h2><PlaceSearch disabled={locating} onPick={p=>{setPlace(p.label);setLat(p.lat);setLon(p.lon);setMsg('')}}/>
  <MapView lat={lat} lon={lon} edit={(y,x)=>{if(!locating){setLat(y);setLon(x);setPlace('');setMsg('')}}}/>
  <p role="status">{locating?'Finding photo location…':place|| (lat!=='' ? 'Issue pin selected' : 'Choose a place to set your pin.')}</p>
  {capture?.lat!=null&&<small>Original photo GPS saved · accuracy ±{Math.round(capture.accuracy)} m</small>}</section>
    <button type="submit" disabled={locating||step!==1}>Continue to details →</button></div>
  <fieldset className="stepfields" disabled={step!==2} hidden={step!==2}><button className="textbtn" type="button" onClick={()=>{setStep(1);setMsg('');window.scrollTo(0,0)}}>← Edit photo and location</button>
  <div className="reviewstrip">{preview&&<img src={preview} alt="Report preview"/>}<div><strong>Issue location</strong><small>{place||'Selected map pin'}</small></div></div>
  <section><h2>Incident details</h2><div className="grid"><Choices label="Issue category" name="category" {...field("category")} options={categories}/><Choices label="Observed impact" name="impact" {...field("impact")} options={impacts}/></div><label>Additional details (optional)<textarea name="note" {...field("note")} maxLength="1500"/></label><VoiceNote append={text=>setFields(prev=>({...prev,note:(prev.note+" "+text).trim().slice(0,1500)}))}/></section>
  <section className="reporter-form"><h2>About you</h2><p>You can report anonymously or share details so the municipal team can follow up.</p>
  <label className="contact-choice"><input type="checkbox" checked={share} onChange={e=>{setShare(e.target.checked);if(!e.target.checked)setFields({...fields,reporter_name:'',reporter_phone:'',reporter_email:''})}}/> Include my details with this report</label>
  {share&&<><input type="hidden" name="share_details" value="yes"/><label>Your name<input name="reporter_name" {...field("reporter_name")} required maxLength="100" autoComplete="name"/></label>
  <label>Phone number (optional)<input name="reporter_phone" {...field("reporter_phone")} type="tel" maxLength="32" autoComplete="tel"/></label>
  <label>Email (optional)<input name="reporter_email" {...field("reporter_email")} type="email" maxLength="254" autoComplete="email"/></label><small>These details are visible to municipal staff handling your case.</small></>}
  </section><button disabled={!online||busy||locating||step!==2}>{busy?'Submitting…':'Submit report'}</button></fieldset><p role="status" className="msg">{msg}</p></form>
}
