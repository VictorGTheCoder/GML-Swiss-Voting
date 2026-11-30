// V29.5a historical CSV boundary, no training or target outcomes.
import {readFileSync,writeFileSync,mkdirSync,existsSync} from 'node:fs';
import {resolve,join} from 'node:path';
import {createHash} from 'node:crypto';
const paths={
  "objects": "data/processed/municipal_v3/object_features.csv",
  "current": "data/external/polls/srg_gfs_polls.csv",
  "historical": "data/external/polls_historical_v3/polls.csv",
  "regional": "data/external/polls_regional_v8/regional_polls.csv"
};
const objectFields=["vote_id","vote_key","vote_date","extra_domain_tokens_1","extra_domain_tokens_2","extra_domain_tokens_3"];
const schemas={
  "current": [
    "vote_key",
    "vote_date",
    "swissvotes_title",
    "poll_object_title",
    "wave",
    "survey_start",
    "survey_end",
    "survey_midpoint",
    "published_at",
    "yes_certain",
    "yes_lean",
    "undecided",
    "no_lean",
    "no_certain",
    "yes_total",
    "no_total",
    "source_url",
    "chart_url",
    "chart_title",
    "page_sha256",
    "extraction_sha256",
    "chart_created_at",
    "chart_updated_at",
    "chart_updated_on_or_after_vote_date",
    "captured_before_vote",
    "retrieved_at",
    "institute",
    "commissioner",
    "mapping_status",
    "historical_version_verified",
    "strict_forecast_ready",
    "availability_status"
  ],
  "historical": [
    "vote_key",
    "vote_date",
    "swissvotes_title",
    "poll_object_title",
    "wave",
    "survey_start",
    "survey_end",
    "survey_midpoint",
    "published_at",
    "undecided",
    "yes_total",
    "no_total",
    "source_url",
    "chart_url",
    "page_sha256",
    "chart_sha256",
    "extraction_sha256",
    "captured_before_vote",
    "retrieved_at",
    "institute",
    "commissioner",
    "mapping_status",
    "historical_version_verified",
    "strict_forecast_ready",
    "availability_status",
    "survey_midpoint_method",
    "survey_midpoint_is_approximate",
    "survey_midpoint_lower",
    "survey_midpoint_upper",
    "source_id",
    "record_id",
    "page_modified_at",
    "published_at_provenance",
    "numeric_extraction_method"
  ],
  "regional": [
    "vote_key",
    "vote_date",
    "wave",
    "survey_midpoint",
    "survey_start",
    "survey_end",
    "published_at",
    "source_url",
    "chart_url",
    "chart_title",
    "region",
    "yes_certain",
    "yes_lean",
    "undecided",
    "no_lean",
    "no_certain",
    "yes_total",
    "no_total",
    "chart_sha256",
    "chart_updated_at",
    "historical_version_verified"
  ]
};
const cutoff="2023-01-01";
function demand(ok,message){if(!ok)throw new Error(message)}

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

function encodeCsv(header,rows){
  const q=x=>'"'+String(x).replaceAll('"','""')+'"';
  return [header.map(q).join(","),...rows.map(row=>header.map(k=>q(row[k])).join(","))].join("\n")+"\n";
}

function validDate(value){
  return /^\d{4}-\d{2}-\d{2}$/.test(value)&&Number.isFinite(Date.parse(value))&&new Date(value).toISOString().slice(0,10)===value;
}

function unique(rows,fields){
  const keys=rows.map(row=>JSON.stringify(fields.map(k=>row[k])));
  demand(new Set(keys).size===keys.length,"Duplicate "+fields.join("/"));
}

function numeric(row,field){
  const v=Number(row[field]);demand(row[field]!==""&&Number.isFinite(v)&&v>=0&&v<=100,"Invalid proportion: "+field);return v;
}

function audit(inputs){
  const data=Object.fromEntries(Object.keys(paths).map(k=>[k,parseCsv(inputs[k])]));
  for(const [k,t] of Object.entries(data)){
    demand(k==="objects"?objectFields.every(c=>t.header.includes(c)):JSON.stringify(t.header)===JSON.stringify(schemas[k]),"Unexpected schema: "+k);
    demand(t.rows.every(row=>validDate(row.vote_date)),"Invalid vote date: "+k);
  }
  const h=Object.fromEntries(Object.entries(data).map(([k,t])=>[k,t.rows.filter(x=>x.vote_date<cutoff)]));
  unique(h.objects,["vote_id"]);unique(h.objects,["vote_key"]);
  demand(h.objects.every(x=>/^\d+$/.test(x.vote_id)&&/^\d+$/.test(x.vote_key)),"Invalid historical object identity");
  const roster=new Map(h.objects.map(x=>[x.vote_key,x.vote_date]));
  const national=[...h.current,...h.historical];
  unique(national,["vote_key","wave"]);unique(h.regional,["vote_key","wave","region"]);
  for(const k of ["current","historical","regional"]){
    for(const row of h[k]){
      demand(roster.get(row.vote_key)===row.vote_date,"Object/date mismatch: "+k);
      demand(/^[1-9]\d*$/.test(row.wave),"Invalid wave");
      demand(["survey_start","survey_midpoint","survey_end"].every(f=>validDate(row[f])),"Invalid fieldwork date");
      const pub=Date.parse(row.published_at);
      demand(/(?:Z|[+-]\d{2}:\d{2})$/.test(row.published_at)&&Number.isFinite(pub)&&row.survey_start<=row.survey_midpoint&&row.survey_midpoint<=row.survey_end&&Date.parse(row.survey_end)<=pub&&pub<=Date.parse(row.vote_date)-86400000,"Invalid publication/fieldwork chronology: "+k);
      const y=numeric(row,"yes_total"),n=numeric(row,"no_total"),u=numeric(row,"undecided");
      demand(Math.abs(y+n+u-100)<=2.01,"Invalid rounded total: "+k);
      if(k!=="historical"){
        demand(Math.abs(numeric(row,"yes_certain")+numeric(row,"yes_lean")-y)<1e-8&&Math.abs(numeric(row,"no_certain")+numeric(row,"no_lean")-n)<1e-8,"Inconsistent detailed responses: "+k);
      }
    }
  }
  const key=x=>JSON.stringify([x.vote_key,x.wave]);
  const lookup=new Map(h.current.map(x=>[key(x),x]));
  const groups=new Map();
  for(const row of h.regional){
    const n=lookup.get(key(row));
    demand(n&&["vote_date","survey_midpoint","survey_start","survey_end","published_at","chart_url"].every(f=>row[f]===n[f]),"Regional/national source mismatch");
    demand(["de","fr","it"].includes(row.region),"Unexpected region");
    const g=groups.get(key(row))||new Set();g.add(row.region);groups.set(key(row),g);
  }
  demand([...groups.values()].every(g=>g.size===3),"Incomplete regional wave");
  const projected={},stats={};
  for(const [k,rows] of Object.entries(h)){
    const header=k==="objects"?objectFields:schemas[k];
    const selected=rows.map(row=>Object.fromEntries(header.map(f=>[f,row[f]])));
    const csv=encodeCsv(header,selected);
    demand(JSON.stringify(parseCsv(csv).rows)===JSON.stringify(selected),"Projection readback mismatch");
    projected[k]=csv;
    stats[k]={source_rows:data[k].rows.length,admitted_rows:rows.length,excluded_future_rows:data[k].rows.length-rows.length,objects:new Set(rows.map(x=>x.vote_key)).size,columns:header.length};
  }
  return {projected,report:{status:"complete",cutoff_exclusive:cutoff,stats,national_waves:national.length,national_objects:new Set(national.map(x=>x.vote_key)).size,regional_complete_waves:groups.size,regional_objects:new Set(h.regional.map(x=>x.vote_key)).size,strict_forecast_ready:false,new_fits:0,new_scores:0,settlement_checked:false,full_replay_isolated:false}};
}

function checks(inputs){
  const base=audit(inputs),passed=[];
  function change(source,mutate){const t=parseCsv(inputs[source]);mutate(t);return {...inputs,[source]:encodeCsv(t.header,t.rows)}}
  function rejects(name,changed,expected){let err;try{audit(changed)}catch(e){err=String(e.message)}demand(err&&err.includes(expected),"Test failed: "+name+" ("+err+")");passed.push(name)}
  const poison=change("current",t=>{const future=t.rows.find(r=>r.vote_date>=cutoff);demand(future,"Fixture has no future poll");future.yes_total="99999"});
  demand(JSON.stringify(audit(poison).projected)===JSON.stringify(base.projected),"Future poll poison affected admitted projection");passed.push("future_poll_poison_invariance");
  rejects("duplicate_national_wave",change("current",t=>t.rows.push({...t.rows.find(r=>r.vote_date<cutoff)})),"Duplicate");
  rejects("late_publication",change("current",t=>{const v=t.rows.find(r=>r.vote_date<cutoff);v.published_at=v.vote_date+"T00:00:00Z"}),"chronology");
  rejects("regional_chart_mismatch",change("regional",t=>{t.rows[0].chart_url="https://invalid.example"}),"source mismatch");
  rejects("incomplete_region_wave",change("regional",t=>t.rows.shift()),"Incomplete regional wave");
  rejects("unexpected_poll_column",change("historical",t=>{t.header.push("unknown");t.rows.forEach(x=>x.unknown="")}),"Unexpected schema");
  rejects("object_date_mismatch",change("current",t=>{t.rows.find(r=>r.vote_date<cutoff).vote_key="99999999"}),"Object/date mismatch");
  demand(parseCsv(encodeCsv(["x"],[{x:'a,"b"\nç'}])).rows[0].x==='a,"b"\nç',"CSV quoting");passed.push("csv_quoted_multiline_roundtrip");
  return passed;
}
const [rootArg,outputArg]=process.argv.slice(2);
demand(rootArg&&outputArg,"Usage: node experiments/municipal_v29/auxiliary_poll_boundary_v295a.mjs ROOT NEW_OUTPUT_DIR");
const root=resolve(rootArg),output=resolve(outputArg);
demand(!existsSync(output),"Preserve previous outputs");
const inputs=Object.fromEntries(Object.entries(paths).map(([k,p])=>[k,readFileSync(join(root,p),'utf8')]));
const result=audit(inputs),tests=checks(inputs);
mkdirSync(output,{recursive:true});
const hashes={};
for(const [k,csv] of Object.entries(result.projected)){
  const p=join(output,k+'.csv');writeFileSync(p,csv,{flag:'wx'});
  const readback=readFileSync(p,'utf8');demand(readback===csv,"Disk readback mismatch");
  hashes[k]=createHash('sha256').update(readback,'utf8').digest('hex');
}
const manifest={...result.report,projection_sha256:hashes,tests_passed:tests};
writeFileSync(join(output,'manifest.json'),JSON.stringify(manifest,null,2)+'\n',{flag:'wx'});
console.log(JSON.stringify(manifest));
