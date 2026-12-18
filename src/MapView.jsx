import React,{useEffect,useRef,useState} from 'react';

const fallbackCenter=[21.19,81.34];
const levels=['Normal','High','Urgent'];
export function MapView({lat,lon,edit,rows,onSelect}){
  const host=useRef(null),map=useRef(null),layer=useRef(null),callbacks=useRef({});
  const bounds=useRef([]),previous=useRef(null);
  const [offline,setOffline]=useState(false);
  const [zoom,setZoom]=useState(12);
  callbacks.current={edit,onSelect};
  function fit(){
    if(bounds.current.length)map.current?.fitBounds(bounds.current,{padding:[32,32],maxZoom:16});
  }
  useEffect(()=>{
    const L=window.L;
    if(!L){setOffline(true);return}
    const view=L.map(host.current,{scrollWheelZoom:false,zoomControl:false}).setView(fallbackCenter,12);
    map.current=view;view.on('zoomend',()=>setZoom(view.getZoom()));
    L.control.zoom({position:'topright'}).addTo(view);
    L.control.scale({imperial:false}).addTo(view);
    L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png',{maxZoom:19,attribution:'© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'})
      .on('tileerror',()=>setOffline(true)).on('tileload',()=>setOffline(false)).addTo(view);
    layer.current=L.layerGroup().addTo(view);
    view.on('click',({latlng})=>callbacks.current.edit?.(latlng.lat.toFixed(6),latlng.lng.toFixed(6)));
    const observer=new ResizeObserver(()=>view.invalidateSize());observer.observe(host.current);
    return ()=>{observer.disconnect();view.remove();map.current=null};
  },[]);
  useEffect(()=>{
    const v=map.current,L=window.L;if(!v)return;
    const points=layer.current;
    if(rows){
      const signature=zoom+JSON.stringify(rows.map(r=>[r.id,r.lat,r.lon,r.category,r.priority,r.status]));
      if(signature===previous.current)return;
      previous.current=signature;
      const groups=new Map();
      for(const r of rows){
        if(!Number.isFinite(r.lat)||!Number.isFinite(r.lon))continue;
        const projected=v.project([r.lat,r.lon],zoom);
        const key=zoom>=17?r.lat+','+r.lon:Math.floor(projected.x/54)+','+Math.floor(projected.y/54);
        if(!groups.has(key))groups.set(key,[]);
        groups.get(key).push(r);
      }
      points.clearLayers();
      const positions=[];
      for(const group of groups.values()){
        const first=group[0],xy=[first.lat,first.lon];
        const rank=Math.max(0,...group.map(r=>levels.indexOf(r.priority)));
        const title=group.length===1?first.category+' · '+first.priority:group.length+' nearby reports';
        const marker=L.marker(xy,{title,alt:title,icon:L.divIcon({className:'incidentmarker',
          html:'<span class="pinface '+levels[rank]+'">'+(group.length>1?group.length:'•')+'</span>',iconSize:[28,28],iconAnchor:[14,26]})}).addTo(points);
        const label=document.createElement('span');label.textContent=title;marker.bindTooltip(label);
        if(group.length===1)marker.on('click',()=>callbacks.current.onSelect?.(first.id));
        else{
          const menu=document.createElement('div');menu.className='pinmenu';
          for(const r of group){
            const btn=document.createElement('button');btn.type='button';btn.textContent=r.category+' · '+r.priority+' · '+r.id;
            btn.onclick=()=>callbacks.current.onSelect?.(r.id);menu.append(btn);
          }
          marker.bindPopup(menu);
        }
      }
      positions.push(...rows.filter(r=>Number.isFinite(r.lat)&&Number.isFinite(r.lon)).map(r=>[r.lat,r.lon]));
      const changed=JSON.stringify(bounds.current)!==JSON.stringify(positions);
      bounds.current=positions;if(changed)fit();
    }else{
      points.clearLayers();
      if(lat===''||lon===''||lat==null||lon==null||Math.abs(lat)>90||Math.abs(lon)>180)return;
      const xy=[Number(lat),Number(lon)];
      L.marker(xy,{draggable:Boolean(edit)}).addTo(points).on('dragend',e=>{
        const pos=e.target.getLatLng();callbacks.current.edit?.(pos.lat.toFixed(6),pos.lng.toFixed(6));
      });v.setView(xy,Math.max(v.getZoom(),16));
    }
  },[lat,lon,rows,rows?zoom:null]);
  return <><div className="mapframe"><div className="map" ref={host} aria-label="Incident location map"/>{rows?.length>0&&<button type="button" className="fitmap" onClick={fit}>⌖ Fit reports</button>}</div>
    {offline&&<p role="status">Map tiles unavailable. Use the coordinates or report list.</p>}{edit&&<small>Tap the map or drag the pin to set the issue location.</small>}</>
}
