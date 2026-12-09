"use strict";
const $=id=>document.getElementById(id);
const ids=["E01","E02","E03"];
let token=null,busy=false,current="checking",actionOwner=null;
const workspaceRequests=createWorkspaceRequests({readToken:()=>token});
const screenNames=new Map([["overview","Operations overview"],["directory","Operations directory"],["fleet","Fleet directory"],["customers","Customer directory"],["dispatch","Event ledger"],["recovery","Recovery & connectivity"]]);
const inventoryEnabled=document.body.dataset.inventoryEnabled==="true";
// D242 presentation aliases for exact known seed names and stable IDs only.
// Descriptive model labels are not verified specifications or real registrations.
const identitySites=["Aloe","Acacia","Coral","Marula","Fern","Kudu","Quartz","Protea"];
const identityCities=["Gqeberha","Bloemfontein","Pietermaritzburg","Polokwane","Mbombela","Rustenburg","Kimberley","Cape Town"];
const identityCustomers=["Aloe Ridge Markets","Acacia Basket Retail","Coral Bay Foods","Marula Gate Grocers","Fern Valley Stores","Kudu Crest Wholesale","Quartz Plains Retail","Protea Harbour Markets"];
const identityGiven=["Ayanda","Naledi","Thabo","Lerato","Sibusiso","Zanele","Kabelo","Nomsa","Mandla","Refilwe","Sipho","Nokuthula","Tshepo","Bongani","Nandi","Lindiwe","Mpho","Katlego","Themba","Palesa","Siyabonga","Karabo","Nosipho","Tebogo","Lungile"];
const identitySurnames=["Mokoena","Dlamini","Mahlangu","Ndlovu","Maseko","Mthembu","Molefe","Nkosi","Mabaso","Motaung","Mkhize","Msimang","Mokoagodi","Mabena","Masondo","Mahlase","Mothibi","Mofokeng"];
const identityPerson=i=>{const k=i-1,g=k%25;return identityGiven[g]+" "+identitySurnames[(Math.floor(k/25)+7*g)%18];};
const identityFacilityLabels=["Bayview Distribution Centre, Gqeberha","Central Plains Hub, Bloemfontein","Midlands Distribution Centre, Pietermaritzburg","Marula Gate Depot, Polokwane","Lowveld Logistics Depot, Mbombela","Platinum Belt Hub, Rustenburg","Diamond Fields Depot, Kimberley","Atlantic Gateway DC, Cape Town"];
const identityFixed={
    "FAC-01":["Fictional Atlas Works","Highveld Manufacturing Hub"],"FAC-02":["Fictional Cedar Depot","Cedar East Depot"],"FAC-03":["Fictional Harbour Distribution Centre","Durban Harbour Distribution Centre"],
    "CUS-01":["Fictional Atlas Retail","Atlas Junction Markets"],"CUS-02":["Fictional Cedar Stores","Cedar Valley Stores"],"CUS-03":["Fictional Birch Wholesale","Birch Coast Wholesale"],
    "VEH-01":["Fictional Atlas Truck","Mercedes-Benz Actros · LP-T001"],"VEH-02":["Fictional Cedar Trailer","Dry-freight trailer · LP-R001"],"VEH-03":["Fictional Birch Van","Toyota Hiace · LP-V001"],"VEH-04":["Fictional Maple Truck","Isuzu F-Series · LP-T002"],"VEH-05":["Fictional Atlas Spare","MAN TGS · LP-T003"],
    "SKU-001":["Fictional bottled water","LaPioché Pure Spring Water"],"SKU-002":["Fictional canned food","LaPioché Pantry Canned Foods"],"SKU-003":["Fictional paper supplies","LaPioché Essentials Paper Supplies"],
    "LOC-01":["Atlas warehouse","Gauteng finished goods warehouse"],"LOC-02":["Atlas loading bay","Gauteng dispatch bay"],"LOC-03":["Cedar depot","Cedar East depot"],"LOC-04":["Harbour receiving warehouse","Durban Harbour receiving warehouse"]
};
function identityLabel(id,name){
    if(!inventoryEnabled||typeof name!=="string")return name;
    const fixed=identityFixed[id];if(fixed&&name===fixed[0])return fixed[1];
    let m=/^EMP-0([1-6])$/.exec(id);
    if(m){const i=Number(m[1]);if(name==="Fictional "+(i<=3?"Employee":"Driver")+" 0"+i)return identityPerson(i);}
    m=/^NAT-(FAC|CUS|DRV|TRK|LOC)-(\d{3})$/.exec(id);
    if(m){const i=Number(m[2]),site=identitySites[i-1],serial=m[2];
        if(m[1]==="FAC"&&site&&name==="Fictional "+site+" Depot")return identityFacilityLabels[i-1];
        if(m[1]==="CUS"&&site&&name==="Fictional "+site+" Retail")return identityCustomers[i-1];
        if(m[1]==="LOC"&&site&&name==="Fictional "+site+" Depot warehouse")return identityFacilityLabels[i-1]+" warehouse";
        if(m[1]==="DRV"&&i>=1&&i<=16&&name==="Fictional National Driver "+serial)return identityPerson(i+6);
        if(m[1]==="TRK"&&i>=1&&i<=16&&name==="Fictional National Truck "+serial)return identityTruck(i+3);
    }
    m=/^SCL-(EMP|TRK)-(\d{3})$/.exec(id);
    if(m){const i=Number(m[2]);if(m[1]==="EMP"&&i>=1&&i<=428&&name==="Fictional Scale Employee "+m[2])return identityPerson(i+22);
        if(m[1]==="TRK"&&i>=1&&i<=130&&name==="Fictional Scale Truck "+m[2])return identityTruck(i+19);}
    return name;
}
function identityTruck(i){return ["Mercedes-Benz Actros","MAN TGS","Scania G-Series","Volvo FM"][i%4]+" · LP-T"+String(i).padStart(3,"0");}
const identityRow=x=>({...x,name:identityLabel(x.id,x.name)});
// D181 visual planning only. Models never determine operational category, capacity or eligibility.
// Slots without a reviewed model remain explicitly unassigned; no image is installed.
const visualModelSlots=[
 ["ART-01","Articulated","Mercedes-Benz Actros","Truck"],["ART-02","Articulated","MAN TGS","Truck"],["ART-03","Articulated","Scania G-Series","Truck"],["ART-04","Articulated","Volvo FM","Truck"],
 ["RIG-01","Medium rigid","Isuzu F-Series","Truck"],["RIG-02","Medium rigid",null,null],["RIG-03","Medium rigid",null,null],["RIG-04","Medium rigid",null,null],
 ["VAN-01","Cargo van","Toyota Hiace","Commercial van"],["VAN-02","Cargo van",null,null],["VAN-03","Cargo van",null,null],["VAN-04","Cargo van",null,null],
 ["UTL-01","Utility",null,null],["UTL-02","Utility",null,null],["UTL-03","Utility",null,null],["UTL-04","Utility",null,null]
];
function visualVehicle(v){
    const name=identityLabel(v.id,v.name);
    const model=name!==v.name?name.split(" · ")[0]:null;
    const slot=visualModelSlots.find(x=>x[2]!==null&&x[2]===model&&x[3]===v.category);
    return {...v,name,visualModel:slot?.[0]??"unassigned"};
}
const visualPortraitPlan=[
 ["Driver",30],["Warehouse",15],["Fleet/maintenance",8],["Dispatch/planning",10],["Administration/HR",5],["Management",5],["Finance/analytics",4],["IT",3]
];
const visualPortraitIds=new Map();
const padded=(prefix,i)=>prefix+String(i).padStart(3,"0");
for(const id of ["EMP-04","EMP-05","EMP-06",...Array.from({length:16},(_,i)=>padded("NAT-DRV-",i+1)),...Array.from({length:11},(_,i)=>padded("SCL-EMP-",i+1))])visualPortraitIds.set(id,["Driver","Driver"]);
for(let i=0;i<15;i++)visualPortraitIds.set(padded("SCL-EMP-",131+i*3),["Warehouse","Warehouse"]);
for(const id of ["EMP-02",...Array.from({length:9},(_,i)=>padded("SCL-EMP-",133+i*3))])visualPortraitIds.set(id,["Dispatch","Dispatch/planning"]);
function visualEmployee(e){
    const name=identityLabel(e.id,e.name),slot=visualPortraitIds.get(e.id);
    return {...e,name,portraitGroup:slot&&name!==e.name&&e.role===slot[0]?slot[1]:null};
}
function renderVisualModelCatalogue(){
    if(!inventoryEnabled||!fleetData||!referenceVisible("fleet"))return;
    const counts=new Map();for(const v of fleetData.vehicles)counts.set(v.visualModel,(counts.get(v.visualModel)??0)+1);
    const linked=fleetData.vehicles.length-(counts.get("unassigned")??0);
    $("visual-model-summary").textContent=linked+" / "+fleetData.vehicles.length+" records linked to "+visualModelSlots.filter(x=>counts.has(x[0])).length+" reusable model labels. 16 planned slots; 0 approved images installed.";
    directoryRows("visual-model-rows",visualModelSlots.map(x=>[x[0],x[1],x[2]??"Unassigned",counts.get(x[0])??0,"Fallback"]),5);
}
function renderVisualPortraitCatalogue(){
    if(!inventoryEnabled||!directoryData||!referenceVisible("directory"))return;
    const counts=new Map();for(const e of directoryData.employees)if(e.portraitGroup)counts.set(e.portraitGroup,(counts.get(e.portraitGroup)??0)+1);
    const linked=[...counts.values()].reduce((a,b)=>a+b,0);
    $("visual-portrait-summary").textContent=linked+" / 80 portrait slots have matching staff candidates; "+(80-linked)+" unassigned. 0 approved portraits installed; all staff retain initials.";
    directoryRows("visual-portrait-rows",visualPortraitPlan.map(([role,n])=>[role,n,counts.get(role)??0,n-(counts.get(role)??0)]),4);
}

// Preserve unknown and owner-edited names; a matching label alone is not an identity.
function identityFacilityName(id,name){return identityLabel(id,name);}

// Original lightweight line symbols, decorative alongside existing accessible labels.
function addWorkspaceIcon(element,kind){
    const paths={
        intelligence:"M3 5l6-2 6 2 6-2v16l-6 2-6-2-6 2z M9 3v16 M15 5v16",
        planning:"M5 6h14 M5 12h14 M5 18h14 M3 6h.1 M3 12h.1 M3 18h.1 M8 3v6 M16 9v6 M10 15v6",
        resources:"M3 5h12v12H3z M15 10h4l3 4v3h-7 M6 17a2 2 0 1 0 4 0 M17 17a2 2 0 1 0 4 0",
        analytics:"M4 3v17h17 M8 16v-4 M13 16V7 M18 16V4",
        settings:"M12 3v3 M12 18v3 M3 12h3 M18 12h3 M5.6 5.6l2.1 2.1 M16.3 16.3l2.1 2.1 M5.6 18.4l2.1-2.1 M16.3 7.7l2.1-2.1 M12 8a4 4 0 1 0 0 8 4 4 0 1 0 0-8",
        overview:"M3 3h8v8H3z M13 3h8v5h-8z M13 10h8v11h-8z M3 13h8v8H3z",
        simulation:"M5 3l14 9-14 9z",
        inventory:"M3 7l9-4 9 4v10l-9 4-9-4z M3 7l9 4 9-4 M12 11v10",
        directory:"M3 21h18 M5 21V7l7-4 7 4v14 M9 10h1 M14 10h1 M9 14h1 M14 14h1",
        fleet:"M3 6h12v11H3z M15 10h4l3 4v3h-7 M6 17a2 2 0 1 0 4 0 M17 17a2 2 0 1 0 4 0",
        customers:"M3 21v-3a5 5 0 0 1 5-5h2a5 5 0 0 1 5 5v3 M9 3a4 4 0 1 0 0 8 4 4 0 1 0 0-8 M17 4a4 4 0 0 1 0 8 M18 14a5 5 0 0 1 3 4v3",
        dispatch:"M5 3h14v18H5z M8 8h8 M8 12h8 M8 16h5",
        recovery:"M4 11a8 8 0 1 1 3 7 M4 4v7h7"
    };
    if(!element||!Object.hasOwn(paths,kind)||element.querySelector(":scope > .workspace-icon"))return;
    const ns="http://www.w3.org/2000/svg",svg=document.createElementNS(ns,"svg"),path=document.createElementNS(ns,"path");
    svg.setAttribute("viewBox","0 0 24 24");svg.setAttribute("aria-hidden","true");svg.setAttribute("focusable","false");svg.classList.add("workspace-icon");
    path.setAttribute("d",paths[kind]);svg.append(path);element.prepend(svg);
}
if(inventoryEnabled){
    screenNames.set("inventory","Inventory & custody");
    $("inventory").setAttribute("data-workspace-screen","");
    const link=document.createElement("a");link.href="#inventory";link.textContent="Inventory & custody";
    $("workspace-nav").insertBefore(link,$("workspace-nav").querySelector('a[href="#fleet"]'));
    screenNames.set("planning","Orders & manual dispatch");$("planning").setAttribute("data-workspace-screen","");
    const planningLink=document.createElement("a");planningLink.href="#planning";planningLink.textContent="Orders & manual dispatch";$("workspace-nav").insertBefore(planningLink,$("workspace-nav").querySelector('a[href="#dispatch"]'));
    screenNames.set("intelligence","Operations map & optimisation");$("intelligence").setAttribute("data-workspace-screen","");
    const geoLink=document.createElement("a");geoLink.href="#intelligence";geoLink.textContent="Operations map & optimisation";$("workspace-nav").insertBefore(geoLink,$("workspace-nav").querySelector('a[href="#dispatch"]'));
    screenNames.set("analytics","Business intelligence");$("analytics").setAttribute("data-workspace-screen","");
    const biLink=document.createElement("a");biLink.href="#analytics";biLink.textContent="Business intelligence";$("workspace-nav").insertBefore(biLink,$("workspace-nav").querySelector('a[href="#dispatch"]'));
    screenNames.set("simulation","Journey simulation");$("simulation").setAttribute("data-workspace-screen","");
    const simLink=document.createElement("a");simLink.href="#simulation";simLink.textContent="Journey simulation";$("workspace-nav").insertBefore(simLink,$("workspace-nav").querySelector('a[href="#dispatch"]'));
    screenNames.set("resources","Fleet & workforce");$("resources").setAttribute("data-workspace-screen","");
    const resourceLink=document.createElement("a");resourceLink.href="#resources";resourceLink.textContent="Fleet & workforce";
    $("workspace-nav").insertBefore(resourceLink,$("workspace-nav").querySelector('a[href="#customers"]'));
    const groups=[["Control tower",["intelligence","overview","simulation"]],["Planning",["planning"]],["Resources",["resources","inventory","directory","fleet","customers"]],["Analytics",["analytics"]],["Settings",["dispatch","recovery"]]];
    const nav=$("workspace-nav"),links=new Map([...nav.querySelectorAll("a")].map(a=>[a.hash.slice(1),a]));
    const fragment=document.createDocumentFragment();
    for(const [name,routes] of groups){
        const group=document.createElement("div");group.className="nav-group";
        if(routes.length===1){links.get(routes[0]).textContent=name;group.append(links.get(routes[0]));}
        else{
            const detail=document.createElement("details");detail.className="nav-subgroup";const heading=document.createElement("summary");
            const primary=routes[0]==="intelligence"||routes[0]==="resources";
            if(primary){links.get(routes[0]).textContent=name;group.append(links.get(routes[0]));}
            heading.textContent=routes[0]==="intelligence"?"Tower details":routes[0]==="resources"?"Reference & custody":name;
            if(name==="Settings")addWorkspaceIcon(heading,"settings");detail.append(heading);
            for(const route of primary?routes.slice(1):routes)detail.append(links.get(route));group.append(detail);
        }
        fragment.append(group);
    }
    nav.replaceChildren(fragment);
    screenNames.set("intelligence","Control tower");screenNames.set("planning","Planning");screenNames.set("analytics","Analytics");
    links.get("overview").textContent="Network overview";links.get("simulation").textContent="Journey details";
    links.get("directory").textContent="Facilities & staff";links.get("fleet").textContent="Fleet reference";links.get("customers").textContent="Customer accounts";
    for(const [route,link] of links)addWorkspaceIcon(link,route);
    $("workspace-name").textContent="W1 · National operations";
    $("workspace-note").textContent="Local control tower · W1";$("demo-disclosure").hidden=false;
    $("workspace-context").textContent="LA PIOCHÉ / OPERATIONS CONTROL";
    $("workspace-description").textContent="Monitor distribution, plan deliveries and manage simulated journeys.";
    $("workspace-scope").textContent="Workspace W1 · Simulated operations";
    $("ops-overview").hidden=false;$("ops-foundation").append($("foundation-overview"));
    $("tower-metrics").append($("ops-overview").querySelector(".ops-metrics"));
    for(const id of ["directory","fleet","customer"])$(id+"-facets").hidden=false;
    for(const id of ["visual-model-catalogue","visual-portrait-catalogue"])$(id).hidden=false;
    for(const [id,cls,name] of visualModelSlots){const opt=document.createElement("option");opt.value=id;opt.textContent=name??cls+" · "+id+" (unassigned slot)";$("fleet-model").append(opt);}
    const other=document.createElement("option");other.value="unassigned";other.textContent="No linked model";$("fleet-model").append(other);
    for(const id of ["employees","vehicles","customer-rows"])$(id).closest(".table-scroll").classList.add("reference-scroll");
    for(const table of document.querySelectorAll("table")){
        table.querySelectorAll("thead th").forEach(th=>th.setAttribute("scope","col"));
        const wrapper=table.closest(".table-scroll");
        if(wrapper){wrapper.tabIndex=0;wrapper.setAttribute("role","region");const section=table.closest("section");const name=section?.querySelector("h2")?.textContent??"Operational";const head=table.querySelector("thead");wrapper.setAttribute("aria-label",name+" table: "+[...(head?.querySelectorAll("th")??[])].slice(0,3).map(th=>th.textContent).join(", "));}
    }
}
const screens=[...document.querySelectorAll("[data-workspace-screen]")];
const navLinks=[...$("workspace-nav").querySelectorAll("a")];
// Reference snapshots remain available for shared summaries and exact-key links.
// Only the active reference workspace owns materialised detail rows.
const referenceTables={directory:["facilities","employees","visual-portrait-rows"],fleet:["vehicles","visual-model-rows"],customers:["customer-rows"]};
let mountedReference=null;
function referenceVisible(route){return !inventoryEnabled||(current==="ready"&&mountedReference===route);}
function mountReference(route){
    if(!inventoryEnabled)return;
    const next=current==="ready"&&Object.hasOwn(referenceTables,route)?route:null;
    if(next===mountedReference)return;
    if(mountedReference)for(const id of referenceTables[mountedReference])$(id).replaceChildren();
    mountedReference=next;
    if(next==="directory"){renderVisualPortraitCatalogue();filterDirectory();}
    else if(next==="fleet"){renderVisualModelCatalogue();filterFleet();}
    else if(next==="customers")filterCustomers();
}
// Shared snapshots, counters and controls remain current; only route-local record tables are mounted.
const detailTables={"planning":["planning-orders","planning-shifts","planning-plans","planning-multi","planning-shipments"],"inventory":["inventory-balances","inventory-locations","inventory-consignments","inventory-movements","stock-context-orders","stock-context-consignments","stock-context-movements"],"analytics":["bi-orders","bi-trips","bi-stock","bi-fleet","bi-cost-versions","bi-recovery-rows","bi-paired-rows"]};
let mountedDetail=null;
function detailVisible(route){return current==="ready"&&mountedDetail===route;}
function mountDetail(route){
    if(!inventoryEnabled)return;
    const next=current==="ready"&&Object.hasOwn(detailTables,route)?route:null;
    if(next===mountedDetail)return;
    if(mountedDetail==="inventory")releaseLedger();
    if(mountedDetail)for(const id of detailTables[mountedDetail])$(id).replaceChildren();
    mountedDetail=next;
    if(next==="planning"&&planningData){renderPlanningOrders();renderPlanningTables();}
    else if(next==="inventory"&&operationalInventory){renderStockBalances();renderInventoryHistory();queueLedger("all");if($("stock-filter-lot").value)queueLedger("lot");}
    else if(next==="analytics"&&bi){renderBiOrderTable();renderBiPairedTable();renderBiDetailTables();}
}
const narrowWorkspace=matchMedia("(max-width:850px)");
const workspaceMenu=$("workspace-menu"),workspaceSidebar=workspaceMenu.closest(".sidebar");
function setWorkspaceMenu(open){
    if(!inventoryEnabled)return;
    workspaceSidebar.dataset.menuOpen=String(open);
    workspaceMenu.setAttribute("aria-expanded",String(open));
}
function revealWorkspaceNavigation(){
    if(inventoryEnabled&&narrowWorkspace.matches)setWorkspaceMenu(true);
}
if(inventoryEnabled){
    setWorkspaceMenu(false);
    workspaceMenu.addEventListener("click",()=>{if(current==="ready")setWorkspaceMenu(workspaceMenu.getAttribute("aria-expanded")!=="true");});
    workspaceSidebar.addEventListener("keydown",e=>{
        if(e.key!=="Escape"||!narrowWorkspace.matches||current!=="ready"||workspaceMenu.getAttribute("aria-expanded")!=="true"||!(e.target===workspaceMenu||$("workspace-menu-content").contains(e.target)))return;
        e.preventDefault();workspaceMenu.focus({preventScroll:true});setWorkspaceMenu(false);
    });
    narrowWorkspace.addEventListener("change",e=>{
        if(e.matches)setWorkspaceMenu(current==="ready"&&$("workspace-menu-content").contains(document.activeElement));
        else if(document.activeElement===workspaceMenu&&current==="ready")$("screen-title").focus();
    });
    $("workspace-nav").addEventListener("click",e=>{
        const link=e.target.closest("a");
        if(narrowWorkspace.matches&&current==="ready"&&link?.hash===location.hash){
            // Same-route activation is a disclosure action, not fragment navigation.
            // Cancel the native fragment scroll/focus before restoring the heading.
            e.preventDefault();
            $("screen-title").focus({preventScroll:true});
            setWorkspaceMenu(false);window.scrollTo(0,0);
        }
    });
}
function renderScreen(focus=false){
    const requested=location.hash.slice(1);
    const authorised=current==="ready";
    const home=inventoryEnabled?"intelligence":"overview";
    const route=screenNames.has(requested)?requested:home;
    if((authorised&&requested!==route)||((current==="signin"||current==="forbidden")&&requested!==home))history.replaceState(null,"", "#"+home);
    screens.forEach(el=>{el.hidden=!authorised||el.id!==route;});
    mountReference(route);
    mountDetail(route);
    navLinks.forEach(link=>{
        if(authorised&&link.getAttribute("href")==="#"+route){link.setAttribute("aria-current","page");const group=link.closest("details");if(group)group.open=true;}
        else link.removeAttribute("aria-current");
    });
    $("screen-title").textContent=authorised?screenNames.get(route):"Operations workspace";$("workspace-nav-return").hidden=!authorised;
    if(inventoryEnabled){workspaceMenu.hidden=!authorised;if(!authorised||focus)setWorkspaceMenu(false);}
    if(inventoryEnabled){
        document.body.classList.toggle("tower-active",authorised&&route==="intelligence");
        const workbench=authorised&&["planning","simulation","resources","analytics","recovery","dispatch"].includes(route);
        document.body.classList.toggle("workbench-active",workbench);
        const toolbar=$("workspace-toolbar"),toolbarTarget=authorised&&route==="intelligence"?$("tower-toolbar-slot"):workbench?$(route+"-toolbar-slot"):$("protected");
        if(toolbar.parentElement!==toolbarTarget)toolbarTarget.prepend(toolbar);
        const planningTarget=route==="planning"?$("planning-intelligence-slot"):$("tower-planning-slot");
        if($("tower-planning").parentElement!==planningTarget)planningTarget.append($("tower-planning"));
        if(route==="planning")$("tower-planning").open=true;
        const departureTarget=route==="intelligence"?$("tower-departure-slot"):$("planning-departure-slot");
        if($("committed-departure-queue").parentElement!==departureTarget)departureTarget.append($("committed-departure-queue"));
        const target=route==="intelligence"?$("tower-clock-slot"):$("sim-clock-slot");
        if($("clock-controls").parentElement!==target)target.append($("clock-controls"));
        for(const detail of $("workspace-nav").querySelectorAll("details"))if(!detail.querySelector("[aria-current]"))detail.open=false;
    }
    if(focus&&authorised){$("screen-title").focus();window.scrollTo(0,0);}
    if(inventoryEnabled&&authorised)document.title=screenNames.get(route)+" | LaPioché Logistique";
}
// One pending, route-scoped focus intent. No callback survives a route mismatch or access loss.
let pendingWorkspaceReview=null;
function navigateWorkspaceReview(route,review){
    if(current!=="ready"||!screenNames.has(route))return;
    pendingWorkspaceReview=null;
    if(location.hash==="#"+route){if(!$(route).hidden)review();return;}
    pendingWorkspaceReview={route,review};
    location.hash="#"+route;
}
window.addEventListener("hashchange",event=>{
    // Several hash changes can queue before delivery. Never consume a newer
    // review on an older event, or render/focus an intermediate route.
    if(new URL(event.newURL).hash!==location.hash)return;
    const intent=pendingWorkspaceReview;pendingWorkspaceReview=null;
    renderScreen(true);
    if(intent&&current==="ready"&&location.hash==="#"+intent.route&&!$(intent.route).hidden)intent.review();
});
document.querySelector(".skip").addEventListener("click",ev=>{ev.preventDefault();$("main").focus();});
$("workspace-nav-return").addEventListener("click",ev=>{
    ev.preventDefault();if(current!=="ready"||$("workspace-nav").hidden)return;
    const target=$("workspace-nav").querySelector('a[aria-current="page"]')||$("workspace-nav").querySelector("a");
    revealWorkspaceNavigation();
    if(target){const group=target.closest("details");if(group)group.open=true;target.focus();target.scrollIntoView({block:"nearest"});}
});
let directoryData=null,fleetData=null,customerData=null;
let directoryOverviewState="Awaiting authorised data",fleetOverviewState="Awaiting authorised data";
const facetFields={directory:["directory-role","directory-active","directory-portrait"],fleet:["fleet-category","fleet-availability","fleet-model"],customer:["customer-active"]};
function resetFacets(kind,enabled=false){
    for(const id of facetFields[kind]){$(id).value="";$(id).disabled=!enabled;}
    const button=$(kind+"-reset-filters");button.dataset.allowed=String(enabled);button.disabled=!enabled||busy;
}
function facet(id,value){return !inventoryEnabled||!$(id).value||$(id).value===String(value);}
function enableFacets(kind){for(const id of facetFields[kind])$(id).disabled=false;$(kind+"-reset-filters").dataset.allowed="true";}

function renderOverview(){
    const count=(rows,predicate)=>rows.filter(predicate).length;
    const activeSummary=rows=>rows.length?count(rows,x=>x.active)+" active · "+count(rows,x=>!x.active)+" inactive":"No records";
    $("overview-facilities").textContent=directoryData?directoryData.facilities.length:"—";
    $("overview-employees").textContent=directoryData?directoryData.employees.length:"—";
    $("overview-facility-detail").textContent=directoryData?activeSummary(directoryData.facilities):directoryOverviewState;
    $("overview-employee-detail").textContent=directoryData?activeSummary(directoryData.employees):directoryOverviewState;
    $("overview-vehicles").textContent=fleetData?fleetData.vehicles.length:"—";
    $("overview-category-detail").textContent=fleetData?(fleetData.vehicles.length?["Truck","Trailer","Commercial van"].map(k=>k+": "+count(fleetData.vehicles,v=>v.category===k)).join(" · "):"No records"):fleetOverviewState;
    $("overview-availability-detail").textContent=fleetData&&fleetData.vehicles.length?["Available","Unavailable","Maintenance","Inactive"].map(k=>k+": "+count(fleetData.vehicles,v=>v.availability===k)).join(" · "):"";
    $("overview-reference-status").textContent="Directory: "+(directoryData?"Authorised records":directoryOverviewState)+" · Fleet: "+(fleetData?"Authorised records":fleetOverviewState);
}
function clearFleet(message="Awaiting authorised fleet"){
    fleetData=null;if(inventoryEnabled&&$("resource-reference")){$("resource-reference").hidden=true;$("resource-reference").dataset.allowed="false";$("resource-reference").disabled=true;}$("vehicles").replaceChildren();$("visual-model-rows").replaceChildren();$("visual-model-summary").textContent="Awaiting authorised fleet";$("fleet-filter").value="";resetFacets("fleet");
    $("fleet-filter").disabled=true;$("fleet-status").textContent=message;
    fleetOverviewState=message.startsWith("Loading")?"Loading":message.startsWith("Fleet unavailable")?"Unavailable":"Awaiting authorised data";renderOverview();
}
function filterFleet(){
    if(!fleetData||!referenceVisible("fleet"))return;
    const query=$("fleet-filter").value.trim().toLowerCase();
    const rows=fleetData.vehicles.filter(v=>facet("fleet-category",v.category)&&facet("fleet-availability",v.availability)&&facet("fleet-model",v.visualModel)).map(v=>[v.id,v.name,v.category,v.capability,v.payloadKg,v.active?"Active":"Inactive",v.availability])
        .filter(values=>values.some(v=>String(v).toLowerCase().includes(query)));
    directoryRows("vehicles",rows,7);if(inventoryEnabled)linkReferenceResourceRows("vehicles","vehicle");$("fleet-status").textContent=rows.length+" vehicles"+(inventoryEnabled?"":" (fictional)");
}
function renderFleet(data){
    if(data?.workspace!=="W1"||!Array.isArray(data.vehicles)||!data.vehicles.every(v=>
        ["id","name","category","capability","availability"].every(k=>typeof v?.[k]==="string"&&v[k].length>0)&&
        Number.isInteger(v.payloadKg)&&v.payloadKg>0&&typeof v.active==="boolean"&&
        ["Truck","Trailer","Commercial van"].includes(v.category)&&["Available","Unavailable","Maintenance","Inactive"].includes(v.availability)&&
        (v.active===(v.availability!=="Inactive"))))throw Error("Invalid fleet");
    fleetData=inventoryEnabled?{...data,vehicles:data.vehicles.map(visualVehicle)}:data;$("fleet-filter").disabled=false;if(inventoryEnabled){enableFacets("fleet");renderVisualModelCatalogue();}filterFleet();renderOverview();
}
$("fleet-filter").addEventListener("input",filterFleet);
function clearCustomers(message="Awaiting authorised customers"){
    customerData=null;$("customer-rows").replaceChildren();$("customer-filter").value="";resetFacets("customer");
    $("customer-filter").disabled=true;$("customer-status").textContent=message;
}
function filterCustomers(){
    if(!customerData||!referenceVisible("customers"))return;
    const query=$("customer-filter").value.trim().toLowerCase();
    const rows=customerData.customers.filter(v=>facet("customer-active",v.active)).map(v=>[v.id,v.name,v.province,v.region,v.active?"Active":"Inactive"])
        .filter(values=>values.some(v=>String(v).toLowerCase().includes(query)));
    directoryRows("customer-rows",rows,5);$("customer-status").textContent=rows.length+" customers"+(inventoryEnabled?"":" (fictional)");
}
function renderCustomers(data){
    if(data?.workspace!=="W1"||!Array.isArray(data.customers)||!data.customers.every(v=>
        ["id","name","province","region"].every(k=>typeof v?.[k]==="string"&&v[k].trim().length>0)&&typeof v.active==="boolean")||
        new Set(data.customers.map(v=>v.id)).size!==data.customers.length)throw Error("Invalid customers");
    customerData=inventoryEnabled?{...data,customers:data.customers.map(identityRow)}:data;$("customer-filter").disabled=false;if(inventoryEnabled)enableFacets("customer");filterCustomers();
}
$("customer-filter").addEventListener("input",filterCustomers);
function clearDirectory(message="Awaiting authorised directory"){
    directoryData=null;if(inventoryEnabled&&$("resource-reference")){$("resource-reference").hidden=true;$("resource-reference").dataset.allowed="false";$("resource-reference").disabled=true;}$("facilities").replaceChildren();$("employees").replaceChildren();$("visual-portrait-rows").replaceChildren();$("visual-portrait-summary").textContent="Awaiting authorised directory";resetFacets("directory");
    $("directory-filter").value="";$("directory-filter").disabled=true;$("directory-status").textContent=message;
    directoryOverviewState=message.startsWith("Loading")?"Loading":message.startsWith("Directory unavailable")?"Unavailable":"Awaiting authorised data";renderOverview();
}
function directoryRows(id,rows,columns){
    const target=$(id);target.replaceChildren();
    const fragment=document.createDocumentFragment();
    const statusColumns={facilities:[5],employees:[3],vehicles:[5,6],"customer-rows":[4],"resource-vehicles":[5],"resource-drivers":[5]};
    const tones={"Active":"positive","Available":"positive","On duty":"positive","Inactive":"neutral","Unavailable":"attention","Maintenance":"attention","Off duty":"neutral"};
    for(const cells of rows){
        const tr=document.createElement("tr");
        for(const [i,value] of cells.entries()){
            const td=document.createElement("td");td.textContent=value;
            if(inventoryEnabled){
                if(typeof value==="number")td.classList.add("numeric");
                if(i===0&&["facilities","employees","vehicles","customer-rows"].includes(id))td.classList.add("record-key");
                if(id==="employees"&&i===1){td.classList.add("identity-name");td.dataset.initials=String(value).split(/\s+/).slice(0,2).map(x=>x[0]??"").join("").toUpperCase();}
                if(statusColumns[id]?.includes(i)&&Object.hasOwn(tones,value)){
                    const badge=document.createElement("span");badge.className="record-status "+tones[value];badge.textContent=value;td.replaceChildren(badge);
                }
            }
            tr.append(td);
        }
        fragment.append(tr);
    }
    target.append(fragment);
    if(!rows.length){const tr=document.createElement("tr"),td=document.createElement("td");td.colSpan=columns;td.textContent="No matching records";tr.append(td);target.append(tr);}
}
function filterDirectory(){
    if(!directoryData||!referenceVisible("directory"))return;
    const query=$("directory-filter").value.trim().toLowerCase();
    const matches=values=>values.some(v=>String(v).toLowerCase().includes(query));
    const facilities=directoryData.facilities.filter(f=>facet("directory-active",f.active)).map(f=>[f.id,f.name,f.province,f.region,[f.factory?"Factory":"",f.distributionCentre?"Distribution centre":""].filter(Boolean).join(" / "),f.active?"Active":"Inactive"]).filter(matches);
    const employees=directoryData.employees.filter(e=>facet("directory-active",e.active)&&facet("directory-role",e.role)&&facet("directory-portrait",Boolean(e.portraitGroup))).map(e=>[e.id,e.name,e.role,e.active?"Active":"Inactive"]).filter(matches);
    directoryRows("facilities",facilities,6);directoryRows("employees",employees,4);if(inventoryEnabled)linkReferenceResourceRows("employees","driver");
    $("directory-status").textContent=facilities.length+" facilities · "+employees.length+" employees"+(inventoryEnabled?"":" (fictional)");
}
function renderDirectory(data){
    const stringFields=(obj,fields)=>fields.every(k=>typeof obj?.[k]==="string"&&obj[k].length>0);
    if(data?.workspace!=="W1"||!Array.isArray(data.facilities)||!Array.isArray(data.employees)||
        !data.facilities.every(f=>stringFields(f,["id","name","province","region"])&&typeof f.factory==="boolean"&&typeof f.distributionCentre==="boolean"&&typeof f.active==="boolean")||
        !data.employees.every(e=>stringFields(e,["id","name","role"])&&typeof e.active==="boolean"))throw Error("Invalid directory");
    directoryData=inventoryEnabled?{...data,facilities:data.facilities.map(identityRow),employees:data.employees.map(visualEmployee)}:data;$("directory-filter").disabled=false;if(inventoryEnabled){enableFacets("directory");renderVisualPortraitCatalogue();}filterDirectory();renderOverview();
}
$("directory-filter").addEventListener("input",filterDirectory);
if(inventoryEnabled)for(const [kind,filter] of [["directory",filterDirectory],["fleet",filterFleet],["customer",filterCustomers]]){
    for(const id of facetFields[kind])$(id).addEventListener("change",filter);
    $(kind+"-reset-filters").addEventListener("click",()=>{$(kind+"-filter").value="";resetFacets(kind,true);filter();$(kind+"-filter").focus();});
}
function connection(){$("connection").textContent=inventoryEnabled?(navigator.onLine?"Browser online · local workspace":"Browser offline · local workspace"):(navigator.onLine?"Browser online · geography disabled":"Browser offline · local core only");}
window.addEventListener("online",connection);window.addEventListener("offline",connection);connection();
function status(message,tone="info"){$("status").textContent=message;$("status").dataset.tone=tone;}
let inventoryLocations=[];
const inventoryButtons=["transfer-submit","receipt-submit","dispatch-submit","settle-submit"];
function inventoryOptions(id,rows,label){
    const select=$(id),prior=select.value;select.replaceChildren();
    for(const item of rows){const opt=document.createElement("option");opt.value=item.id;opt.textContent=label(item);select.append(opt);}
    if(rows.some(item=>item.id===prior))select.value=prior;
}
// Simulation selects use plain, ordered options. Preserve actual nodes when
// the committed snapshot has not changed their IDs or visible labels.
function stableJourneyOptions(id,rows,label){
    const select=$(id),options=select.options;
    if(options.length===rows.length&&rows.every((item,i)=>options[i].value===String(item.id)&&options[i].textContent===String(label(item)))){
        if(rows.length&&select.selectedIndex<0)select.selectedIndex=0;
        return;
    }
    inventoryOptions(id,rows,label);
}
function updateDestinations(){
    for(const [prefix,cross] of [["transfer",false],["dispatch",true]]){
        const source=inventoryLocations.find(l=>l.id===$(prefix+"-source").value);
        const destinations=source?inventoryLocations.filter(l=>l.id!==source.id&&((l.facilityId!==source.facilityId)===cross)):[];
        inventoryOptions(prefix+"-destination",destinations,l=>l.name);
        $(prefix+"-submit").dataset.allowed=String(destinations.length>0&&$(prefix+"-lot").options.length>0);
    }
    controls();
}
function resetStockFilters(enabled=false){
    for(const id of ["stock-filter-lot","stock-filter-facility","stock-filter-custody"]){$(id).value="";$(id).disabled=!enabled;}
    $("stock-filter-reset").dataset.allowed=String(enabled);
    if(!enabled){$("stock-filter-lot").replaceChildren();$("stock-filter-facility").replaceChildren();$("stock-filter-status").textContent="Awaiting authorised stock.";}
}
function renderStockBalances(){
    if(!operationalInventory)return;
    const d=operationalInventory,lots=new Map(d.lots.map(l=>[l.id,l])),locations=new Map(d.locations.map(l=>[l.id,l]));
    const lot=$("stock-filter-lot").value,facility=$("stock-filter-facility").value,custody=$("stock-filter-custody").value;
    const kind=l=>l?.transit?"transit":l?.delivered?"customer":l?"site":"unknown";
    const rows=d.balances.filter(b=>{const l=locations.get(b.location),k=kind(l);return (!lot||b.lot===lot)&&(!facility||k==="transit"||k==="customer"||l?.facilityId===facility)&&(!custody||k===custody);});
    if(detailVisible("inventory"))directoryRows("inventory-balances",rows.map(b=>{const l=lots.get(b.lot),loc=locations.get(b.location);return [b.lot,l.product,loc?.name??b.location,b.cases,b.reserved,loc?.active?b.cases-b.reserved:"—",l.gramsPerCase/1000,[l.lengthMm,l.widthMm,l.heightMm].join(" × ")];}),8);
    const sum=(a,k)=>a.reduce((n,x)=>n+x[k],0);
    const site=rows.filter(b=>kind(locations.get(b.location))==="site"),transit=rows.filter(b=>kind(locations.get(b.location))==="transit"),customer=rows.filter(b=>kind(locations.get(b.location))==="customer");
    $("stock-filter-status").textContent=rows.length+" balance records · "+sum(site,"cases")+" site cases ("+sum(site,"reserved")+" reserved) · "+sum(transit,"cases")+" pooled transit · "+sum(customer,"cases")+" pooled customer custody.";
    renderStockContext();
}

let ledgerPages={all:null,lot:null},ledgerNeeds=new Set(),ledgerGeneration=0;
const ledgerConfig={all:{table:"inventory-movements",prefix:"inventory-history"},lot:{table:"stock-context-movements",prefix:"stock-history"}};
function clearLedgerPage(kind,message="Awaiting authorised history",pending=false){
    ledgerPages[kind]=null;
    const {table,prefix}=ledgerConfig[kind];
    $(table).replaceChildren();$(prefix+"-status").textContent=message;
    $(prefix+"-latest").dataset.allowed=String(!!operationalInventory);
    $(prefix+"-older").dataset.allowed="false";
    if(pending)ledgerNeeds.add(kind);else ledgerNeeds.delete(kind);
}
function releaseLedger(){
    ledgerGeneration++;
    for(const kind of ["all","lot"])clearLedgerPage(kind);
}
function ledgerScope(kind){
    return kind==="lot"?[$("stock-filter-lot").value,$("stock-filter-facility").value]:["",""];
}
function ledgerVisible(kind){
    return detailVisible("inventory")&&!!operationalInventory&&(kind==="all"||!!$("stock-filter-lot").value);
}
function renderLedgerPage(kind){
    if(!ledgerVisible(kind))return;
    const page=ledgerPages[kind],{table,prefix}=ledgerConfig[kind];
    if(!page)return;
    const name=id=>operationalInventory.locations.find(l=>l.id===id)?.name??id,short=id=>id?id.slice(0,8):"—";
    const labels={opening:"Opening balance",transfer:"Local transfer",receipt:"External receipt",dispatch:"Dispatch",receive:"Received",return:"Returned",shipment_depart:"Shipment departure",shipment_deliver:"Customer delivery",shipment_return:"Shipment return"};
    const rows=page.movements;
    directoryRows(table,kind==="all"?rows.map(m=>[m.sequence,labels[m.kind]??m.kind,m.lot,m.source?name(m.source):m.kind==="receipt"?"External receipt":"Opening balance",name(m.destination),m.cases,short(m.consignment),new Date(m.recordedUtc).toLocaleString("en-ZA")]):rows.map(m=>[m.sequence,m.kind,m.source?name(m.source):"External / opening",name(m.destination),m.cases,m.consignment??"Not linked"]),kind==="all"?8:6);
    $(prefix+"-status").textContent=rows.length?rows.length+" records · sequences "+rows[0].sequence+" to "+rows.at(-1).sequence+(page.nextBefore===null?" · oldest page":" · older records available"):"No matching movements.";
    $(prefix+"-latest").dataset.allowed="true";$(prefix+"-older").dataset.allowed=String(page.nextBefore!==null);
}
async function loadLedgerPage(kind,before=null){
    if(!ledgerVisible(kind))return;
    const snapshot=operationalInventory,generation=ledgerGeneration,scope=ledgerScope(kind),{prefix}=ledgerConfig[kind];
    clearLedgerPage(kind,"Loading history…");
    const query=new URLSearchParams({watermark:String(snapshot.watermark)});
    if(before!==null)query.set("before",String(before));
    if(scope[0])query.set("lot",scope[0]);if(scope[1])query.set("facility",scope[1]);
    try{
        const r=await request("/api/inventory/W1/movements?"+query);
        if(denied(r))return;
        if(snapshot!==operationalInventory||generation!==ledgerGeneration||!ledgerVisible(kind)||JSON.stringify(scope)!==JSON.stringify(ledgerScope(kind)))return;
        if(r.status===409){clearInventory("Inventory ledger changed. Refresh inventory before relying on balances or history.");controls();return;}
        const p=r.data;
        if(r.status!==200||p?.watermark!==snapshot.watermark||!Array.isArray(p.movements)||p.movements.length>100||!p.movements.every((m,i)=>Number.isSafeInteger(m.sequence)&&m.sequence>0&&m.sequence<=snapshot.watermark&&(before===null||m.sequence<before)&&(i===0||m.sequence<p.movements[i-1].sequence))||(p.nextBefore!==null&&p.nextBefore!==p.movements.at(-1)?.sequence))throw Error("Invalid ledger page");
        ledgerPages[kind]=p;renderLedgerPage(kind);
    }catch{if(snapshot===operationalInventory&&generation===ledgerGeneration&&ledgerVisible(kind)&&JSON.stringify(scope)===JSON.stringify(ledgerScope(kind)))clearLedgerPage(kind,"History unavailable. Select Latest to retry.");}
}
function requestLedgerRefresh(){
    if(!inventoryEnabled||busy||!detailVisible("inventory")||!operationalInventory)return;
    if([...ledgerNeeds].some(ledgerVisible))void action(async()=>{for(const kind of ["all","lot"])if(ledgerNeeds.has(kind)&&ledgerVisible(kind))await loadLedgerPage(kind);});
}
function queueLedger(kind){
    clearLedgerPage(kind,"History awaiting retrieval",true);
    requestLedgerRefresh();
}
function renderStockContext(){
    const section=$("stock-context"),lot=$("stock-filter-lot").value,facility=$("stock-filter-facility").value;
    const d=operationalInventory,c=workspaceProjections.inventoryLotContext(d,planningData,lot,facility);
    section.hidden=!c;
    for(const id of ["stock-context-orders","stock-context-consignments"])$(id).replaceChildren();
    $("stock-context-summary").textContent="";
    if(!c){clearLedgerPage("lot");return;}
    const loc=id=>d.locations.find(x=>x.id===id)?.name??id;
    const scope=facility?$("stock-filter-facility").selectedOptions[0]?.textContent:"All physical sites";
    $("stock-context-summary").textContent=lot+" · "+scope+": "+c.siteCases+" site cases ("+c.reserved+" reserved). Across all sites and pools for this lot: "+c.total+" cases held or delivered; "+c.inbound+" opening/received cases; "+c.transit+" in transit and "+c.delivered+" in customer custody (pooled). "+(c.total===c.inbound?"Inventory ledger totals reconcile.":"Inventory ledger mismatch; refresh before relying on totals.")+" "+(c.orders===null?"Order snapshot unavailable.":c.reservationParity?"Separate order and inventory snapshots agree on "+c.reserved+" reserved cases by location.":"Separate order and inventory snapshots disagree; refresh workspace before relying on reservations.");
    if(detailVisible("inventory"))directoryRows("stock-context-orders",(c.orders??[]).map(o=>[o.id,loc(o.source),o.cases,o.reserved,o.status]),5);
    if(detailVisible("inventory"))directoryRows("stock-context-consignments",c.consignments.map(x=>[x.id,loc(x.source),loc(x.destination),x.dispatched,x.received,x.returned,x.dispatched-x.received-x.returned]),7);
    if(detailVisible("inventory"))renderLedgerPage("lot");
    $("stock-context-order-state").textContent=c.orders===null?"Order snapshot unavailable. Refresh workspace.":c.orders.length+" related orders";
}
function clearInventory(message="Awaiting authorised inventory"){
    if(!inventoryEnabled)return;
    operationalInventory=null;releaseLedger();resetStockFilters();renderStockContext();
    inventoryLocations=[];
    for(const id of ["inventory-balances","inventory-locations","inventory-movements","inventory-consignments","transfer-lot","transfer-source","transfer-destination","receipt-lot","receipt-destination","dispatch-lot","dispatch-source","dispatch-destination","settle-consignment"])$(id).replaceChildren();
    for(const id of ["inventory-total","inventory-lots","inventory-active","inventory-transit","inventory-delivered"])$(id).textContent="—";
    for(const id of inventoryButtons){$(id).dataset.allowed="false";$(id).disabled=true;}
    $("inventory-feedback").textContent="";
    $("inventory-status").textContent=message;
}
function renderInventoryHistory(){
    if(!detailVisible("inventory")||!operationalInventory)return;
    const data=operationalInventory,locations=new Map(data.locations.map(l=>[l.id,l]));
    const name=id=>locations.get(id)?.name??id,remaining=c=>c.dispatched-c.received-c.returned,short=id=>id?id.slice(0,8):"—";
    directoryRows("inventory-locations",data.locations.map(l=>[l.name,l.facility,l.transit?"Transit only":l.delivered?"Delivered custody":l.active?"Active":"Inactive"]),3);
    directoryRows("inventory-consignments",data.consignments.map(c=>[short(c.id),c.lot,name(c.source),name(c.destination),c.dispatched,c.received,c.returned,remaining(c),remaining(c)===0?"Reconciled":c.received||c.returned?"Partially reconciled":"In transit"]),9);
    renderLedgerPage("all");
}
function renderInventory(data){
    if(!data||!["locations","lots","balances","inbound","consignments"].every(k=>Array.isArray(data[k]))||!Number.isSafeInteger(data.watermark)||data.watermark<0||!Number.isSafeInteger(data.movementCount)||data.movementCount<0||data.inbound.length!==data.lots.length||data.lots.some(l=>data.inbound.filter(x=>x.lot===l.id&&Number.isSafeInteger(x.cases)&&x.cases>=0).length!==1))throw Error("Invalid inventory");
    data={...data,locations:data.locations.map(l=>({...identityRow(l),facility:identityFacilityName(l.facilityId,l.facility)})),lots:data.lots.map(l=>({...l,product:identityLabel(l.sku,l.product)}))};
    operationalInventory=data;
    const lots=new Map(data.lots.map(l=>[l.id,l])),locations=new Map(data.locations.map(l=>[l.id,l]));
    const name=id=>locations.get(id)?.name??id;
    const remaining=c=>c.dispatched-c.received-c.returned;
    const short=id=>id?id.slice(0,8):"—";
    $("inventory-total").textContent=data.balances.filter(b=>!locations.get(b.location)?.delivered).reduce((sum,b)=>sum+b.cases,0);
    $("inventory-delivered").textContent=data.balances.filter(b=>locations.get(b.location)?.delivered).reduce((sum,b)=>sum+b.cases,0);
    $("inventory-transit").textContent=data.balances.filter(b=>locations.get(b.location)?.transit).reduce((sum,b)=>sum+b.cases,0);
    $("inventory-lots").textContent=data.lots.length;
    inventoryLocations=data.locations.filter(l=>l.active&&!l.transit);
    $("inventory-active").textContent=inventoryLocations.length;
    inventoryOptions("stock-filter-lot",[{id:"",product:"All lots"},...data.lots],l=>l.id?l.id+" · "+l.product:l.product);
    const sites=[...new Map(data.locations.filter(l=>!l.transit&&!l.delivered&&l.facilityId).map(l=>[l.facilityId,{id:l.facilityId,name:l.facility}])).values()];
    inventoryOptions("stock-filter-facility",[{id:"",name:"All facilities"},...sites],l=>l.name);
    resetStockFilters(true);renderStockBalances();renderInventoryHistory();
    for(const prefix of ["transfer","receipt","dispatch"])inventoryOptions(prefix+"-lot",data.lots,l=>l.id+" · "+l.product);
    for(const id of ["transfer-source","receipt-destination","dispatch-source"])inventoryOptions(id,inventoryLocations,l=>l.name);
    $("receipt-submit").dataset.allowed=String(inventoryLocations.length>0&&data.lots.length>0);
    const open=data.consignments.filter(c=>remaining(c)>0);
    inventoryOptions("settle-consignment",open,c=>short(c.id)+" · "+c.lot+" · "+remaining(c)+" cases remaining");
    $("settle-submit").dataset.allowed=String(open.length>0);
    updateDestinations();
    $("inventory-status").textContent="Current authorised inventory · "+data.movementCount+" recorded movements";
    if(detailVisible("inventory"))queueLedger("all");
}
async function loadInventory(){
    if(!inventoryEnabled)return;
    clearInventory("Loading inventory…");
    let response;
    try{response=await request("/api/inventory/W1/summary");}catch{clearInventory("Inventory unavailable. Refresh to try again.");return;}
    if(denied(response))return;
    try{if(response.status!==200)throw Error("Unavailable");renderInventory(response.data);}
    catch{clearInventory("Inventory unavailable. Refresh to try again.");}
}
let operationalResources=null,operationalInventory=null;
function resetResourceFilters(enabled=false){
    for(const id of ["resource-filter","resource-facility","resource-screening"]){$(id).value="";$(id).disabled=!enabled;}
    $("resource-reset").dataset.allowed=String(enabled);$("resource-export").dataset.allowed=String(enabled);$("resource-export").disabled=!enabled||busy;
    if(!enabled){$("resource-facility").replaceChildren();$("resource-filter-status").textContent="Awaiting authorised resources.";}
}
function setWorkbenchMode(prefix,kinds,selected){
    if(!kinds.includes(selected))return;
    for(const kind of kinds){$(prefix+"-pane-"+kind).hidden=kind!==selected;$(prefix+(prefix==="bi"?"-view-":"-mode-")+kind).setAttribute("aria-pressed",String(kind===selected));}
}
const resourceModes=["vehicle","driver","maintenance"],biModes=["service","cost","recovery"];
// Connect reference records only to an exact, currently authorised operational record.
function referenceResource(kind,id){
    const rows=kind==="vehicle"?operationalResources?.vehicles:operationalResources?.drivers;
    return rows?.find(r=>r.id===id)??null;
}
function linkReferenceResourceRows(table,kind){
    if(!operationalResources)return;
    for(const row of $(table).rows){
        const id=row.cells[0]?.textContent,cell=row.cells[1],record=referenceResource(kind,id);
        if(!cell||!record)continue;
        const button=document.createElement("button");button.type="button";button.className="resource-row-link";
        button.textContent=cell.textContent;button.dataset.referenceResource=kind+":"+id;button.disabled=busy;
        button.setAttribute("aria-label","Inspect operational "+kind+" "+record.name+" "+id);
        button.title="Open current operational screening for this exact record";
        button.addEventListener("click",()=>openReferenceResource(kind,id));cell.replaceChildren(button);
    }
}
function openReferenceResource(kind,id){
    if(current!=="ready"||busy||!referenceResource(kind,id))return;
    const focus=()=>{
        if(current!=="ready"||busy||location.hash!=="#resources"||!referenceResource(kind,id))return;
        $("resource-filter").value=id;$("resource-facility").value="";$("resource-screening").value="";
        $("resource-vehicle-admin").open=false;$("resource-driver-admin").open=false;
        renderResourceLists();const value=kind+":"+id;
        if(![...$("resource-inspect").options].some(o=>o.value===value))return;
        $("resource-inspect").value=value;setWorkbenchMode("resource",resourceModes,kind);renderResourceInspector();
        $("resource-inspect").focus();$("resource-inspect").scrollIntoView({block:"center"});
    };
    navigateWorkspaceReview("resources",focus);
}
function selectedResource(){
    if(!operationalResources)return null;
    const value=$("resource-inspect").value,kind=value.startsWith("vehicle:")?"vehicle":value.startsWith("driver:")?"driver":null;
    if(!kind)return null;
    const record=(kind==="vehicle"?operationalResources.vehicles:operationalResources.drivers).find(x=>kind+":"+x.id===value);
    return record?{kind,record}:null;
}
function referenceProfile(kind,id){
    const rows=kind==="vehicle"?fleetData?.vehicles:kind==="driver"?directoryData?.employees:null;
    return rows?.find(r=>r.id===id)??null;
}
function openResourceReference(){
    const selected=selectedResource();
    if(current!=="ready"||busy||!selected||!referenceProfile(selected.kind,selected.record.id))return;
    const {kind,record:{id}}=selected,route=kind==="vehicle"?"fleet":"directory",table=kind==="vehicle"?"vehicles":"employees";
    navigateWorkspaceReview(route,()=>{
        if(current!=="ready"||busy||location.hash!=="#"+route||!referenceProfile(kind,id)||!referenceResource(kind,id))return;
        resetFacets(route,true);$(route+"-filter").value=id;
        if(kind==="vehicle")filterFleet();else filterDirectory();
        // Search may include related matches; the focus target is always the exact stable key.
        const row=[...$(table).rows].find(r=>r.cells[0]?.textContent===id);
        const target=row?.querySelector("button[data-reference-resource]");
        if(target&&target.dataset.referenceResource===kind+":"+id){
            target.focus();target.scrollIntoView({block:"center"});
        }
    });
}
let resourceAdminContext="";
function resetResourceAdmin(){
    $("resource-vehicle-admin").open=false;$("resource-driver-admin").open=false;
    $("resource-description").value="";$("resource-vehicle-action").value="maintenance_start";
    const driver=operationalResources?.drivers.find(x=>x.id===$("resource-driver").value);
    $("resource-duty").value=String(!!driver?.onDuty);
}
function renderResourceInspector(){
    const selection=selectedResource(),key=selection?selection.kind+":"+selection.record.id:"";
    if(key!==resourceAdminContext){resetResourceAdmin();resourceAdminContext=key;}
    $("resource-inspect-title").textContent=selection?selection.record.name+" · "+selection.record.id:"No resource selected";
    let detail="Search and select a vehicle or driver to inspect its current screening.";
    if(selection){
        const {kind,record:x}=selection;
        const facts=kind==="vehicle"?[x.availability,"Payload "+(x.payloadKg??"Unknown")+" kg","Odometer "+(x.odometerKm??"Unknown")+" km"]: [x.onDuty?"On duty":"Off duty",x.credential,"Credential expiry "+(x.expiry??"Unknown")];
        if(kind==="vehicle"){const count=operationalResources.maintenance.filter(m=>m.vehicle===x.id&&!m.closedUtc).length;facts.push(count+" open maintenance records");}
        detail=[x.facility,...facts,x.eligible?"Passes current screening":"Does not pass current screening",x.reason].filter(Boolean).join(" · ");
    }
    $("resource-inspect-detail").textContent=detail;
    $("resource-manage").dataset.allowed=String(!!selection&&(selection.kind==="driver"||selection.record.availability!=="Inactive"));
    const reference=$("resource-reference"),available=!!selection&&!!referenceProfile(selection.kind,selection.record.id);
    reference.hidden=!available;reference.dataset.allowed=String(available);
    reference.textContent=selection?.kind==="driver"?"View staff reference":"View fleet reference";
    controls();
}
function scopedResources(){
    if(!operationalResources)return null;
    const d=operationalResources,q=$("resource-filter").value.trim().toLowerCase(),facility=$("resource-facility").value,screening=$("resource-screening").value;
    const match=x=>(!facility||x.facilityId===facility)&&(!screening||Boolean(x.eligible)===(screening==="eligible"))&&(!q||[x.id,x.name,x.facility,x.reason,x.availability,x.credential].some(v=>String(v??"").toLowerCase().includes(q)));
    const vehicles=d.vehicles.filter(match),drivers=d.drivers.filter(match),ids=new Set(vehicles.map(v=>v.id));
    return {vehicles,drivers,maintenance:d.maintenance.filter(m=>ids.has(m.vehicle))};
}
function exportResources(){
    if(current!=="ready"||busy)return;
    const scope=scopedResources();if(!scope)return;
    const mode=resourceModes.find(kind=>$("resource-mode-"+kind).getAttribute("aria-pressed")==="true");
    if(mode==="vehicle")downloadCsv(["Vehicle ID","Vehicle","Facility ID","Facility","Payload kg","Odometer km","Availability","Pass screening","Screening reason"],scope.vehicles.map(v=>[v.id,v.name,v.facilityId,v.facility,v.payloadKg,v.odometerKm??"Unknown",v.availability,v.eligible,v.reason]),"resource-fleet");
    else if(mode==="driver")downloadCsv(["Driver ID","Driver","Facility ID","Facility","Credential","Expiry","On duty","Pass screening","Screening reason"],scope.drivers.map(v=>[v.id,v.name,v.facilityId,v.facility,v.credential,v.expiry,v.onDuty,v.eligible,v.reason]),"resource-drivers");
    else if(mode==="maintenance")downloadCsv(["Maintenance ID","Vehicle ID","Description","Opened UTC","Completed UTC"],scope.maintenance.map(m=>[m.id,m.vehicle,m.description,m.openedUtc,m.closedUtc??"Open"]),"resource-maintenance");
}
function renderResourceLists(){
    const scope=scopedResources();if(!scope)return;
    const d=operationalResources,{vehicles,drivers,maintenance}=scope;
    directoryRows("resource-vehicles",vehicles.map(v=>[v.id,v.name,v.facility,v.payloadKg,v.odometerKm??"Unknown",v.availability,v.reason]),7);
    directoryRows("resource-drivers",drivers.map(v=>[v.id,v.name,v.facility,v.credential,v.expiry,v.onDuty?"On duty":"Off duty",v.reason]),7);
    const date=v=>v?new Date(v).toLocaleString("en-ZA"):"Open";
    directoryRows("resource-maintenance",maintenance.map(m=>[m.vehicle,m.description,date(m.openedUtc),date(m.closedUtc)]),4);
    for(const [kind,rows] of [["vehicle",vehicles],["driver",drivers]]){
        const target=$("resource-"+(kind==="vehicle"?"vehicles":"drivers"));
        for(const [i,record] of rows.entries()){
            const td=target.rows[i].cells[1],button=document.createElement("button");button.type="button";button.className="resource-row-link";button.textContent=record.name;button.setAttribute("aria-label","Inspect "+record.name+" "+record.id);button.addEventListener("click",()=>{if(!operationalResources)return;$("resource-inspect").value=kind+":"+record.id;renderResourceInspector();$("resource-inspect").focus();});td.replaceChildren(button);
        }
    }
    for(const [kind,n] of [["vehicle",vehicles.length],["driver",drivers.length],["maintenance",maintenance.length]])$("resource-mode-"+kind+"-count").textContent=String(n);
    $("resource-filter-status").textContent=vehicles.length+" of "+d.vehicles.length+" vehicle records · "+drivers.length+" of "+d.drivers.length+" drivers";
    const screened=vehicles.filter(v=>v.eligible).length,roster=drivers.filter(v=>v.eligible).length;
    $("resource-focus-summary").textContent=vehicles.length+" matching vehicles ("+screened+" pass screening) · "+drivers.length+" matching drivers ("+roster+" pass screening). Scope affects inspection, not booking eligibility.";
    inventoryOptions("resource-inspect",[{id:"",name:"Choose a resource"},...vehicles.map(v=>({id:"vehicle:"+v.id,name:v.name+" · "+v.id})),...drivers.map(v=>({id:"driver:"+v.id,name:v.name+" · "+v.id}))],x=>x.name);
    $("resource-inspect").disabled=vehicles.length+drivers.length===0;renderResourceInspector();
}
function clearResources(message="Awaiting authorised resources"){
    if(!inventoryEnabled)return;
    for(const id of ["resource-vehicles","resource-drivers","resource-maintenance","resource-vehicle","resource-driver"])$(id).replaceChildren();
    for(const id of ["resource-vehicles-count","resource-drivers-count","resource-maintenance-count"])$(id).textContent="—";
    for(const id of ["resource-vehicle-submit","resource-driver-submit"]){$(id).dataset.allowed="false";$(id).disabled=true;}
    operationalResources=null;filterFleet();filterDirectory();for(const kind of resourceModes)$("resource-mode-"+kind+"-count").textContent="—";setWorkbenchMode("resource",resourceModes,"vehicle");resetResourceFilters();$("resource-inspect").replaceChildren();$("resource-inspect").disabled=true;$("resource-focus-summary").textContent=message;renderResourceInspector();$("resource-inspect-detail").textContent=message;resetResourceAdmin();resourceAdminContext="";
    $("resource-status").textContent=message;$("resource-feedback").textContent="";
}
async function loadResources(){
    if(!inventoryEnabled)return;
    const prior={query:$("resource-filter").value,facility:$("resource-facility").value,screening:$("resource-screening").value,inspect:$("resource-inspect").value,mode:resourceModes.find(kind=>$("resource-mode-"+kind).getAttribute("aria-pressed")==="true")??"vehicle"};
    clearResources("Loading resources…");
    try{
        const r=await request("/api/resources/W1");if(denied(r))return;
        let d=r.data;if(r.status!==200||!d||!["vehicles","drivers","maintenance"].every(k=>Array.isArray(d[k])))throw Error("Resources unavailable");
        d={...d,vehicles:d.vehicles.map(v=>({...identityRow(v),facility:identityFacilityName(v.facilityId,v.facility)})),drivers:d.drivers.map(v=>({...identityRow(v),facility:identityFacilityName(v.facilityId,v.facility),credential:v.credential==="Fictional heavy vehicle"?"Scenario heavy-vehicle credential":v.credential}))};
        operationalResources=d;
        $("resource-vehicles-count").textContent=d.vehicles.filter(v=>v.eligible).length;
        $("resource-drivers-count").textContent=d.drivers.filter(v=>v.eligible).length;
        $("resource-maintenance-count").textContent=d.maintenance.filter(m=>!m.closedUtc).length;
        const facilities=[...new Map([...d.vehicles,...d.drivers].filter(x=>x.facilityId).map(x=>[x.facilityId,{id:x.facilityId,name:x.facility}])).values()];
        inventoryOptions("resource-facility",[{id:"",name:"All facilities"},...facilities],x=>x.name);
        resetResourceFilters(true);$("resource-filter").value=prior.query;if(facilities.some(f=>f.id===prior.facility))$("resource-facility").value=prior.facility;$("resource-screening").value=prior.screening;renderResourceLists();
        if([...$("resource-inspect").options].some(o=>o.value===prior.inspect))$("resource-inspect").value=prior.inspect;
        const vehicles=d.vehicles.filter(v=>v.availability!=="Inactive");
        inventoryOptions("resource-vehicle",vehicles,v=>v.id+" · "+v.name);
        inventoryOptions("resource-driver",d.drivers,v=>v.id+" · "+v.name);
        $("resource-vehicle-submit").dataset.allowed=String(vehicles.length>0);
        $("resource-driver-submit").dataset.allowed=String(d.drivers.length>0);
        $("resource-status").textContent="Current authorised resource records";setWorkbenchMode("resource",resourceModes,prior.mode);renderResourceInspector();filterFleet();filterDirectory();
    }catch{clearResources("Resources unavailable. Refresh to try again.");}
}
const planButtons=["order-submit","order-cancel-submit","shift-submit","plan-submit","plan-cancel-submit","shipment-submit"];
let planningData=null;
function renderPlanningOrders(){
    const rows=planningData?.orders??[],query=$("planning-order-search").value.trim().toLowerCase(),scope=$("planning-order-scope").value;
    const name=id=>(customerData?.customers??[]).find(c=>c.id===id)?.name??id;
    const visible=rows.filter(o=>(!scope||(scope==="unallocated"?o.status==="Reserved"&&o.cases>o.allocated:o.status===scope))&&(!query||[o.id,o.customer,name(o.customer),o.lot,o.source].some(v=>String(v??"").toLowerCase().includes(query))));
    if(detailVisible("planning"))directoryRows("planning-orders",visible.map(o=>[o.id.slice(0,8),name(o.customer),o.lot,o.source,o.cases,o.allocated,o.delivered,o.reserved,o.status==="Reserved"?o.cases-o.allocated:0,o.status]),10);
    $("planning-order-scope-status").textContent=planningData?visible.length+" of "+rows.length+" orders · view filter only; dispatch demand unchanged.":"Awaiting authorised orders";
    $("planning-records-count").textContent=planningData?rows.length+" records":"";
    $("planning-order-search").disabled=!planningData;$("planning-order-scope").disabled=!planningData;
}
const localDateTime=value=>{const d=new Date(value);return new Date(d.getTime()-d.getTimezoneOffset()*60000).toISOString().slice(0,16);};
function demandWindows(){
    const orders=(planningData?.orders??[]).filter(o=>o.status==="Reserved"&&o.cases>o.allocated&&Number.isFinite(Date.parse(o.windowStart))&&Number.isFinite(Date.parse(o.windowEnd))&&Date.parse(o.windowEnd)>Date.parse(o.windowStart));
    return orders.length?{start:orders.reduce((n,o)=>Math.min(n,Date.parse(o.windowStart)),Infinity),end:orders.reduce((n,o)=>Math.max(n,Date.parse(o.windowEnd)),-Infinity)}:null;
}
function renderDispatchContext(){
    const demand=geography?.demand,resources=operationalResources,window=demandWindows();
    $("opt-use-demand").dataset.allowed=String(!!window&&!!geography);
    const canPrepare=!!window&&!!demand?.length&&!!resources&&!!geography;
    $("opt-prepare").dataset.allowed=String(canPrepare);
    $("opt-prepare-status").textContent=!planningData||!demand||!resources?"Refresh workspace to load demand and resources.":!canPrepare?"No eligible reserved demand window to prepare.":"Ready to compare · "+demand.length+" unallocated orders · "+demand.reduce((n,o)=>n+o.cases,0)+" cases. Server screening determines feasibility.";
    $("opt-demand-context").textContent=!planningData||!demand||!resources?"Demand or resource facts unavailable. Refresh before relying on readiness.":demand.length+" unallocated reserved orders · "+demand.reduce((n,o)=>n+o.cases,0)+" cases · "+demand.filter(o=>o.state==="Scenario estimate available").length+" orders with scenario estimates · "+resources.vehicles.filter(v=>v.category==="Truck"&&v.eligible).length+" screened trucks · "+resources.drivers.filter(v=>v.eligible).length+" screened drivers. Shift, capacity and overlap validation still apply.";
    if(window&&geography&&!$("opt-start").value&&!$("opt-end").value){$("opt-start").value=localDateTime(window.start);$("opt-end").value=localDateTime(window.end);}
}
function readOptimiseInputs(){
    const start=new Date($("opt-start").value),end=new Date($("opt-end").value);
    if(!Number.isFinite(+start)||!Number.isFinite(+end)||+end<=+start)return null;
    return {start:start.toISOString(),end:end.toISOString(),litresPer100:Number($("opt-rate").value),priceCents:Math.round(Number($("opt-price").value)*100)};
}
function previewMatchesInputs(){return !!optimiseInputs&&JSON.stringify(readOptimiseInputs())===JSON.stringify(optimiseInputs);}
function dispatchStep(step){
    for(const [i,id] of ["opt-step-demand","opt-step-review","opt-step-publish"].entries()){
        const node=$(id);node.classList.toggle("done",i<step);if(i===step)node.setAttribute("aria-current","step");else node.removeAttribute("aria-current");
    }
}
function renderStrategyCards(d){
    const host=$("opt-strategy-cards");host.replaceChildren();
    for(const [key,label] of [["baseline","Reference allocation"],["optimised","Improved allocation"]]){
        const a=d[key],card=document.createElement("article"),heading=document.createElement("h4"),total=document.createElement("strong"),detail=document.createElement("p"),cost=document.createElement("p");
        card.className="strategy-card";card.classList.toggle("chosen",key===$("opt-strategy").value);heading.textContent=label+(key===$("opt-strategy").value?" · selected":"");total.textContent=a.servedCases+" / "+(a.servedCases+a.unservedCases)+" cases served";detail.textContent=a.trips.length+" trips · "+a.unservedCases+" unserved"+(a.bounded?" · bounded search":"");cost.textContent="R "+(a.fuelCostCents/100).toLocaleString("en-ZA",{minimumFractionDigits:2,maximumFractionDigits:2})+" estimated fuel · "+a.kilometres+" scenario km";const choose=document.createElement("button");choose.type="button";choose.className="strategy-choice";choose.textContent=key===$("opt-strategy").value?"Selected strategy":"Choose this strategy";choose.dataset.allowed=String(key!==$("opt-strategy").value);choose.addEventListener("click",()=>{if(!optimisePreview)return;$("opt-strategy").value=key;$("opt-strategy").dispatchEvent(new Event("change"));const heading=host.querySelector(".strategy-card.chosen h4");if(heading){heading.tabIndex=-1;heading.focus({preventScroll:true});}});card.append(heading,total,detail,cost,choose);host.append(card);
    }
}
function reviewStrategy(){
    const choice=optimisePreview?.[$("opt-strategy").value],valid=!!choice&&choice.trips.length>0&&previewMatchesInputs();
    $("opt-confirm").disabled=!valid;$("opt-publish").dataset.allowed=String(valid&&$("opt-confirm").checked);dispatchStep(valid&&$("opt-confirm").checked?2:optimisePreview?1:0);
    $("opt-review").textContent=choice?choice.strategy+" · "+choice.trips.length+" trips · "+choice.servedCases+" cases served · "+choice.unservedCases+" unserved. "+(choice.bounded?"Bounded search; results may be incomplete. ":"")+"Publication revalidates current stock, demand, shifts and resources.":"Compare plans before allocating resources.";
    controls();
}
function clearPlanning(message="Awaiting authorised planning"){
    if(!inventoryEnabled)return;
    for(const id of ["planning-orders","planning-shifts","planning-plans","planning-multi","order-customer","order-lot","order-source","order-cancel","shift-driver","plan-order","plan-vehicle","plan-trailer","plan-driver","plan-cancel","shipment-plan","planning-shipments"])$(id).replaceChildren();
    for(const id of ["planning-reserved","planning-published","planning-cost"])$(id).textContent="—";
    for(const id of planButtons){$(id).dataset.allowed="false";$(id).disabled=true;}
    planningData=null;renderStockContext();$("planning-order-search").value="";$("planning-order-scope").value="";$("planning-order-scope-status").textContent=message;$("planning-records-count").textContent="";$("planning-order-search").disabled=true;$("planning-order-scope").disabled=true;$("opt-use-demand").dataset.allowed="false";$("opt-prepare").dataset.allowed="false";$("opt-prepare-status").textContent="Awaiting current demand and resource facts.";$("opt-demand-context").textContent="Awaiting current demand and resource facts.";$("planning-status").textContent=message;$("planning-feedback").textContent="";$("shipment-feedback").textContent="";
}
function renderPlanningTables(){
    if(!detailVisible("planning")||!planningData)return;
    const d=planningData,short=id=>id.slice(0,8),date=v=>new Date(v).toLocaleString("en-ZA"),money=c=>(c/100).toFixed(2);
    directoryRows("planning-shifts",d.shifts.map(s=>[s.driver,date(s.start),date(s.end)]),3);
    directoryRows("planning-plans",d.plans.map(p=>[short(p.id),short(p.order),p.cases,p.vehicle+(p.trailer?" / "+p.trailer:""),p.driver,date(p.start),date(p.end),p.distanceKm,(p.fuelMillilitres/1000).toFixed(2),money(p.fuelCostCents),p.status]),11);
    directoryRows("planning-multi",(d.multiRoutes??[]).map(r=>[short(r.id),r.vehicle,r.driver,r.stops.map(s=>s.customer+" ("+s.cases+")").join(" → "),date(r.start),date(r.end),r.distanceKm,money(r.fuelCostCents),r.stage]),9);
    directoryRows("planning-shipments",d.shipments.map(s=>[short(s.plan),s.customer,s.lot,s.dispatched,s.delivered,s.returned,s.dispatched-s.delivered-s.returned,s.closedUtc?"Closed":s.dispatched===s.delivered+s.returned?"Awaiting depot return":"In transit"]),8);
}
async function loadPlanning(){
    if(!inventoryEnabled)return;
    const orderFilter={query:$("planning-order-search").value,scope:$("planning-order-scope").value};
    clearPlanning("Loading planning…");
    try{
        const r=await request("/api/planning/W1");if(denied(r))return;
        const d=r.data;if(r.status!==200||!d||!["orders","plans","shifts","shipments"].every(k=>Array.isArray(d[k])))throw Error("Planning unavailable");
        planningData=d;renderStockContext();
        const orders=d.orders.filter(o=>o.status==="Reserved"),plans=d.plans.filter(p=>p.status==="Published");
        const short=id=>id.slice(0,8),date=v=>new Date(v).toLocaleString("en-ZA"),money=c=>(c/100).toFixed(2);
        $("planning-reserved").textContent=orders.reduce((sum,o)=>sum+o.reserved,0);
        const multi=(d.multiRoutes??[]).filter(r=>r.stage!=="Cancelled");
        $("planning-published").textContent=plans.length+multi.length;
        $("planning-cost").textContent=money(plans.reduce((sum,p)=>sum+p.fuelCostCents,0)+multi.reduce((sum,r)=>sum+r.fuelCostCents,0));
        $("planning-order-search").value=orderFilter.query;$("planning-order-scope").value=orderFilter.scope;renderPlanningOrders();renderPlanningTables();
        const customers=(customerData?.customers??[]).filter(c=>c.active),lots=operationalInventory?.lots??[],locations=inventoryLocations;
        const drivers=operationalResources?.drivers??[],vehicles=operationalResources?.vehicles??[];
        inventoryOptions("order-customer",customers,c=>c.id+" · "+c.name);inventoryOptions("order-lot",lots,l=>l.id+" · "+l.product);inventoryOptions("order-source",locations,l=>l.name);
        inventoryOptions("order-cancel",orders,o=>short(o.id)+" · "+o.customer);inventoryOptions("shift-driver",drivers,v=>v.id+" · "+v.name);
        inventoryOptions("plan-order",orders.filter(o=>o.allocated<o.cases),o=>short(o.id)+" · "+(o.cases-o.allocated)+" cases unplanned");
        inventoryOptions("plan-vehicle",vehicles.filter(v=>v.category==="Truck"),v=>v.id+" · "+v.name+" · "+v.availability);
        inventoryOptions("plan-trailer",[{id:"",name:"No trailer"},...vehicles.filter(v=>v.category==="Trailer")],v=>v.id?v.id+" · "+v.name+" · "+v.availability:v.name);
        inventoryOptions("plan-driver",drivers,v=>v.id+" · "+v.name+" · "+v.reason);
        inventoryOptions("plan-cancel",plans,p=>short(p.id)+" · "+p.vehicle);
        const executable=d.plans.filter(p=>["Published","In transit","Awaiting depot return"].includes(p.status));
        inventoryOptions("shipment-plan",executable,p=>short(p.id)+" · "+p.status+" · "+p.cases+" cases");
        $("shipment-submit").dataset.allowed=String(executable.length>0);
        for(const [id,allowed] of [["order-submit",customers.length&&lots.length&&locations.length],["order-cancel-submit",orders.length],["shift-submit",drivers.length],["plan-submit",$("plan-order").options.length&&$("plan-vehicle").options.length&&drivers.length],["plan-cancel-submit",plans.length]])$(id).dataset.allowed=String(Boolean(allowed));
        $("planning-status").textContent="Current authorised planning records";
    }catch{clearPlanning("Planning unavailable. Refresh to try again.");}
}
const provinceAnchors={"Western Cape":[190,390],"Northern Cape":[215,235],"Eastern Cape":[380,365],"Free State":[425,230],"North West":[350,145],"Gauteng":[510,145],"Limpopo":[545,65],"Mpumalanga":[640,155],"KwaZulu-Natal":[630,300]};
let geography=null,optimisePreview=null,optimiseInputs=null;
let geographicMap=null,mapEpoch=0,mapProvider=false,mapFacts=null;
function closeGeographicMap(){mapEpoch++;geographicMap?.destroy();geographicMap=null;mapProvider=false;mapFacts=null;$("geo-online-panel").hidden=true;$("tower-map-mode").textContent="Local coordinate overlay";$("geo-open-map").dataset.allowed=String(!!geography);$("geo-online").dataset.allowed="false";$("geo-map-state").textContent="Geographic view closed.";controls();}
async function openGeographicMap(){
    if(!geography||current!=="ready"||geographicMap||!$("geo-online-panel").hidden||$("intelligence").hidden)return;
    const epoch=++mapEpoch;const valid=()=>epoch===mapEpoch&&current==="ready"&&!!geography&&!$("intelligence").hidden;
    $("geo-online-panel").hidden=false;$("geo-map-state").textContent="Loading local renderer…";$("geo-open-map").dataset.allowed="false";controls();
    try{
        const response=await request("/api/map/status");if(!valid()||denied(response))return;if(response.status!==200||!response.data?.renderer)throw Error("Renderer unavailable");
        mapProvider=response.data.provider===true;
        if(!document.getElementById("map-renderer-css")){const link=document.createElement("link");link.id="map-renderer-css";link.rel="stylesheet";link.href="/map-vendor/maplibre-gl.css";document.head.append(link);}
        const module=await import("/operational-map.mjs");if(!valid())return;
        geographicMap=module.createOperationalMap($("geo-basemap"),message=>{if(valid()){$("geo-map-state").textContent=message;$("tower-map-mode").textContent=message.startsWith("OpenFreeMap basemap loaded")?"Online basemap · simulated overlay":message.startsWith("Loading OpenFreeMap")?"Loading online basemap":"Local coordinate overlay · no basemap";}},key=>{if(!valid())return;if([...$("geo-node").options].some(o=>o.value===key)){$("tower-journey").value="";$("geo-node").value=key;renderGeography();}else if([...$("tower-journey").options].some(o=>o.value===key)){$("geo-node").value="";$("tower-journey").value=key;renderGeography();}});
        geographicMap.reset();$("geo-online").dataset.allowed=String(mapProvider);renderGeography();controls();
    }catch{if(valid()){closeGeographicMap();$("geo-map-state").textContent="Map renderer unavailable. Coordinate grid remains available.";}}
}

let optimiseRevision=0,assistedDraftActive=false;
// MX03_DRAFT_QUEUE_BEGIN
function createDraftQueue({eligible,isBusy,run,schedule=setTimeout,unschedule=clearTimeout,delay=250}){
    let pending=null,timer=null;
    function cancel(){if(timer!==null)unschedule(timer);timer=null;pending=null;}
    function flush(){
        timer=null;
        if(pending===null||isBusy())return;
        const key=pending;pending=null;
        if(eligible(key))run(key);
    }
    function wake(){if(timer===null&&pending!==null&&!isBusy())timer=schedule(flush,delay);}
    function offer(key){if(pending!==key){cancel();pending=key;}wake();}
    return Object.freeze({offer,wake,cancel});
}
// MX03_DRAFT_QUEUE_END

const draftRoute=()=>["#planning","#intelligence"].includes(location.hash);
function draftEligible(key){
    return inventoryEnabled&&current==="ready"&&!document.hidden&&draftRoute()&&$("opt-assisted").checked&&
        !!planningData&&!!geography?.demand?.length&&!!operationalResources&&$("opt-prepare").dataset.allowed==="true"&&
        $("opt-preview").dataset.allowed==="true"&&$("optimise-form").checkValidity()&&
        JSON.stringify(readOptimiseInputs())===key&&!previewMatchesInputs();
}
const draftQueue=createDraftQueue({eligible:draftEligible,isBusy:()=>busy,run:()=>{
    assistedDraftActive=true;
    void prepareComparison(true).finally(()=>{assistedDraftActive=false;draftQueue.wake();});
}});
function queueAssistedDraft(afterRefresh=false){
    if(!inventoryEnabled||(busy&&!assistedDraftActive&&!afterRefresh))return;
    const body=readOptimiseInputs(),key=body&&JSON.stringify(body);
    if(key&&draftEligible(key))draftQueue.offer(key);else draftQueue.cancel();
}
function stopAssistedDraft(){
    draftQueue.cancel();
    if(inventoryEnabled)$("opt-assisted").checked=false;
}
function clearOptimiser(){
    draftQueue.cancel();
    optimiseRevision++;
    optimisePreview=null;optimiseInputs=null;$("opt-evidence").open=false;$("opt-open-allocation").dataset.allowed="false";$("opt-config").open=true;$("opt-results").hidden=true;$("opt-strategy-cards").replaceChildren();$("opt-decision-title").textContent="Comparison unavailable";$("opt-decision-detail").textContent="";dispatchStep(0);$("opt-confirm").checked=false;$("opt-confirm").disabled=true;$("opt-review").textContent="Compare plans before allocating resources.";
    for(const id of ["opt-comparison","opt-trips","opt-unserved","opt-consolidation"])$(id).replaceChildren();
    $("opt-consolidation-panel").hidden=true;$("opt-consolidation-status").textContent="";$("multi-offer").replaceChildren();$("multi-publish").dataset.allowed="false";$("multi-publish-confirm").checked=false;
    $("opt-publish").dataset.allowed="false";$("opt-publish").disabled=true;$("opt-export").dataset.allowed="false";$("opt-export").disabled=true;
    $("opt-feedback").textContent="";$("opt-improvement").textContent="";$("opt-bars").replaceChildren();$("opt-visual").hidden=true;
}
async function prepareComparison(assisted=false){
    if(busy||current!=="ready"||!geography||!$("optimise-form").checkValidity())return;
    if(assisted&&!draftEligible(JSON.stringify(readOptimiseInputs())))return;
    clearOptimiser();
    const body=readOptimiseInputs();if(!body){$("opt-feedback").textContent="Choose a valid horizon with an end after its start.";return;}
    const revision=optimiseRevision;
    await action(async()=>{
        $("opt-feedback").textContent=assisted?"Preparing comparison from current inputs…":"Preparing comparison…";
        await refreshToken();
        // An access, input or view change during CSRF acquisition cannot dispatch an obsolete preview.
        if(current!=="ready"||revision!==optimiseRevision||(assisted&&(!draftRoute()||document.hidden||!$("opt-assisted").checked))||JSON.stringify(readOptimiseInputs())!==JSON.stringify(body))return;
        const r=await request("/api/optimise/W1/preview","POST",body);if(denied(r))return;
        if(r.status!==200||!r.data?.result){stopAssistedDraft();if(current==="ready"&&revision===optimiseRevision)$("opt-feedback").textContent="Cannot compare: "+(r.data?.outcome??"unavailable")+". Assisted preparation paused; review before retrying.";return;}
        if(current!=="ready"||revision!==optimiseRevision||JSON.stringify(readOptimiseInputs())!==JSON.stringify(body)||(assisted&&(!draftRoute()||document.hidden||!$("opt-assisted").checked)))return;
        optimiseInputs=body;optimisePreview=r.data.result;$("opt-config").open=false;renderOptimiser();$("opt-feedback").textContent="Preview only. "+optimisePreview.provenance;
    });
}
function clearGeography(message="Awaiting authorised network"){
    if(!inventoryEnabled)return;
    geography=null;renderTowerCustody(null);renderTowerLocation(null);$("tower-clear-selection").hidden=true;$("tower-clear-selection").dataset.allowed="false";$("tower-location-reference").hidden=true;$("tower-journey-label").hidden=true;$("tower-journey").hidden=true;closeGeographicMap();closeJourneyGeography();
    for(const id of ["geo-map","geo-nodes","geo-lanes","geo-node","geo-demand-rows","geo-origin","geo-destination"])$(id).replaceChildren();
    $("geo-status").textContent=message;$("geo-selection").textContent="No authorised location selected.";$("tower-context-title").textContent="National network";$("tower-context-detail").textContent="No authorised network selected.";$("tower-positioned").textContent="";$("tower-journey").replaceChildren();$("tower-journey").disabled=true;$("geo-coordinate-status").textContent="Awaiting authorised coordinates";$("geo-road-status").textContent="Road routing unavailable";$("geo-demand-summary").textContent="No authorised demand snapshot";$("geo-estimate-result").textContent="No authorised route estimate";
    $("opt-preview").dataset.allowed="false";$("opt-preview").disabled=true;clearOptimiser();renderDispatchContext();$("tower-journey-action").dataset.allowed="false";
}
function renderRouteEstimate(){
    if(!geography)return;
    const origin=$("geo-origin").value,destination=$("geo-destination").value;
    const lane=geography.lanes.find(l=>l.facility===origin&&l.customer===destination);
    $("geo-estimate-result").textContent=!origin||!destination?"Select an active origin and customer.":lane?
        lane.roundTripKm+" km round trip · "+lane.minutes+" min scenario duration · "+lane.provenance:
        "Estimate unavailable for this pair. No road distance or duration inferred.";
}
function renderRouteDemand(){
    const rows=geography.demand,covered=rows.filter(x=>x.state==="Scenario estimate available");
    const cases=a=>a.reduce((n,x)=>n+x.cases,0);
    $("geo-demand-summary").textContent=covered.length+" / "+rows.length+" unallocated reserved orders have scenario estimates · "+cases(covered)+" / "+cases(rows)+" cases covered. Estimate coverage is not dispatch feasibility.";
    const filtered=$("geo-demand-gap").checked?rows.filter(x=>x.state!=="Scenario estimate available"):rows;
    directoryRows("geo-demand-rows",filtered.map(x=>[x.order,x.facility,x.customer,x.lot,x.cases,x.roundTripKm??"Unavailable",x.minutes??"Unavailable",x.state,x.provenance]),9);
}
function renderGeography(){
    if(!geography)return;
    const nodes=geography.nodes.filter(n=>(!$("geo-province").value||n.province===$("geo-province").value)&&(!$("geo-type").value||n.kind===$("geo-type").value)&&(!$("geo-active").value||String(n.active)===$("geo-active").value));
    const key=n=>n.kind+":"+n.id,svg=$("geo-map"),ns="http://www.w3.org/2000/svg";
    const selected=$("geo-node").value;
    inventoryOptions("geo-node",[{id:"",name:"Select a location"},...nodes.map(n=>({id:key(n),name:n.id+" · "+n.name}))],n=>n.name);
    $("geo-node").value=nodes.some(n=>key(n)===selected)?selected:"";
    const chosen=nodes.find(n=>key(n)===$("geo-node").value);
    const hasCoordinate=n=>Number.isFinite(n?.latitude)&&Number.isFinite(n?.longitude)&&n.latitude>=-90&&n.latitude<=90&&n.longitude>=-180&&n.longitude<=180;
    renderTowerContext(chosen);
    $("geo-selection").textContent=chosen?[chosen.id,chosen.name,chosen.province,chosen.active?"Active":"Inactive",hasCoordinate(chosen)?chosen.latitude.toFixed(4)+", "+chosen.longitude.toFixed(4):"Coordinates unknown",chosen.coordinateSource].join(" · "):"Select a location.";
    $("geo-road-status").textContent=geography.roadState;
    const positioned=nodes.filter(hasCoordinate);
    $("geo-coordinate-status").textContent=positioned.length+" of "+nodes.length+" filtered locations have fictional coordinates · "+(nodes.length-positioned.length)+" unavailable";
    svg.replaceChildren();
    function add(tag,attrs,content){const e=document.createElementNS(ns,tag);for(const [k,v] of Object.entries(attrs))e.setAttribute(k,String(v));if(content!==undefined)e.textContent=content;svg.append(e);return e;}
    const coordinateMode=$("geo-view").value==="coordinates";
    const points=new Map(),groups={};
    if(coordinateMode){
        // Fixed national coordinate viewport, not a geographic basemap.
        const project=(lat,lon)=>[44+(lon-16)*672/17.5,34+(-22-lat)*400/13.5];
        for(let lon=18;lon<=32;lon+=2){const [x]=project(-22,lon);add("line",{x1:x,y1:34,x2:x,y2:434,class:"geo-grid"});add("text",{x,y:452,"text-anchor":"middle",class:"geo-axis"},lon+"°E");}
        for(let lat=-24;lat>=-34;lat-=2){const [,y]=project(lat,16);add("line",{x1:44,y1:y,x2:716,y2:y,class:"geo-grid"});add("text",{x:38,y:y+4,"text-anchor":"end",class:"geo-axis"},Math.abs(lat)+"°S");}
        for(const n of positioned){const [x,y]=project(n.latitude,n.longitude);if(x>=44&&x<=716&&y>=34&&y<=434)points.set(key(n),[x,y]);}
        svg.setAttribute("aria-label","Fictional location coordinates on a latitude and longitude grid, no basemap");
    }else{
        for(const [name,[x,y]] of Object.entries(provinceAnchors)){
            add("rect",{x:x-67,y:y-32,width:134,height:64,rx:10,class:"geo-province"});
            add("text",{x,y:y-12,"text-anchor":"middle",class:"geo-label"},name);
        }
        for(const n of nodes){if(!provinceAnchors[n.province])continue;const group=groups[n.province]??(groups[n.province]=[]);group.push(n);}
        for(const [province,group] of Object.entries(groups)){
            const [x,y]=provinceAnchors[province];group.forEach((n,i)=>points.set(key(n),[x+(i-(group.length-1)/2)*25,y+12]));
        }
        svg.setAttribute("aria-label","Fictional South African province network schematic");
    }
    if(chosen)for(const lane of geography.lanes){
        const a="Facility:"+lane.facility,b="Customer:"+lane.customer;
        if((key(chosen)===a||key(chosen)===b)&&points.has(a)&&points.has(b)){
            const [x1,y1]=points.get(a),[x2,y2]=points.get(b);
            add("line",{x1,y1,x2,y2,class:"geo-link"});
        }
    }
    for(const n of nodes){
        const pos=points.get(key(n));if(!pos)continue;
        const [x,y]=pos,attrs={class:"geo-point "+(n.kind==="Customer"?"customer ":"facility ")+(n.active?"":"inactive")+(key(n)===$("geo-node").value?" selected":""),"data-location":key(n),tabindex:0,role:"button","aria-label":n.id+" "+n.name+(n.active?" active":" inactive")};
        const marker=n.kind==="Facility"?add("rect",{...attrs,x:x-9,y:y-9,width:18,height:18,rx:2}):add("circle",{...attrs,cx:x,cy:y,r:9});
        const title=document.createElementNS(ns,"title");title.textContent=n.name+" · "+n.id;marker.append(title);
        const select=()=>{$("tower-journey").value="";$("geo-node").value=key(n);renderGeography();};
        marker.addEventListener("click",select);marker.addEventListener("keydown",e=>{if(e.key==="Enter"||e.key===" "){e.preventDefault();select();}});
    }
    directoryRows("geo-nodes",nodes.map(n=>[n.id,n.name,n.kind,n.province,n.active?"Active":"Inactive",hasCoordinate(n)?n.latitude.toFixed(4)+", "+n.longitude.toFixed(4):"Unknown",n.coordinateSource]),7);
    const keys=new Set(nodes.map(key));
    const lanes=geography.lanes.filter(l=>keys.has("Facility:"+l.facility)&&keys.has("Customer:"+l.customer)&&(!chosen||key(chosen)==="Facility:"+l.facility||key(chosen)==="Customer:"+l.customer));
    directoryRows("geo-lanes",lanes.map(l=>[l.facility,l.customer,l.roundTripKm,l.minutes,l.provenance]),5);
    $("geo-open-map").dataset.allowed=String(!geographicMap&&$("geo-online-panel").hidden);controls();
    if(geographicMap){const byKey=new Map(positioned.map(n=>[key(n),n]));const coordinates=n=>[n.longitude,n.latitude];const fc=features=>({type:"FeatureCollection",features});
        const points=fc(positioned.map(n=>({type:"Feature",properties:{key:key(n),kind:n.kind,selected:key(n)===key(chosen??{kind:"",id:""})},geometry:{type:"Point",coordinates:coordinates(n)}})));
        const lines=fc(chosen?lanes.filter(l=>byKey.has("Facility:"+l.facility)&&byKey.has("Customer:"+l.customer)).map(l=>({type:"Feature",properties:{},geometry:{type:"LineString",coordinates:[coordinates(byKey.get("Facility:"+l.facility)),coordinates(byKey.get("Customer:"+l.customer))]}})):[]);
        const active=towerActiveJourneys(),selectedJourney=active.find(j=>j.plan===$("tower-journey").value);
        const movement=journeyGeographicFeatures(active,selectedJourney);
        points.features.push(...movement.points);lines.features.push(...movement.lines);
        $("tower-positioned").textContent=movement.points.length+" of "+active.length+" active journeys positioned";
        geographicMap.update(points,lines);
    }
}
async function loadGeography(){
    if(!inventoryEnabled)return;
    const priorLocation=$("tower-journey").value?"":$("geo-node").value;
    // A successful workspace refresh must not destroy an open journey map.
    // Keep the last committed overlay visible until loadSimulation supplies fresh facts.
    // Failed or denied reads still clear the map via the existing fail-closed path.
    if((journeyGeoMap&&!$("sim-geo-panel").hidden)||(geographicMap&&!$("geo-online-panel").hidden&&!$("intelligence").hidden)){
        $("geo-status").textContent="Refreshing local network…";
        $("sim-geo-coverage").textContent="Refreshing network and journey facts · last committed view";
        $("opt-preview").dataset.allowed="false";clearOptimiser();
    }else clearGeography("Loading local network…");
    try{
        const r=await request("/api/geography/W1");if(denied(r))return;
        if(r.status!==200||!Array.isArray(r.data?.nodes)||!Array.isArray(r.data?.lanes)||!Array.isArray(r.data?.demand))throw Error("Network unavailable");
        geography={...r.data,nodes:r.data.nodes.map(identityRow)};$("geo-status").textContent="Network snapshot loaded · local scenario data";
        for(const [id,kind] of [["geo-origin","Facility"],["geo-destination","Customer"]])inventoryOptions(id,[{id:"",name:"Select "+kind.toLowerCase()},...geography.nodes.filter(n=>n.active&&n.kind===kind)],n=>n.id?n.id+" · "+n.name:n.name);
        renderRouteEstimate();renderRouteDemand();
        $("opt-preview").dataset.allowed="true";renderDispatchContext();renderGeography();
        if(priorLocation&&!$("tower-journey").value&&[...$("geo-node").options].some(o=>o.value===priorLocation)){$("geo-node").value=priorLocation;renderGeography();}
        if(!$("intelligence").hidden)await openGeographicMap();
    }catch{clearGeography("Network data unavailable. Core operations remain separate.");}
}
function renderOptimiser(){
    if(!optimisePreview)return;
    const d=optimisePreview,choice=d[$("opt-strategy").value],money=x=>(x/100).toFixed(2),short=x=>x.slice(0,8),date=x=>new Date(x).toLocaleString("en-ZA");
    $("opt-results").hidden=false;$("opt-open-allocation").dataset.allowed="true";renderStrategyCards(d);
    directoryRows("opt-comparison",[d.baseline,d.optimised].map((a,i)=>[a.strategy,a.trips.length,a.servedCases,a.unservedCases,a.kilometres,money(a.fuelCostCents),a.bounded?"Partial search":"Within bounded model",Number(i?d.optimisedMilliseconds:d.baselineMilliseconds).toFixed(2)]),8);
    const served=a=>{const totals=new Map();for(const t of a.trips)totals.set(t.order,(totals.get(t.order)??0)+t.cases);return JSON.stringify([...totals].sort((x,y)=>x[0].localeCompare(y[0])));};
    const comparable=served(d.baseline)===served(d.optimised)&&!d.baseline.bounded&&!d.optimised.bounded&&d.baseline.fuelCostCents>0;
    const sameService=served(d.baseline)===served(d.optimised),delta=d.baseline.fuelCostCents-d.optimised.fuelCostCents,caseDelta=d.optimised.servedCases-d.baseline.servedCases;
    $("opt-decision-title").textContent=comparable?(delta===0?"Comparable fuel estimates are equal":delta>0?"Improved allocation has lower estimated fuel":"Reference allocation has lower estimated fuel"):!sameService?"Different served demand: compare coverage first":"Fuel comparison not established";
    $("opt-decision-detail").textContent=(caseDelta===0?"Same total served packages":(caseDelta>0?"+":"")+caseDelta+" packages served by improved allocation relative to reference")+". "+(comparable?"Estimated fuel difference: "+biMoney(Math.abs(delta))+". Scenario only, not actual savings.":"Cost differences are not comparable under the current service or search evidence.")+" Review allocations and unserved demand before approval.";
    if(optimiseInputs){const stamp=v=>v.slice(0,16).replace("T"," ");$("opt-decision-detail").textContent+=" Basis: "+stamp(optimiseInputs.start)+" to "+stamp(optimiseInputs.end)+" UTC · "+optimiseInputs.litresPer100+" L/100 km · R"+(optimiseInputs.priceCents/100).toFixed(2)+"/L (scenario).";}
    $("opt-improvement").textContent=comparable?"Comparable estimated fuel improvement: "+(100*(d.baseline.fuelCostCents-d.optimised.fuelCostCents)/d.baseline.fuelCostCents).toFixed(2)+"% (same served orders and quantities; not actual savings).":"Cost improvement N/A: service differs, baseline zero or bounded search. Compare unserved cases and costs separately.";
    const orderLabel=id=>{const o=planningData?.orders.find(x=>x.id===id);return o?short(id)+" · "+customerDisplay(o.customer):short(id);};
    const driverLabel=id=>{const n=operationalResources?.drivers.find(x=>x.id===id)?.name;return n?n+" · "+id:id;};
    directoryRows("opt-trips",choice.trips.map(t=>[orderLabel(t.order),vehicleDisplay(t.vehicle),driverLabel(t.driver),t.cases,date(t.start),date(t.end),t.distanceKm,money(t.fuelCostCents)]),8);
    directoryRows("opt-unserved",choice.unserved.map(o=>[orderLabel(o.order),o.cases,o.reason]),3);
    // Presentation only; exact keys remain available without changing preview or publication payload.
    for(const [i,t] of choice.trips.entries()){const row=$("opt-trips").rows[i];row.dataset.order=t.order;row.dataset.vehicle=t.vehicle;row.dataset.driver=t.driver;row.cells[0].title=t.order;row.cells[0].setAttribute("aria-label",row.cells[0].textContent+" · order "+t.order);}
    for(const [i,o] of choice.unserved.entries()){const row=$("opt-unserved").rows[i];row.dataset.order=o.order;row.cells[0].title=o.order;row.cells[0].setAttribute("aria-label",row.cells[0].textContent+" · order "+o.order);}
    const consolidation=d.consolidation;
    $("opt-consolidation-panel").hidden=!consolidation;
    if(consolidation){
        $("opt-consolidation-status").textContent=consolidation.routes.length+" independent two-stop alternatives"+(consolidation.bounded?" · bounded search":"")+" · "+consolidation.publicationState+". "+consolidation.provenance;
        directoryRows("opt-consolidation",consolidation.routes.map(r=>[r.facility,r.vehicle,r.driver,r.stops.map(s=>s.customer+" ("+short(s.order)+": "+s.cases+" cases, "+date(s.arrival)+")").join(" → "),r.cases,r.separateKm,r.distanceKm,money(r.separateFuelCents-r.fuelCents)]),8);
        inventoryOptions("multi-offer",consolidation.routes.map((r,i)=>({...r,id:String(i)})),r=>r.facility+" · "+r.vehicle+" · "+r.stops.map(s=>s.customer).join(" → "));
        $("multi-publish").dataset.allowed=String(consolidation.routes.length>0);
    }
    const total=Math.max(d.baseline.servedCases+d.baseline.unservedCases,d.optimised.servedCases+d.optimised.unservedCases);
    renderBars("opt-bars",[[d.baseline.strategy,d.baseline.servedCases,total],[d.optimised.strategy,d.optimised.servedCases,total]]);
    $("opt-visual").hidden=false;
    $("opt-export").dataset.allowed="true";reviewStrategy();
}
let simulation=null,replayBefore=null,replayDeferred=false,paceTimer=null,paceRate=0,paceLast=0,paceCredit=0,journeyPage=0;
const journeyPageSize=25;
function renderClockSnapshot(){
    $("sim-clock-tick").textContent=simulation?String(simulation.tick):"—";
    $("sim-clock-mode").textContent=!simulation?"Unavailable":paceRate?"Playing "+paceRate+"×":"Paused";
}
function paceStop(message="Clock stopped. Manual steps available."){
    if(paceTimer!==null)clearInterval(paceTimer);
    paceTimer=null;paceRate=0;paceCredit=0;
    if(!inventoryEnabled)return;
    renderClockSnapshot();
    $("sim-pace-status").textContent=simulation&&message==="Clock stopped. Manual steps available."?"Clock paused · committed tick "+simulation.tick+" · manual steps available":message;
    $("sim-pause").dataset.allowed="false";
    $("sim-run").dataset.allowed=String(simulation!==null);
    $("sim-advance").dataset.allowed=String(simulation!==null);
}
async function paceTick(){
    if(!paceRate)return;
    if(document.hidden||current!=="ready"||!simulation||($("simulation").hidden&&$("intelligence").hidden)){paceStop("Clock stopped: simulation view unavailable.");controls();return;}
    const now=performance.now(),elapsed=now-paceLast;paceLast=now;
    // Do not catch up after a suspended browser or stalled foreground scheduler.
    if(elapsed>5000){paceStop("Clock stopped: pacing interrupted. Review committed time.");controls();return;}
    if(busy){return;}
    paceCredit+=elapsed*paceRate/60000;
    const minutes=Math.min(1440,Math.floor(paceCredit));
    if(minutes===0)return;
    paceCredit-=minutes;
    const expectedTick=simulation.tick;
    await action(async()=>{
        await refreshToken();
        if(!paceRate)return;
        const r=await request("/api/simulation/W1","POST",{id:crypto.randomUUID(),kind:"advance",minutes,expectedTick});
        if(denied(r))return;
        if(r.status!==200||r.data?.outcome!=="committed"){paceStop("Clock stopped: advance not confirmed. Refresh to verify committed time.");return;}
        await loadSimulation(replayVisible());
        if(!simulation||simulation.tick!==expectedTick+minutes){paceStop("Clock stopped: refreshed tick differs. Review committed time.");return;}
        if(paceRate)$("sim-pace-status").textContent="Running "+paceRate+"× · committed tick "+simulation.tick;
    });
}
function setJourneyField(id,visible){const field=$(id);field.closest("label").hidden=!visible;field.disabled=!visible;}
function journeyMilestone(j,tick){
    if(!j)return "No committed journey selected";
    if(j.pausedTick!=null)return "Movement paused; resolve the incident before continuing";
    if(j.stage==="Published")return "Awaiting confirmed departure";
    if(["At customer","At stop"].includes(j.stage))return "Service decision required; arrival is not acceptance";
    if(j.stage==="At depot")return "Reconcile outstanding custody before closure";
    if(["Closed","Cancelled"].includes(j.stage))return j.stage;
    if(Number.isInteger(j.dueTick)&&Number.isInteger(tick))return "Next scheduled milestone: virtual tick "+j.dueTick+" · "+Math.max(0,j.dueTick-tick)+" virtual min remaining";
    return "Next scheduled milestone unavailable";
}
function departureFacts(p,multi=false){
    if(!p)return "";
    const driver=(directoryData?.employees??[]).find(e=>e.id===p.driver)?.name;
    const destinations=multi?p.stops.map(s=>customerDisplay(s.customer)).join(" → "):customerDisplay(p.customer);
    const cases=multi?p.stops.reduce((n,s)=>n+s.cases,0):p.cases;
    return [identityVehicleDisplay(p.vehicle)+" · "+p.vehicle,"Driver: "+(driver?driver+" · "+p.driver:p.driver),"Destination: "+destinations,cases+" planned cases · "+(multi?"two-stop route":p.minutes+" virtual min/leg")].join("\n");
}
function renderDepartureContext(){
    const p=simulation?.ready.find(x=>x.plan===$("sim-ready").value);
    $("sim-depart-basis").textContent=p?departureFacts(p):"No authorised departure facts.";
    $("sim-depart-context").textContent=p?identityVehicleDisplay(p.vehicle)+" · "+p.plan.slice(0,8)+" · "+p.cases+" planned cases · "+p.minutes+" virtual min/leg · Awaiting confirmed inspection and loading.":"No committed assignment selected.";
}
function journeyRecoveryHint(j){
    if(!j||j.pausedTick==null)return "";
    if(j.breakdownState==="Repair required")return "Repair evidence or a screened replacement is required before movement can resume.";
    if(j.breakdownState==="Cleared for rescreening")return "Repair recorded; resource re-screening and explicit resume confirmation are still required.";
    if(j.breakdownState)return "Review the current recovery state and permitted actions before resuming.";
    return "Delay remains active until explicitly cleared and resumed.";
}
function custodyReviewFacts(prefix){
    const multi=prefix==="multi",kind=$(prefix+"-kind").value;
    const j=multi?simulation?.multiRoutes.find(x=>x.id===$("multi-route").value):simulation?.journeys.find(x=>x.plan===$("sim-journey").value);
    if(!j)return null;
    const outstanding=x=>x.dispatched-x.delivered-x.returned;
    const total=multi?j.stops.reduce((n,s)=>n+outstanding(s),0):outstanding(j);
    const stop=multi?j.stops.find(s=>String(s.sequence)===$("multi-stop").value):null;
    const quantity=["deliver","return"].includes(kind);
    const available=quantity?(multi?(stop?outstanding(stop):0):total):kind==="handover"?total:0;
    return {kind,total,quantity,available};
}
function renderJourneyActionReview(prefix){
    const multi=prefix==="multi",select=$(multi?"multi-route":"sim-journey"),kind=$(prefix+"-kind"),key=select.value;
    const j=multi?simulation?.multiRoutes.find(x=>x.id===key):simulation?.journeys.find(x=>x.plan===key);
    const target=$(prefix+"-action-review"),facts=custodyReviewFacts(prefix),fill=$(prefix+"-use-outstanding");
    const offer=!!facts?.quantity&&Number.isInteger(facts.available)&&facts.available>0&&!$(prefix+"-cases").disabled;
    fill.hidden=!offer;fill.dataset.allowed=String(offer);fill.disabled=busy||!offer;
    if(offer)fill.textContent="Use outstanding "+facts.available;
    delete target.dataset.custody;
    if(!j||!kind.value){target.textContent="No authorised action selected.";return;}
    const fields=[kind.selectedOptions[0]?.textContent??kind.value,"Assignment "+key.slice(0,8)];
    if(multi&&!$("multi-stop").disabled)fields.push($("multi-stop").selectedOptions[0]?.textContent??"No stop selected");
    if(!$(prefix+"-cases").disabled)fields.push("Cases: "+($(prefix+"-cases").value===""?"not entered":$(prefix+"-cases").value));
    if(!$(prefix+"-replacement").disabled)fields.push("Replacement: "+($(prefix+"-replacement").selectedOptions[0]?.textContent??"not selected"));
    if(!$(prefix+"-reason").disabled)fields.push($(prefix+"-reason").value.trim()?"Evidence entered":"Evidence not entered");
    let balance="";
    if(facts?.quantity){
        const input=$(prefix+"-cases"),n=Number(input.value);
        const valid=input.value!==""&&Number.isInteger(n)&&n>0&&n<=facts.available;
        target.dataset.custody=valid?"valid":"invalid";
        balance=valid?" Projected remaining custody: "+(facts.total-n)+" cases if confirmed and committed.":" Select a confirmed quantity between 1 and "+facts.available+"; current total custody "+facts.total+".";
    }else if(facts?.kind==="close"){
        target.dataset.custody=facts.total===0?"valid":"invalid";
        balance=facts.total===0?" No outstanding custody in this snapshot; server must validate closure.":" "+facts.total+" outstanding cases must be reconciled before closure.";
    }else if(facts?.kind==="leave")balance=" "+facts.total+" outstanding cases remain in transit until explicitly reconciled.";
    target.textContent=fields.join(" · ")+". Pending confirmation; not committed."+balance+(journeyRecoveryHint(j)?" "+journeyRecoveryHint(j):"");
}
function renderSingleActionContext(){
    const j=simulation?.journeys.find(x=>x.plan===$("sim-journey").value),kind=$("sim-kind").value;
    const quantity=["deliver","return","handover"].includes(kind),reason=["delay","breakdown","repair","handover"].includes(kind);
    setJourneyField("sim-cases",!!j&&quantity);setJourneyField("sim-reason",!!j&&reason);setJourneyField("sim-replacement",!!j&&kind==="handover");
    const remaining=j?j.dispatched-j.delivered-j.returned:null;
    $("sim-cases").min=String(j&&quantity?(kind==="handover"?remaining:1):0);$("sim-cases").max=String(j&&quantity?Math.max(0,remaining):1000000);
    $("sim-action-context").textContent=j?identityVehicleDisplay(j.vehicle)+" · "+(j.pausedTick!==null?"Paused":j.stage)+" · "+remaining+" cases in custody · "+j.delivered+" accepted · "+j.returned+" returned"+(j.incident?" · "+j.incident:"")+" · "+journeyMilestone(j,simulation.tick):"No active single-stop journey selected. Use the departure queue to start a committed plan.";
    renderJourneyActionReview("sim");
}
function clearJourneyDraft(){
    $("sim-confirm").checked=false;$("sim-cases").value="0";$("sim-reason").value="";$("sim-replacement").value="";renderJourneyActionReview("sim");
}
function journeyState(j){return j?JSON.stringify([j.plan,j.stage,j.pausedTick,j.breakdownState,j.assignmentVersion,j.dispatched,j.delivered,j.returned]):null;}
let journeyGeoMap=null,journeyGeoEpoch=0,journeyGeoProvider=false;
function closeJourneyGeography(){
    journeyGeoEpoch++;journeyGeoMap?.destroy();journeyGeoMap=null;journeyGeoProvider=false;
    $("sim-geo-panel").hidden=true;$("sim-geo-open").dataset.allowed=String(!!simulation&&!!geography);$("sim-geo-online").dataset.allowed="false";
    $("sim-geo-state").textContent="Geographic journey view closed.";$("sim-geo-coverage").textContent="";controls();
}
async function openJourneyGeography(){
    if(!simulation||!geography||current!=="ready"||!$("sim-geo-panel").hidden||$("simulation").hidden)return;
    const epoch=++journeyGeoEpoch;
    const valid=()=>epoch===journeyGeoEpoch&&current==="ready"&&!!simulation&&!!geography&&!$("simulation").hidden;
    $("sim-geo-panel").hidden=false;$("sim-geo-state").textContent="Loading local renderer…";$("sim-geo-open").dataset.allowed="false";controls();
    try{
        const r=await request("/api/map/status");if(!valid()||denied(r))return;
        if(r.status!==200||!r.data?.renderer)throw Error("Renderer unavailable");
        journeyGeoProvider=r.data.provider===true;
        if(!document.getElementById("map-renderer-css")){const link=document.createElement("link");link.id="map-renderer-css";link.rel="stylesheet";link.href="/map-vendor/maplibre-gl.css";document.head.append(link);}
        const module=await import("/operational-map.mjs");if(!valid())return;
        journeyGeoMap=module.createOperationalMap($("sim-geo-map"),message=>{if(valid())$("sim-geo-state").textContent=message;},key=>{
            if(valid()&&[...$("sim-map-select").options].some(o=>o.value===key)){$("sim-map-select").value=key;renderJourneyBoard();}
        });
        journeyGeoMap.reset();$("sim-geo-online").dataset.allowed=String(journeyGeoProvider);renderJourneyBoard();
    }catch{if(valid()){closeJourneyGeography();$("sim-geo-state").textContent="Renderer unavailable. The local schematic remains available.";}}
}
// Multi-stop route progress comes from committed moving minutes, never wall time.
// Shared view adapters pass current server snapshots, never duplicate state.
const {journeyProgress,multiLegPosition,orderMatchesRecordScope,locationDemand,biJourneys}=workspaceProjections;
let projectedBoard=[],projectedActive=[];
function replaceSimulation(snapshot){
    simulation=snapshot;
    projectedBoard=snapshot?workspaceProjections.journeyBoardRows(snapshot):[];
    projectedActive=projectedBoard.filter(j=>!["Closed","Cancelled","Published"].includes(j.stage));
}
const journeyBoardRows=()=>projectedBoard;
const journeyGeographicFeatures=(rows,selected)=>workspaceProjections.journeyGeographicFeatures(simulation,geography,rows,selected);
function journeyPosition(j){
    if(j.multiRoute)return multiLegPosition(j,(kind,id)=>{
        const n=geography?.nodes.find(x=>x.kind===kind&&x.id===id),a=provinceAnchors[n?.province];
        return a?[a[0]+(kind==="Facility"?-21:21),a[1]+12]:null;
    });
    const a=provinceAnchors[j.originProvince],b=provinceAnchors[j.customerProvince],movement=journeyProgress(j);
    if(!a||!b||!movement)return null;
    const origin=[a[0]-21,a[1]+12],destination=[b[0]+21,b[1]+12],{fraction,progress}=movement;
    return {origin,destination,x:origin[0]+(destination[0]-origin[0])*fraction,y:origin[1]+(destination[1]-origin[1])*fraction,progress};
}
function renderJourneyGeography(rows,selected){
    $("sim-geo-open").dataset.allowed=String(!!simulation&&!!geography&&$("sim-geo-panel").hidden);
    if(!journeyGeoMap||!geography)return;
    const {points,lines}=journeyGeographicFeatures(rows,selected);
    const fc=features=>({type:"FeatureCollection",features});
    $("sim-geo-coverage").textContent=points.length+" of "+rows.length+" page journeys positioned · "+(rows.length-points.length)+" unavailable · committed tick "+simulation.tick;
    journeyGeoMap.update(fc(points),fc(lines));
}
function renderJourneyMap(rows){
    const svg=$("sim-map"),ns="http://www.w3.org/2000/svg";
    svg.replaceChildren();svg.dataset.virtualTick=String(simulation.tick);
    stableJourneyOptions("sim-map-select",rows.map(j=>({id:j.plan,name:j.vehicle+" · "+j.plan.slice(0,8)+" · "+j.stage})),x=>x.name);
    const selected=rows.find(j=>j.plan===$("sim-map-select").value);
    $("sim-map-select").disabled=!rows.length;
    $("sim-map-inspect").dataset.allowed=String(!!selected&&selected.stage!=="Closed");
    function add(tag,attrs,content){const e=document.createElementNS(ns,tag);for(const [k,v] of Object.entries(attrs))e.setAttribute(k,String(v));if(content!==undefined)e.textContent=content;svg.append(e);return e;}
    for(const [name,[x,y]] of Object.entries(provinceAnchors)){
        add("rect",{x:x-67,y:y-32,width:134,height:64,rx:10,class:"geo-province"});
        add("text",{x,y:y-12,"text-anchor":"middle",class:"geo-label"},name);
    }
    const positioned=rows.map(j=>({j,p:journeyPosition(j)})).filter(x=>x.p);
    const selection=positioned.find(x=>x.j.plan===selected?.plan);
    if(selection){const p=selection.p,path=p.path??[p.origin,p.destination];
        for(let i=1;i<path.length;i++)add("line",{x1:path[i-1][0],y1:path[i-1][1],x2:path[i][0],y2:path[i][1],class:"sim-map-route"});
        add("rect",{x:path[0][0]-5,y:path[0][1]-5,width:10,height:10,class:"sim-map-origin"});
        for(const destination of (p.path?path.slice(1,-1):path.slice(1)))add("circle",{cx:destination[0],cy:destination[1],r:5,class:"sim-map-destination"});}
    const clusters=new Map();
    for(const item of positioned){if(item===selection)continue;const key=Math.round(item.p.x/12)+":"+Math.round(item.p.y/12);if(!clusters.has(key))clusters.set(key,[]);clusters.get(key).push(item);}
    for(const group of clusters.values()){
        const x=group.reduce((n,o)=>n+o.p.x,0)/group.length,y=group.reduce((n,o)=>n+o.p.y,0)/group.length;
        const g=add("g",{"data-member-count":group.length,"aria-label":group.length+" simulated journeys",class:"sim-map-cluster"});
        const point=document.createElementNS(ns,"circle");point.setAttribute("cx",x);point.setAttribute("cy",y);point.setAttribute("r",group.length>1?11:6);g.append(point);
        if(group.length>1){const label=document.createElementNS(ns,"text");label.setAttribute("x",x);label.setAttribute("y",y+4);label.setAttribute("text-anchor","middle");label.textContent=group.length;g.append(label);}
    }
    if(selection){
        const p=selection.p,j=selection.j;
        add("circle",{cx:p.x,cy:p.y,r:8,class:"sim-map-selected"+(j.pausedTick!==null?" paused":""),"data-plan":j.plan,"data-progress":p.progress??"unknown","data-member-count":1,"aria-label":j.vehicle+" "+(j.pausedTick!==null?"paused":j.stage)});
    }
    const count=positioned.length;
    $("sim-map-status").textContent=count+" of "+rows.length+" page journeys positioned · "+(rows.length-count)+" unavailable · committed tick "+simulation.tick;
    renderJourneyGeography(rows,selected);
    $("sim-map-detail").textContent=selected?[selected.vehicle,selected.originFacility??"Origin unknown",...(selected.multiRoute?["Two-stop route","via "+selected.customer]:[selected.originProvince??"Province unknown","to "+selected.customer,selected.customerProvince??"Province unknown"]),selected.pausedTick!==null?"Paused":selected.stage,selection?.p.progress!==null&&selection?.p.progress!==undefined?(selection.p.progress*100).toFixed(1)+"% round-trip movement":"Movement progress unknown",selection?"Illustrative position":"Position unavailable"].join(" · "):"No matching journey selected.";
}
function renderJourneyBoard(){
    if(!simulation)return;
    const query=$("sim-filter").value.trim().toLowerCase(),stage=$("sim-stage").value;
    const all=journeyBoardRows();
    const active=all.filter(j=>j.stage!=="Closed"&&j.stage!=="Cancelled"),moving=active.filter(j=>j.pausedTick===null&&["Outbound","Between stops","Returning"].includes(j.stage)),service=active.filter(j=>j.pausedTick===null&&["At customer","At stop","At depot"].includes(j.stage));
    for(const [id,n] of [["board-moving",moving.length],["board-service",service.length],["board-paused",active.filter(j=>j.pausedTick!==null).length],["board-closed",all.filter(j=>j.stage==="Closed").length]])$(id).textContent=String(n);
    const rows=all.filter(j=>(!stage||(stage==="Paused"?j.pausedTick!==null:j.stage===stage&&j.pausedTick===null))&&
        (!query||[j.plan,j.vehicle,j.originalVehicle,j.driver,j.customer,j.incident??""].some(v=>String(v).toLowerCase().includes(query))));
    journeyPage=Math.max(0,Math.min(journeyPage,Math.ceil(rows.length/journeyPageSize)-1));
    const first=journeyPage*journeyPageSize,visible=rows.slice(first,first+journeyPageSize),short=x=>x?.slice(0,8)??"Unknown";
    directoryRows("sim-journeys",visible.map(j=>[short(j.plan),j.vehicle+" · v"+j.assignmentVersion+(j.assignmentVersion>1?" (original "+j.originalVehicle+")":""),j.driver,j.customer,j.stage,j.pausedTick!==null?"Paused":j.dueTick??"Unknown",j.dispatched,j.delivered,j.returned,j.dispatched-j.delivered-j.returned,[j.incident,j.breakdownState].filter(Boolean).join(" · ")||"None"]),11);
    for(const [i,j] of visible.entries()){
        if(j.stage==="Closed"||j.stage==="Cancelled")continue;
        const cell=$("sim-journeys").rows[i].cells[0],button=document.createElement("button");button.type="button";button.className="journey-row-link";button.textContent=short(j.plan);button.setAttribute("aria-label","Inspect journey "+j.plan+" "+j.vehicle);const plan=j.plan;button.addEventListener("click",()=>{const current=simulation&&journeyBoardRows().find(x=>x.plan===plan&&x.stage!=="Closed"&&x.stage!=="Cancelled");if(current)selectJourneyControl(current);});cell.replaceChildren(button);
    }
    directoryRows("sim-telemetry",visible.map(j=>{const m=j.telemetry;return [short(j.plan),m?.movingMinutes??"Unknown",m?(m.distanceMetres/1000).toFixed(3):"Unknown",Number.isFinite(m?.fuelMillilitres)?(m.fuelMillilitres/1000).toFixed(3):"Unknown",m?(m.fuelCostCents/100).toFixed(2):"Unknown",m?.lastTick??"Unknown"];}),6);
    $("sim-board-status").textContent=(rows.length?(first+1)+"-"+(first+visible.length):"0")+" of "+rows.length+" matching journeys · "+all.length+" total";
    $("sim-prev-page").dataset.allowed=String(journeyPage>0);
    $("sim-next-page").dataset.allowed=String(first+visible.length<rows.length);
    renderJourneyMap(visible);controls();
}
function towerActiveJourneys(){return projectedActive;}
function identityVehicleDisplay(id){return (fleetData?.vehicles??[]).find(v=>v.id===id)?.name??id;}
function renderTowerCustody(j){
    $("tower-custody").hidden=!j;
    $("tower-movement").hidden=!j;$("tower-journey-action").hidden=!j;
    const p=j?(j.multiRoute?journeyPosition(j):journeyProgress(j)):null,progress=p?.progress;
    const known=Number.isFinite(progress)&&progress>=0&&progress<=1;
    $("tower-movement-progress").hidden=!known;$("tower-movement-progress").value=known?progress:0;
    $("tower-movement-detail").textContent=!j?"Movement evidence unavailable":(known?(progress*100).toFixed(1)+"% of scenario movement · ":"Movement progress unavailable · ")+(j.pausedTick!==null?"Paused":j.stage)+" · committed tick "+simulation.tick;
    for(const [id,value] of [["tower-custody-remaining",j?j.dispatched-j.delivered-j.returned:"—"],["tower-custody-accepted",j?j.delivered:"—"],["tower-custody-returned",j?j.returned:"—"]])$(id).textContent=String(value);
}
function towerSelectedLocation(){
    if(!geography||$("tower-journey").value)return null;
    return geography.nodes.find(n=>n.kind+":"+n.id===$("geo-node").value)??null;
}
function renderTowerLocation(node){
    const target=$("tower-location-demand"),review=$("tower-location-review"),counts=locationDemand(bi,node);
    target.hidden=!node;
    $("tower-focus-card").dataset.selection=node?"location":$("tower-journey-action").hidden?"network":"journey";
    $("tower-location-demand-title").textContent=node?.kind==="Facility"?"Origin demand":node?.kind==="Customer"?"Destination demand":"Location demand";
    for(const [id,key] of [["tower-location-open","open"],["tower-location-outstanding","outstanding"],["tower-location-overdue","overdue"]])$(id).textContent=counts?biNumber(counts[key]):"—";
    $("tower-location-basis").textContent=!node?"":!counts?"Authorised analytics snapshot unavailable.":(node.kind==="Facility"?"Orders originating here":"Orders destined here")+" · all lots · non-cancelled outstanding orders · snapshot tick "+bi.tick+". Package counts are descriptive across lots.";
    const select=node?.kind==="Facility"?$("bi-facility"):$("bi-order-customer");
    const allowed=!!counts&&[...select.options].some(o=>o.value===node.id);
    review.dataset.allowed=String(allowed);review.disabled=busy||!allowed;
    review.classList.toggle("primary",allowed);
    // One visually dominant contextual action; general planning remains available.
    $("tower-plan").classList.toggle("primary",!node&&$("tower-journey-action").hidden);
}
function openTowerLocationOrders(){
    const node=towerSelectedLocation();
    if(!bi||!node)return;
    const select=node.kind==="Facility"?$("bi-facility"):$("bi-order-customer");
    if(![...select.options].some(o=>o.value===node.id))return;
    $("bi-facility").value=node.kind==="Facility"?node.id:"";$("bi-lot").value="";$("bi-order-customer").value=node.kind==="Customer"?node.id:"";$("bi-order-scope").value="outstanding";
    renderAnalytics();setWorkbenchMode("bi",biModes,"service");$("bi-order-detail").open=true;
    openExceptionReview("analytics",node.kind==="Facility"?"bi-facility":"bi-order-customer");
}
function renderTowerContext(chosen){
    const active=towerActiveJourneys(),select=$("tower-journey"),previous=select.value;
    stableJourneyOptions("tower-journey",[{id:"",name:"Select an active journey"},...active.map(j=>({id:j.plan,name:identityVehicleDisplay(j.vehicle)+" · "+(j.pausedTick!==null?"Paused":j.stage)}))],x=>x.name);
    select.value=active.some(j=>j.plan===previous)?previous:"";
    select.disabled=!simulation||active.length===0;select.hidden=select.disabled;$("tower-journey-label").hidden=select.disabled;
    const j=active.find(x=>x.plan===select.value);
    $("tower-journey-action").dataset.allowed=String(!!j);$("tower-journey-action").disabled=busy||!j;
    $("tower-journey-action").textContent=!j?"Manage selected journey":j.pausedTick!==null?"Review paused journey":["At customer","At stop"].includes(j.stage)?"Review service decision":j.stage==="At depot"?"Review return and closure":"Manage selected journey";
    $("tower-journey-status").textContent=!simulation?"Journey state unavailable":active.length+(active.length===1?" active journey":" active journeys")+" · committed tick "+simulation.tick;
    $("tower-positioned").textContent=geographicMap?"Updating positioned journeys…":"Coordinate view shows sites; use Journey details for movement.";
    $("tower-context-title").textContent=j?identityVehicleDisplay(j.vehicle):chosen?chosen.name:"National network";
    renderTowerCustody(j);renderTowerLocation(j?null:chosen);
    const selected=!!j||!!chosen;$("tower-clear-selection").hidden=!selected;$("tower-clear-selection").dataset.allowed=String(selected);$("tower-clear-selection").disabled=busy||!selected;$("tower-location-reference").hidden=!!j||!chosen;
    const name=id=>(customerData?.customers??[]).find(x=>x.id===id)?.name??id;
    $("tower-context-detail").textContent=j?[j.pausedTick!==null?"Paused":j.stage,"Driver: "+((directoryData?.employees??[]).find(e=>e.id===j.driver)?.name??j.driver),"Destination: "+String(j.customer).split(" → ").map(name).join(" → "),"Dispatched "+j.dispatched+" · accepted "+j.delivered+" · returned "+j.returned+" cases",journeyMilestone(j,simulation?.tick),j.incident??"" ].filter(Boolean).join("\n"):chosen?[chosen.kind,chosen.province,chosen.active?"Active":"Inactive"].join(" · "):"Select a site or active journey to inspect its context.";
}
function renderDepartureQueue(){
    const rows=[...(simulation?.ready??[]).map(p=>({id:"single:"+p.plan,label:identityVehicleDisplay(p.vehicle)+" · "+p.cases+" cases · "+p.plan.slice(0,8)})),...(simulation?.multiRoutes??[]).filter(r=>r.stage==="Published").map(r=>({id:"multi:"+r.id,label:identityVehicleDisplay(r.vehicle)+" · two stops · "+r.stops.reduce((n,s)=>n+s.cases,0)+" cases · "+r.id.slice(0,8)}))];
    stableJourneyOptions("opt-ready",[{id:"",label:"Select a committed assignment"},...rows],r=>r.label);
    $("opt-ready").disabled=!rows.length;
    renderDepartureQueueSelection();
    $("opt-ready-status").textContent=!simulation?"Journey state unavailable. Refresh before departure.":rows.length+" published assignments awaiting departure.";
}
function renderDepartureQueueSelection(){
    const value=$("opt-ready").value,[kind,id]=value.split(":");
    const p=kind==="single"?simulation?.ready.find(x=>x.plan===id):kind==="multi"?simulation?.multiRoutes.find(x=>x.id===id&&x.stage==="Published"):null;
    $("opt-open-ready").dataset.allowed=String(!!p);
    $("opt-ready-context").textContent=p?departureFacts(p,kind==="multi"):simulation?"Select an assignment to review.":"No authorised departure facts.";
}
let journeyMode=null;
function setJourneyMode(mode,explicit=false){
    if(!["depart","single","multi"].includes(mode))return;
    if(explicit&&journeyMode!==mode){$("sim-inspection").checked=false;clearJourneyDraft();$("multi-confirm").checked=false;}
    journeyMode=mode;
    for(const kind of ["depart","single","multi"]){$("journey-pane-"+kind).hidden=kind!==mode;$("journey-mode-"+kind).setAttribute("aria-pressed",String(kind===mode));}
    $("journey-action-slot").hidden=mode==="depart";
}
function updateJourneyDesk(){
    const single=(simulation?.journeys??[]).filter(j=>j.stage!=="Closed").length,multi=(simulation?.multiRoutes??[]).filter(r=>!["Closed","Cancelled"].includes(r.stage)).length,depart=simulation?.ready.length??0;
    for(const [kind,n] of [["depart",depart],["single",single],["multi",multi]])$("journey-count-"+kind).textContent=simulation?String(n):"—";
    if(!journeyMode)setJourneyMode(single?"single":multi?"multi":"depart");
    else setJourneyMode(journeyMode);
}
function focusJourneyControl(id){
    setJourneyMode(id==="sim-ready"?"depart":id==="multi-route"?"multi":"single");
    navigateWorkspaceReview("simulation",()=>{if(!$(id).disabled)$(id).focus();});
}
// Explicit inspection shares the authorised active journey across the tower and desk.
// Do not promote published, closed or unavailable assignments into a live map selection.
function syncActiveJourneySelection(id){
    if(!inventoryEnabled||current!=="ready"||!towerActiveJourneys().some(x=>x.plan===id))return;
    if(![...$("tower-journey").options].some(o=>o.value===id))renderTowerContext(null);
    if([...$("tower-journey").options].some(o=>o.value===id)){
        $("tower-journey").value=id;$("geo-node").value="";
        if(geography&&!$("intelligence").hidden)renderGeography();
    }
}
function selectJourneyControl(j){
    if(!j)return;
    syncActiveJourneySelection(j.plan);
    if(j.multiRoute){$("multi-route").value=j.plan;multiControls();focusJourneyControl("multi-route");}
    else {$("sim-journey").value=j.plan;clearJourneyDraft();simActions();focusJourneyControl("sim-journey");}
}
function clearSimulation(message="Awaiting authorised simulation"){
    if(!inventoryEnabled)return;
    replaceSimulation(null);renderClockSnapshot();renderTowerCustody(null);for(const id of ["board-moving","board-service","board-paused","board-closed"])$(id).textContent="—";journeyMode=null;updateJourneyDesk();journeyMode=null;closeJourneyGeography();replayBefore=null;replayDeferred=false;journeyPage=0;renderDepartureQueue();$("tower-journey-action").dataset.allowed="false";
    $("tower-journey").replaceChildren();$("tower-journey").disabled=true;$("tower-journey-status").textContent="Journey state unavailable";$("tower-positioned").textContent="";$("tower-context-title").textContent="National network";$("tower-context-detail").textContent="No authorised journey selected.";if(geography&&!$("intelligence").hidden)renderGeography();
    for(const id of ["multi-journeys","multi-route","multi-kind","multi-stop","multi-replacement"])$(id).replaceChildren();$("multi-act").dataset.allowed="false";$("multi-confirm").checked=false;$("multi-cases").value="0";$("multi-reason").value="";$("multi-reason").disabled=true;$("multi-reason").required=false;$("multi-replacement").disabled=true;$("multi-replacement").required=false;$("multi-feedback").textContent="";
    $("sim-filter").value="";$("sim-stage").value="";$("sim-filter").disabled=true;$("sim-stage").disabled=true;
    $("sim-board-status").textContent="Awaiting authorised journeys";$("sim-map").replaceChildren();delete $("sim-map").dataset.virtualTick;$("sim-map-select").replaceChildren();$("sim-map-select").disabled=true;$("sim-map-status").textContent="Awaiting authorised journeys";$("sim-map-detail").textContent="No authorised journey selected.";clearJourneyDraft();$("sim-inspection").checked=false;
    $("sim-replay-status").textContent="Awaiting event history";$("sim-backup-status").textContent="";$("sim-backup-confirm").checked=false;
    for(const id of ["sim-ready","sim-journey","sim-kind","sim-journeys","sim-events","sim-telemetry","sim-replacement"])$(id).replaceChildren();
    for(const id of ["sim-tick","sim-open","sim-paused"])$(id).textContent="—";
    for(const id of ["sim-advance","sim-start","sim-submit","sim-latest","sim-older","sim-backup","sim-run","sim-pause","sim-prev-page","sim-next-page","sim-map-inspect"]){$(id).dataset.allowed="false";$(id).disabled=true;}
    renderTowerExceptions(bi);
    $("sim-status").textContent=message;$("sim-feedback").textContent="";renderSingleActionContext();$("multi-action-context").textContent="Journey state unavailable.";for(const id of ["multi-stop","multi-cases","multi-reason","multi-replacement"])setJourneyField(id,false);renderDepartureContext();renderJourneyActionReview("multi");
}
function multiControls(){
    const route=(simulation?.multiRoutes??[]).find(r=>r.id===$("multi-route").value);
    const allowed=route?.pausedTick!=null?(route.breakdownState==="Repair required"?["repair","handover"]:route.breakdownState?["resume","handover"]:["resume"]):route?.stage==="Published"?["start","cancel"]:route?.stage==="At stop"?["deliver","leave"]:route?.stage==="At depot"?["return","close"]:route?.dueTick!=null?["delay","breakdown"]:[];
    stableJourneyOptions("multi-kind",allowed.map(id=>({id})),x=>({start:"Confirm departure / loaded cargo",cancel:"Cancel before departure",deliver:"Confirm accepted cases",leave:"Leave current stop",return:"Return outstanding cases at depot",close:"Close reconciled route",delay:"Report journey delay",breakdown:"Report vehicle breakdown",repair:"Record repair and inspection",resume:"Re-screen same resources and resume",handover:"Confirm replacement vehicle and cargo"}[x.id]));
    const kind=$("multi-kind").value,quantity=kind==="deliver"||kind==="return",handover=kind==="handover",reason=["delay","breakdown","repair","handover"].includes(kind);
    const stops=quantity?(route?.stops??[]).filter(s=>kind==="deliver"?s.sequence===route.currentStop&&s.dispatched>s.delivered+s.returned:s.dispatched>s.delivered+s.returned):[];
    stableJourneyOptions("multi-stop",stops.map(s=>({...s,id:String(s.sequence)})),s=>customerDisplay(s.customer)+" · "+(s.dispatched-s.delivered-s.returned)+" remaining");
    const remaining=handover?route.stops.reduce((n,s)=>n+s.dispatched-s.delivered-s.returned,0):0;
    const selected=stops.find(s=>String(s.sequence)===$("multi-stop").value);
    const candidates=handover?(operationalResources?.vehicles??[]).filter(v=>v.id!==route.vehicle&&v.facilityId===route.facility&&v.category==="Truck"&&v.eligible):[];
    stableJourneyOptions("multi-replacement",[{id:"",name:"Select replacement"},...candidates],v=>v.id?v.id+" · "+v.name:v.name);
    $("multi-replacement").disabled=!handover;$("multi-replacement").required=handover;$("multi-replacement").value="";
    $("multi-stop").disabled=!quantity;$("multi-cases").disabled=!quantity&&!handover;
    $("multi-reason").disabled=!reason;$("multi-reason").required=reason;$("multi-reason").value="";
    $("multi-cases").value=quantity?"":String(remaining);$("multi-cases").min=String(handover?remaining:quantity?1:0);$("multi-cases").max=String(handover?remaining:selected?selected.dispatched-selected.delivered-selected.returned:0);$("multi-confirm").checked=false;
    $("multi-act").dataset.allowed=String(!!route&&allowed.length>0&&(!quantity||stops.length>0)&&(!handover||candidates.length>0));
    for(const [id,visible] of [["multi-stop",quantity],["multi-cases",quantity||handover],["multi-reason",reason],["multi-replacement",handover]])setJourneyField(id,!!route&&visible);
    $("multi-action-context").textContent=route?identityVehicleDisplay(route.vehicle)+" · "+(route.pausedTick!=null?"Paused":route.stage)+" · "+route.stops.map(s=>customerDisplay(s.customer)+": "+(s.dispatched-s.delivered-s.returned)+" in custody").join(" · ")+" · "+journeyMilestone(route,simulation.tick):"No two-stop route selected. Published routes can be selected here for departure.";
    renderJourneyActionReview("multi");
    controls();
}
function renderMultiJourneys(){
    const routes=simulation?.multiRoutes??[];
    directoryRows("multi-journeys",routes.map(r=>[r.id.slice(0,8),r.vehicle+(r.assignmentVersion>1?" (v"+r.assignmentVersion+")":""),r.pausedTick!=null?(r.breakdownState??"Delayed")+": "+r.incident:r.stage,r.currentStop,r.pausedTick!=null?"Paused":r.dueTick??"—",r.stops.map(s=>s.customer+": "+s.delivered+"/"+s.dispatched+" accepted, "+s.returned+" returned").join(" · "),(r.distanceMetres/1000).toFixed(2),(r.accruedFuelCents/100).toFixed(2)]),8);
    stableJourneyOptions("multi-route",routes.filter(r=>!["Closed","Cancelled"].includes(r.stage)),r=>r.id.slice(0,8)+" · "+vehicleDisplay(r.vehicle)+" · "+(r.pausedTick!=null?(r.breakdownState??"Delayed"):r.stage));
    multiControls();
}
function simActions(){
    const j=simulation?.journeys.find(j=>j.plan===$("sim-journey").value);
    let actions=[];
    if(j){
        if(j.pausedTick!==null){
            actions=j.breakdownState==="Repair required"?[["repair","Record repair and inspection"]]:[["resume",j.breakdownState?"Re-screen and resume after repair":"Clear delay and resume"]];
            if(j.breakdownState)actions.push(["handover","Confirm replacement truck and custody"]);
        }
        else if(j.stage==="Outbound"||j.stage==="Returning")actions=[["delay","Report journey delay"],["breakdown","Report simulated breakdown"]];
        else if(j.stage==="At customer")actions=[["deliver","Confirm accepted delivery"],["leave","Leave customer for depot"]];
        else if(j.stage==="At depot")actions=[["return","Confirm stock returned"],["close","Close reconciled journey"]];
    }
    stableJourneyOptions("sim-kind",actions.map(([id,name])=>({id,name})),a=>a.name);
    const currentTruck=operationalResources?.vehicles.find(v=>v.id===j?.vehicle);
    const candidates=currentTruck?(operationalResources?.vehicles??[]).filter(v=>v.id!==currentTruck.id&&v.category==="Truck"&&v.facilityId===currentTruck.facilityId&&v.eligible):[];
    stableJourneyOptions("sim-replacement",[{id:"",name:"Select truck"},...candidates],v=>v.name? v.id?v.id+" · "+v.name:v.name:v.id);
    $("sim-submit").dataset.allowed=String(actions.length>0);renderSingleActionContext();controls();
}
function replayVisible(){return inventoryEnabled&&current==="ready"&&!$("simulation").hidden&&$("journey-history-details").open;}
function deferReplay(){
    replayDeferred=true;replayBefore=null;$("sim-events").replaceChildren();
    $("sim-older").dataset.allowed="false";$("sim-latest").dataset.allowed="true";
    $("sim-replay-status").textContent="Event history deferred during playback. Open history to load the latest events.";
}
function refreshDeferredReplay(){
    if(!replayDeferred||busy||!replayVisible())return;
    replayDeferred=false;void action(()=>loadReplay(null));
}
function renderReplay(page){
    replayDeferred=false;
    directoryRows("sim-events",page.events.map(e=>[e.sequence,e.tick,e.plan?.slice(0,8)??"—",e.kind,e.detail]),5);
    replayBefore=page.nextBefore??null;
    $("sim-older").dataset.allowed=String(replayBefore!==null);
    $("sim-latest").dataset.allowed="true";
    $("sim-replay-status").textContent=page.events.length?"Events "+page.events[page.events.length-1].sequence+" to "+page.events[0].sequence+" · read-only":"No events in this page.";
}
async function loadReplay(before){
    replayDeferred=false;
    const r=await request("/api/simulation/W1/replay"+(before===null?"":"?before="+encodeURIComponent(before)));
    if(denied(r))return;
    if(r.status!==200||!Array.isArray(r.data?.events)){$("sim-replay-status").textContent="Event history unavailable; live state unchanged.";return;}
    renderReplay(r.data);
}
async function loadSimulation(includeReplay=true){
    if(!inventoryEnabled)return;
    const previous=simulation,selected=$("sim-journey").value,ready=$("sim-ready").value,kind=$("sim-kind").value;
    $("sim-status").textContent="Loading journeys…";
    try{
        const r=await request("/api/simulation/W1"+(includeReplay?"":"?includeReplay=false"));if(denied(r))return;
        const d=r.data;if(r.status!==200||!Number.isInteger(d?.tick)||!["journeys","ready","events","multiRoutes"].every(k=>Array.isArray(d[k])))throw Error("Unavailable");
        replaceSimulation(d);renderClockSnapshot();updateJourneyDesk();renderDepartureQueue();const open=d.journeys.filter(j=>j.stage!=="Closed"),short=x=>x?.slice(0,8)??"—";
        renderMultiJourneys();
        const multiOpen=(d.multiRoutes??[]).filter(r=>!["Published","Cancelled","Closed"].includes(r.stage));
        $("sim-tick").textContent=d.tick;$("sim-open").textContent=open.length+multiOpen.length;$("sim-paused").textContent=open.filter(j=>j.pausedTick!==null).length+multiOpen.filter(r=>r.pausedTick!=null).length;
        $("sim-filter").disabled=false;$("sim-stage").disabled=false;renderJourneyBoard();
        if(includeReplay)renderReplay(d);else deferReplay();$("sim-backup").dataset.allowed="true";
        if(geography&&!$("intelligence").hidden)renderGeography();
        stableJourneyOptions("sim-ready",d.ready.map(p=>({...p,id:p.plan})),p=>short(p.plan)+" · "+p.vehicle+" · "+p.cases+" cases · "+p.minutes+" min/leg");
        stableJourneyOptions("sim-journey",open.map(j=>({...j,id:j.plan})),j=>short(j.plan)+" · "+vehicleDisplay(j.vehicle)+" · "+(j.pausedTick!==null?"Paused":j.stage));
        $("sim-start").dataset.allowed=String(d.ready.length>0);$("sim-advance").dataset.allowed=String(!paceRate);$("sim-run").dataset.allowed=String(!paceRate);$("sim-pause").dataset.allowed=String(!!paceRate);simActions();
        // Never carry an incident/delivery confirmation to another assignment or changed custody state.
        const oldJourney=previous?.journeys.find(j=>j.plan===selected),newJourney=d.journeys.find(j=>j.plan===$("sim-journey").value);
        if(journeyState(oldJourney)!==journeyState(newJourney)||kind!==$("sim-kind").value)clearJourneyDraft();
        if(ready!==$("sim-ready").value||JSON.stringify(previous?.ready.find(p=>p.plan===ready))!==JSON.stringify(d.ready.find(p=>p.plan===$("sim-ready").value)))$("sim-inspection").checked=false;
        renderDepartureContext();
        renderTowerExceptions(bi);
        $("sim-backup-confirm").checked=false;
        $("sim-status").textContent="Persisted virtual clock; movement is simulated";
        if(!paceRate&&(!previous||/^(Clock idle|Clock paused|Clock stopped\. Manual steps)/.test($("sim-pace-status").textContent)))$("sim-pace-status").textContent="Clock paused · committed tick "+d.tick+" · manual steps available";
    }catch{clearSimulation("Simulation unavailable. Refresh to try again.");paceStop("Clock stopped: simulation unavailable.");}
}
 let bi=null,biOrderRows=[],biTripRows=[],biCostRows=[],biRecoveryRows=[],biPairedRows=[];
const biOrderHeaders=["Order","Facility","Customer","Lot","Requested","Accepted","Allocated","Reserved","Due by cutoff","Status"];
const biTripHeaders=["Plan","Order","Origin","Lot","Original vehicle","Effective vehicle","Status","Planned km","Planned fuel R","Simulated km","Accrued fuel R","Accepted cases","Journey type"];
const biCostHeaders=["Plan","Version","Recorded UTC","Duty min","R/hour","Labour R","Tolls R","Reserve R/km","Maintenance R","Recovery R","Modelled total R","Journey type","Planned fuel R"];
const biRecoveryHeaders=["Plan","Origin","Lot","Opened tick","Resolved tick","Status","Virtual minutes"];
const biCostFields=[["bi-duty","dutyMinutes",1],["bi-hourly","hourlyCents",100],["bi-toll","tollCents",100],["bi-reserve","reserveCentsPerKm",100],["bi-recovery-cost","recoveryCents",100]];
function latestCost(plan){return bi?.costVersions.filter(x=>x.plan===plan).reduce((a,x)=>!a||x.version>a.version?x:a,null)??null;}
function fillCostForm(){
    const v=latestCost($("bi-cost-plan").value);
    for(const [id,key,factor] of biCostFields)$(id).value=v?.[key]==null?"":String(v[key]/factor);
    $("bi-cost-confirm").checked=false;
    $("bi-cost-status").textContent=v?"Latest version "+v.version+"; saving appends a new version.":"No existing assumptions; blank values remain unknown.";
    $("bi-cost-save").dataset.allowed=String(!!bi&&!!$("bi-cost-plan").value);
    controls();
}
const biNumber=n=>Number(n).toLocaleString("en-ZA");
const biMoney=c=>"R "+(c/100).toLocaleString("en-ZA",{minimumFractionDigits:2,maximumFractionDigits:2});
function renderBars(id,rows){
    const target=$(id);target.replaceChildren();
    if(!rows.length){const p=document.createElement("p");p.className="muted";p.textContent="No matching demand";target.append(p);return;}
    for(const [name,value,total] of rows){
        const row=document.createElement("div");row.className="data-bar";
        const text=document.createElement("div");text.className="data-bar-label";
        const label=document.createElement("strong");label.textContent=name;
        const count=document.createElement("span");count.textContent=biNumber(value)+" / "+biNumber(total);
        text.append(label,count);const bar=document.createElement("progress");bar.max=Math.max(1,total);bar.value=value;bar.setAttribute("aria-label",name+": "+value+" of "+total+" cases");
        row.append(text,bar);target.append(row);
    }
}
function openExceptionReview(route,target){
    navigateWorkspaceReview(route,()=>{if(!$(target).disabled){$(target).focus();$(target).scrollIntoView({block:"center"});}});
}
function pausedExceptionJourneys(snapshot){
    if(!simulation||!snapshot||simulation.tick!==snapshot.tick)return [];
    const rows=towerActiveJourneys().filter(j=>j.pausedTick!=null);
    return rows.length===snapshot.openIncidents?rows.sort((a,b)=>a.pausedTick-b.pausedTick||a.plan.localeCompare(b.plan)):[];
}
function appendPausedExceptionLinks(row,snapshot){
    const paused=pausedExceptionJourneys(snapshot);
    if(!paused.length)return;
    const list=document.createElement("div");list.className="incident-assignments";
    for(const j of paused.slice(0,3)){
        const a=document.createElement("a"),state=document.createElement("small");
        a.href="#simulation";a.dataset.incidentPlan=j.plan;
        a.textContent=identityVehicleDisplay(j.vehicle)+" · "+j.plan.slice(0,8);
        state.textContent=(j.breakdownState??"Delay")+" · paused at tick "+j.pausedTick;
        a.addEventListener("click",ev=>{
            ev.preventDefault();
            if(current!=="ready"||busy)return;
            const latest=pausedExceptionJourneys(bi).find(x=>x.plan===j.plan);
            if(latest){selectJourneyControl(latest);return;}
            $("sim-filter").value="";$("sim-stage").value="Paused";journeyPage=0;
            if(simulation)renderJourneyBoard();
            openExceptionReview("simulation","sim-stage");
        });
        list.append(a,state);
    }
    if(paused.length>3){const more=document.createElement("small");more.textContent=(paused.length-3)+" more paused assignments in the category review.";list.append(more);}
    row.append(list);
}
function renderTowerExceptions(snapshot){
    const target=$("tower-exceptions-list"),first=$("tower-exceptions-summary").textContent==="Exceptions unavailable";target.replaceChildren();
    if(!snapshot){$("tower-exceptions").open=false;$("tower-exceptions-summary").textContent="Exceptions unavailable";$("tower-exceptions-basis").textContent="Awaiting authorised operational snapshot";return;}
    const orders=snapshot.orders.filter(x=>x.status!=="Cancelled"&&x.due&&x.delivered<x.requested),trucks=snapshot.fleet.filter(x=>x.active&&x.status!=="Available");
    const rows=[["paused","Paused journeys",snapshot.openIncidents,"#simulation",snapshot.openBreakdowns+" open breakdowns (may overlap)"],["overdue","Overdue orders",orders.length,"#analytics",biNumber(orders.reduce((n,x)=>n+x.requested-x.delivered,0))+" outstanding packages in due orders"],["fleet","Active trucks unavailable",trucks.length,"#resources","Point-in-time status, not shift eligibility"]];
    const flagged=rows.filter(x=>x[2]>0);
    if(first)$("tower-exceptions").open=flagged.length>0;
    $("tower-exceptions-summary").textContent=flagged.length?flagged.length+" flagged exception "+(flagged.length===1?"category":"categories"):"No flagged exceptions";
    $("tower-exceptions-basis").textContent="Workspace snapshot · virtual tick "+snapshot.tick+" · not filtered by map";
    for(const [key,name,n,href,detail] of flagged){const row=document.createElement("article"),link=document.createElement("a"),note=document.createElement("p");row.className="tower-exception-row";row.dataset.exception=key;row.dataset.count=String(n);link.href=href;link.textContent=name+" · "+biNumber(n);note.textContent=detail;note.className="muted";link.addEventListener("click",ev=>{if(key==="paused"&&simulation){ev.preventDefault();$("sim-filter").value="";$("sim-stage").value="Paused";journeyPage=0;renderJourneyBoard();openExceptionReview("simulation","sim-stage");}else if(key==="overdue"&&bi){ev.preventDefault();$("bi-facility").value="";$("bi-lot").value="";$("bi-order-scope").value="overdue";$("bi-order-customer").value="";renderAnalytics();setWorkbenchMode("bi",biModes,"service");$("bi-order-detail").open=true;openExceptionReview("analytics","bi-order-scope");}else if(key==="fleet"&&operationalResources){ev.preventDefault();resetResourceFilters(true);renderResourceLists();setWorkbenchMode("resource",resourceModes,"vehicle");openExceptionReview("resources","resource-filter");}});row.append(link,note);if(key==="paused")appendPausedExceptionLinks(row,snapshot);target.append(row);}
}
function renderOpsOverview(){
    renderTowerExceptions(bi);renderTowerLocation(towerSelectedLocation());
    const fields=["ops-orders","ops-cases","ops-overdue","ops-trucks","ops-trucks-detail","ops-paused","ops-breakdowns","ops-site","ops-transit","ops-customer","ops-fulfilment-text"];
    if(!bi){
        for(const id of fields)$(id).textContent="—";
        $("ops-fulfilment").value=0;$("ops-asof").textContent="No authorised operational snapshot";
        $("ops-alerts").replaceChildren();const p=document.createElement("p");p.className="muted";p.textContent="Operational snapshot unavailable. Refresh workspace.";$("ops-alerts").append(p);return;
    }
    const active=bi.orders.filter(x=>x.status!=="Cancelled"),open=active.filter(x=>x.delivered<x.requested),sum=(rows,key)=>rows.reduce((s,x)=>s+x[key],0);
    const demand=sum(active,"requested"),delivered=sum(active,"delivered"),overdue=open.filter(x=>x.due),overdueCases=sum(overdue,"requested")-sum(overdue,"delivered");
    const trucks=bi.fleet.filter(x=>x.active),available=trucks.filter(x=>x.status==="Available");
    $("ops-orders").textContent=biNumber(open.length);$("ops-cases").textContent=biNumber(demand-delivered);$("ops-overdue").textContent=biNumber(overdueCases)+" overdue cases";
    $("ops-trucks").textContent=available.length+" / "+trucks.length;$("ops-trucks-detail").textContent=available.filter(x=>!x.booked).length+" available and unbooked";
    $("ops-paused").textContent=biNumber(bi.openIncidents);$("ops-breakdowns").textContent=biNumber(bi.openBreakdowns)+" open breakdowns";
    $("ops-fulfilment").value=demand?delivered/demand:0;$("ops-fulfilment-text").textContent=demand?biNumber(delivered)+" of "+biNumber(demand)+" packages accepted":"No non-cancelled demand";
    for(const [id,kind] of [["ops-site","Site"],["ops-transit","Transit"],["ops-customer","Customer"]])$(id).textContent=biNumber(sum(bi.stock.filter(x=>x.custody===kind),"cases"))+" cases";
    $("ops-asof").textContent="Snapshot "+new Date(bi.cutoff).toLocaleString("en-ZA")+" · virtual tick "+bi.tick;
    const alerts=[["Overdue orders",overdue.length,"#planning"],["Paused journeys",bi.openIncidents,"#simulation"],["Open breakdowns",bi.openBreakdowns,"#simulation"],["Active trucks unavailable",trucks.length-available.length,"#resources"]];
    const target=$("ops-alerts");target.replaceChildren();
    for(const [name,n,href] of alerts){
        const link=document.createElement("a");link.href=href;link.className="ops-alert";
        const label=document.createElement("span");label.textContent=name;const value=document.createElement("strong");value.textContent=biNumber(n);if(n>0)link.classList.add("attention");link.append(label,value);target.append(link);
    }
}
function clearAnalytics(message="Awaiting authorised snapshot"){
    if(!inventoryEnabled)return;
    setWorkbenchMode("bi",biModes,"service");bi=null;biOrderRows=[];biTripRows=[];biCostRows=[];biRecoveryRows=[];biPairedRows=[];$("bi-paired-rows").replaceChildren();$("bi-paired-detail").open=false;renderAnalyticsReview();for(const id of ["bi-service-brief","bi-cost-brief","bi-recovery-brief"])$(id).textContent="Unavailable until an authorised snapshot is loaded.";$("bi-multi-summary").textContent="";for(const id of ["bi-paired-fuel","bi-recovery-outcome","bi-custody-outcome"])$(id).replaceChildren();for(const id of ["bi-paired-basis","bi-recovery-basis","bi-custody-basis"])$(id).textContent="Awaiting authorised snapshot.";renderOpsOverview();for(const id of ["bi-facility-bars","bi-fuel-evidence","bi-custody-visual","bi-fleet-visual"])$(id).replaceChildren();$("bi-scope-label").textContent="No authorised data";$("bi-scope-count").textContent="";
    for(const id of ["bi-orders","bi-trips","bi-stock","bi-fleet","bi-cost-versions","bi-recovery-rows","bi-cost-plan","bi-facility","bi-lot"])$(id).replaceChildren();
    for(const id of ["bi-demand","bi-delivered","bi-outstanding","bi-infull","bi-planned","bi-accrued","bi-closed","bi-cost-km","bi-efficiency","bi-cost-case","bi-fill","bi-overdue","bi-due-basis","bi-coverage","bi-stock-summary","bi-fleet-summary"])$(id).textContent="—";
    $("bi-order-scope").value="";$("bi-order-scope").disabled=true;$("bi-order-customer").replaceChildren();$("bi-order-customer").disabled=true;$("bi-order-scope-status").textContent="Awaiting authorised order records";$("bi-export-orders").textContent="Export cohort orders (CSV)";$("bi-order-detail").open=false;
    $("bi-volume-coverage").textContent="";$("bi-fulfilment").value=0;$("bi-status").textContent=message;$("bi-model-summary").textContent="";$("bi-recovery-summary").textContent="";$("bi-cost-status").textContent="";for(const [id] of biCostFields)$(id).value="";$("bi-cost-confirm").checked=false;
    for(const id of ["bi-export-orders","bi-export-trips","bi-export-costs","bi-export-recovery","bi-paired-review","bi-paired-export","bi-cost-save"]){$(id).dataset.allowed="false";$(id).disabled=true;}
}
// One row per plan or consolidated route, never one fuel row per stop.
const facilityDisplay=id=>{const n=directoryData?.facilities.find(x=>x.id===id)?.name;return n?n+" · "+id:id;};
const customerDisplay=id=>{const n=customerData?.customers.find(x=>x.id===id)?.name;return n?n+" · "+id:id;};
const lotDisplay=id=>{const n=operationalInventory?.lots.find(x=>x.id===id)?.product;return n?n+" · "+id:id;};
const vehicleDisplay=id=>{const n=fleetData?.vehicles.find(x=>x.id===id)?.name;return n?n+" · "+id:id;};
function renderEvidenceTiles(id,items){
    const host=$(id);host.replaceChildren();
    for(const [label,value] of items){const tile=document.createElement("div"),caption=document.createElement("span"),number=document.createElement("strong");caption.textContent=label;number.textContent=biNumber(value);tile.append(caption,number);host.append(tile);}
}
function renderFacilityDemand(groups){
    const target=$("bi-facility-bars");target.replaceChildren();
    const rows=[...groups.values()].sort((a,b)=>(b[2]-b[1])-(a[2]-a[1])||b[2]-a[2]||a[0].localeCompare(b[0]));
    if(!rows.length){const p=document.createElement("p");p.className="muted";p.textContent="No matching demand";target.append(p);return;}
    const max=Math.max(1,...rows.map(x=>x[2]));
    for(const [id,accepted,requested] of rows){
        const row=document.createElement("article");row.className="bi-demand-row";row.dataset.facility=id;
        const label=document.createElement("div");label.className="bi-demand-label";
        const button=document.createElement("button");button.type="button";button.className="bi-drill";button.textContent=facilityDisplay(id);button.setAttribute("aria-label","Filter demand to "+facilityDisplay(id));button.addEventListener("click",()=>{if(!bi||![...$("bi-facility").options].some(o=>o.value===id))return;$("bi-facility").value=id;renderAnalytics();$("bi-facility").focus();});
        const values=document.createElement("span");values.textContent=biNumber(requested-accepted)+" outstanding / "+biNumber(requested)+" requested";label.append(button,values);
        const track=document.createElement("div");track.className="bi-demand-track";track.setAttribute("role","img");track.setAttribute("aria-label",biNumber(accepted)+" accepted, "+biNumber(requested-accepted)+" outstanding, "+biNumber(requested)+" requested packages");
        for(const [kind,n] of [["accepted",accepted],["outstanding",requested-accepted]]){const part=document.createElement("span");part.className="bi-demand-"+kind;part.style.width=100*Math.max(0,n)/max+"%";track.append(part);}
        row.append(label,track);target.append(row);
    }
}
function renderBiOrderTable(){
    if(!detailVisible("analytics")||!bi)return;
    directoryRows("bi-orders",biOrderRows.map(([id,f,c,l,...rest])=>[id,facilityDisplay(f),customerDisplay(c),lotDisplay(l),...rest]),biOrderHeaders.length);
}
function renderBiOrderRecords(){
    if(!bi)return;
    const facility=$("bi-facility").value,lot=$("bi-lot").value,customer=$("bi-order-customer").value,scope=$("bi-order-scope").value;
    const cohort=bi.orders.filter(x=>(!facility||x.facility===facility)&&(!lot||x.lot===lot));
    const rows=cohort.filter(x=>(!customer||x.customer===customer)&&orderMatchesRecordScope(x,scope));
    biOrderRows=rows.map(x=>[x.id,x.facility,x.customer,x.lot,x.requested,x.delivered,x.allocated,x.reserved,x.due?"Yes":"No",x.status]);
    renderBiOrderTable();
    $("bi-order-scope").disabled=false;$("bi-order-customer").disabled=false;$("bi-order-scope-status").textContent=biNumber(rows.length)+" of "+biNumber(cohort.length)+" cohort records"+(customer?" · "+customerDisplay(customer):"")+" · table and order export only; KPI cohort unchanged.";
    $("bi-export-orders").textContent="Export "+(customer?"customer ":"")+(scope==="overdue"?"overdue ":scope==="outstanding"?"outstanding ":customer?"":"cohort ")+"orders (CSV)";
}
function analyticsReviewFacts(){
    if(!bi)return null;
    const facility=$("bi-facility").value,lot=$("bi-lot").value;
    const match=x=>(!facility||x.facility===facility)&&(!lot||x.lot===lot);
    const outstanding=bi.orders.filter(x=>match(x)&&x.status!=="Cancelled"&&x.delivered<x.requested);
    return {scope:outstanding.some(x=>x.due)?"overdue":outstanding.length?"outstanding":"",hasDemand:outstanding.length>0,hasCosts:biJourneys(bi).some(x=>match(x)&&x.status!=="Cancelled"),hasRecovery:bi.recovery.some(match)};
}
function renderAnalyticsReview(){
    const f=analyticsReviewFacts();
    for(const [id,allowed] of [["service",f?.hasDemand],["cost",f?.hasCosts],["recovery",f?.hasRecovery]]){
        const b=$("bi-"+id+"-review");b.dataset.allowed=String(!!allowed);b.disabled=busy||!allowed;
    }
    $("bi-service-review").textContent=f?.scope==="overdue"?"Review overdue":"Review demand";
}
function openAnalyticsReview(kind){
    if(current!=="ready"||busy||!bi)return;
    const f=analyticsReviewFacts();
    if(kind==="service"&&f?.hasDemand){
        $("bi-order-customer").value="";$("bi-order-scope").value=f.scope;
        renderBiOrderRecords();setWorkbenchMode("bi",biModes,"service");$("bi-order-detail").open=true;
        $("bi-order-scope").focus();$("bi-order-scope").scrollIntoView({block:"center"});
    }else if(kind==="cost"&&f?.hasCosts){
        $("bi-cost-confirm").checked=false;setWorkbenchMode("bi",biModes,"cost");$("bi-trip-detail").open=true;
        $("bi-trip-detail").querySelector("summary").focus();$("bi-trip-detail").scrollIntoView({block:"start"});
    }else if(kind==="recovery"&&f?.hasRecovery){
        $("bi-cost-confirm").checked=false;setWorkbenchMode("bi",biModes,"recovery");$("bi-recovery-detail").open=true;
        $("bi-recovery-detail").querySelector("summary").focus();$("bi-recovery-detail").scrollIntoView({block:"start"});
    }
}
function renderOutcomeBars(id,items,format,denominator){
    const host=$(id);host.replaceChildren();
    if(denominator===null){const note=document.createElement("p");note.className="muted";note.textContent="No comparable records in this scope.";host.append(note);return;}
    for(const [label,value] of items){
        const row=document.createElement("div"),caption=document.createElement("div"),name=document.createElement("span"),amount=document.createElement("strong"),bar=document.createElement("progress");
        row.className="bi-outcome-row";caption.className="bi-demand-label";name.textContent=label;amount.textContent=format(value);caption.append(name,amount);
        bar.max=denominator>0?denominator:1;bar.value=value;bar.setAttribute("aria-label",label+": "+format(value)+"; scale "+format(denominator));
        row.append(caption,bar);host.append(row);
    }
}
const biPairedHeaders=["Journey ID","Journey type","Origin ID","Lot ID","Planned fuel R","Simulated accrued fuel R","Simulated km","Snapshot UTC","Virtual tick","Facility filter","Lot filter","Provenance"];
function renderBiPairedTable(){
    if(!detailVisible("analytics")||!bi)return;
    directoryRows("bi-paired-rows",biPairedRows.map(a=>a.slice(0,7)),7);
}
function renderIntelligenceOutcomes(){
    const x=workspaceProjections.intelligenceOutcomes(bi,$("bi-facility").value,$("bi-lot").value);
    const f=x.fuel,r=x.recovery,s=x.custody;
    const ids=new Set(f.ids),facility=$("bi-facility").value,lot=$("bi-lot").value;
    biPairedRows=biJourneys(bi).filter(j=>ids.has(j.id)).map(j=>[j.id,j.journeyType,j.facility,j.lot,(j.plannedFuelCents/100).toFixed(2),(j.fuelCents/100).toFixed(2),(j.distanceMetres/1000).toFixed(3),bi.cutoff,bi.tick,facility||"All facilities",lot||"All lots","Scenario fuel estimates; not actual expense"]);
    renderBiPairedTable();
    $("bi-paired-review").dataset.allowed=String(biPairedRows.length>0);
    $("bi-paired-export").dataset.allowed="true";
    if(!biPairedRows.length)$("bi-paired-detail").open=false;
    renderOutcomeBars("bi-paired-fuel",[["Planned fuel estimate",f.planned],["Simulated accrued fuel",f.accrued]],biMoney,f.paired?Math.max(f.planned,f.accrued):null);
    $("bi-paired-basis").textContent=f.paired+" / "+f.closed+" closed journeys with both estimates and recorded distance. Same journey IDs, same selected facility/lot and snapshot; no actual expenditure or savings claim.";
    renderOutcomeBars("bi-recovery-outcome",[["Resolved breakdowns",r.resolved],["Open breakdowns",r.open]],biNumber,r.total||null);
    $("bi-recovery-basis").textContent=r.total+" breakdown records in this cohort; repeated breakdowns on a journey are separate events. Virtual time only.";
    const total=s.site+s.transit+s.customer;
    renderOutcomeBars("bi-custody-outcome",[["Unreserved site cases",s.unreserved],["Reserved site cases",s.reserved],["Pooled transit",s.transit],["Pooled customer custody",s.customer]],biNumber,total||null);
    $("bi-custody-basis").textContent=biNumber(total)+" displayed package cases: site stock within facility scope plus lot-filtered workspace pools. Reserved is part of site stock, not additional stock. Not a depot total when a facility is selected.";
}
function renderBiDetailTables(){
    if(!detailVisible("analytics")||!bi)return;
    const facility=$("bi-facility").value,lot=$("bi-lot").value;
    const stock=bi.stock.filter(x=>(!lot||x.lot===lot)&&(!facility||x.facility===facility||x.custody!=="Site"));
    const fleet=bi.fleet.filter(x=>!facility||x.facility===facility);
    directoryRows("bi-trips",biTripRows.map(([id,o,f,l,v,e,...rest])=>[id,o,facilityDisplay(f),lotDisplay(l),vehicleDisplay(v),vehicleDisplay(e),...rest]),biTripHeaders.length);
    directoryRows("bi-cost-versions",biCostRows,biCostHeaders.length);
    directoryRows("bi-recovery-rows",biRecoveryRows,biRecoveryHeaders.length);
    directoryRows("bi-stock",stock.map(x=>[x.facility?facilityDisplay(x.facility):"Workspace pool",operationalInventory?.locations.find(l=>l.id===x.location)?.name??x.location,lotDisplay(x.lot),x.cases,x.reserved,x.custody]),6);
    directoryRows("bi-fleet",fleet.map(x=>[vehicleDisplay(x.id),facilityDisplay(x.facility),x.status,x.booked?"Booked":"Unbooked"]),4);
}
function renderAnalytics(){
    if(!bi)return;
    const facility=$("bi-facility").value,lot=$("bi-lot").value;
    const match=x=>(!facility||x.facility===facility)&&(!lot||x.lot===lot);
    const orders=bi.orders.filter(match),trips=biJourneys(bi).filter(match),active=orders.filter(x=>x.status!=="Cancelled"),plans=trips.filter(x=>x.status!=="Cancelled");
    const multi=(bi.multiRoutes??[]).filter(match).filter(r=>r.stage!=="Cancelled");
    $("bi-multi-summary").textContent=multi.length+" two-stop routes · "+multi.reduce((n,r)=>n+r.stops.reduce((s,x)=>s+x.delivered,0),0)+" accepted cases · "+(multi.reduce((n,r)=>n+r.distanceMetres,0)/1000).toFixed(2)+" simulated km · "+biMoney(multi.reduce((n,r)=>n+r.accruedFuelCents,0))+" accrued fuel. Journey KPIs and trip exports include both route types; order totals remain at order grain.";
    const due=active.filter(x=>x.due),full=due.filter(x=>x.delivered===x.requested);
    $("bi-scope-label").textContent=(facility?facilityDisplay(facility):"All facilities")+" · "+(lot?lotDisplay(lot):"All lots");$("bi-scope-count").textContent=orders.length+" order records · "+trips.length+" trip records";
    const groups=new Map();for(const x of active){const row=groups.get(x.facility)??[x.facility,0,0];row[1]+=x.delivered;row[2]+=x.requested;groups.set(x.facility,row);}renderFacilityDemand(groups);
    const sum=(a,k)=>a.reduce((s,x)=>s+x[k],0);
    const demand=sum(active,"requested"),accepted=sum(active,"delivered"),outstanding=demand-accepted;
    const tracked=plans.filter(x=>x.fuelCents!==null),departed=plans.filter(x=>x.departed),closed=plans.filter(x=>x.closed),complete=closed.filter(x=>x.distanceMetres!==null&&x.fuelCents!==null),volume=complete.filter(x=>x.fuelMl!==null);
    const km=sum(complete,"distanceMetres")/1000,cents=sum(complete,"fuelCents"),cases=sum(complete,"delivered");
    $("bi-demand").textContent=biNumber(demand);$("bi-delivered").textContent=biNumber(accepted);$("bi-outstanding").textContent=biNumber(outstanding);
    $("bi-overdue").textContent=biNumber(sum(due,"requested")-sum(due,"delivered"))+" overdue cases";
    $("bi-infull").textContent=due.length?(100*full.length/due.length).toFixed(1)+"%":"N/A";
    $("bi-due-basis").textContent=full.length+" of "+due.length+" due orders fully accepted; current cutoff";
    $("bi-planned").textContent=plans.length?biMoney(sum(plans,"plannedFuelCents")):"N/A";
    $("bi-accrued").textContent=tracked.length?biMoney(sum(tracked,"fuelCents")):"N/A";
    $("bi-coverage").textContent=tracked.length+" of "+departed.length+" departed trips tracked";
    const trackedDeparted=departed.filter(x=>x.fuelCents!==null).length;
    renderEvidenceTiles("bi-fuel-evidence",[["Departed",departed.length],["Fuel recorded",trackedDeparted],["Not recorded",departed.length-trackedDeparted]]);
    const overdue=sum(due,"requested")-sum(due,"delivered");
    $("bi-service-brief").textContent=!active.length?"No non-cancelled orders in this scope.":biNumber(outstanding)+" outstanding packages · "+biNumber(overdue)+" overdue. "+(due.length?full.length+" of "+due.length+" due orders fully accepted.":"No orders due by the snapshot cutoff.");
    $("bi-cost-brief").textContent=!plans.length?"No non-cancelled trips in this scope.":tracked.length+" of "+departed.length+" departed trips have recorded fuel cost; "+complete.length+" closed cost-tracked trips. Estimated fuel only, not actual expense.";
    $("bi-fulfilment").value=demand?accepted/demand:0;
    const dueDemand=sum(due,"requested"),singleLot=new Set(due.map(x=>x.lot)).size===1;
    $("bi-fill").textContent=biNumber(accepted)+" / "+biNumber(demand)+" packages accepted. Due fill rate: "+(dueDemand&&singleLot?(100*sum(due,"delivered")/dueDemand).toFixed(1)+"%":"N/A");
    $("bi-closed").textContent=complete.length+" / "+closed.length;
    $("bi-cost-km").textContent=km>0?"R "+(cents/100/km).toFixed(2):"N/A";
    const volumeKm=sum(volume,"distanceMetres")/1000;
    $("bi-efficiency").textContent=volumeKm>0?(100*sum(volume,"fuelMl")/1000/volumeKm).toFixed(2):"N/A";
    $("bi-volume-coverage").textContent=volume.length+" / "+complete.length+" closed cost-tracked journeys have recorded fuel volume.";
    $("bi-cost-case").textContent=cases>0&&new Set(complete.map(x=>x.lot)).size===1?"R "+(cents/100/cases).toFixed(2):"N/A";
    renderBiOrderRecords();
    biTripRows=trips.map(x=>[x.id,x.order,x.facility,x.lot,x.originalVehicle,x.effectiveVehicle,x.status,x.plannedKm,(x.plannedFuelCents/100).toFixed(2),x.distanceMetres===null?"Unknown":(x.distanceMetres/1000).toFixed(3),x.fuelCents===null?"Unknown":(x.fuelCents/100).toFixed(2),x.delivered,x.journeyType]);
    const planIds=new Set(trips.map(x=>x.id));
    const versions=bi.costVersions.filter(x=>planIds.has(x.plan));
    const fmt=x=>x===null?"Unknown":(x/100).toFixed(2);
    biCostRows=versions.map(x=>[x.plan,x.version,x.recordedUtc,x.dutyMinutes??"Unknown",fmt(x.hourlyCents),fmt(x.labourCents),fmt(x.tollCents),fmt(x.reserveCentsPerKm),fmt(x.maintenanceCents),fmt(x.recoveryCents),fmt(x.modelledTotalCents),x.journeyType,fmt(x.plannedFuelCents)]);
    const costPlans=plans,latest=costPlans.map(x=>latestCost(x.id)).filter(Boolean),modelled=latest.filter(x=>x.modelledTotalCents!==null);
    $("bi-model-summary").textContent=modelled.length+" / "+costPlans.length+" non-cancelled journeys have all five scenario components specified. Modelled subset total: "+(modelled.length?biMoney(sum(modelled,"modelledTotalCents")):"N/A")+". No actual or full accounting total.";
    inventoryOptions("bi-cost-plan",costPlans.map(x=>({id:x.id,name:x.journeyType+" · "+x.id+" · "+x.facility+" · "+x.effectiveVehicle})),x=>x.name);fillCostForm();
    const recovery=bi.recovery.filter(match),resolved=recovery.filter(x=>x.resolvedTick!==null).map(x=>x.minutes).sort((a,b)=>a-b),open=recovery.filter(x=>x.resolvedTick===null);
    const percentile=p=>resolved.length?resolved[Math.ceil(p*resolved.length)-1]+" min":"N/A";
    $("bi-recovery-brief").textContent=open.length+" open and "+resolved.length+" resolved breakdowns in the selected cohort. "+bi.openBreakdowns+" open breakdowns across the workspace; virtual time only.";
    $("bi-recovery-summary").textContent=resolved.length+" resolved · "+open.length+" open · p50 "+percentile(.5)+" · p95 "+percentile(.95)+" · oldest open "+(open.length?Math.max(...open.map(x=>x.minutes))+" min":"N/A")+" (nearest-rank virtual minutes).";
    biRecoveryRows=recovery.map(x=>[x.plan,x.facility,x.lot,x.openedTick,x.resolvedTick??"Open",x.status,x.minutes]);
    const stock=bi.stock.filter(x=>(!lot||x.lot===lot)&&(!facility||x.facility===facility||x.custody!=="Site"));
    const site=stock.filter(x=>x.custody==="Site"),transit=stock.filter(x=>x.custody==="Transit"),customer=stock.filter(x=>x.custody==="Customer");
    $("bi-stock-summary").textContent=biNumber(sum(site,"cases"))+" site cases · "+biNumber(sum(site,"reserved"))+" reserved · "+biNumber(sum(transit,"cases"))+" pooled transit · "+biNumber(sum(customer,"cases"))+" pooled customer custody (pooled balances are lot-filtered, never assigned to a depot).";
    renderEvidenceTiles("bi-custody-visual",[[facility?"Selected site cases":"All site cases",sum(site,"cases")],["Reserved at site",sum(site,"reserved")],["Pooled transit",sum(transit,"cases")],["Pooled customer",sum(customer,"cases")]]);
    const fleet=bi.fleet.filter(x=>!facility||x.facility===facility),eligible=fleet.filter(x=>x.active),serviceable=eligible.filter(x=>x.status==="Available");
    $("bi-fleet-summary").textContent=serviceable.length+" / "+eligible.length+" active trucks available at snapshot · "+serviceable.filter(x=>!x.booked).length+" available and unbooked · "+bi.openIncidents+" paused journeys · "+bi.openBreakdowns+" open breakdowns (workspace).";
    renderEvidenceTiles("bi-fleet-visual",[["Active trucks",eligible.length],["Available",serviceable.length],["Available & unbooked",serviceable.filter(x=>!x.booked).length],["Workspace breakdowns",bi.openBreakdowns]]);
    renderBiDetailTables();renderIntelligenceOutcomes();renderAnalyticsReview();
    $("bi-status").textContent="Authorised snapshot "+new Date(bi.cutoff).toLocaleString("en-ZA")+" · virtual tick "+bi.tick+" · simulated operations";
    for(const id of ["bi-export-orders","bi-export-trips","bi-export-costs","bi-export-recovery"])$(id).dataset.allowed="true";
    controls();
}
async function loadAnalytics(){
    if(!inventoryEnabled)return;
    const priorFacility=$("bi-facility").value,priorLot=$("bi-lot").value,priorOrderScope=$("bi-order-scope").value,priorCustomer=$("bi-order-customer").value,priorOrderOpen=$("bi-order-detail").open,priorView=biModes.find(k=>$("bi-view-"+k).getAttribute("aria-pressed")==="true")??"service";
    clearAnalytics("Loading consistent snapshot…");
    try{
        const r=await request("/api/analytics/W1");if(denied(r))return;
        if(r.status!==200||!["orders","trips","stock","fleet","costVersions","recovery","multiRoutes"].every(k=>Array.isArray(r.data?.[k])))throw Error("Analytics unavailable");
        bi=r.data;
        const options=(id,values,label,display)=>inventoryOptions(id,[{id:"",name:label},...Array.from(new Set(values.filter(Boolean))).sort().map(v=>({id:v,name:display(v)}))],x=>x.name);
        options("bi-facility",[...bi.orders,...biJourneys(bi),...bi.stock,...bi.fleet].map(x=>x.facility),"All facilities",facilityDisplay);
        options("bi-lot",[...bi.orders,...biJourneys(bi),...bi.stock].map(x=>x.lot),"All lots",lotDisplay);
        options("bi-order-customer",bi.orders.map(x=>x.customer),"All customers in cohort",customerDisplay);
        if([...$("bi-order-customer").options].some(o=>o.value===priorCustomer))$("bi-order-customer").value=priorCustomer;
        if([...$("bi-facility").options].some(o=>o.value===priorFacility))$("bi-facility").value=priorFacility;
        if([...$("bi-lot").options].some(o=>o.value===priorLot))$("bi-lot").value=priorLot;
        $("bi-order-scope").value=priorOrderScope;$("bi-order-detail").open=priorOrderOpen;renderOpsOverview();renderAnalytics();setWorkbenchMode("bi",biModes,priorView);
    }catch{clearAnalytics("Analytics unavailable. Refresh to try again.");}
}
function exportAnalytics(headers,rows,name){
    if(!bi||current!=="ready")return;
    downloadCsv(headers,rows,name+"-"+bi.cutoff.slice(0,10));
}
function downloadCsv(headers,rows,name){
    if(current!=="ready")return;
    // All fields are server-authorised snapshot facts; escape CSV and spreadsheet formula prefixes.
    const cell=value=>{let s=String(value??"");if(/^[=+@\-\t\r\n]/.test(s))s="'"+s;return '"'+s.replaceAll('"','""')+'"';};
    const csv=[headers,...rows].map(row=>row.map(cell).join(",")).join("\r\n")+"\r\n";
    const url=URL.createObjectURL(new Blob([csv],{type:"text/csv;charset=utf-8"}));
    const a=document.createElement("a");a.href=url;a.download=name+".csv";document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),1000);
}
function clear(){
    clearPilot();$("pilot-rights").checked=false;
    clearAnalytics();clearDirectory();clearFleet();clearCustomers();clearInventory();clearResources();clearPlanning();clearGeography();clearSimulation();
    for(const id of ["stock","cursor","tick",...ids.map(x=>"event-"+x)])$(id).textContent="—";
    $("state").textContent="No local state read yet";$("fixture-progress").value=0;$("fixture-progress-label").textContent="No authorised state";
    $("verified-at").textContent="Awaiting authorised state";
    document.querySelectorAll("#dispatch [data-id], [data-proof-id]").forEach(el=>{el.dataset.allowed="false";el.disabled=true;});
}
function mode(next){
    current=next;
    $("signin").hidden=next!=="signin";$("protected").hidden=next!=="ready";$("workspace-nav").hidden=next!=="ready";
    $("logout").hidden=next!=="ready"&&next!=="forbidden";$("unavailable").hidden=next!=="unavailable";$("forbidden").hidden=next!=="forbidden";
    $("access-state").textContent=({checking:"Checking session",signin:"Sign-in required",ready:"Authorised · W1",forbidden:"Permission denied",unavailable:"Service unavailable"})[next];
    if(next!=="ready"){workspaceRequests.invalidate();pendingWorkspaceReview=null;token=null;stopAssistedDraft();clear();if(inventoryEnabled){$("opt-start").value="";$("opt-end").value="";paceStop("Clock stopped: no authorised simulation.");}}
    renderScreen();
}
function request(path,method="GET",body,csrf=true){
    return workspaceRequests.request(actionOwner??workspaceRequests.capture(),path,method,body,csrf);
}
async function refreshToken(){
    const r=await request("/csrf");
    if(r.stale||r.status!==200||typeof r.data?.token!=="string"||!r.data.token)throw Error("CSRF unavailable");
    token=r.data.token;
}
function render(s){
    if(!s||!Number.isInteger(s.cursor)||s.cursor<0||s.cursor>3||!Number.isInteger(s.stock)||s.stock<0||!Number.isInteger(s.tick)||!Number.isInteger(s.ledger)||s.ledger!==s.cursor||s.audit!==s.cursor||s.receipts!==s.cursor||s.outbox!==s.cursor||typeof s.digest!=="string"||!/^[0-9a-f]{64}$/i.test(s.digest))throw Error("Invalid server state");
    $("stock").textContent=s.stock;$("cursor").textContent=s.cursor;$("tick").textContent=s.tick;
    $("fixture-progress").value=s.cursor;$("fixture-progress-label").textContent=s.cursor+" of 3";
    $("verified-at").textContent="Fresh authorised response";
    ids.forEach((id,i)=>{$("event-"+id).textContent=i<s.cursor?"Committed":i===s.cursor?"Next":"Pending";});
    document.querySelectorAll("#dispatch [data-id]").forEach(el=>{el.dataset.allowed=String(ids[s.cursor]===el.dataset.id);el.disabled=busy||el.dataset.allowed!=="true";});
    document.querySelectorAll("[data-proof-id]").forEach(el=>{el.dataset.allowed=String(s.cursor===2);el.disabled=busy||el.dataset.allowed!=="true";});
    $("state").textContent=JSON.stringify(s,null,2);mode("ready");
}
function denied(r){
    if(r.stale)return true;
    if(r.status===401){const hadSession=current==="ready"||current==="forbidden";mode("signin");status(hadSession?"Session ended. Sign in again.":"Sign in to access local operations.","warning");return true;}
    if(r.status===403){mode("forbidden");status("Workspace permission denied. No operational data displayed.","warning");return true;}
    return false;
}
async function show(message="Workspace state refreshed.",tone="success"){
    const selectedJourney=inventoryEnabled?$("tower-journey").value:"";
    clearDirectory("Loading directory…");clearFleet("Loading fleet…");clearCustomers("Loading customers…");
    const r=await request("/api/state/W1");if(denied(r))return;
    if(r.status!==200){mode("unavailable");status("Workspace access unavailable: HTTP "+r.status,"error");return;}
    // The lists are independent reads; never retain stale data on either error.
    const [directoryResult,fleetResult,customerResult]=await Promise.allSettled([request("/api/directory/W1"),request("/api/fleet/W1"),request("/api/customers/W1")]);
    for(const result of [directoryResult,fleetResult,customerResult])if(result.status==="fulfilled"&&denied(result.value))return;
    if(directoryResult.status==="fulfilled"&&directoryResult.value.status===200)renderDirectory(directoryResult.value.data);
    else clearDirectory("Directory unavailable. Refresh to try again.");
    if(fleetResult.status==="fulfilled"&&fleetResult.value.status===200)renderFleet(fleetResult.value.data);
    else clearFleet("Fleet unavailable. Refresh to try again.");
    if(customerResult.status==="fulfilled"&&customerResult.value.status===200){
        try{renderCustomers(customerResult.value.data);}catch{clearCustomers("Customers unavailable. Refresh to try again.");}
    }else clearCustomers("Customers unavailable. Refresh to try again.");
    render(r.data);status(message,tone);
    await loadInventory();
    if(current==="ready")await loadResources();
    if(current==="ready")await loadPlanning();
    if(current==="ready")await loadGeography();
    if(current==="ready")await loadSimulation();
    if(current==="ready")await loadAnalytics();
    if(inventoryEnabled&&current==="ready"&&simulation&&geography&&towerActiveJourneys().some(j=>j.plan===selectedJourney)){ $("tower-journey").value=selectedJourney; if(!$("intelligence").hidden)renderGeography(); }
}
function controls(){document.querySelectorAll("button").forEach(el=>{el.disabled=busy||el.dataset.allowed==="false";});$("user").disabled=busy;$("password").disabled=busy;if(inventoryEnabled)$("protected").setAttribute("aria-busy",String(busy));}
async function action(fn){
    if(busy)return;
    draftQueue.cancel();
    const owner=workspaceRequests.capture();actionOwner=owner;busy=true;controls();
    try{await fn();}
    catch{if(workspaceRequests.isCurrent(owner)){mode("unavailable");status("Local request unavailable. Refresh to verify state; no automatic retry.","error");}}
    finally{actionOwner=null;busy=false;controls();draftQueue.wake();refreshDeferredReplay();requestLedgerRefresh();}
}
$("login").addEventListener("submit",ev=>{ev.preventDefault();action(async()=>{try{await refreshToken();const r=await request("/login","POST",{user:$("user").value,password:$("password").value});if(r.stale)return;if(r.status===204){await refreshToken();await show("Signed in to workspace W1.");}else if(r.status===401||r.status===403){mode("signin");status("Sign-in unsuccessful. Check credentials or try again after lockout.","warning");}else{mode("unavailable");status("Sign-in service unavailable: HTTP "+r.status,"error");}}finally{$("password").value="";}});});
$("logout").addEventListener("click",()=>action(async()=>{await refreshToken();const r=await request("/logout","POST",{});if(r.stale)return;if(r.status===204||r.status===401){mode("signin");status("Signed out.");}else{mode("unavailable");status("Sign-out not confirmed. Check connection.","error");}}));
$("retry").addEventListener("click",()=>action(()=>show()));
$("check-access").addEventListener("click",()=>action(()=>show()));
async function refreshForDraft(){await show();if(current==="ready")queueAssistedDraft(true);}
$("read").addEventListener("click",()=>action(refreshForDraft));
$("directory-refresh").addEventListener("click",()=>action(async()=>{clearDirectory("Loading directory…");await show();}));
$("fleet-refresh").addEventListener("click",()=>action(async()=>{clearFleet("Loading fleet…");await show();}));
$("customer-refresh").addEventListener("click",()=>action(async()=>{clearCustomers("Loading customers…");await show();}));
$("denial").addEventListener("click",()=>action(async()=>{const r=await request("/api/state/W2");if(r.stale)return;if(r.status===401){denied(r);return;}await show("Denied workspace response: HTTP "+r.status,r.status===403?"warning":"error");}));
$("no-csrf").addEventListener("click",()=>action(async()=>{const r=await request("/api/step/W1","POST",{eventId:"E01",quantity:3},false);if(r.stale)return;if(r.status===401){denied(r);return;}await show("Missing CSRF response: HTTP "+r.status,r.status===403?"warning":"error");}));
document.querySelectorAll("[data-id]").forEach(el=>el.addEventListener("click",()=>action(async()=>{await refreshToken();const r=await request("/api/step/W1","POST",{eventId:el.dataset.id,quantity:Number(el.dataset.quantity)});if(denied(r))return;await show("Event response: HTTP "+r.status+" "+(r.data?.outcome||""),r.status===200?"success":r.status===409?"warning":"error");})));
document.querySelectorAll("[data-proof-id]").forEach(el=>el.addEventListener("click",()=>action(async()=>{if(el.dataset.allowed!=="true")return;await refreshToken();const r=await request("/api/step/W1","POST",{eventId:el.dataset.proofId,quantity:Number(el.dataset.proofQuantity)});if(denied(r))return;await show("Recovery probe: HTTP "+r.status+" "+(r.data?.outcome||""),r.status===200||r.status===409?"success":"error");})));
$("observe").addEventListener("click",()=>action(async()=>{await refreshToken();const r=await request("/api/observe","POST",{online:navigator.onLine});if(denied(r))return;await show("Browser observation response: HTTP "+r.status,r.status===204?"success":"error");}));
if(inventoryEnabled){
    for(const kind of biModes)$("bi-"+kind+"-review").addEventListener("click",()=>openAnalyticsReview(kind));
    for(const kind of biModes)$("bi-view-"+kind).addEventListener("click",()=>{if(kind!=="cost")$("bi-cost-confirm").checked=false;setWorkbenchMode("bi",biModes,kind);});
    $("bi-refresh").addEventListener("click",()=>action(()=>loadAnalytics()));
    $("bi-cost-plan").addEventListener("change",fillCostForm);
    $("bi-cost-form").addEventListener("submit",ev=>{ev.preventDefault();if(!bi||!$("bi-cost-plan").value||!$("bi-cost-confirm").checked)return;
        const plan=$("bi-cost-plan").value,body={id:crypto.randomUUID(),plan,expectedVersion:latestCost(plan)?.version??0,confirmed:true};
        for(const [id,key,factor] of biCostFields){const value=$(id).value;body[key]=value===""?null:Math.round(Number(value)*factor);}
        action(async()=>{await refreshToken();const r=await request("/api/analytics/W1/cost","POST",body);if(denied(r))return;
            await loadAnalytics();if(current!=="ready")return;$("bi-cost-status").textContent=r.status===200?"Cost scenario version recorded.":"Cost scenario not saved: "+(r.data?.outcome??"unavailable")+". Review refreshed version.";});
    });
    $("bi-export-costs").addEventListener("click",()=>exportAnalytics(biCostHeaders,biCostRows,"cost-scenario-versions"));
    $("bi-export-recovery").addEventListener("click",()=>exportAnalytics(biRecoveryHeaders,biRecoveryRows,"breakdown-recovery"));
    for(const id of ["bi-facility","bi-lot"])$(id).addEventListener("change",renderAnalytics);
    $("bi-order-scope").addEventListener("change",renderBiOrderRecords);$("bi-order-customer").addEventListener("change",renderBiOrderRecords);
    $("bi-reset").addEventListener("click",()=>{$("bi-facility").value="";$("bi-lot").value="";$("bi-order-scope").value="";$("bi-order-customer").value="";renderAnalytics();$("bi-facility").focus();});
    $("bi-export-orders").addEventListener("click",()=>exportAnalytics(biOrderHeaders,biOrderRows,"orders"));
    $("bi-export-trips").addEventListener("click",()=>exportAnalytics(biTripHeaders,biTripRows,"trip-fuel-estimates"));
    $("bi-paired-review").addEventListener("click",()=>{if(!bi||busy||current!=="ready"||!biPairedRows.length)return;$("bi-cost-confirm").checked=false;$("bi-paired-detail").open=true;$("bi-paired-detail").querySelector("summary").focus();$("bi-paired-detail").scrollIntoView({block:"start"});});
    $("bi-paired-export").addEventListener("click",()=>{if(!busy)exportAnalytics(biPairedHeaders,biPairedRows,"paired-closed-fuel-estimates");});
    $("sim-refresh").addEventListener("click",()=>{paceStop();action(()=>show());});
    $("sim-pace-form").addEventListener("submit",ev=>{ev.preventDefault();
        if(busy||!simulation||paceRate||document.hidden||($("simulation").hidden&&$("intelligence").hidden))return;
        const speed=Number($("sim-speed").value);if(![1,10,60].includes(speed))return;
        paceRate=speed;paceCredit=0;paceLast=performance.now();renderClockSnapshot();
        $("sim-run").dataset.allowed="false";$("sim-advance").dataset.allowed="false";$("sim-pause").dataset.allowed="true";
        $("sim-pace-status").textContent="Running "+speed+"× · committed tick "+simulation.tick;
        paceTimer=setInterval(()=>void paceTick(),1000);controls();
    });
    $("sim-pause").addEventListener("click",()=>{paceStop();controls();});
    document.addEventListener("visibilitychange",()=>{if(document.hidden&&paceRate){paceStop("Clock stopped: page hidden.");controls();}});
    window.addEventListener("hashchange",()=>{if(paceRate){paceStop("Clock stopped: left simulation view.");controls();}});
    window.addEventListener("pagehide",()=>{if(paceRate)paceStop();});
    for(const kind of ["depart","single","multi"])$("journey-mode-"+kind).addEventListener("click",()=>setJourneyMode(kind,true));
    $("planning-order-search").addEventListener("input",renderPlanningOrders);
    $("planning-order-scope").addEventListener("change",renderPlanningOrders);
    $("sim-journey").addEventListener("change",()=>{clearJourneyDraft();simActions();});
    $("sim-kind").addEventListener("change",()=>{clearJourneyDraft();renderSingleActionContext();});
    $("sim-ready").addEventListener("change",()=>{$("sim-inspection").checked=false;renderDepartureContext();});
    for(const prefix of ["sim","multi"])$(prefix+"-use-outstanding").addEventListener("click",()=>{
        const facts=custodyReviewFacts(prefix);
        if(current!=="ready"||busy||!facts?.quantity||!Number.isInteger(facts.available)||facts.available<=0||$(prefix+"-cases").disabled)return;
        $(prefix+"-cases").value=String(facts.available);
        $(prefix+"-confirm").checked=false;
        renderJourneyActionReview(prefix);
    });
    for(const prefix of ["sim","multi"])for(const field of ["cases","reason","replacement"])for(const event of ["input","change"])$(prefix+"-"+field).addEventListener(event,()=>{$(prefix+"-confirm").checked=false;renderJourneyActionReview(prefix);});
    $("sim-filter").addEventListener("input",()=>{journeyPage=0;renderJourneyBoard();});
    $("sim-stage").addEventListener("change",()=>{journeyPage=0;renderJourneyBoard();});
    $("sim-prev-page").addEventListener("click",()=>{journeyPage--;renderJourneyBoard();});
    $("sim-next-page").addEventListener("click",()=>{journeyPage++;renderJourneyBoard();});
    $("sim-map-select").addEventListener("change",renderJourneyBoard);
    $("sim-geo-open").addEventListener("click",openJourneyGeography);
    $("sim-geo-online").addEventListener("click",()=>{if(journeyGeoProvider&&current==="ready")journeyGeoMap?.online();});
    $("sim-geo-reset").addEventListener("click",()=>journeyGeoMap?.reset());
    $("sim-geo-close").addEventListener("click",closeJourneyGeography);
    window.addEventListener("hashchange",()=>{if(location.hash!=="#simulation"&&!$("sim-geo-panel").hidden)closeJourneyGeography();});
    window.addEventListener("offline",()=>{if(!$("sim-geo-panel").hidden){closeJourneyGeography();$("sim-geo-state").textContent="Connectivity lost. Local schematic available.";}});
    $("sim-map-inspect").addEventListener("click",()=>{const j=simulation&&journeyBoardRows().find(x=>x.plan===$("sim-map-select").value&&!["Closed","Cancelled"].includes(x.stage));if(j)selectJourneyControl(j);});
    $("journey-history-details").addEventListener("toggle",refreshDeferredReplay);
    window.addEventListener("hashchange",refreshDeferredReplay);
    $("sim-latest").addEventListener("click",()=>action(()=>loadReplay(null)));
    $("sim-older").addEventListener("click",()=>{if(replayBefore!==null)action(()=>loadReplay(replayBefore));});
    $("sim-backup-form").addEventListener("submit",ev=>{ev.preventDefault();if(!simulation||!$("sim-backup-confirm").checked)return;
        action(async()=>{await refreshToken();const r=await request("/api/simulation/W1/backup","POST",{confirmed:true});if(denied(r))return;
            $("sim-backup-confirm").checked=false;const d=r.data;
            $("sim-backup-status").textContent=r.status===200&&d?.status==="verified"?"Verified backup "+d.id+": "+d.tables+" tables, "+d.rows+" rows; isolated restore matches. Live database unchanged.":"Backup verification held; live database not replaced.";
        });
    });
    function submitSim(body){
        if(!simulation)return;
        paceStop();
        const requestBody={id:crypto.randomUUID(),expectedTick:simulation.tick,...body};
        action(async()=>{await refreshToken();const r=await request("/api/simulation/W1","POST",requestBody);if(denied(r))return;
            const messages={committed:"Simulation event committed.",already_committed:"Event already committed.",clock_changed:"Clock changed. Review current state.",wrong_stage:"Action not available at current journey milestone.",unresolved_custody:"All cases must be accounted for before closure.",exceeds_transit:"Quantity exceeds outstanding cases.",invalid_incident:"Enter incident or repair evidence and confirm the action.",repair_required:"Record repair and inspection before resuming.",resource_unavailable:"Resource no longer passes screening.",incident_open:"Resolve delay first.",quantity_mismatch:"Loaded quantity must match plan.",invalid_reference:"Journey or plan no longer available.",invalid_input:"Check confirmation and quantity.",insufficient_stock:"Reserved stock unavailable.",resource_overlap:"Resources held by another shipment.",telemetry_conflict:"Movement history inconsistent; clock not advanced.",invalid_handover:"Select a different truck and record confirmed fictional handover evidence.",handover_custody_mismatch:"Confirmed remaining cases must match custody and replacement capacity.",handover_trailer_unsupported:"Trailer handover is not supported by this fictional recovery fixture."};
            const msg=messages[r.data?.outcome]??("Simulation change not confirmed: "+(r.data?.outcome??"unavailable"));
            if(r.status===200){$("sim-inspection").checked=false;$("sim-confirm").checked=false;$("sim-cases").value="0";$("sim-reason").value="";}
            await show(msg,r.status===200?"success":"warning");if(current==="ready"){$("sim-feedback").textContent=msg;if(r.status===200&&body.kind==="start"&&simulation?.journeys.some(j=>j.plan===body.plan&&j.stage!=="Closed")){$("sim-journey").value=body.plan;clearJourneyDraft();simActions();setJourneyMode("single");}}});
    }
    $("sim-clock-form").addEventListener("submit",ev=>{ev.preventDefault();submitSim({kind:"advance",minutes:Number($("sim-minutes").value)});});
    $("sim-start-form").addEventListener("submit",ev=>{ev.preventDefault();const p=simulation?.ready.find(p=>p.plan===$("sim-ready").value);if(p)submitSim({kind:"start",plan:p.plan,cases:p.cases,confirmed:$("sim-inspection").checked});});
    $("sim-event-form").addEventListener("submit",ev=>{ev.preventDefault();const kind=$("sim-kind").value;submitSim({kind,plan:$("sim-journey").value,cases:["deliver","return","handover"].includes(kind)?Number($("sim-cases").value):0,reason:$("sim-reason").value,confirmed:$("sim-confirm").checked,replacement:kind==="handover"?$("sim-replacement").value:null});});
    for(const province of Object.keys(provinceAnchors).sort()){const opt=document.createElement("option");opt.value=province;opt.textContent=province;$("geo-province").append(opt);}
    for(const id of ["geo-province","geo-type","geo-active","geo-node","geo-view"])$(id).addEventListener("change",()=>{if(id==="geo-node")$("tower-journey").value="";if(id==="geo-view"&&$("geo-view").value==="schematic"&&!$("geo-online-panel").hidden)closeGeographicMap();renderGeography();});
    $("tower-journey").addEventListener("change",()=>{$("geo-node").value="";renderGeography();});
    $("tower-clear-selection").addEventListener("click",()=>{if(!geography)return;$("geo-node").value="";$("tower-journey").value="";renderGeography();$("geo-node").focus();});
    $("tower-plan").addEventListener("click",()=>{location.hash="#planning";});
    $("tower-location-review").addEventListener("click",openTowerLocationOrders);
    $("tower-journey-action").addEventListener("click",()=>selectJourneyControl(towerActiveJourneys().find(j=>j.plan===$("tower-journey").value)));
    $("opt-use-demand").addEventListener("click",()=>{const window=demandWindows();if(!window||!geography)return;clearOptimiser();$("opt-start").value=localDateTime(window.start);$("opt-end").value=localDateTime(window.end);queueAssistedDraft();});
    $("opt-prepare").addEventListener("click",()=>{if(busy||current!=="ready"||$("opt-prepare").dataset.allowed!=="true")return;const window=demandWindows();if(!window||!geography?.demand?.length||!operationalResources)return;clearOptimiser();$("opt-start").value=localDateTime(window.start);$("opt-end").value=localDateTime(window.end);$("optimise-form").requestSubmit($("opt-preview"));});
    $("opt-ready").addEventListener("change",()=>{renderDepartureQueueSelection();controls();});
    $("opt-open-ready").addEventListener("click",()=>{
        if(!simulation||busy||current!=="ready")return;
        const [kind,id]=$("opt-ready").value.split(":");
        if(kind==="single"&&simulation.ready.some(p=>p.plan===id)){$("sim-ready").value=id;$("sim-inspection").checked=false;renderDepartureContext();focusJourneyControl("sim-ready");}
        else if(kind==="multi"&&simulation.multiRoutes.some(r=>r.id===id&&r.stage==="Published")){$("multi-route").value=id;multiControls();$("multi-kind").value="start";multiControls();focusJourneyControl("multi-route");}
    });
    $("tower-advanced").addEventListener("click",()=>{$("tower-network-details").open=true;$("tower-network-details").querySelector("summary").focus();});
    $("geo-refresh").addEventListener("click",()=>action(()=>loadGeography()));
    for(const id of ["geo-origin","geo-destination"])$(id).addEventListener("change",renderRouteEstimate);
    $("geo-demand-gap").addEventListener("change",()=>{if(geography)renderRouteDemand();});
    $("geo-open-map").addEventListener("click",openGeographicMap);
    $("geo-online").addEventListener("click",()=>{if(mapProvider&&current==="ready")geographicMap?.online();});
    $("geo-close-map").addEventListener("click",closeGeographicMap);
    $("geo-reset-map").addEventListener("click",()=>geographicMap?.reset());
    window.addEventListener("hashchange",()=>{if(location.hash!=="#intelligence"&&!$("geo-online-panel").hidden)closeGeographicMap();else if(location.hash==="#intelligence"&&current==="ready"&&geography){renderGeography();void openGeographicMap();}});
    window.addEventListener("offline",()=>{if(!$("geo-online-panel").hidden){closeGeographicMap();$("geo-map-state").textContent="Connectivity lost. Local coordinate grid available.";}});
    $("opt-strategy").addEventListener("change",()=>{$("opt-confirm").checked=false;$("multi-publish-confirm").checked=false;renderOptimiser();});
    $("opt-confirm").addEventListener("change",reviewStrategy);
    $("opt-open-allocation").addEventListener("click",()=>{if(!optimisePreview||$("opt-results").hidden)return;$("opt-allocation-title").focus({preventScroll:true});$("opt-allocation-title").scrollIntoView({block:"start"});});
    for(const id of ["opt-start","opt-end","opt-rate","opt-price"])$(id).addEventListener("input",()=>{clearOptimiser();queueAssistedDraft();});
    $("opt-assisted").addEventListener("change",()=>{if($("opt-assisted").checked)queueAssistedDraft();else{draftQueue.cancel();if(assistedDraftActive)clearOptimiser();}});
    window.addEventListener("hashchange",()=>{if(!draftRoute()){draftQueue.cancel();if(assistedDraftActive)clearOptimiser();}else queueAssistedDraft();});
    document.addEventListener("visibilitychange",()=>{if(document.hidden){draftQueue.cancel();if(assistedDraftActive)clearOptimiser();}});
    $("optimise-form").addEventListener("submit",ev=>{ev.preventDefault();void prepareComparison(false);});
    $("multi-route").addEventListener("change",multiControls);
    $("multi-kind").addEventListener("change",multiControls);
    $("multi-stop").addEventListener("change",multiControls);
    $("multi-replacement").addEventListener("change",()=>$("multi-confirm").checked=false);
    $("multi-action-form").addEventListener("submit",ev=>{ev.preventDefault();if(!simulation||!$("multi-route").value||!$("multi-confirm").checked)return;
        const kind=$("multi-kind").value,quantity=kind==="deliver"||kind==="return";
        const body={id:crypto.randomUUID(),route:$("multi-route").value,kind,stop:quantity?Number($("multi-stop").value):0,cases:quantity||kind==="handover"?Number($("multi-cases").value):0,expectedTick:simulation.tick,confirmed:true,...(["delay","breakdown","repair","handover"].includes(kind)?{reason:$("multi-reason").value}: {}),...(kind==="handover"?{replacement:$("multi-replacement").value}:{})};
        paceStop();action(async()=>{await refreshToken();const r=await request("/api/multi-stop/W1/action","POST",body);if(denied(r))return;const message=r.status===200?"Multi-stop action committed.":"Action not committed: "+(r.data?.outcome??"unavailable");await show(message,r.status===200?"success":"warning");if(current==="ready")$("multi-feedback").textContent=message;});
    });
    $("multi-offer").addEventListener("change",()=>$("multi-publish-confirm").checked=false);
    $("multi-publish-form").addEventListener("submit",ev=>{ev.preventDefault();const route=optimisePreview?.consolidation?.routes[Number($("multi-offer").value)];
        if(!route||!previewMatchesInputs()||!$("multi-publish-confirm").checked)return;
        const body={id:crypto.randomUUID(),request:{...optimiseInputs,fingerprint:optimisePreview.fingerprint},route,confirmed:true};
        action(async()=>{await refreshToken();const r=await request("/api/multi-stop/W1/publish","POST",body);if(denied(r))return;const message=r.status===200?"Selected two-stop route published; other preview trips not published.":"Route not published: "+(r.data?.outcome??"unavailable");await show(message,r.status===200?"success":"warning");if(current==="ready")$("opt-feedback").textContent=message;});
    });
    $("opt-export").addEventListener("click",()=>{
        if(!optimisePreview||!optimiseInputs||current!=="ready")return;
        const d=optimisePreview,i=optimiseInputs,rows=[];
        for(const [key,a,ms] of [["baseline",d.baseline,d.baselineMilliseconds],["optimised",d.optimised,d.optimisedMilliseconds]]){
            const prefix=[d.fingerprint,d.provenance,i.start,i.end,i.litresPer100,i.priceCents,key,a.strategy,a.bounded?"Bounded":"Complete bounded-model search",Number(ms).toFixed(2)];
            rows.push([...prefix,"Summary","","","","","",a.servedCases,a.unservedCases,a.kilometres,(a.fuelCostCents/100).toFixed(2),""]);
            for(const t of a.trips)rows.push([...prefix,"Trip",t.order,t.vehicle,t.driver,t.start,t.end,t.cases,0,t.distanceKm,(t.fuelCostCents/100).toFixed(2),""]);
            for(const o of a.unserved)rows.push([...prefix,"Unserved",o.order,"","","","",0,o.cases,"","",o.reason]);
        }
        downloadCsv(["Fingerprint","Provenance","Horizon start","Horizon end","L/100 km","Price cents/L","Strategy key","Strategy","Search","Compute ms","Record type","Order","Vehicle","Driver","Start","End","Served cases","Unserved cases","Scenario km","Estimated fuel R","Reason"],rows,"dispatch-comparison-"+d.fingerprint.slice(0,12));
    });
    $("opt-publish").addEventListener("click",()=>{if(!optimisePreview||!previewMatchesInputs()||!$("opt-confirm").checked||!optimisePreview[$("opt-strategy").value]?.trips.length)return;const body={...optimiseInputs,fingerprint:optimisePreview.fingerprint,strategy:$("opt-strategy").value};action(async()=>{await refreshToken();const r=await request("/api/optimise/W1/publish","POST",body);if(denied(r))return;const message=r.status===200?"Selected plans published.":"Nothing published: "+(r.data?.outcome??"unavailable")+". Compare again.";await show(message,r.status===200?"success":"warning");if(current==="ready")$("opt-feedback").textContent=message;});});
    $("planning-refresh").addEventListener("click",()=>action(refreshForDraft));
    const time=id=>new Date($(id).value).toISOString();
    function submitPlanning(body){action(async()=>{await refreshToken();const r=await request("/api/planning/W1","POST",body);if(denied(r))return;
        const messages={cargo_capacity_exceeded:"Cases exceed the fictional payload or upright cargo capacity.",cargo_space_exceeded:"Cases exceed the fictional upright cargo grid.",departure_history:"A departed shipment requires exception or return handling; it cannot be cancelled.",committed:"Planning change committed.",insufficient_stock:"Insufficient unreserved stock.",order_window:"Order not reserved or plan is outside its delivery window.",exceeds_order:"Quantity exceeds unplanned order demand.",outside_shift:"Plan must fit one driver shift.",shift_overlap:"Shift overlaps an existing roster interval.",resource_overlap:"Vehicle, trailer or driver already booked for this interval.",vehicle_unavailable:"Truck unavailable or at a different facility.",driver_unavailable:"Driver off duty, credential invalid or different facility.",incompatible_trailer:"Trailer combination not supported or unavailable.",payload_exceeded:"Payload exceeds fictional rating.",cancel_plans_first:"Cancel published plans before cancelling the order.",invalid_input:"Enter valid quantities and times.",invalid_reference:"Record inactive or unknown.",reference_exists:"Reference already exists."};
        const message=messages[r.data?.outcome]??"Planning change not confirmed.";await show(message,r.status===200?"success":"warning");if(current==="ready")$("planning-feedback").textContent=message;});}
    $("shipment-form").addEventListener("submit",ev=>{ev.preventDefault();const body={id:crypto.randomUUID(),plan:$("shipment-plan").value,kind:$("shipment-kind").value,cases:Number($("shipment-cases").value),confirmed:$("shipment-confirmed").checked};action(async()=>{await refreshToken();const r=await request("/api/shipments/W1","POST",body);if(denied(r))return;const messages={committed:"Shipment event recorded.",already_committed:"Event already recorded.",simulation_managed:"This plan is managed in Journey simulation.",quantity_mismatch:"Departure quantity must match published plan.",unresolved_custody:"Account for every dispatched case before closing.",exceeds_transit:"Quantity exceeds outstanding custody.",resource_overlap:"An earlier shipment still holds these resources.",vehicle_unavailable:"Vehicle unavailable.",driver_unavailable:"Driver unavailable.",outside_shift:"Plan outside roster.",incompatible_trailer:"Trailer unavailable.",invalid_reference:"Invalid plan or custody location.",already_departed:"Shipment already departed.",shipment_not_open:"Shipment not open.",insufficient_stock:"Reserved stock unavailable.",invalid_input:"Confirm the event and enter a valid quantity."};const msg=messages[r.data?.outcome]??"Shipment change not confirmed.";await show(msg,r.status===200?"success":"warning");if(current==="ready")$("shipment-feedback").textContent=msg;});});
    $("order-form").addEventListener("submit",ev=>{ev.preventDefault();submitPlanning({kind:"create_order",id:crypto.randomUUID(),customer:$("order-customer").value,lot:$("order-lot").value,source:$("order-source").value,cases:Number($("order-cases").value),start:time("order-start"),end:time("order-end")});});
    $("shift-form").addEventListener("submit",ev=>{ev.preventDefault();submitPlanning({kind:"add_shift",id:crypto.randomUUID(),driver:$("shift-driver").value,start:time("shift-start"),end:time("shift-end")});});
    $("plan-form").addEventListener("submit",ev=>{ev.preventDefault();submitPlanning({kind:"publish",id:crypto.randomUUID(),order:$("plan-order").value,cases:Number($("plan-cases").value),vehicle:$("plan-vehicle").value,trailer:$("plan-trailer").value,driver:$("plan-driver").value,start:time("plan-start"),end:time("plan-end"),distanceKm:Number($("plan-km").value),litresPer100:Number($("plan-rate").value),priceCents:Math.round(Number($("plan-price").value)*100)});});
    $("order-cancel-form").addEventListener("submit",ev=>{ev.preventDefault();submitPlanning({kind:"cancel_order",id:$("order-cancel").value});});
    $("plan-cancel-form").addEventListener("submit",ev=>{ev.preventDefault();submitPlanning({kind:"cancel_plan",id:$("plan-cancel").value});});
    for(const kind of resourceModes)$("resource-mode-"+kind).addEventListener("click",()=>{resetResourceAdmin();setWorkbenchMode("resource",resourceModes,kind);});
    $("resource-inspect").addEventListener("change",renderResourceInspector);
    $("resource-reference").addEventListener("click",openResourceReference);
    $("resource-manage").addEventListener("click",()=>{
        if(busy||current!=="ready")return;
        const selected=selectedResource();if(!selected)return;
        const id="resource-"+selected.kind,target=$(id);
        if(![...target.options].some(o=>o.value===selected.record.id))return;
        target.value=selected.record.id;
        if(selected.kind==="vehicle"){$("resource-description").value="";$("resource-vehicle-action").value="maintenance_start";}
        else $("resource-duty").value=String(!!selected.record.onDuty);
        setWorkbenchMode("resource",resourceModes,selected.kind);$(id+"-admin").open=true;target.focus();
    });
    $("resource-vehicle").addEventListener("change",()=>{$("resource-description").value="";$("resource-vehicle-action").value="maintenance_start";});
    $("resource-driver").addEventListener("change",()=>{const selected=operationalResources?.drivers.find(x=>x.id===$("resource-driver").value);if(selected)$("resource-duty").value=String(!!selected.onDuty);});
    $("resource-filter").addEventListener("input",renderResourceLists);
    for(const id of ["resource-facility","resource-screening"])$(id).addEventListener("change",renderResourceLists);
    $("resource-reset").addEventListener("click",()=>{resetResourceFilters(true);renderResourceLists();$("resource-filter").focus();});
    for(const id of ["stock-filter-lot","stock-filter-facility"])$(id).addEventListener("change",()=>{clearLedgerPage("lot");renderStockBalances();if($("stock-filter-lot").value)queueLedger("lot");});
    $("stock-filter-custody").addEventListener("change",renderStockBalances);
    $("stock-filter-reset").addEventListener("click",()=>{clearLedgerPage("lot");resetStockFilters(true);renderStockBalances();$("stock-filter-lot").focus();});
    for(const kind of ["all","lot"]){const {prefix}=ledgerConfig[kind];$(prefix+"-latest").addEventListener("click",()=>action(()=>loadLedgerPage(kind)));$(prefix+"-older").addEventListener("click",()=>{const before=ledgerPages[kind]?.nextBefore;if(before!=null)action(()=>loadLedgerPage(kind,before));});}
    $("resource-refresh").addEventListener("click",()=>action(()=>show()));
    $("resource-export").addEventListener("click",exportResources);
    function submitResource(body){
        action(async()=>{
            await refreshToken();
            const r=await request("/api/resources/W1","POST",body);if(denied(r))return;
            const messages={committed:"Resource updated.",resource_booked:"Cancel or review published plans before changing booked resource availability.",maintenance_open:"Complete open maintenance before changing availability.",no_maintenance:"No open maintenance to complete.",inactive_or_unknown:"Resource or facility is inactive or unknown.",invalid_input:"Enter valid details; a maintenance description is required when starting."};
            const message=messages[r.data?.outcome]??"Resource change not confirmed.";
            if(r.status===200)$("resource-description").value="";
            await show(message,r.status===200?"success":"warning");
            if(current==="ready")$("resource-feedback").textContent=message;
        });
    }
    $("resource-vehicle-form").addEventListener("submit",ev=>{
        ev.preventDefault();if(current!=="ready"||busy||!$("resource-vehicle-admin").open||$("resource-pane-vehicle").hidden||$("resource-vehicle-submit").disabled)return;submitResource({kind:$("resource-vehicle-action").value,target:$("resource-vehicle").value,description:$("resource-description").value});
    });
    $("resource-driver-form").addEventListener("submit",ev=>{
        ev.preventDefault();if(current!=="ready"||busy||!$("resource-driver-admin").open||$("resource-pane-driver").hidden||$("resource-driver-submit").disabled)return;submitResource({kind:"duty",target:$("resource-driver").value,onDuty:$("resource-duty").value==="true"});
    });
    $("inventory-refresh").addEventListener("click",()=>action(()=>loadInventory()));
    for(const id of ["transfer-source","dispatch-source"])$(id).addEventListener("change",updateDestinations);
    const messages={committed:"Movement committed.",already_committed:"Movement already committed.",insufficient_stock:"Insufficient stock at the selected source.",inactive_or_unknown_location:"Select an active custody location.",invalid_transfer:"Enter a positive quantity and different source and destination.",invalid_operation:"Enter valid movement details.",unknown_lot:"Select a valid lot.",operation_conflict:"Movement reference conflicts with an existing movement.",unknown_consignment:"Consignment not found.",exceeds_transit:"Quantity exceeds the cases remaining in transit.",use_consignment:"Use inter-facility dispatch for different facilities.",use_local_transfer:"Use local transfer within the same facility.",stock_limit:"Stock quantity exceeds the supported limit."};
    function submitMovement(path,body,input){
        action(async()=>{
            await refreshToken();
            const response=await request(path,"POST",body);
            if(denied(response))return;
            const result=messages[response.data?.outcome]??"Movement could not be confirmed. Check movement history before retrying.";
            if(response.status===200)$(input).value="";
            await loadInventory();
            if(current==="ready"){
                $("inventory-feedback").textContent=result;
                status(result,response.status===200?"success":"warning");
            }
        });
    }
    $("inventory-transfer").addEventListener("submit",ev=>{
        ev.preventDefault();
        submitMovement("/api/inventory/W1/transfer",{id:crypto.randomUUID(),lot:$("transfer-lot").value,source:$("transfer-source").value,destination:$("transfer-destination").value,cases:Number($("transfer-cases").value)},"transfer-cases");
    });
    for(const prefix of ["receipt","dispatch"]){
        $("inventory-"+prefix).addEventListener("submit",ev=>{
            ev.preventDefault();
            submitMovement("/api/inventory/W1/operation",{id:crypto.randomUUID(),kind:prefix,lot:$(prefix+"-lot").value,source:prefix==="dispatch"?$("dispatch-source").value:null,destination:$(prefix+"-destination").value,cases:Number($(prefix+"-cases").value)},prefix+"-cases");
        });
    }
    $("inventory-settle").addEventListener("submit",ev=>{
        ev.preventDefault();
        submitMovement("/api/inventory/W1/operation",{id:crypto.randomUUID(),kind:$("settle-kind").value,consignment:$("settle-consignment").value,cases:Number($("settle-cases").value)},"settle-cases");
    });
}

let pilotPreview=null,pilotTimer=null,pilotGeneration=0;
function clearPilot(message="Not loaded. Existing records expire for preview after 24 hours."){
    pilotGeneration++;clearTimeout(pilotTimer);pilotTimer=null;pilotPreview=null;
    $("pilot-result").hidden=true;$("pilot-comparisons").replaceChildren();$("pilot-geometry").replaceChildren();
    $("pilot-position").value="0";$("pilot-position").disabled=true;$("pilot-movement").textContent="";
    $("pilot-profile-detail").textContent="";$("pilot-expiry").textContent="";$("pilot-status").textContent=message;
}
function renderPilotPosition(){
    const p=pilotPreview;if(!p)return;
    if(Date.now()>=p.expiry){clearPilot("Private records expired. No refresh or fallback.");return;}
    const svg=$("pilot-geometry");svg.querySelector("[data-pilot-marker]")?.remove();
    if(!p.data.continuous||p.joinStatus!=="GeometryOnly"){$("pilot-movement").textContent=p.joinStatus==="Reversal"?"Immediate retrace detected. Movement held; turn permission unverified.": "Snapped leg endpoints differ or geometry is invalid. Movement held; no connector invented.";return;}
    const legs=p.data.legs,total=legs.reduce((sum,l)=>sum+l.cumulativeMm.at(-1),0);
    const target=Math.round(total*Number($("pilot-position").value)/1000);
    let remainder=target,leg=legs[0];
    for(const candidate of legs){leg=candidate;if(remainder<=leg.cumulativeMm.at(-1))break;remainder-=leg.cumulativeMm.at(-1);}
    const m=leg.cumulativeMm,g=leg.geometry;let i=m.findIndex(n=>n>=remainder);if(i<0)i=m.length-1;
    let point=g[i];
    if(i>0&&m[i]!==remainder){const f=(remainder-m[i-1])/(m[i]-m[i-1]);point=g[i-1].map((n,k)=>n+(g[i][k]-n)*f);}
    const [x,y]=p.project(point),marker=document.createElementNS("http://www.w3.org/2000/svg","circle");
    marker.setAttribute("cx",x);marker.setAttribute("cy",y);marker.setAttribute("r","6");marker.setAttribute("fill","#d97706");marker.setAttribute("stroke","currentColor");marker.setAttribute("data-pilot-marker","");svg.append(marker);
    $("pilot-movement").textContent="Preview position: "+(target/1000000).toFixed(3)+" / "+(total/1000000).toFixed(3)+" km. Geometry only; not committed journey progress or verified turn permission.";
}
function showPilot(data){
    const expiry=Date.parse(data.expiresUtc);
    if(!Number.isFinite(expiry)||expiry<=Date.now()||!Array.isArray(data.legs)||!data.legs.length||!Array.isArray(data.comparisons)||data.comparisons.length!==5||typeof data.planBinding!=="string")throw Error("Pilot unavailable");
    const points=data.legs.flatMap(l=>l.geometry);let minX=Infinity,maxX=-Infinity,minY=Infinity,maxY=-Infinity;
    for(const [x,y] of points){if(!Number.isFinite(x)||!Number.isFinite(y))throw Error("Pilot geometry");minX=Math.min(minX,x);maxX=Math.max(maxX,x);minY=Math.min(minY,y);maxY=Math.max(maxY,y);}
    const k=Math.cos((minY+maxY)/2*Math.PI/180),scale=Math.min(590/Math.max((maxX-minX)*k,1e-9),250/Math.max(maxY-minY,1e-9));
    const project=([x,y])=>[320+(x-(minX+maxX)/2)*k*scale,150-(y-(minY+maxY)/2)*scale];
    const svg=$("pilot-geometry");svg.replaceChildren();
    for(const leg of data.legs){
        const line=document.createElementNS("http://www.w3.org/2000/svg","polyline");line.setAttribute("points",leg.geometry.map(p=>project(p).join(",")).join(" "));line.setAttribute("fill","none");line.setAttribute("stroke","currentColor");line.setAttribute("stroke-width","3");svg.append(line);
    }
    $("pilot-comparisons").replaceChildren();
    for(const comparison of data.comparisons){
        const row=document.createElement("tr");for(const value of [comparison.label,(comparison.metres/1000).toFixed(3),(comparison.seconds/60).toFixed(2)]){const cell=document.createElement("td");cell.textContent=value;row.append(cell);}$("pilot-comparisons").append(row);
    }
    const joinStatus=workspaceProjections.routeJoinStatus(data.legs.map(l=>l.geometry));
    pilotPreview={data,expiry,project,joinStatus};
    $("pilot-profile-detail").textContent=(data.profile===0?"2.2":"3.5")+" m height · 6 m length · 2 m width · 3.5 t gross · 2 t axle · no hazmat. Fictional test signature.";
    $("pilot-expiry").textContent="Preview eligibility ends "+new Date(expiry).toLocaleString()+". No automatic renewal.";
    $("pilot-status").textContent="Independent leg estimates only. Road-turn permission unverified. No operational publication.";
    $("pilot-result").hidden=false;$("pilot-position").disabled=!data.continuous||joinStatus!=="GeometryOnly";renderPilotPosition();
    pilotTimer=setTimeout(()=>clearPilot("Private records expired. No refresh or fallback."),Math.max(0,expiry-Date.now()));
}
if(inventoryEnabled){
    $("pilot-load").addEventListener("click",()=>action(async()=>{
        clearPilot("Checking retained records…");const generation=pilotGeneration;
        if(!$("pilot-rights").checked){clearPilot("Confirm current private-use terms before loading.");return;}
        const profile=Number($("pilot-profile").value),choice=Number($("pilot-choice").value);
        const stillCurrent=()=>generation===pilotGeneration&&current==="ready"&&location.hash==="#intelligence"&&!document.hidden&&$("private-road-preview").open&&$("pilot-rights").checked;
        await refreshToken();if(!stillCurrent())return;
        const r=await request("/api/routing-preview/W1","POST",{rightsConfirmed:true,profile,choice});
        if(denied(r)||!stillCurrent())return;
        if(r.status!==200){clearPilot("Private records unavailable, invalid or expired. No new requests.");return;}
        try{if(r.data?.profile!==profile||r.data?.choice!==choice||!(/^[a-f0-9]{64}$/.test(r.data?.planBinding??"")))throw Error("Pilot identity");showPilot(r.data);}catch{clearPilot("Private preview unavailable. No new requests.");}
    }));
    for(const id of ["pilot-profile","pilot-choice","pilot-rights"])$(id).addEventListener("change",()=>clearPilot());
    $("pilot-position").addEventListener("input",renderPilotPosition);
    $("private-road-preview").addEventListener("toggle",()=>{if(!$("private-road-preview").open)clearPilot();});
    window.addEventListener("hashchange",()=>{if(location.hash!=="#intelligence"){clearPilot();$("pilot-rights").checked=false;}});
    document.addEventListener("visibilitychange",()=>{if(document.hidden){clearPilot();$("pilot-rights").checked=false;}});
    window.addEventListener("pagehide",()=>clearPilot());
}

action(()=>show());
