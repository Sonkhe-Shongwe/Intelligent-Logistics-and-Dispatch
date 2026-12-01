import {Map, setWorkerUrl, setWorkerCount} from './maplibre-gl.mjs';
setWorkerUrl(location.origin+'/maplibre-gl-worker.mjs');setWorkerCount(1);
const by=id=>document.getElementById(id);
const assets=Array.from({length:150},(_,i)=>({type:'Feature',id:i,properties:{id:i,active:i%2===0},geometry:{type:'Point',coordinates:[28+(i%15-7)*.025,-26+(Math.floor(i/15)-4.5)*.025]}}));
const routes=Array.from({length:100},(_,i)=>({type:'Feature',id:i,properties:{id:i},geometry:{type:'LineString',coordinates:[assets[i].geometry.coordinates,assets[i+15].geometry.coordinates]}}));
const collection=features=>({type:'FeatureCollection',features});
let filter=false,selected=null,unavailable=false,ready=false,errors=[],actions=[],mapClickCount=0;
const status=()=>by('status').textContent=unavailable?'Geography unavailable (synthetic outage)':ready?'Synthetic map ready':'Loading';
const ids=()=>assets.filter(x=>!filter||x.properties.active).map(x=>x.id);
const glCanvas=document.createElement('canvas');
const gl=glCanvas.getContext('webgl2');const capability={webgl2:!!gl};
if(gl){const ext=gl.getExtension('WEBGL_debug_renderer_info');capability.renderer=ext?String(gl.getParameter(ext.UNMASKED_RENDERER_WEBGL)).slice(0,180):'Unavailable';gl.getExtension('WEBGL_lose_context')?.loseContext();}
const map=new Map({container:'map',center:[28,-26],zoom:9,attributionControl:false,style:{version:8,sources:{assets:{type:'geojson',data:collection(assets)},routes:{type:'geojson',data:collection(routes)}},layers:[{id:'background',type:'background',paint:{'background-color':'#edf3f7'}},{id:'routes',type:'line',source:'routes',paint:{'line-color':'#789bb8','line-width':2}},{id:'assets',type:'circle',source:'assets',paint:{'circle-radius':5,'circle-color':'#17508e'}},{id:'selected',type:'circle',source:'assets',filter:['==',['get','id'],-1],paint:{'circle-radius':9,'circle-color':'#e38b20','circle-stroke-width':2,'circle-stroke-color':'#ffffff'}}]}});
const rendered=layer=>[...new Set(map.queryRenderedFeatures({layers:[layer]}).map(x=>x.properties.id))].sort((a,b)=>a-b);
function updateList(){const old=by('list');old.replaceChildren(...ids().map(i=>{const b=document.createElement('button');b.id='asset-'+i;b.dataset.id=i;b.textContent='Fictional asset '+i;b.setAttribute('aria-pressed',String(selected===i));b.addEventListener('click',()=>select(i,'list'));return b}));by('selected').textContent=selected===null?'None selected':'Selected asset '+selected;}
function select(i,kind){const start=performance.now();if(!ids().includes(i))throw Error('not visible');selected=i;for(const b of by('list').children)b.setAttribute('aria-pressed',String(+b.dataset.id===i));by('selected').textContent='Selected asset '+i;if(!unavailable)map.setFilter('selected',['==',['get','id'],i]);record(kind,start);}
let actionPending=false;
function record(kind,start){if(actionPending){errors.push('concurrent_action');return;}actionPending=true;if(unavailable){actions.push({kind,ms:0});actionPending=false;return;}map.once('idle',()=>{actions.push({kind,ms:performance.now()-start});actionPending=false;});map.triggerRepaint();}
by('filter').onclick=()=>{const start=performance.now();filter=!filter;by('filter').setAttribute('aria-pressed',String(filter));if(selected!==null&&!ids().includes(selected))selected=null;updateList();if(!unavailable){map.setFilter('assets',filter?['==',['get','active'],true]:null);map.setFilter('selected',['==',['get','id'],selected??-1]);}record('filter',start)};
by('outage').onclick=()=>{const start=performance.now();unavailable=true;by('map').style.visibility='hidden';status();record('outage',start)};
by('restore').onclick=()=>{const start=performance.now();unavailable=false;by('map').style.visibility='visible';map.resize();map.setFilter('assets',filter?['==',['get','active'],true]:null);map.setFilter('selected',['==',['get','id'],selected??-1]);status();record('restore',start)};
map.on('error',()=>errors.push('map_error'));
window.addEventListener('error',()=>errors.push('page_error'));window.addEventListener('unhandledrejection',()=>errors.push('promise_error'));
map.on('click','assets',e=>{mapClickCount++;select(e.features[0].properties.id,'map')});
map.once('load',()=>{map.fitBounds([[27.80,-26.14],[28.20,-25.86]],{padding:30,duration:0});map.once('idle',()=>{ready=true;status();});});
updateList();status();
function projectPoint(coord){const p=map.project(coord);if(!Number.isFinite(p.x)||!Number.isFinite(p.y))throw Error('invalid_projected_point');return [p.x,p.y];}
window.proofState=()=>({ready,visible:document.visibilityState,focused:document.hasFocus(),capability,errors:[...errors],filter,selected,unavailable,localAssetCount:assets.length,localRouteCount:routes.length,expected:ids(),listed:[...by('list').children].map(x=>+x.dataset.id),rendered:ready&&!unavailable?rendered('assets'):[],renderedRoutes:ready&&!unavailable?rendered('routes'):[],renderedSelection:ready&&!unavailable?rendered('selected'):[],pressed:[...by('list').querySelectorAll('[aria-pressed=true]')].map(x=>+x.dataset.id),actions:actions.slice(),pending:actionPending,mapClickCount,status:by('status').textContent,mapRect:by('map').getBoundingClientRect().toJSON(),point:ready?projectPoint(assets[74].geometry.coordinates):null});
