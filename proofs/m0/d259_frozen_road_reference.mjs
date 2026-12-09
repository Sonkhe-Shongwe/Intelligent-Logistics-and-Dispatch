// Independent D259 synthetic reference. No provider, app solver or private data.
const fixture={
  "graph": "D259-FROZEN-REF-1",
  "profiles": {
    "rigid26": {
      "height": 4000,
      "gross": 26000,
      "axle": 9000
    },
    "rigid14": {
      "height": 3500,
      "gross": 14000,
      "axle": 8000
    }
  },
  "controls": [
    "A",
    "B",
    "C"
  ],
  "edges": [
    [
      "AB",
      "A",
      "B",
      1000000,
      400,
      4000,
      26000,
      9000,
      true
    ],
    [
      "AX",
      "A",
      "X",
      700000,
      100,
      4000,
      26000,
      9000,
      true
    ],
    [
      "XB",
      "X",
      "B",
      700000,
      100,
      4000,
      26000,
      9000,
      true
    ],
    [
      "BA",
      "B",
      "A",
      1300000,
      300,
      4000,
      26000,
      9000,
      true
    ],
    [
      "AC",
      "A",
      "C",
      2000000,
      200,
      4000,
      26000,
      9000,
      true
    ],
    [
      "CA",
      "C",
      "A",
      1900000,
      600,
      4000,
      26000,
      9000,
      true
    ],
    [
      "BC",
      "B",
      "C",
      900000,
      500,
      3500,
      14000,
      8000,
      false
    ],
    [
      "CB",
      "C",
      "B",
      1100000,
      100,
      3500,
      14000,
      8000,
      false
    ],
    [
      "BX",
      "B",
      "X",
      1000000,
      200,
      4000,
      26000,
      9000,
      true
    ],
    [
      "XC",
      "X",
      "C",
      800000,
      200,
      4000,
      26000,
      9000,
      true
    ]
  ],
  "allowedReversals": [
    "AC/CA"
  ],
  "expected": {
    "rigid26": {
      "AB": [
        [
          1000000,
          400,
          "AB"
        ],
        [
          1400000,
          200,
          "AX,XB"
        ]
      ],
      "AC": [
        [
          1500000,
          300,
          "AX,XC"
        ],
        [
          2000000,
          200,
          "AC"
        ]
      ],
      "BA": [
        [
          1300000,
          300,
          "BA"
        ],
        [
          1300000,
          300,
          "BA"
        ]
      ],
      "BC": [
        [
          1800000,
          400,
          "BX,XC"
        ],
        [
          1800000,
          400,
          "BX,XC"
        ]
      ],
      "CA": [
        [
          1900000,
          600,
          "CA"
        ],
        [
          1900000,
          600,
          "CA"
        ]
      ],
      "CB": null,
      "ABA": [
        [
          2700000,
          500,
          "AX,XB,BA"
        ],
        [
          2700000,
          500,
          "AX,XB,BA"
        ]
      ],
      "ACA": [
        [
          3400000,
          900,
          "AX,XC,CA"
        ],
        [
          3900000,
          800,
          "AC,CA"
        ]
      ],
      "ABCA": [
        [
          4700000,
          1400,
          "AB,BX,XC,CA"
        ],
        [
          4700000,
          1400,
          "AB,BX,XC,CA"
        ]
      ],
      "ACBA": null
    },
    "rigid14": {
      "AB": [
        [
          1000000,
          400,
          "AB"
        ],
        [
          1400000,
          200,
          "AX,XB"
        ]
      ],
      "AC": [
        [
          1500000,
          300,
          "AX,XC"
        ],
        [
          2000000,
          200,
          "AC"
        ]
      ],
      "BA": [
        [
          1300000,
          300,
          "BA"
        ],
        [
          1300000,
          300,
          "BA"
        ]
      ],
      "BC": [
        [
          900000,
          500,
          "BC"
        ],
        [
          1800000,
          400,
          "BX,XC"
        ]
      ],
      "CA": [
        [
          1900000,
          600,
          "CA"
        ],
        [
          1900000,
          600,
          "CA"
        ]
      ],
      "CB": [
        [
          1100000,
          100,
          "CB"
        ],
        [
          1100000,
          100,
          "CB"
        ]
      ],
      "ABA": [
        [
          2700000,
          500,
          "AX,XB,BA"
        ],
        [
          2700000,
          500,
          "AX,XB,BA"
        ]
      ],
      "ACA": [
        [
          3400000,
          900,
          "AX,XC,CA"
        ],
        [
          3900000,
          800,
          "AC,CA"
        ]
      ],
      "ABCA": [
        [
          3800000,
          1500,
          "AB,BC,CA"
        ],
        [
          4200000,
          1300,
          "AX,XB,BC,CA"
        ]
      ],
      "ACBA": [
        [
          3900000,
          700,
          "AX,XC,CB,BA"
        ],
        [
          4400000,
          600,
          "AC,CB,BA"
        ]
      ]
    }
  }
};
function run(f){
 const assert=(b,m)=>{if(!b)throw Error(m)};
 const intents=["AB","AC","BA","BC","CA","CB","ABA","ACA","ABCA","ACBA"];
 const objectives=[0,1];
 function solve(profile,stops,objective,options={}){
  if(options.graph!==undefined&&options.graph!==f.graph)return null;
  const p=f.profiles[profile];if(!p)return null;
  const es=options.edges??f.edges, reversals=options.reversals??f.allowedReversals;
  const valid=e=>e[5]>=p.height&&e[6]>=p.gross&&e[7]>=p.axle&&typeof e[8]==="boolean"&&(!options.hazmat||e[8]);
  const compare=(a,b)=>a[objective]-b[objective]||a[1-objective]-b[1-objective]||(a[2]<b[2]?-1:a[2]>b[2]?1:0);
  const initial={node:stops[0],incoming:null,next:1,cost:[0,0,""]};
  const key=s=>JSON.stringify([s.node,s.incoming?.[0]??null,s.next]);
  const labels=new Map([[key(initial),initial]]),queue=[initial];let expanded=0;
  while(queue.length){
   const s=queue.shift();if(labels.get(key(s))!==s||s.next===stops.length)continue;
   assert(++expanded<10000,"state budget");
   for(const e of es){
    if(e[1]!==s.node||!valid(e))continue;
    if(s.incoming&&e[2]===s.incoming[1]&&!reversals.includes(s.incoming[0]+"/"+e[0]))continue;
    let next=s.next;
    if(f.controls.includes(e[2])){if(e[2]!==stops[next])continue;next++;}
    const n={node:e[2],incoming:e,next,cost:[s.cost[0]+e[3],s.cost[1]+e[4],s.cost[2]?s.cost[2]+","+e[0]:e[0]]};
    const k=key(n),old=labels.get(k);if(!old||compare(n.cost,old.cost)<0){labels.set(k,n);queue.push(n);}
   }
  }
  const done=[...labels.values()].filter(s=>s.next===stops.length).map(s=>s.cost).sort(compare);
  return done[0]??null;
 }
 // Separate path replay, not the solver's accumulated labels.
 function replay(profile,stops,path){
  let node=stops[0],previous=null,visit=node,mm=0,time=0;
  for(const id of path[2].split(",")){
   const e=f.edges.find(x=>x[0]===id),p=f.profiles[profile];
   assert(e&&e[1]===node&&p.height<=e[5]&&p.gross<=e[6]&&p.axle<=e[7]&&typeof e[8]==="boolean","invalid path "+id);
   assert(!previous||previous[1]!==e[2]||f.allowedReversals.includes(previous[0]+"/"+e[0]),"invalid turn "+id);
   node=e[2];if(f.controls.includes(node))visit+=node;mm+=e[3];time+=e[4];previous=e;
  }
  assert(visit===stops&&mm===path[0]&&time===path[1],"replay mismatch "+stops);
 }
 const rows=[];
 for(const profile of Object.keys(f.profiles)){
  assert(Object.keys(f.expected[profile]).sort().join()===intents.slice().sort().join(),"coverage");
  for(const stops of intents){
   const expected=f.expected[profile][stops],actual=objectives.map(o=>solve(profile,stops,o));
   assert(JSON.stringify(actual)===JSON.stringify(expected??[null,null]),profile+" "+stops+" expected "+JSON.stringify(expected)+" got "+JSON.stringify(actual));
   actual.filter(Boolean).forEach(p=>replay(profile,stops,p));
   rows.push({profile,stops,disposition:actual[0]?"accepted finite":"scoped infeasible",distance:actual[0],duration:actual[1]});
  }
 }
 const mutations=[
 ["unknown profile",solve("unknown","AB",0)===null],
 ["stale graph",solve("rigid14","AB",0,{graph:"OLD"})===null],
 ["reverse direction",solve("rigid26","CB",0)===null&&solve("rigid26","BC",0)!==null],
 ["forbidden turn",solve("rigid14","ABA",0)[2]==="AX,XB,BA"],
 ["continuity rejection",solve("rigid14","ACA",1,{reversals:[]})[2]==="AX,XC,CA"],
 ["height",solve("rigid14","CB",0,{edges:f.edges.map(e=>e[0]==="CB"?e.map((x,i)=>i===5?3499:x):e)})===null],
 ["gross",solve("rigid14","CB",0,{edges:f.edges.map(e=>e[0]==="CB"?e.map((x,i)=>i===6?13999:x):e)})===null],
 ["axle",solve("rigid14","CB",0,{edges:f.edges.map(e=>e[0]==="CB"?e.map((x,i)=>i===7?7999:x):e)})===null],
 ["hazmat",solve("rigid14","CB",0,{hazmat:true})===null],
 ["unknown access",solve("rigid14","CB",0,{edges:f.edges.map(e=>e[0]==="CB"?e.map((x,i)=>i===8?null:x):e)})===null],
 ["wrong ordered service",solve("rigid26","ACBA",0)===null&&solve("rigid26","ABCA",0)!==null],
 ["disconnection",solve("rigid14","CA",0,{edges:f.edges.filter(e=>e[1]!=="C")})===null]
 ];
 for(const [m,ok] of mutations)assert(ok,m);
 return {scope:"synthetic complete reference model only",outcomes:rows.length,objectiveChecks:rows.length*2,finite:rows.filter(r=>r.distance).length,infeasible:rows.filter(r=>!r.distance).length,mutations:mutations.length,rows};
}
console.log(JSON.stringify(run(fixture),null,2));
