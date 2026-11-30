"""V30.5i: bounded historical acquisition; no outcomes or automatic admission."""
import argparse, json, pathlib, re, tempfile, hashlib
from datetime import date
from extract_legal_text_v305e import sha, require, cmd, words, footer, download, page_text

ROOT = pathlib.Path("reports/experiments/v30_campaign")
def blob(raw):
    return hashlib.sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest()

def sid(v):
    require(re.fullmatch(r"[0-9]{4}",v), "invalid ID")
    n=int(v)
    return f"{n//10}.{n%10}0"

def afs_metadata(t):
    if not ("Bundesarchiv" in t and "Bundesblatt" in t and "Ref." in t):
        return None
    def match(pattern):
        m=re.search(pattern,t,re.M)
        require(m is not None,"unparsed AFS metadata")
        return m
    dt=match(r"^\s*Datum[ \t]+(\d{2}\.\d{2}\.\d{4})").group(1)
    day,month,year=map(int,dt.split("."))
    pub=date(year,month,day).isoformat()
    p=match(r"^\s*Seite[ \t]+(\d+)(?:\s*[-–]\s*(\d+))?")
    first,last=int(p.group(1)),int(p.group(2) or p.group(1))
    ref=match(r"^\s*Ref\.\s*No[ \t]+([0-9 \t]+)").group(1)
    ref=re.sub(r"\s","",ref)
    require(len(ref)==8 and 1<=first<=last,"invalid AFS reference/range")
    return dict(publication_date=pub,archive_id=ref,first_page=first,last_page=last)

def load_plan():
    p=json.loads((ROOT/"V30.5i-batch-plan.json").read_text())
    raw=(ROOT/"V30.5f-readback-results.json").read_bytes()
    prev=(ROOT/"V30.5h-readback-results.json").read_bytes()
    require(blob(raw)==p["roster_blob"] and blob(prev)==p["readback_blob"],"roster evidence changed")
    done={x["vote_id"] for x in json.loads(prev)["rows"]}
    expected={(x["vote_id"],x["vote_date"]) for x in json.loads(raw)["remaining_roster"]
              if x["vote_date"]<"2016-01-01" and x["vote_id"] not in done and x["usable_summary"]=="False"}
    rows=p["rows"]
    require(len(rows)==len(expected)==67 and len({x["vote_date"] for x in rows})==28,"wrong historical scope")
    require({(x["vote_id"],x["vote_date"]) for x in rows}==expected,"roster mismatch")
    for i,x in enumerate(rows):
        require(x["shard"]==i%4 and x["swissvotes_id"]==sid(x["vote_id"]),"shard or ID mismatch")
        require(date(1990,1,1)<=date.fromisoformat(x["vote_date"])<date(2016,1,1),"out of scope")
    return p

def inspect(x,out,pins):
    url=f'https://swissvotes.ch/vote/{sid(x["vote_id"])}/abstimmungstext-de.pdf'
    out["url"]=url
    b,final=download(url)
    out.update(pdf_sha256=sha(b),pdf_bytes=len(b),final_url=final)
    with tempfile.TemporaryDirectory() as d:
        tmp=pathlib.Path(d); pdf=tmp/"act.pdf"; pdf.write_bytes(b)
        m=re.search(r"^Pages:\s+(\d+)\s*$",cmd("pdfinfo",str(pdf)).decode(errors="replace"),re.M)
        require(m is not None,"unknown physical pages")
        count=int(m.group(1))
        require(1<=count<=60,"page budget exceeded")
        last,method=page_text(pdf,count,tmp)
        meta=afs_metadata(last)
        if meta:
            require(meta["publication_date"]<x["vote_date"],"publication not ex ante")
            require(meta["last_page"]-meta["first_page"]+1==count-1,"notice/page range mismatch")
            out.update(meta,metadata_sha256=sha(last.encode()),metadata_method=method)
            if x["vote_id"] in pins:
                require(meta==pins[x["vote_id"]],"independent visual pin mismatch")
            n=count-1
        else:
            # No archive notice: do not infer publication date from act date.
            # Preserve only a metadata/header candidate, not an unverified corpus.
            first,method=page_text(pdf,1,tmp)
            out.update(status="quarantine_no_AFS_notice",physical_pages=count,
                       first_page_sha256=sha(first.encode()),first_page_method=method)
            return None
        texts=[]; pages=[]
        for i in range(1,n+1):
            t,method=page_text(pdf,i,tmp)
            printed=meta["first_page"]+i-1
            pages.append(dict(page=i,expected_printed_page=printed,method=method,
                              words=words(t),text_sha256=sha(t.encode()),
                              footer_ok=footer(t,printed),density_ok=words(t)>=30))
            texts.append(t)
        text="\n".join(texts)
        ok=all(a["footer_ok"] and a["density_ok"] for a in pages)
        out.update(status="candidate_review_required",physical_pages=count,pages=pages,
                   mechanical_checks_pass=ok,candidate_words=words(text),text_sha256=sha(text.encode()))
        return dict(vote_id=x["vote_id"],vote_date=x["vote_date"],language="de",
                    **meta,pdf_sha256=sha(b),text_sha256=sha(text.encode()),
                    mechanical_checks_pass=ok,legal_text=text,admitted=False)

def self_test():
    t="Schweizerisches Bundesarchiv\nIn Bundesblatt\nDatum 06.07.1993\nSeite 892-893\nRef. No 10 052 666\n"
    assert afs_metadata(t)==dict(publication_date="1993-07-06",archive_id="10052666",first_page=892,last_page=893)
    assert afs_metadata("Bundesbeschluss 22. März 2002") is None
    assert sid("4891")=="489.10" and sid("4892")=="489.20" and sid("4050")=="405.00"
    try:
        afs_metadata(t.replace("892-893","893-892"))
    except ValueError:
        pass
    else:
        raise AssertionError("inverted range")
    p=load_plan()
    assert len({x["vote_id"] for x in p["rows"]})==67
    return p

def main():
    a=argparse.ArgumentParser()
    a.add_argument("--shard",type=int,choices=range(4))
    a.add_argument("--self-test",action="store_true")
    args=a.parse_args()
    p=self_test()
    if args.self_test:
        print("V30.5i self-tests passed")
        return
    require(args.shard is not None,"shard required")
    pins={x["vote_id"]:{k:v for k,v in x.items() if k!="vote_id"} for x in p["visual_pins"]}
    rows=[x for x in p["rows"] if x["shard"]==args.shard]
    results=[]; corpus=[]
    dest=pathlib.Path(f"artifacts/v305i-{args.shard}")
    dest.mkdir(parents=True,exist_ok=True)
    for x in rows:
        out=dict(vote_id=x["vote_id"],vote_date=x["vote_date"],admitted=False)
        try:
            result=inspect(x,out,pins)
            if result is not None:
                corpus.append(result)
        except Exception as e:
            out.update(status="blocked",error_type=type(e).__name__,error=str(e)[:300])
        results.append(out)
        # Persist after every object, including failures.
        raw="".join(json.dumps(y,ensure_ascii=False,sort_keys=True)+"\n" for y in corpus).encode()
        (dest/"candidate_legal_text.jsonl").write_bytes(raw)
        manifest=dict(version="V30.5i",shard=args.shard,requested=len(rows),attempted=len(results),
                      candidate_count=len(corpus),candidate_corpus_sha256=sha(raw),rows=results,
                      new_admissions=0,new_fits=0,new_scores=0,reserved_targets_opened=False)
        (dest/"manifest.json").write_text(json.dumps(manifest,indent=2)+"\n")
        print(x["vote_id"],out["status"],flush=True)

if __name__=="__main__":
    main()
