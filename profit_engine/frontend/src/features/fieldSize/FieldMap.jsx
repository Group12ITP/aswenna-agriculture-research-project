import { useEffect, useRef } from 'react';
import L from 'leaflet';
import 'leaflet/dist/leaflet.css';

const BASEMAPS = {
  satellite: {url:'https://services.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}', attribution:'Tiles &copy; <a href="https://www.esri.com/" target="_blank" rel="noopener noreferrer">Esri</a> — Esri, Maxar, Earthstar Geographics, and the GIS User Community', maxNativeZoom:19},
  streets: {url:'https://tile.openstreetmap.org/{z}/{x}/{y}.png', attribution:'&copy; <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener noreferrer">OpenStreetMap contributors</a>', maxNativeZoom:19}
};
export default function FieldMap({points,closed,layer,view,gps,sharedPoint,invalid,dispatch,onSelect,onMapStatus}) {
  const container=useRef(null), mapRef=useRef(null),boundaryLayer=useRef(null),latest=useRef({points,closed,dispatch,onSelect});
  useEffect(()=>{latest.current={points,closed,dispatch,onSelect};},[points,closed,dispatch,onSelect]);
  useEffect(()=>{
    const map=L.map(container.current,{center:[7.9,80.7],zoom:7,maxZoom:21,doubleClickZoom:false});
    mapRef.current=map;L.control.scale({imperial:false}).addTo(map);
    map.on('click',event=>{const state=latest.current;if(!state.closed)state.dispatch({type:'add',point:[event.latlng.lat,event.latlng.lng]});});
    const resize=new ResizeObserver(()=>map.invalidateSize());resize.observe(container.current);
    return ()=>{resize.disconnect();map.remove();mapRef.current=null;};
  },[]);
  useEffect(()=>{
    const map=mapRef.current;
    const config=BASEMAPS[layer];
    onMapStatus({loading:true,error:''});
    const tiles=L.tileLayer(config.url,{...config,maxZoom:21,keepBuffer:2}).addTo(map);
    const loaded=()=>onMapStatus(previous=>({...previous,loading:false}));
    const failed=()=>onMapStatus({loading:false,error:'Some map images could not load. Check your connection, try the other map layer, or zoom out.'});
    tiles.on('tileload',loaded);tiles.on('tileerror',failed);
    return ()=>{tiles.off();map.removeLayer(tiles);};
  },[layer,onMapStatus]);
  useEffect(()=>{
    const map=mapRef.current, group=L.layerGroup().addTo(map);
    const shape=points.length>=3?L.polygon(points,{color:invalid?'#fb7185':'#b8fb73',weight:3,fillOpacity:0.17,interactive:false}).addTo(group):L.polyline(points,{color:'#b8fb73',weight:3,interactive:false}).addTo(group);
    points.forEach((point,index)=>{
      const icon=L.divIcon({className:'fs-corner-marker',html:'<span>'+String(index+1)+'</span>',iconSize:[28,28],iconAnchor:[14,14]});
      const marker=L.marker(point,{icon,draggable:true,keyboard:true,title:'Corner '+(index+1),alt:'Corner '+(index+1)}).addTo(group);
      marker.on('click',event=>{L.DomEvent.stopPropagation(event);const state=latest.current;if(index===0&&!state.closed&&state.points.length>=3)state.dispatch({type:'finish'});state.onSelect(index);});
      marker.on('drag',()=>{const preview=[...latest.current.points];const position=marker.getLatLng();preview[index]=[position.lat,position.lng];shape.setLatLngs(preview);});
      marker.on('dragend',()=>{const pos=marker.getLatLng();latest.current.dispatch({type:'move',index,point:[pos.lat,pos.lng]});latest.current.onSelect(index);});
    });
    boundaryLayer.current=group;
    return ()=>{map.removeLayer(group);};
  },[points,closed,invalid]);
  useEffect(()=>{
    if(!view)return;
    const map=mapRef.current;
    if(view.bounds)map.fitBounds(view.bounds,{padding:[35,35],maxZoom:20});
    else map.setView(view.center,view.zoom??18);
  },[view]);
  useEffect(()=>{
    if(!gps)return;
    const map=mapRef.current,group=L.layerGroup().addTo(map);
    L.circle([gps.lat,gps.lon],{radius:gps.accuracy,color:'#67b7ff',weight:1,fillOpacity:0.12}).addTo(group);
    L.circleMarker([gps.lat,gps.lon],{radius:7,color:'white',weight:3,fillColor:'#1688ff',fillOpacity:1}).bindTooltip('Your location · accuracy ±'+Math.round(gps.accuracy)+' m').addTo(group);
    return ()=>map.removeLayer(group);
  },[gps]);
  useEffect(()=>{
    if(!sharedPoint)return;
    const map=mapRef.current;
    const marker=L.circleMarker(sharedPoint,{radius:8,color:'white',weight:3,fillColor:'#9333ea',fillOpacity:1}).bindTooltip('Shared location · verify against landmarks').addTo(map);
    return ()=>map.removeLayer(marker);
  },[sharedPoint]);
  return <div ref={container} className="fs-map" role="region" aria-label="Field boundary map. Click the map to add corners or enter their coordinates in the corner editor."/>;
}
