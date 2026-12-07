import {Map,setWorkerUrl,setWorkerCount,NavigationControl} from "/map-vendor/maplibre-gl.mjs";
setWorkerUrl(location.origin+"/map-vendor/maplibre-gl-worker.mjs");setWorkerCount(1);
const empty=()=>({type:"FeatureCollection",features:[]});
const localStyle=()=>({version:8,sources:{},layers:[{id:"background",type:"background",paint:{"background-color":"#e8edf2"}}]});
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
    const map=new Map({container,style:localStyle(),center:[25,-28.5],zoom:4.4,minZoom:3.5,maxZoom:12,renderWorldCopies:false,prefetchZoomDelta:0,attributionControl:false,dragRotate:false,pitchWithRotate:false,maxBounds:[[15,-36],[34,-21]],transformRequest:url=>{
        const u=new URL(url,location.origin);if(u.origin!==location.origin||!u.pathname.startsWith("/map-provider/")&& !u.pathname.startsWith("/map-vendor/"))throw Error("Map resource held");return {url:u.href};
    }});
    map.addControl(new NavigationControl({showCompass:false}),"top-right");
    let facts={points:empty(),lines:empty()},active=false,disposed=false,failed=false,timer=null,styleReady=false;
    function invalidateRendered(){delete container.dataset.renderedKeys;delete container.dataset.renderedSelected;}
    function changeStyle(style){styleReady=false;invalidateRendered();delete container.dataset.points;map.setStyle(style,{diff:false});}
    function overlay(){
        if(disposed||!styleReady)return;
        invalidateRendered();
        if(!map.getSource("ops-points")){
            map.addSource("ops-points",{type:"geojson",data:facts.points});
            map.addSource("ops-lines",{type:"geojson",data:facts.lines});
            map.addLayer({id:"ops-lines",type:"line",source:"ops-lines",paint:{"line-color":"#b77820","line-width":2.5,"line-dasharray":[3,3]}});
            map.addLayer({id:"ops-points",type:"circle",source:"ops-points",paint:{"circle-radius":["case",["get","selected"],9,6],"circle-color":["case",["get","selected"],"#db8b20",["==",["get","kind"],"Facility"],"#155c98","#168579"],"circle-stroke-color":"#fff","circle-stroke-width":2}});
        }else{map.getSource("ops-points").setData(facts.points);map.getSource("ops-lines").setData(facts.lines);}
        container.dataset.points=String(facts.points.features.length);
    }
    function local(message){
        active=false;clearTimeout(timer);changeStyle(localStyle());status(message);
    }
    map.on("style.load",()=>{if(!disposed){styleReady=true;overlay();if(!active)status(failed?"Provider unavailable. Local geographic overlay; no basemap.":"Local geographic overlay; no basemap.");}});
    map.on("idle",()=>{
        if(disposed||!styleReady||!map.getLayer("ops-points"))return;
        const features=map.queryRenderedFeatures({layers:["ops-points"]});
        container.dataset.renderedKeys=JSON.stringify([...new Set(features.map(f=>f.properties.key))].sort());
        container.dataset.renderedSelected=JSON.stringify([...new Set(features.filter(f=>f.properties.selected===true).map(f=>f.properties.key))].sort());
        if(active&&map.areTilesLoaded()){clearTimeout(timer);status("OpenFreeMap basemap loaded. Fictional locations and scenario links.");}
    });
    map.on("error",()=>{if(active&&!failed&&!disposed){failed=true;local("Provider unavailable. Local geographic overlay; no basemap.");}});
    map.on("click",e=>{if(disposed||!map.getLayer("ops-points"))return;const features=map.queryRenderedFeatures(e.point,{layers:["ops-points"]});if(features.length)select(features[0].properties.key);});
    return {
        // isStyleLoaded() can be false while existing GeoJSON sources are processing.
        // Once the style-load event has installed the sources, setData is legal even then.
        // During a genuine style replacement keep the newest snapshot for style.load.
        update(points,lines){facts={points,lines};if(styleReady)overlay();},
        online(){if(disposed||active)return;failed=false;active=true;status("Loading OpenFreeMap…");changeStyle(onlineStyle());clearTimeout(timer);timer=setTimeout(()=>{if(active&&!disposed){failed=true;local("Provider timed out. Local geographic overlay; no basemap.");}},20000);},
        destroy(){disposed=true;clearTimeout(timer);map.remove();delete container.dataset.points;invalidateRendered();},
        reset(){map.fitBounds([[16.4,-34.9],[33.1,-22.1]],{padding:32,duration:0});}
    };
}
