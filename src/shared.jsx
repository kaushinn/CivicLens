import React from 'react';
const categories=['Road damage','Electrical issue','Drainage','Waste','Streetlight','Other'];
const impacts=['Local inconvenience','Access blocked','Immediate danger'];
const statuses=['Submitted','Under review','Assigned','In progress','Resolved'];
const priorities=['Normal','High','Urgent'];
async function api(path,options){
  const res=await fetch('/api/'+path,options);
  const data=await res.json().catch(()=>({}));
  if(!res.ok) throw Object.assign(new Error(data.error||'Request failed. Please try again.'),{status:res.status});
  return data;
}
function json(method,data){return {method,headers:{'Content-Type':'application/json'},body:JSON.stringify(data)}}
function Choices({label,options,...props}){return <label>{label}<select {...props}>{options.map(s=><option key={s}>{s}</option>)}</select></label>}

export {api,json,Choices,categories,impacts,statuses,priorities};
