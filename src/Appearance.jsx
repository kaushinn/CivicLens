import React,{useEffect,useState} from 'react';

export function ThemeSwitch({compact=false}){
  const [choice,setChoice]=useState(()=>localStorage.getItem('civic-appearance')||'system');
  const [system,setSystem]=useState(()=>matchMedia('(prefers-color-scheme: dark)').matches);
  const active=choice==='system'?(system?'dark':'light'):choice;
  useEffect(()=>{
    const media=matchMedia('(prefers-color-scheme: dark)');
    const change=e=>setSystem(e.matches);
    media.addEventListener('change',change);
    return ()=>media.removeEventListener('change',change);
  },[]);
  useEffect(()=>{document.documentElement.dataset.theme=active},[active]);
  function select(value){setChoice(value);localStorage.setItem('civic-appearance',value)}
  if(compact)return <label className="appearance-menu"><span>Appearance</span><select aria-label="Appearance" value={choice} onChange={e=>select(e.target.value)}>
    <option value="system">System</option><option value="light">Light</option><option value="dark">Dark</option></select></label>;
  return <div role="group" aria-label="Appearance" className="appearance-toggle">{['light','dark'].map(mode=>
    <button type="button" key={mode} aria-pressed={active===mode} onClick={()=>select(mode)}><span aria-hidden="true">{mode==='light'?'☀':'☾'}</span> {mode==='light'?'Light':'Dark'}</button>)}</div>
}
