"""V36.1: collect official act candidates for the pinned historical roster.

Never reads electoral results, or assigns legal/semantic admission automatically.
PDFs are kept only temporarily; text candidates have page-level evidence, hashes,
and explicit missing publication, scope and OCR flags. No raw scan redistribution.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import re
import tempfile
from datetime import date
from pathlib import Path
from extract_legal_text_v305e import sha, require, cmd, words, footer, download
from acquire_legal_batch_v305i import afs_metadata, sid

PLAN = Path("reports/experiments/v36_campaign/V36.1-plan.json")
OUT = Path("artifacts/v36")
SHARDS = 10

def validate(p):
    reuse, pending = p["reuse_existing_legal"], p["download"]
    rows = reuse + pending
    require(len(rows) == 257 and len(reuse) == 57 and len(pending) == 200, "roster size")
    require(len({r["vote_id"] for r in rows}) == len(rows), "duplicate ID")
    for r in rows:
        require(re.fullmatch(r"[0-9]{4}", r["vote_id"]) is not None, "invalid ID")
        require(date(1981,1,1) <= date.fromisoformat(r["vote_date"]) < date(2023,1,1), "outside historical scope")
        require(r["vote_id"] != "3050", "ineligible old object")
    for i, r in enumerate(pending):
        require(r["shard"] == i % SHARDS, "shard mismatch")
    for s in range(SHARDS):
        require(sum(r["shard"] == s for r in pending) == 20, "shard size")
    require(not p["reserved_targets_opened"] and not p["admission"], "admission/target gate")
    return rows

def read_plan():
    p = json.loads(PLAN.read_text())
    validate(p)
    # Check exact immutable sources, including the old annotation sets.
    for name, expected in p["source_blobs"].items():
        b = Path(name).read_bytes()
        require(hashlib.sha1(f"blob {len(b)}\0".encode()+b).hexdigest() == expected, "source changed: " + name)
    return p

def source_url(v, language):
    require(language in {"de", "fr"}, "invalid language")
    return f"https://swissvotes.ch/vote/{sid(v)}/abstimmungstext-{language}.pdf"

def parse_early_publication(text):
    # Modern official BBl text carries an explicit publication date, not merely act date.
    months = "Januar Februar März April Mai Juni Juli August September Oktober November Dezember".split()
    matches = re.findall(r"Datum der Veröffentlichung:\s*(\d{1,2})\.\s+("+"|".join(months)+r")\s+(\d{4})", text)
    if not matches:
        return None
    dates = {date(int(y),months.index(m)+1,int(d)).isoformat() for d,m,y in matches}
    require(len(dates)==1,"ambiguous publication date")
    return dates.pop()

def inspect(row, out):
    attempts = []
    for language in ("de","fr"):
        url = source_url(row["vote_id"],language)
        try:
            b, final = download(url)
            attempts.append({"language":language,"url":url,"status":"downloaded"})
            break
        except Exception as e:
            attempts.append({"language":language,"url":url,"status":"blocked","error":str(e)[:180]})
    else:
        out.update(attempts=attempts,status="blocked_download")
        return None
    out.update(attempts=attempts,language=language,url=url,final_url=final,pdf_sha256=sha(b),pdf_bytes=len(b))
    with tempfile.TemporaryDirectory() as d:
        tmp=Path(d); pdf=tmp/"act.pdf"; pdf.write_bytes(b)
        info=cmd("pdfinfo",str(pdf)).decode(errors="replace")
        m=re.search(r"^Pages:\s+(\d+)\s*$",info,re.M)
        require(m is not None,"missing page count")
        count=int(m.group(1))
        require(1<=count<=100,"page budget exceeded")
        raw=cmd("pdftotext","-layout",str(pdf),"-").decode("utf-8",errors="replace")
        pages=raw.split("\f")
        if pages and not pages[-1].strip(): pages.pop()
        require(len(pages)==count,"extraction/page count mismatch")
        meta=None
        try:
            meta=afs_metadata(pages[-1])
        except Exception as e:
            out["archive_notice_parse_error"]=str(e)[:180]
        if meta:
            n=count-1
            out.update(meta)
            out["archive_range_ok"] = meta["last_page"]-meta["first_page"]+1==n
            publication=meta["publication_date"]
            chronology=publication < row["vote_date"]
            out["publication_evidence"]="AFS notice"
        else:
            n=count
            publication=parse_early_publication("\n".join(pages))
            chronology=bool(publication and publication<row["vote_date"])
            out["publication_evidence"]="explicit BBl date" if publication else "not established"
            out["archive_range_ok"]=None
        out["publication_date"]=publication
        out["publication_before_vote"]=chronology
        out["physical_pages"]=count
        out["legal_page_count"]=n
        texts=pages[:n]
        # Keep every legal page, including low-density and empty terminal pages.
        evidence=[]
        for i,t in enumerate(texts,1):
            evidence.append({"physical_page":i,"words":words(t),"text_sha256":sha(t.encode()),
                "footer_ok":footer(t,meta["first_page"]+i-1) if meta else None,
                "density_ok":words(t)>=30})
        text="\n".join(texts)
        ok=bool(meta and out["archive_range_ok"] and chronology and all(x["footer_ok"] and x["density_ok"] for x in evidence))
        out.update(pages=evidence,words=words(text),text_sha256=sha(text.encode()),
            mechanical_checks_pass=ok, status="candidate_text_needs_review" if words(text)>=30 else "blocked_no_embedded_text",
            needs_scope_review=True, needs_semantic_review=True, admitted=False)
        if words(text)<30:
            return None
        return {**row,"language":language,"url":url,"final_url":final,"pdf_sha256":sha(b),
            "publication_date":publication,"publication_before_vote":chronology,"text_sha256":sha(text.encode()),
            "mechanical_checks_pass":ok,"legal_text":text,"admitted":False}

def selftest(p):
    import copy
    assert sid("3112")=="311.20"
    assert source_url("3060","de").endswith("/306.00/abstimmungstext-de.pdf")
    assert parse_early_publication("Datum der Veröffentlichung: 29. Juni 2021")=="2021-06-29"
    assert parse_early_publication("vom 18. Juni 2021") is None
    for field,value in (("vote_id","9999"),("vote_date","2023-01-01"),("shard",99)):
        bad=copy.deepcopy(p)
        bad["download"][0][field]=value
        if field=="vote_id": bad["download"][0][field]=bad["reuse_existing_legal"][0]["vote_id"]
        try: validate(bad)
        except ValueError: pass
        else: raise AssertionError(field)
    print("V36.1: 7 synthetic assertions and exact source pins passed",flush=True)

def main():
    a=argparse.ArgumentParser()
    a.add_argument("--shard",type=int,choices=range(SHARDS))
    a.add_argument("--self-test",action="store_true")
    args=a.parse_args()
    p=read_plan();selftest(p)
    if args.self_test:return
    require(args.shard is not None,"shard required")
    rows=[r for r in p["download"] if r["shard"]==args.shard]
    dest=OUT/str(args.shard);dest.mkdir(parents=True,exist_ok=True)
    results=[];corpus=[]
    for r in rows:
        out={**r,"admitted":False}
        try:
            entry=inspect(r,out)
            if entry:corpus.append(entry)
        except Exception as e:
            out.update(status="blocked_extraction",error_type=type(e).__name__,error=str(e)[:250])
        results.append(out)
        data="".join(json.dumps(x,ensure_ascii=False,sort_keys=True)+"\n" for x in corpus).encode()
        (dest/"candidate_legal_text.jsonl").write_bytes(data)
        (dest/"manifest.json").write_text(json.dumps(dict(version="V36.1",shard=args.shard,requested=len(rows),
            attempted=len(results),candidates=len(corpus),corpus_sha256=sha(data),rows=results,
            reserved_targets_opened=False,new_admissions=0,new_fits=0),indent=2)+"\n")
        print(r["vote_id"],out["status"],flush=True)

if __name__=="__main__":
    main()
