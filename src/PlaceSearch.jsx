import React,{useState,useRef,useEffect} from 'react';
import {api} from './shared';

export function PlaceSearch({disabled,onPick}){
  const [query,setQuery]=useState(''),[results,setResults]=useState([]),[message,say]=useState('');
  const current=useRef(null);
  function cancel(){current.current?.abort();current.current=null}
  useEffect(()=>()=>cancel(),[]);
  useEffect(()=>{if(disabled){cancel();setResults([]);say('')}},[disabled]);
  async function find(){
    cancel();setResults([]);
    if(query.trim().length<2){say('Enter at least two characters.');return}
    const controller=new AbortController();current.current=controller;say('Searching…');
    try{
      const found=await api('places?q='+encodeURIComponent(query.trim()),{signal:controller.signal});
      if(current.current!==controller)return;
      setResults(found);say(found.length?'Choose a result to place the pin.':'No places found. Add the city name or tap the map.');
    }catch(e){if(!controller.signal.aborted)say(e.message)}
  }
  return <><label>Search for a place<input type="search" enterKeyHint="search" maxLength="160" value={query}
    disabled={disabled} placeholder="Street, landmark or area, e.g. Nehru Nagar, Bhilai"
    onChange={e=>{cancel();setQuery(e.target.value);setResults([]);say('')}}
    onKeyDown={e=>{if(e.key==='Enter'){e.preventDefault();find()}}}/></label>
    <button type="button" className="secondary" disabled={disabled} onClick={find}>Search places</button>
    <p role="status">{message}</p>
    {results.length>0&&<ul className="place-results">{results.map((p,i)=><li key={i}><button type="button" onClick={()=>{onPick(p);setQuery(p.label);setResults([]);say('')}}>{p.label}</button></li>)}</ul>}
    <small>Place search by Photon · © OpenStreetMap contributors</small></>
}
