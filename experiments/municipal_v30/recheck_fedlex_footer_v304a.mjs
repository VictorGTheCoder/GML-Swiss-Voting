// V30.4a: bounded recheck of pinned historic PDFs; never a model input.
import {readFile,writeFile,mkdir} from "node:fs/promises";
import {createHash} from "node:crypto";
import {execFileSync} from "node:child_process";
function footer(xml,page){
  const p=[...xml.matchAll(/<page\b([^>]*)>([\s\S]*?)<\/page>/g)];
  const attr=(s,n)=>Number(s.match(new RegExp(`\\b${n}="([0-9.]+)"`))?.[1]);
  if(p.length!==1)throw Error("Expected exactly one page");
  const w=attr(p[0][1],"width"),h=attr(p[0][1],"height");
  if(!(w>0&&h>0))throw Error("Invalid geometry");
  const matches=[];
  for(const m of p[0][2].matchAll(/<word\b([^>]*)>([^<]*)<\/word>/g)){
    if(m[2].trim()!==String(page))continue;
    const [x0,x1,y0,y1]=["xMin","xMax","yMin","yMax"].map(n=>attr(m[1],n));
    if(![x0,x1,y0,y1].every(Number.isFinite)||x0<0||y0<0||x1>w||y1>h||x1<=x0||y1<=y0)throw Error("Invalid word geometry");
    if(y0>=.85*h&&(x1<=.25*w||x0>=.75*w))matches.push([x0/w,y0/h,x1/w,y1/h]);
  }
  return {matched:matches.length===1,match_count:matches.length,boxes:matches};
}
function validate(m){
  if(m.revision!=="V18.2b-r1"||m.objects!==12||m.rows.length!==12||m.training_rows_admitted!==0)throw Error("Unexpected pinned manifest");
  const ids=new Set(),rows=[];
  for(const r of m.rows){
    if(!["fga","oc"].includes(r.family)||!Number.isInteger(r.page)||r.page<1||!Number.isInteger(r.year)||r.vote_date<"2016-01-01"||r.vote_date>="2023-01-01")throw Error("Bad row");
    for(const a of r.matches){
      const path=a.act.match(new RegExp(`^https://fedlex\\.data\\.admin\\.ch(/eli/${r.family}/${r.year}/[0-9]+)$`))?.[1];
      const url=a.pdf_candidates[0];
      if(!path||a.pdf_candidates.length!==1||!new RegExp(`^https://(?:fedlex\\.data\\.admin\\.ch|www\\.fedlex\\.admin\\.ch)/filestore/fedlex\\.data\\.admin\\.ch${path}/fr/(?:pdf-a|pdf|pdf-x)/[A-Za-z0-9._-]+\\.pdf$`).test(url)||!a.date.startsWith(String(r.year)+"-")||a.date>=r.vote_date||a.docDate>a.date||!(/^[a-f0-9]{64}$/).test(a.pdf_sha256)||a.status!=="page_unverified"||ids.has(a.act))throw Error("Unsafe or duplicate act");
      ids.add(a.act);rows.push({act:a.act,url,sha256:a.pdf_sha256,bytes:a.bytes,doc_date:a.docDate,publication_date:a.date,vote_date:r.vote_date,page:r.page});
    }
  }
  if(rows.length!==14)throw Error("Unexpected act count");
  return rows;
}
function selfTest(m){
  const wrap=s=>`<page width="840" height="1191">${s}</page>`;
  const word=(t,x,y)=>`<word xMin="${x}" yMin="${y}" xMax="${x+40}" yMax="${y+15}">${t}</word>`;
  const good=wrap(word("2013-1808",158,1115)+word("2487",732,1115));
  let tests=0;
  const check=b=>{if(!b)throw Error("Test "+(tests+1)+" failed");tests++};
  check(!"2013-1808                                             2487".trim().split(/\r?\n/).some(x=>x==="2487"));
  check(footer(good,2487).matched);
  check(footer(wrap(word("2487",50,1115)),2487).matched);
  check(!footer(wrap(word("2487",400,1115)),2487).matched);
  check(!footer(wrap(word("2487",732,450)),2487).matched);
  check(!footer(good,2488).matched);
  check(!footer(wrap(word("2487",50,1115)+word("2487",732,1115)),2487).matched);
  check(validate(m).length===14);
  const bad=JSON.parse(JSON.stringify(m));bad.rows[0].matches[0].pdf_candidates[0]="https://example.org/x.pdf";
  let rejected=false;try{validate(bad)}catch{rejected=true}check(rejected);
  const future=JSON.parse(JSON.stringify(m));future.rows[0].vote_date="2023-01-01";
  rejected=false;try{validate(future)}catch{rejected=true}check(rejected);
  return tests;
}
const sha=b=>createHash("sha256").update(b).digest("hex");
const raw=await readFile("data/external/fedlex_v182/pdf_r1_results.json");
const gitBlob=b=>createHash("sha1").update("blob "+b.length+"\0").update(b).digest("hex");
if(gitBlob(raw)!=="4586a1e3d2891ee3914b19ddfa6d81d8ace21f14")throw Error("Historical manifest changed");
const input=JSON.parse(raw), tests=selfTest(input), rows=validate(input);
console.log("SELF_TESTS",tests);
async function fetchPdf(url){
  const r=await fetch(url,{headers:{Accept:"application/pdf"},redirect:"error",signal:AbortSignal.timeout(20000)});
  if(!r.ok)throw Error("HTTP "+r.status);
  const chunks=[];let size=0;
  for await(const chunk of r.body){size+=chunk.length;if(size>10*1024*1024)throw Error("size limit");chunks.push(Buffer.from(chunk));}
  const b=Buffer.concat(chunks);if(b.subarray(0,5).toString()!=="%PDF-")throw Error("not a PDF");
  return b;
}
function checkPdf(b,page){
  const xml=execFileSync("pdftotext",["-f","1","-l","1","-bbox","-","-"],{input:b,encoding:"utf8",timeout:15000,maxBuffer:1024*1024});
  return footer(xml,page);
}
if(!process.argv.includes("--self-test")){
  const out=[];
  for(const r of rows){
    const rec={...r,status:"unverified",admitted:false};
    try{
      const b=await fetchPdf(r.url);rec.observed_sha256=sha(b);rec.observed_bytes=b.length;
      if(rec.observed_sha256!==r.sha256||b.length!==r.bytes)throw Error("Pinned bytes changed");
      rec.footer=checkPdf(b,r.page);rec.status=rec.footer.matched?"footer_corroborated_not_admitted":"footer_unverified";
    }catch(e){rec.error=String(e.message??e);}
    out.push(rec);
  }
  const mirror={url:"https://politchronik.swiss/references/827934/download?filename=FF%2C+2015%2C+p.+2487+ss._1051_20150320.pdf&inline=true&locale=fr",page:2487,admitted:false};
  try{const b=await fetchPdf(mirror.url);mirror.sha256=sha(b);mirror.bytes=b.length;mirror.footer=checkPdf(b,2487);mirror.identical_to_pinned=mirror.sha256===rows.find(r=>r.page===2487).sha256;}catch(e){mirror.error=String(e.message??e);}
  const result={revision:"V30.4a",tests,rows:out,mirror,pinned_matches:out.filter(x=>x.observed_sha256===x.sha256&&x.observed_bytes===x.bytes).length,footer_matches:out.filter(x=>x.footer?.matched).length,objects_with_unique_footer:input.rows.filter(x=>out.filter(r=>r.vote_date===x.vote_date&&r.page===x.page&&r.footer?.matched).length===1).length,training_rows_admitted:0,new_scores:0};
  await mkdir("artifacts/v304a",{recursive:true});
  await writeFile("artifacts/v304a/manifest.json",JSON.stringify(result,null,2)+"\n",{flag:"wx"});
  console.log("SUMMARY",JSON.stringify(result));
}
