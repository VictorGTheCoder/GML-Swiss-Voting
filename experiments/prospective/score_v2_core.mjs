// Pure scoring kernel; no file access, acquisition, fitting, or actual target execution.
// The production caller must independently verify authorization, source hashes, official status,
// frozen forecasts, geography and historical/weight provenance before loading any target rows.
export const V2_PROTOCOL = Object.freeze({date:"2026-11-29",objects:Object.freeze(["6900","6910","6920","6930"]),panelSize:2105,minCoverage:0.99});
export function scoreProspective({authorized, forecast, official, officialTotals, historicalBaseline=null, exAnteWeights=null}, {date, objects, panelSize, minCoverage=0.99}) {
  const req=(ok,msg)=>{if(!ok)throw Error(msg)};
  req(authorized===true,"Separate authorization required");
  req(Number.isInteger(panelSize)&&panelSize>0&&minCoverage===0.99,"Invalid protocol");
  req(new Set(objects).size===objects.length&&objects.length>0,"Invalid objects");
  const ids=new Set(objects), expected=new Map(), observed=new Map(), totals=new Map();
  const key=r=>JSON.stringify([r.vote_id,r.municipality_id]);
  const validId=v=>typeof v==="string"&&/^[1-9][0-9]*$/.test(v);
  const common=r=>{req(ids.has(r.vote_id)&&r.vote_date===date&&validId(r.municipality_id)&&typeof r.canton==="string"&&/^[A-Z]{2}$/.test(r.canton),"Noncanonical identity/date/canton");};
  const share=v=>typeof v==="number"&&Number.isFinite(v)&&v>=0&&v<=1;
  const ballots=v=>Number.isSafeInteger(v)&&v>=0;
  for(const r of forecast){common(r);req(share(r.prediction_yes_share),"Invalid forecast");req(!expected.has(key(r)),"Duplicate forecast");expected.set(key(r),r);}
  const panels=objects.map(o=>new Set(forecast.filter(r=>r.vote_id===o).map(r=>r.municipality_id)));
  req(panels.every(p=>p.size===panelSize&&[...p].every(m=>panels[0].has(m))),"Forecast panel mismatch");
  for(const t of officialTotals){req(ids.has(t.vote_id)&&t.vote_date===date&&t.status==="final"&&!totals.has(t.vote_id),"Nonfinal or duplicate official total");req(ballots(t.yes)&&ballots(t.no)&&t.yes+t.no>0&&Number.isSafeInteger(t.yes+t.no),"Invalid official total");totals.set(t.vote_id,t);}
  req(totals.size===objects.length,"Missing final official totals");
  for(const r of official){common(r);req(r.status==="final","Nonfinal municipality");req(ballots(r.yes)&&ballots(r.no)&&r.yes+r.no>0&&Number.isSafeInteger(r.yes+r.no),"Invalid ballots");req(!observed.has(key(r)),"Duplicate official key");const p=expected.get(key(r));req(!p||p.canton===r.canton,"Canton mismatch");observed.set(key(r),r);}
  const sum=a=>a.reduce((s,v)=>s+v,0);
  const mean=a=>sum(a)/a.length;
  const auxiliary=(rows,field,validate)=>{if(rows===null)return null;const map=new Map();for(const r of rows){common(r);req(expected.has(key(r))&&expected.get(key(r)).canton===r.canton&&!map.has(key(r))&&validate(r[field]),"Invalid auxiliary key/value");map.set(key(r),r[field]);}req(map.size===expected.size,"Incomplete auxiliary panel");return map;};
  const baseline=auxiliary(historicalBaseline,"prediction_yes_share",share);
  const weights=auxiliary(exAnteWeights,"weight",v=>typeof v==="number"&&Number.isFinite(v)&&v>0);
  const summaries=[];
  const metrics=[];
  for(const o of objects){
    const officialRows=official.filter(r=>r.vote_id===o), t=totals.get(o);
    req(sum(officialRows.map(r=>r.yes))===t.yes&&sum(officialRows.map(r=>r.no))===t.no,"Official totals mismatch");
    const rows=forecast.filter(r=>r.vote_id===o), matched=rows.filter(r=>observed.has(key(r)));
    const missing=rows.filter(r=>!observed.has(key(r))).map(r=>r.municipality_id);
    const outside=officialRows.filter(r=>!expected.has(key(r))).map(r=>r.municipality_id);
    const paired=matched.map(p=>({p:p.prediction_yes_share,y:observed.get(key(p)).yes/(observed.get(key(p)).yes+observed.get(key(p)).no),k:key(p),canton:p.canton,yes:observed.get(key(p)).yes,no:observed.get(key(p)).no}));
    summaries.push({vote_id:o,expected:panelSize,matched:matched.length,coverage:matched.length/panelSize,missing_ids:missing,outside_capture_ids:outside,official_ballot_coverage:sum(paired.map(r=>r.yes+r.no))/(t.yes+t.no)});
    if(matched.length/panelSize<minCoverage)continue;
    const abs=paired.map(r=>Math.abs(r.p-r.y));
    const pm=mean(paired.map(r=>r.p)),ym=mean(paired.map(r=>r.y));
    const agg=rs=>{const denominator=sum(rs.map(r=>weights.get(r.k)));const predicted=sum(rs.map(r=>r.p*weights.get(r.k)))/denominator;const actual=sum(rs.map(r=>r.yes))/sum(rs.map(r=>r.yes+r.no));return 100*Math.abs(predicted-actual);};
    const cantons=[...new Set(paired.map(r=>r.canton))];
    metrics.push({vote_id:o,mae_pp:100*mean(abs),rmse_pp:100*Math.sqrt(mean(abs.map(a=>a*a))),centered_mae_pp:100*mean(paired.map(r=>Math.abs((r.p-pm)-(r.y-ym)))),constant50_mae_pp:100*mean(paired.map(r=>Math.abs(.5-r.y))),historical_mae_pp:baseline?100*mean(paired.map(r=>Math.abs(baseline.get(r.k)-r.y))):null,complete_mae_bounds_pp:[100*sum(abs)/panelSize,100*(sum(abs)+missing.length)/panelSize],national_matched_mae_pp:weights?agg(paired):null,canton_macro_matched_mae_pp:weights?mean(cantons.map(c=>agg(paired.filter(r=>r.canton===c)))):null});
  }
  if(metrics.length!==objects.length)return {status:"coverage_only",coverage:summaries,metrics:null};
  const fields=["mae_pp","rmse_pp","centered_mae_pp","constant50_mae_pp","historical_mae_pp","national_matched_mae_pp","canton_macro_matched_mae_pp"];
  const macro=Object.fromEntries(fields.map(f=>[f,metrics[0][f]===null?null:mean(metrics.map(m=>m[f]))]));
  macro.complete_mae_bounds_pp=[0,1].map(i=>mean(metrics.map(m=>m.complete_mae_bounds_pp[i])));
  return {status:"scored",coverage:summaries,per_object:metrics,macro,uncertainty:"Single date; no independent generalization interval. Aggregates on matched municipalities only."};
}
export function selfTest(){
  const config={date:"2000-01-01",objects:["1","2"],panelSize:100};
  const forecast=config.objects.flatMap(v=>Array.from({length:100},(_,i)=>({vote_id:v,vote_date:config.date,municipality_id:String(i+1),canton:i<50?"VD":"GE",prediction_yes_share:.6})));
  const official=forecast.map(r=>({vote_id:r.vote_id,vote_date:r.vote_date,municipality_id:r.municipality_id,canton:r.canton,status:"final",yes:40,no:60}));
  const officialTotals=config.objects.map(v=>({vote_id:v,vote_date:config.date,status:"final",yes:4000,no:6000}));
  const data={authorized:true,forecast,official,officialTotals};
  const run=d=>scoreProspective(d,config);
  const results=[];
  const test=(name,fn)=>{if(!fn())throw Error("Failed "+name);results.push(name);};
  const rejects=(d)=>{try{run(d);return false}catch{return true}};
  const near=(a,b)=>Math.abs(a-b)<1e-8;
  test("known scores and absent weights",()=>{const r=run(data);return near(r.macro.mae_pp,20)&&near(r.macro.rmse_pp,20)&&near(r.macro.centered_mae_pp,0)&&near(r.macro.constant50_mae_pp,10)&&r.macro.national_matched_mae_pp===null});
  test("authorization gate",()=>rejects({...data,authorized:false}));
  test("duplicate forecast",()=>rejects({...data,forecast:[...forecast,forecast[0]]}));
  test("duplicate official",()=>rejects({...data,official:[...official,official[0]]}));
  test("wrong date",()=>rejects({...data,official:[{...official[0],vote_date:"2000-01-02"},...official.slice(1)]}));
  test("provisional status",()=>rejects({...data,officialTotals:[{...officialTotals[0],status:"provisional"},officialTotals[1]]}));
  test("canton mismatch",()=>rejects({...data,official:[{...official[0],canton:"BE"},...official.slice(1)]}));
  test("negative ballots",()=>rejects({...data,official:[{...official[0],yes:-1},...official.slice(1)]}));
  test("zero denominator",()=>rejects({...data,official:[{...official[0],yes:0,no:0},...official.slice(1)]}));
  test("official total mismatch",()=>rejects({...data,officialTotals:[{...officialTotals[0],yes:3999},officialTotals[1]]}));
  test("noncanonical ID",()=>rejects({...data,official:[{...official[0],municipality_id:"001"},...official.slice(1)]}));
  const omit=n=>({...data,official:official.slice(n),officialTotals:[{...officialTotals[0],yes:4000-40*n,no:6000-60*n},officialTotals[1]]});
  test("99% boundary and missing sensitivity",()=>{const r=run(omit(1));return r.status==="scored"&&near(r.coverage[0].coverage,.99)&&near(r.per_object[0].complete_mae_bounds_pp[0],19.8)&&near(r.per_object[0].complete_mae_bounds_pp[1],20.8)});
  test("98% coverage no score",()=>{const r=run(omit(2));return r.status==="coverage_only"&&r.metrics===null&&!r.macro});
  test("auxiliary incomplete rejected",()=>rejects({...data,exAnteWeights:[]}));
  test("weighted and historical baselines",()=>{const r=run({...data,exAnteWeights:forecast.map(p=>({...p,weight:2})),historicalBaseline:forecast.map(p=>({...p,prediction_yes_share:.45}))});return near(r.macro.national_matched_mae_pp,20)&&near(r.macro.canton_macro_matched_mae_pp,20)&&near(r.macro.historical_mae_pp,5)});
  test("extra official municipalities reported",()=>{const r=run({...data,official:[...official,{...official[0],municipality_id:"101"}],officialTotals:[{...officialTotals[0],yes:4040,no:6060},officialTotals[1]]});return r.coverage[0].outside_capture_ids[0]==="101"&&r.coverage[0].official_ballot_coverage<1});
  return results;
}
