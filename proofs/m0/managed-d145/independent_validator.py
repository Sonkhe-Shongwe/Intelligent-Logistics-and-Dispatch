"""Independent M04 candidate validator, Python standard library only.

Consumes a separately parsed immutable JSON fixture and route claims; never calls
the C# baseline evaluator, never mutates reservations. Source-only until executed.
"""
import copy, hashlib, json, pathlib, time

EXPECTED_S25="a5398b975afd259cb0886f4394d670c517c5c34346eba16e9e478ae7011f5e57"
class Invalid(ValueError): pass
def need(condition, reason):
    if not condition:
        raise Invalid(reason)
def integer(value, reason):
    need(type(value) is int and value >= 0, reason)
    return value

def load_fixture(path):
    data=pathlib.Path(path).read_bytes()
    need(hashlib.sha256(data).hexdigest()==EXPECTED_S25,"FIXTURE_HASH")
    f=json.loads(data)
    need(f["Schema"]=="LAP-D145-fixture-v1" and f["Synthetic"] is True and f["Id"]=="LAP-S25-v1" and f["Nodes"]==26 and f["Profiles"]==3 and len(f["Jobs"])==25 and len(f["Vehicles"])==12 and len(f["Matrix"])==2028,"FIXTURE_SHAPE")
    return f

def validate(f, plan):
    for field in ("MatrixRevision","Snapshot","Rules","Cost","Lot"):
        need(plan[field]==f[field],"STALE_"+field.upper())
    need(plan["Fixture"]==f["Id"] and plan["Lock"]=="LOCK-S25-v1","STALE_LOCK")
    need(plan["Status"]=="CANDIDATE_REVIEW_REQUIRED","NO_USABLE_INCUMBENT")
    jobs={j["Node"]:j for j in f["Jobs"]}
    need(set(jobs)==set(range(1,f["Nodes"])) and len({j["Id"] for j in jobs.values()})==len(jobs),"FIXTURE_JOBS")
    need(len(plan["Routes"])==len(f["Vehicles"]),"ROUTE_COUNT")
    seen=set(); vehicles=set(); used_resources=set(); totals={"mandatory":0,"high":0,"normal":0}; overall_cases=overall_metres=0
    for route in plan["Routes"]:
        v=integer(route["Vehicle"],"VEHICLE_ID")
        need(v<len(f["Vehicles"]) and v not in vehicles,"VEHICLE_ID")
        vehicles.add(v); vehicle=f["Vehicles"][v]
        p=integer(route["Profile"],"PROFILE")
        need(p==vehicle["Profile"] and 1<=p<=f["Profiles"],"PROFILE")
        need(route["Start"]==0 and route["Return"]==0,"DEPOT")
        ns=route["Nodes"]; need(isinstance(ns,list),"ROUTE_SHAPE")
        if ns:
            need(all(vehicle["Evidence"].get(k) is True for k in ("Active","Credential","Inspection","Load","Fuel")),"QUALIFICATION")
            # Every occupied route departs at zero, so any shared active resource overlaps.
            for kind in ("Id","Driver","Trailer"):
                key=(kind,vehicle[kind]);need(key not in used_resources,"RESOURCE_OVERLAP");used_resources.add(key)
        q=mass=volume=pallets=0
        for n in ns:
            need(type(n) is int and n in jobs,"JOB_ID")
            need(n not in seen,"DUPLICATE_JOB");seen.add(n)
            j=jobs[n];need(v in j["Eligible"],"ELIGIBILITY")
            demand=integer(j["Cases"],"DEMAND")
            q+=demand;mass+=demand*integer(j["MassPerCase"],"MASS");volume+=demand*integer(j["VolumePerCase"],"VOLUME");pallets+=demand*integer(j["PalletsPerCase"],"PALLETS")
            need(j["Tier"] in totals,"TIER");totals[j["Tier"]]+=1
        for qty,cap,reason in [(q,"CaseCap","CAPACITY_CASES"),(mass,"MassCap","CAPACITY_MASS"),(volume,"VolumeCap","CAPACITY_VOLUME"),(pallets,"PalletCap","CAPACITY_PALLETS")]:
            need(qty<=integer(vehicle[cap],reason),reason)
        need(overall_cases+q<=integer(f["Stock"],"STOCK"),"STOCK")
        remaining=[q,mass,volume,pallets];prev=0;elapsed=metres=0
        for n in ns+[0] if ns else []:
            cell=f["Matrix"][(p-1)*f["Nodes"]**2+prev*f["Nodes"]+n]
            need(cell["Status"]=="VALID","ARC_"+cell["Status"])
            dm=integer(cell["Metres"],"ARC_METRES");dt=integer(cell["Seconds"],"ARC_SECONDS")
            metres+=dm;elapsed+=dt
            if n:
                j=jobs[n];elapsed=max(elapsed,integer(j["Earliest"],"EARLIEST"));need(elapsed<=integer(j["Latest"],"LATEST"),"LATE_SERVICE")
                elapsed+=integer(j["Service"],"SERVICE")
                for i,x in enumerate((j["Cases"],j["Cases"]*j["MassPerCase"],j["Cases"]*j["VolumePerCase"],j["Cases"]*j["PalletsPerCase"])):
                    remaining[i]-=x
                need(all(x>=0 for x in remaining),"REMAINING_LOAD")
            prev=n
        need(remaining==[0,0,0,0],"RETURN_LOAD")
        need(elapsed<=integer(vehicle["ShiftEnd"],"SHIFT_END"),"LATE_RETURN")
        for k,val in (("Metres",metres),("End",elapsed),("Cases",q),("Mass",mass),("Volume",volume),("Pallets",pallets)):
            need(type(route[k]) is int and route[k]==val,"ROUTE_CLAIM_"+k.upper())
        overall_cases+=q;overall_metres+=metres
    expected_unserved=sorted(j["Id"] for n,j in jobs.items() if n not in seen)
    need(sorted(plan["Unserved"])==expected_unserved,"UNSERVED_PARTITION")
    need(totals["mandatory"]==sum(j["Tier"]=="mandatory" for j in jobs.values()),"MANDATORY_UNSERVED")
    for k,v in (("Mandatory",totals["mandatory"]),("High",totals["high"]),("Normal",totals["normal"]),("Cases",overall_cases),("Metres",overall_metres)):
        need(type(plan[k]) is int and plan[k]==v,"OBJECTIVE_"+k.upper())
    return {"hard_violations":0,"served":len(seen),"cases":overall_cases,"metres":overall_metres,"tiers":totals,"unserved":expected_unserved}

def negative_cases(f, plan):
    """Freeze expected rejection reasons against the actual candidate, not a seeded witness."""
    results=[]
    def reject(name,reason,mutate):
        g,p=copy.deepcopy(f),copy.deepcopy(plan);mutate(g,p)
        try: validate(g,p)
        except Invalid as e:
            need(str(e)==reason,"NEGATIVE_REASON_"+name+":"+str(e));results.append({"case":name,"expected":reason,"actual":str(e)})
        else: raise Invalid("NEGATIVE_ACCEPTED_"+name)
    active=[i for i,r in enumerate(plan["Routes"]) if r["Nodes"]]
    need(len(active)>=2,"NEGATIVE_ACTIVE_ROUTES")
    i,j=active[:2]; route=plan["Routes"][i];n=route["Nodes"][0];v=route["Vehicle"];p=route["Profile"];arc=(p-1)*f["Nodes"]**2+n
    reject("empty_eligibility","ELIGIBILITY",lambda g,p:g["Jobs"][n-1].update(Eligible=[]))
    reject("stock_10","STOCK",lambda g,p:g.update(Stock=10))
    reject("mass_cap","CAPACITY_MASS",lambda g,p:g["Vehicles"][v].update(MassCap=0))
    reject("volume_cap","CAPACITY_VOLUME",lambda g,p:g["Vehicles"][v].update(VolumeCap=0))
    reject("pallet_cap","CAPACITY_PALLETS",lambda g,p:g["Vehicles"][v].update(PalletCap=0))
    reject("shared_driver","RESOURCE_OVERLAP",lambda g,p:g["Vehicles"][p["Routes"][j]["Vehicle"]].update(Driver=g["Vehicles"][v]["Driver"]))
    for field in ("Snapshot","MatrixRevision","Rules","Cost","Lot"):
        reject("stale_"+field,"STALE_"+field.upper(),lambda g,p,field=field:p.update({field:"STALE"}))
    reject("stale_lock","STALE_LOCK",lambda g,p:p.update(Lock="STALE"))
    for status in ("UNKNOWN","UNREACHABLE","UNSUPPORTED"):
        reject("arc_"+status,"ARC_"+status,lambda g,p,status=status:g["Matrix"][arc].update(Status=status,Metres=None,Seconds=None))
    reject("wrong_profile","PROFILE",lambda g,p:p["Routes"][i].update(Profile=(route["Profile"]%3)+1))
    reject("duplicate_visit","DUPLICATE_JOB",lambda g,p:p["Routes"][i]["Nodes"].append(n))
    reject("incorrect_depot","DEPOT",lambda g,p:p["Routes"][i].update(Return=n))
    reject("late_service","LATE_SERVICE",lambda g,p:g["Jobs"][n-1].update(Latest=0))
    reject("late_return","LATE_RETURN",lambda g,p:g["Vehicles"][v].update(ShiftEnd=0))
    reject("quantity_tamper","ROUTE_CLAIM_CASES",lambda g,p:p["Routes"][i].update(Cases=route["Cases"]+1))
    reject("cost_tamper","OBJECTIVE_METRES",lambda g,p:p.update(Metres=plan["Metres"]+1))
    reject("unserved_tamper","UNSERVED_PARTITION",lambda g,p:p.update(Unserved=[] if p["Unserved"] else ["J01"]))
    reject("qualification","QUALIFICATION",lambda g,p:g["Vehicles"][v]["Evidence"].update(Inspection=False))
    return results

def fixed_witness(f):
    # Frozen analytical witness, not passed to either baseline.
    routes=[]
    metres=[13500,16700,19900,15100,12400,15600,18800,14000,11300,14500,17700,12900]
    ends=[1770,2090,2410,1930,1660,1980,2300,1820,1550,1870,2190,1710]
    for i in range(12):
        routes.append(dict(Vehicle=i,Profile=i//4+1,Start=0,Return=0,Nodes=[2*i+1,2*i+2],Metres=metres[i],End=ends[i],Cases=5,Mass=500,Volume=1000,Pallets=5))
    return dict(Method="WITNESS",Fixture=f["Id"],MatrixRevision=f["MatrixRevision"],Snapshot=f["Snapshot"],Rules=f["Rules"],Cost=f["Cost"],Lot=f["Lot"],Lock="LOCK-S25-v1",Status="CANDIDATE_REVIEW_REQUIRED",Routes=routes,Unserved=["J25"],Mandatory=5,High=5,Normal=14,Cases=60,Metres=182400)

def exact_negative_cases(f, witness):
    results=[]
    def reject(name,reason,mutate):
        g,p=copy.deepcopy(f),copy.deepcopy(witness);mutate(g,p)
        try: validate(g,p)
        except Invalid as e:
            need(str(e)==reason,"EXACT_REASON_"+name+":"+str(e))
            results.append(dict(case=name,expected=reason,actual=str(e)))
        else: raise Invalid("EXACT_ACCEPTED_"+name)
    reject("S25-B_J03","ELIGIBILITY",lambda g,p:g["Jobs"][2].update(Eligible=[]))
    reject("S25-C_stock10","STOCK",lambda g,p:g.update(Stock=10))
    reject("S25-D_J02_mass","CAPACITY_MASS",lambda g,p:g["Jobs"][1].update(MassPerCase=1000))
    reject("S25-E_shared_driver","RESOURCE_OVERLAP",lambda g,p:g["Vehicles"][1].update(Driver=g["Vehicles"][0]["Driver"]))
    reject("S25-F_cycle","DUPLICATE_JOB",lambda g,p:p["Routes"][0].update(Nodes=[1,2,1]))
    reject("S25-F_invalid_status","NO_USABLE_INCUMBENT",lambda g,p:p.update(Status="INVALID"))
    return results

def unserved_reasons(f, plan):
    results={}
    for jid in plan["Unserved"]:
        j=next(j for j in f["Jobs"] if j["Id"]==jid)
        n=j["Node"]; size=f["Nodes"]
        if all(f["Matrix"][(p-1)*size*size+i*size+n]["Status"]=="UNKNOWN" for p in range(1,f["Profiles"]+1) for i in range(size) if i!=n):
            results[jid]="UNKNOWN_INBOUND_TRAVEL"
        else:
            results[jid]="HEURISTIC_NOT_SERVED_NOT_INFEASIBILITY"
    return results
