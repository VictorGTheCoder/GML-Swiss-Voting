// Capture-only adapter: no result file argument, no fit, no target access.
import {createHash} from "node:crypto";
import {readFileSync} from "node:fs";
import {pathToFileURL} from "node:url";
export const CONFIG = Object.freeze({"date":"2026-11-29","objects":["6900","6910","6920","6930"],"panelSize":2105});
const hashes = Object.freeze({forecast:"be9457786b2d4010aea2c8f1cf38e032f53eb1b449dfd29d0ac31a1ee830992e",summary:"d8f5dbb407af8f1287907fca5b720c0433fb431f70d6e30efd899f572bd3b8ea"});
function csvRows(s){
  const rows=[];let row=[],field="",state=0;
  const fieldEnd=()=>{row.push(field);field="";state=0;};
  const rowEnd=()=>{fieldEnd();rows.push(row);row=[];};
  for(let i=0;i<s.length;i++){
    const c=s[i];
    if(state===1){if(c==='"'){if(s[i+1]==='"'){field+='"';i++;}else state=2;}else field+=c;continue;}
    if(c===","){fieldEnd();continue;}
    if(c==="\n"||c==="\r"){if(c==="\r"){if(s[i+1]!=="\n")throw Error("Bare CR");i++;}rowEnd();continue;}
    if(state===2)throw Error("Invalid quoted field");
    if(c==='"'){if(field.length)throw Error("Invalid quote");state=1;}else field+=c;
  }
  if(state===1)throw Error("Unterminated quoted field");
  if(row.length||field.length||state===2)rowEnd();
  return rows;
}

function normalizeCapture(raw,{date,objects,panelSize}){
  const [header,...rows]=csvRows(raw);
  const expected=["municipality_id","canton","vote_id","vote_date","title_fr","prediction_yes_share"];
  if(JSON.stringify(header)!==JSON.stringify(expected))throw Error("Unexpected capture header");
  const keys=new Set(),rawByCanonical=new Map(),cantonByCanonical=new Map();
  const panels=new Map(objects.map(o=>[o,new Set()]));
  if(panels.size!==objects.length||!objects.length||!Number.isInteger(panelSize)||panelSize<1)throw Error("Invalid protocol");
  const forecast=[];let paddedRows=0;
  for(const row of rows){
    if(row.length!==6)throw Error("Invalid capture row");
    const [rawId,canton,vote_id,vote_date,title_fr,pred]=row;
    if(!/^[0-9]{4}$/.test(rawId)||rawId==="0000"||!/^[A-Z]{2}$/.test(canton)||!panels.has(vote_id)||vote_date!==date||!title_fr.trim())throw Error("Invalid capture identity");
    const municipality_id=String(Number(rawId));
    if(rawId.startsWith("0"))paddedRows++;
    if(rawByCanonical.has(municipality_id)&&rawByCanonical.get(municipality_id)!==rawId)throw Error("Noninjective normalization");
    if(cantonByCanonical.has(municipality_id)&&cantonByCanonical.get(municipality_id)!==canton)throw Error("Inconsistent canton");
    rawByCanonical.set(municipality_id,rawId);cantonByCanonical.set(municipality_id,canton);
    const key=JSON.stringify([vote_id,municipality_id]);
    if(keys.has(key))throw Error("Duplicate capture key");
    keys.add(key);panels.get(vote_id).add(municipality_id);
    if(!/^(?:0(?:\.\d+)?|1(?:\.0+)?)(?:[eE][+-]?\d+)?$/.test(pred))throw Error("Invalid numeric prediction syntax");
    const prediction_yes_share=Number(pred);
    if(!Number.isFinite(prediction_yes_share)||prediction_yes_share<0||prediction_yes_share>1)throw Error("Invalid prediction range");
    forecast.push({municipality_id,canton,vote_id,vote_date,prediction_yes_share});
  }
  const first=panels.get(objects[0]);
  if(rows.length!==objects.length*panelSize||first.size!==panelSize||[...panels.values()].some(p=>p.size!==panelSize||[...p].some(m=>!first.has(m))))throw Error("Capture panel mismatch");
  return {forecast,diagnostics:{rows:rows.length,objects:objects.length,municipalities:first.size,canonical_keys:keys.size,padded_rows:paddedRows,padded_municipalities:[...rawByCanonical.values()].filter(x=>x.startsWith("0")).length}};
}

function verifySummary(raw,normalized,{date,objects,panelSize}){
  const [header,...rows]=csvRows(raw);
  const expected=["vote_id","vote_date","title_fr","municipalities","mean_yes_share_unweighted","weighted_yes_share_proxy","weighted_municipalities","weight_coverage_share","weight_column","weight_definition"];
  if(JSON.stringify(header)!==JSON.stringify(expected)||rows.length!==objects.length)throw Error("Summary schema/panel mismatch");
  const seen=new Set();let delta=0,declared=0;
  for(const row of rows){
    if(row.length!==10)throw Error("Invalid summary row");
    const [o,d,title,n,mean,w,wn,cov,col,def]=row;
    if(!objects.includes(o)||seen.has(o)||d!==date||!title.trim()||Number(n)!==panelSize||Number(wn)!==panelSize||Number(cov)!==1||col!=="poll_population_weight"||!def.trim())throw Error("Summary identity or declared coverage mismatch");
    seen.add(o);
    const p=normalized.forecast.filter(x=>x.vote_id===o);
    const observed=p.reduce((s,x)=>s+x.prediction_yes_share,0)/p.length;
    const m=Number(mean),v=Number(w);
    if(!mean.trim()||!w.trim()||!Number.isFinite(m)||!Number.isFinite(v)||v<0||v>1||Math.abs(m-observed)>1e-12)throw Error("Summary unweighted mean mismatch");
    delta=Math.max(delta,Math.abs(m-observed));declared+=Number(wn);
  }
  return {summary_objects:seen.size,max_unweighted_mean_delta:delta,declared_weight_rows:declared,verified_individual_weights:0,weighted_summary_recomputed:false};
}

function selfTest(){
  const c={date:"2000-01-01",objects:["1","2"],panelSize:2};
  const h="municipality_id,canton,vote_id,vote_date,title_fr,prediction_yes_share\n";
  const s=h+'0001,VD,1,2000-01-01,"A, ""B""",0.25\n1234,GE,1,2000-01-01,A,0.75\n0001,VD,2,2000-01-01,B,0.5\n1234,GE,2,2000-01-01,B,0.5\n';
  const sh="vote_id,vote_date,title_fr,municipalities,mean_yes_share_unweighted,weighted_yes_share_proxy,weighted_municipalities,weight_coverage_share,weight_column,weight_definition\n";
  const sm=sh+"1,2000-01-01,A,2,0.5,0.5,2,1,poll_population_weight,proxy\n2,2000-01-01,B,2,0.5,0.5,2,1,poll_population_weight,proxy\n";
  const passed=[];const check=(name,ok)=>{if(!ok)throw Error("Failed "+name);passed.push(name);};
  const rejects=f=>{try{f();return false;}catch{return true;}};
  const n=normalizeCapture(s,c);
  check("quoted CSV and canonical IDs",n.forecast[0].municipality_id==="1"&&n.forecast[1].municipality_id==="1234"&&n.diagnostics.padded_rows===2);
  check("preserved forecast values",n.forecast[0].prediction_yes_share===0.25&&n.forecast[1].prediction_yes_share===0.75);
  check("reject duplicate",rejects(()=>normalizeCapture(s.replace("1234,GE,1","0001,VD,1"),c)));
  check("reject mixed spelling",rejects(()=>normalizeCapture(s.replace("0001,VD,2","1,VD,2"),c)));
  check("reject zero",rejects(()=>normalizeCapture(s.replace("0001","0000"),c)));
  check("reject canton conflict",rejects(()=>normalizeCapture(s.replace("0001,VD,2","0001,BE,2"),c)));
  check("reject different panels",rejects(()=>normalizeCapture(s.replace("1234,GE,2","1235,GE,2"),c)));
  check("reject wrong date",rejects(()=>normalizeCapture(s.replace("2000-01-01","2000-01-02"),c)));
  check("reject missing row",rejects(()=>normalizeCapture(s.slice(0,s.lastIndexOf("1234,GE,2")),c)));
  check("reject invalid share",rejects(()=>normalizeCapture(s.replace("0.25","1.1"),c)));
  check("reject wrong header",rejects(()=>normalizeCapture(s.replace("municipality_id","id"),c)));
  check("summary recomputed, no inferred weights",verifySummary(sm,n,c).verified_individual_weights===0);
  check("reject altered summary mean",rejects(()=>verifySummary(sm.replace("2,0.5,0.5","2,0.4,0.5"),n,c)));
  check("reject changed declared weights",rejects(()=>verifySummary(sm.replace(",2,1,poll_population_weight",",1,0.5,poll_population_weight"),n,c)));
  return passed;
}
export {normalizeCapture,verifySummary,selfTest};
function verified(path,kind){const b=readFileSync(path);if(createHash("sha256").update(b).digest("hex")!==hashes[kind])throw Error("Frozen "+kind+" SHA256 mismatch");return b.toString("utf8");}
export function loadFrozenCapture(forecastPath,summaryPath){const n=normalizeCapture(verified(forecastPath,"forecast"),CONFIG);return {...n,diagnostics:{...n.diagnostics,...verifySummary(verified(summaryPath,"summary"),n,CONFIG)}};}
if(process.argv[1]&&import.meta.url===pathToFileURL(process.argv[1]).href){if(process.argv.length===3&&process.argv[2]==="--self-test"){console.log(JSON.stringify(selfTest()));}else{if(process.argv.length!==4)throw Error("Usage: node preflight_v2_capture.mjs FROZEN_FORECAST.csv FROZEN_SUMMARY.csv");console.log(JSON.stringify(loadFrozenCapture(process.argv[2],process.argv[3]).diagnostics,null,2));}}
