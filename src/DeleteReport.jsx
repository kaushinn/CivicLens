import React,{useRef,useState} from 'react';
import {api,json} from './shared';

export function DeleteReport({report,afterDelete}){
  const dialog=useRef(null);
  const [value,setValue]=useState(''),[busy,setBusy]=useState(false),[error,setError]=useState('');
  async function remove(e){
    e.preventDefault();
    if(busy||value.trim()!==report.id)return;
    setBusy(true);
    try{
      await api('reports/'+report.id,json('DELETE',{confirm_id:value.trim()}));
    }catch(err){setError(err.message);setBusy(false);return}
    dialog.current.close();
    await afterDelete();
  }
  return <><button type="button" className="delete-link" onClick={()=>{setValue('');setError('');dialog.current.showModal()}}>Delete report</button>
  <dialog ref={dialog} className="delete-dialog" aria-labelledby="delete-title" onCancel={e=>{if(busy)e.preventDefault()}}>
    <form onSubmit={remove}><h2 id="delete-title">Delete this report?</h2><p>This permanently removes the photos, updates and tracking page for <b>{report.category}</b>. Any linked cases keep their own records.</p>
    <label>Type <code>{report.id}</code> to confirm<input value={value} onChange={e=>setValue(e.target.value)} autoComplete="off" spellCheck={false}/></label>
    <p role="alert">{error}</p><div className="actions"><button type="button" className="secondary" disabled={busy} onClick={()=>dialog.current.close()}>Cancel</button><button className="delete-confirm" disabled={busy||value.trim()!==report.id}>{busy?'Deleting…':'Permanently delete'}</button></div></form>
  </dialog></>
}
