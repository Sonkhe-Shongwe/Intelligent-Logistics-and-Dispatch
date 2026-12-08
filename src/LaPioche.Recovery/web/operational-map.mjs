import {Map,setWorkerUrl,setWorkerCount,NavigationControl} from "/map-vendor/maplibre-gl.mjs";
setWorkerUrl(location.origin+"/map-vendor/maplibre-gl-worker.mjs");setWorkerCount(1);
const empty=()=>({type:"FeatureCollection",features:[]});
// Exact structural comparison of fresh JSON-shaped overlay facts; order matters.
// Do not use a hash, rounded coordinate, or display label as an identity.
function sameOverlay(a,b){
    if(Object.is(a,b))return true;
    if(!a||!b||typeof a!=="object"||typeof b!=="object"||Array.isArray(a)!==Array.isArray(b))return false;
    if(Array.isArray(a))return a.length===b.length&&a.every((v,i)=>sameOverlay(v,b[i]));
    const keys=Object.keys(a);
    return keys.length===Object.keys(b).length&&keys.every(k=>Object.hasOwn(b,k)&&sameOverlay(a[k],b[k]));
}
// Mathematical latitude/longitude reference only. No invented borders, roads or external requests.
function localStyle(){
    const features=[];
    for(let lon=16;lon<=34;lon+=2)features.push({type:"Feature",properties:{},geometry:{type:"LineString",coordinates:[[lon,-36],[lon,-20]]}});
    for(let lat=-36;lat<=-20;lat+=2)features.push({type:"Feature",properties:{},geometry:{type:"LineString",coordinates:[[16,lat],[34,lat]]}});
    return {version:8,sources:{"coordinate-grid":{type:"geojson",data:{type:"FeatureCollection",features}}},layers:[{id:"background",type:"background",paint:{"background-color":"#e8edf2"}},{id:"coordinate-grid",type:"line",source:"coordinate-grid",paint:{"line-color":"#a7b9c7","line-width":0.8,"line-opacity":0.55}}]};
}
const source="basemap";
const layer=(id,type,sourceLayer,paint,extra={})=>({id,type,source,"source-layer":sourceLayer,paint,...extra});
function onlineStyle(){return {version:8,glyphs:location.origin+"/map-provider/fonts/{fontstack}/{range}.pbf",sources:{[source]:{type:"vector",url:location.origin+"/map-provider/planet"}},layers:[
    {id:"background",type:"background",paint:{"background-color":"#f4f1e9"}},
    layer("water","fill","water",{"fill-color":"#b4d7e7"}),
    layer("landcover","fill","landcover",{"fill-color":"#d7e7cf","fill-opacity":0.6}),
    layer("landuse","fill","landuse",{"fill-color":"#e2e4d5","fill-opacity":0.5}),
    layer("waterway","line","waterway",{"line-color":"#a1c7dd","line-width":1}),
    layer("boundary","line","boundary",{"line-color":"#8b8a83","line-width":1.2,"line-dasharray":[3,2]}),
    layer("roads","line","transportation",{"line-color":"#fafafa","line-width":["interpolate",["linear"],["zoom"],5,0.6,12,2.4]}),
    layer("major","line","transportation",{"line-color":"#cfa46e","line-width":["interpolate",["linear"],["zoom"],5,0.7,12,2.5]},{filter:["match",["get","class"],["motorway","trunk","primary"],true,false]}),
    layer("places","symbol","place",{"text-color":"#30465b","text-halo-color":"#fff","text-halo-width":1.5},{layout:{"text-field":["coalesce",["get","name:en"],["get","name"],""],"text-font":["Noto Sans Regular"],"text-size":["interpolate",["linear"],["zoom"],4,10,10,14]},filter:["match",["get","class"],["city","town","village","state","country"],true,false]})
]};}
export function createOperationalMap(container,status,select){
    const map=new Map({container,style:localStyle(),center:[25,-28.5],zoom:4.4,minZoom:2.5,maxZoom:12,renderWorldCopies:false,prefetchZoomDelta:0,attributionControl:false,dragRotate:false,pitchWithRotate:false,transformRequest:url=>{
        const u=new URL(url,location.origin);if(u.origin!==location.origin||!u.pathname.startsWith("/map-provider/")&& !u.pathname.startsWith("/map-vendor/"))throw Error("Map resource held");return {url:u.href};
    }});
    map.addControl(new NavigationControl({showCompass:false}),"top-right");
    let facts={points:empty(),lines:empty()},active=false,disposed=false,failed=false,timer=null,styleReady=false;
    let revision=0,submitted=-1,settled=-1,frame=null,submittedPoints=null,submittedLines=null;
    let pointWrites=0,lineWrites=0;
    function recordWrites(){container.dataset.pointWrites=String(pointWrites);container.dataset.lineWrites=String(lineWrites);}
    function invalidateRendered(){delete container.dataset.renderedKeys;delete container.dataset.renderedSelected;delete container.dataset.renderedRevision;delete container.dataset.renderedJourney;}
    function cancelFrame(){if(frame!==null){cancelAnimationFrame(frame);frame=null;}}
    function changeStyle(style){cancelFrame();styleReady=false;submitted=-1;settled=-1;submittedPoints=null;submittedLines=null;invalidateRendered();delete container.dataset.points;map.setStyle(style,{diff:false});}
    function schedule(){if(disposed||!styleReady||frame!==null||submitted!==settled||submitted===revision)return;
        frame=requestAnimationFrame(()=>{frame=null;overlay();});}
    function overlay(){
        if(disposed||!styleReady||submitted!==settled||submitted===revision)return;
        invalidateRendered();
        submitted=revision;
        container.dataset.submittedRevision=String(submitted);
        if(!map.getSource("ops-points")){
            map.addSource("ops-points",{type:"geojson",data:facts.points});
            map.addSource("ops-lines",{type:"geojson",data:facts.lines});
            map.addLayer({id:"ops-lines",type:"line",source:"ops-lines",paint:{"line-color":"#b77820","line-width":2.5,"line-dasharray":[3,3]}});
            map.addLayer({id:"ops-points",type:"circle",source:"ops-points",paint:{"circle-radius":["case",["get","selected"],9,6],"circle-color":["case",["==",["get","paused"],true],"#e1a128",["==",["get","kind"],"Facility"],"#155c98",["==",["get","kind"],"Journey"],"#7058ae","#168579"],"circle-stroke-color":["case",["get","selected"],"#172e4d","#fff"],"circle-stroke-width":["case",["get","selected"],3,2]}});
            pointWrites++;lineWrites++;
        }else{
            const pointsChanged=!sameOverlay(submittedPoints,facts.points),linesChanged=!sameOverlay(submittedLines,facts.lines);
            // A coalesced revision can return to the last submitted facts. A point
            // submission in that rare case preserves the existing idle acknowledgement.
            if(pointsChanged||!linesChanged){map.getSource("ops-points").setData(facts.points);pointWrites++;}
            if(linesChanged){map.getSource("ops-lines").setData(facts.lines);lineWrites++;}
        }
        submittedPoints=facts.points;submittedLines=facts.lines;recordWrites();
        container.dataset.points=String(facts.points.features.length);
    }
    function local(message){
        active=false;clearTimeout(timer);changeStyle(localStyle());status(message);
    }
    map.on("style.load",()=>{if(!disposed){container.dataset.coordinateGrid=String(!!map.getLayer("coordinate-grid"));styleReady=true;overlay();if(!active)status(failed?"Provider unavailable. Local geographic overlay; no basemap.":"Local geographic overlay; no basemap.");}});
    map.on("idle",()=>{
        if(disposed||!styleReady||!map.getLayer("ops-points"))return;
        settled=submitted;
        if(revision!==submitted){overlay();return;}
        const features=map.queryRenderedFeatures({layers:["ops-points"]});
        container.dataset.renderedKeys=JSON.stringify([...new Set(features.map(f=>f.properties.key))].sort());
        container.dataset.renderedSelected=JSON.stringify([...new Set(features.filter(f=>f.properties.selected===true).map(f=>f.properties.key))].sort());
        const selectedJourney=features.find(f=>f.properties.kind==="Journey"&&f.properties.selected===true);
        if(selectedJourney){const p=selectedJourney.properties;container.dataset.renderedJourney=JSON.stringify({key:p.key,tick:p.tick,movingMinutes:p.movingMinutes,vehicle:p.vehicle,assignment:p.assignment,paused:p.paused,lon:p.lon,lat:p.lat,geometry:selectedJourney.geometry.coordinates});}
        else delete container.dataset.renderedJourney;
        container.dataset.renderedRevision=String(settled);
        const bounds=map.getBounds();
        container.dataset.viewport=JSON.stringify([bounds.getWest(),bounds.getSouth(),bounds.getEast(),bounds.getNorth()].map(n=>Math.round(n*100)/100));
        if(active&&map.areTilesLoaded()){clearTimeout(timer);status("OpenFreeMap basemap loaded. Fictional locations and scenario links.");}
    });
    map.on("error",()=>{if(active&&!failed&&!disposed){failed=true;local("Provider unavailable. Local geographic overlay; no basemap.");}});
    map.on("click",e=>{if(disposed||!map.getLayer("ops-points"))return;const features=map.queryRenderedFeatures(e.point,{layers:["ops-points"]});if(features.length)select(features[0].properties.key);});
    return {
        // Keep only the newest requested snapshot. Do not overlap source writes;
        // idle acknowledges the submitted revision and drains any newer request.
        update(points,lines){if(disposed)return;if(revision>0&&sameOverlay(facts.points,points)&&sameOverlay(facts.lines,lines))return;facts={points,lines};revision++;container.dataset.requestedRevision=String(revision);invalidateRendered();schedule();},
        online(){if(disposed||active)return;failed=false;active=true;status("Loading OpenFreeMap…");changeStyle(onlineStyle());clearTimeout(timer);timer=setTimeout(()=>{if(active&&!disposed){failed=true;local("Provider timed out. Local geographic overlay; no basemap.");}},20000);},
        destroy(){disposed=true;clearTimeout(timer);cancelFrame();map.remove();submittedPoints=null;submittedLines=null;facts={points:empty(),lines:empty()};for(const key of ["points","requestedRevision","submittedRevision","viewport","coordinateGrid","pointWrites","lineWrites"])delete container.dataset[key];invalidateRendered();},
        reset(){map.fitBounds([[16.4,-34.9],[33.1,-22.1]],{padding:32,duration:0});}
    };
}
