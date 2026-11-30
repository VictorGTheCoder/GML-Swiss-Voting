// V29.5b — isolate existing historical semantic annotations; no training.
import {readFileSync,writeFileSync,mkdirSync,existsSync} from 'node:fs';
import {resolve,join} from 'node:path';
import {createHash} from 'node:crypto';
function demand(ok,m){if(!ok)throw Error(m)}
function parseCsv(s){
  const rows=[];let row=[],cell="",quoted=false,closed=false;
  for(let i=0;i<s.length;i++){
    const c=s[i];
    if(quoted){if(c==='"'){if(s[i+1]==='"'){cell+='"';i++}else{quoted=false;closed=true}}else cell+=c;continue}
    if(c==='"'&&!cell&&!closed){quoted=true;continue}
    if(c===','){row.push(cell);cell="";closed=false;continue}
    if(c==='\n'||c==='\r'){if(c==='\r'&&s[i+1]==='\n')i++;row.push(cell);rows.push(row);row=[];cell="";closed=false;continue}
    demand(!closed&&c!=='"',"Malformed CSV quote");cell+=c;
  }
  demand(!quoted,"Unterminated CSV quote");
  if(cell||row.length||closed){row.push(cell);rows.push(row)}
  const header=rows.shift();demand(header&&new Set(header).size===header.length&&rows.every(v=>v.length===header.length),"Malformed CSV schema");
  return {header,rows:rows.map(v=>Object.fromEntries(header.map((k,i)=>[k,v[i]])))};
}


function audit(rosterRows, history, current){
 const cutoff="2023-01-01";
 const date=x=>typeof x==="string"&&/^\d{4}-\d{2}-\d{2}$/.test(x)&&Number.isFinite(Date.parse(x))&&new Date(x).toISOString().slice(0,10)===x;
 const tag=x=>typeof x==="string"&&/^[a-z][a-z0-9_]*$/.test(x);
 const exact=(obj,required,optional=[])=>obj&&typeof obj==="object"&&!Array.isArray(obj)&&required.every(k=>Object.hasOwn(obj,k))&&Object.keys(obj).every(k=>required.includes(k)||optional.includes(k));
 const rr=rosterRows.filter(x=>{demand(date(x.vote_date),"Bad roster date");return x.vote_date<cutoff});
 const roster=new Map(rr.map(x=>[x.vote_id,x.vote_date]));
 demand(roster.size===rr.length&&rr.every(x=>/^\d+$/.test(x.vote_id)),"Duplicate or invalid roster");
 const seen=new Set(),out={},stats={};
 for(const [name,doc] of Object.entries({history,current})){
  const hist=name==="history";
  const top=hist?["version","status","coverage_policy","limitations","sources","votes"]:["version","data_status","strict_forecast_ready","annotation_policy","sources","votes"];
  demand(exact(doc,top)&&doc.version===(hist?"historic-yes-effect-v5-1":"yes-effects-v4-pilot-1"),"Unexpected document schema");
  demand(hist||doc.strict_forecast_ready===false,"Unsupported certification");
  demand(Array.isArray(doc.votes)&&doc.sources&&typeof doc.sources==="object","Invalid source structure");
  const votes=doc.votes.filter(x=>{demand(date(x.vote_date),"Invalid vote date");return x.vote_date<cutoff});
  const used=new Set();let effects=0,conditions=0;
  for(const x of votes){
   demand(exact(x,hist?["vote_id","vote_date","source","review_status","effects"]:["vote_id","vote_date","source","source_review","independent_review","effects"]),"Unexpected vote schema");
   demand(roster.get(x.vote_id)===x.vote_date&&!seen.has(x.vote_id),"Roster mismatch or duplicate vote");
   seen.add(x.vote_id);
   demand((hist?x.vote_date<"2016-01-01":x.vote_date>="2016-01-01")&&x.source===x.vote_date.slice(0,7),"Annotation partition or source date mismatch");
   demand(hist?x.review_status==="first_pass_not_independently_reviewed":x.source_review==="checked_against_prevote_booklet"&&x.independent_review==="pending","Unsupported review change");
   const src=doc.sources[x.source];used.add(x.source);
   demand(exact(src,hist?["kind","url","editorial_cutoff","published_at_verified","checked_scope"]:["url","editorial_cutoff","published_at"]),"Unexpected source schema");
   demand(typeof src.url==="string"&&src.url.startsWith("https://www.bk.admin.ch/"),"Nonofficial source");
   demand(hist?["pdf","html"].includes(src.kind)&&src.published_at_verified===null&&src.editorial_cutoff===null:src.published_at===null&&date(src.editorial_cutoff)&&src.editorial_cutoff<x.vote_date,"Invalid source chronology or certification");
   demand(Array.isArray(x.effects)&&x.effects.length>0,"Missing effects");
   for(const e of x.effects){
    const req=hist?["domain","family","direction","target","evidence_note","source_section_page","evidence_confidence"]:["domain","instrument","direction","quantity","targets","page","evidence_kind","note"];
    demand(exact(e,req,hist?[]:["conditional_on"]),"Unexpected effect schema");
    demand((hist?["domain","family","direction","target"]:["domain","instrument","direction","quantity"]).every(k=>tag(e[k]))&&["increase","decrease","introduce","remove","extend","restrict","reallocate","preserve","mixed"].includes(e.direction),"Invalid controlled tag");
    if(hist) demand(["high","medium"].includes(e.evidence_confidence)&&typeof e.evidence_note==="string"&&e.evidence_note.trim().length>=20&&(e.source_section_page===null||Number.isInteger(e.source_section_page)&&e.source_section_page>0),"Invalid historical evidence");
    else {
     demand(Array.isArray(e.targets)&&e.targets.length>0&&e.targets.every(tag)&&Number.isInteger(e.page)&&e.page>0&&e.evidence_kind==="direct_mechanism"&&typeof e.note==="string"&&e.note.trim().length>0,"Invalid V4 evidence");
     if(Object.hasOwn(e,"conditional_on")){demand(Array.isArray(e.conditional_on)&&e.conditional_on.every(i=>String(i)!==x.vote_id&&roster.get(String(i))===x.vote_date),"Invalid conditional object");conditions+=e.conditional_on.length;}
    }
    effects++;
   }
  }
  const sources=Object.fromEntries(Object.entries(doc.sources).filter(([k])=>used.has(k)));
  out[name]={...doc,sources,votes};stats[name]={input_votes:doc.votes.length,admitted_votes:votes.length,excluded_votes:doc.votes.length-votes.length,input_sources:Object.keys(doc.sources).length,admitted_sources:used.size,effects,conditional_references:conditions,dates:new Set(votes.map(x=>x.vote_date)).size};
 }
 return {projected:out,stats,roster_objects:rr.length,annotated_objects:seen.size,strict_forecast_ready:false,new_fits:0,new_scores:0};
}
function tests(rows,h,v){
 const base=audit(rows,h,v), passed=[];
 const copy=x=>JSON.parse(JSON.stringify(x));
 function reject(name,change,msg){let a=copy(h),b=copy(v),rr=copy(rows);change(a,b,rr);let err="";try{audit(rr,a,b)}catch(e){err=e.message}demand(err.includes(msg),"Test failure: "+name+" "+err);passed.push(name);}
 let future=copy(v);future.votes.find(x=>x.vote_date>="2023-01-01").effects=[{prediction:999}];demand(JSON.stringify(audit(rows,h,future).projected)===JSON.stringify(base.projected),"Future annotation poison changed historical projection");passed.push("future_annotation_poison");
 reject("unknown_effect_field",(a)=>a.votes[0].effects[0].yes_share=0.8,"Unexpected effect schema");
 reject("duplicate_vote",(a)=>a.votes.push(a.votes[0]),"duplicate vote");
 reject("roster_mismatch",(a)=>a.votes[0].vote_id="99999999","Roster mismatch");
 reject("late_editorial_cutoff",(a,b)=>b.sources[b.votes[0].source].editorial_cutoff=b.votes[0].vote_date,"chronology");
 reject("invented_publication",(a)=>a.sources[a.votes[0].source].published_at_verified="2000-01-01","certification");
 reject("invalid_conditional_reference",(a,b)=>b.votes[0].effects[0].conditional_on=["99999999"],"conditional object");
 reject("promoted_review",(a,b)=>b.votes[0].independent_review="approved","review change");
 demand(Object.values(base.projected).every(d=>d.votes.every(x=>x.vote_date<"2023-01-01")&&Object.keys(d.sources).every(k=>d.votes.some(x=>x.source===k))),"Projection includes unreferenced source");passed.push("source_and_vote_boundary");
 return passed;
}
const [rootArg,outputArg]=process.argv.slice(2);
demand(rootArg&&outputArg,"Usage: node experiments/municipal_v29/auxiliary_semantic_boundary_v295b.mjs ROOT NEW_OUTPUT_DIR");
const root=resolve(rootArg),output=resolve(outputArg);
demand(!existsSync(output),"Preserve previous outputs");
const rows=parseCsv(readFileSync(join(root,"data/processed/municipal_v3/object_features.csv"),'utf8')).rows;
const h=JSON.parse(readFileSync(join(root,"data/annotations/yes_effects_historical_v5.json"),'utf8'));
const v=JSON.parse(readFileSync(join(root,"data/annotations/yes_effects_v4.json"),'utf8'));
const result=audit(rows,h,v),passed=tests(rows,h,v);
mkdirSync(output,{recursive:true});
const hashes={};
for(const [k,doc] of Object.entries(result.projected)){
 const content=JSON.stringify(doc,null,2)+'\n',p=join(output,k+'.json');
 writeFileSync(p,content,{flag:'wx'});
 const back=readFileSync(p,'utf8');demand(back===content,"Disk readback mismatch");
 hashes[k]=createHash('sha256').update(back,'utf8').digest('hex');
}
const manifest={stats:result.stats,roster_objects:result.roster_objects,annotated_objects:result.annotated_objects,strict_forecast_ready:false,new_fits:0,new_scores:0,tests_passed:passed,projection_sha256:hashes};
writeFileSync(join(output,'manifest.json'),JSON.stringify(manifest,null,2)+'\n',{flag:'wx'});
console.log(JSON.stringify(manifest));
