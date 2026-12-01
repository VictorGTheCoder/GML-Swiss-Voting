"""V30.5k: only seven historical validation gaps; no outcomes, no admission."""
import argparse, json, pathlib, re, tempfile
from datetime import date
from extract_legal_text_v305e import sha, require, cmd, words, footer, download
from acquire_legal_batch_v305i import blob

ROOT=pathlib.Path("reports/experiments/v30_campaign")
MONTHS="Januar Februar März April Mai Juni Juli August September Oktober November Dezember".split()

def german_date(s):
    d=date.fromisoformat(s)
    return f"{d.day}. {MONTHS[d.month-1]} {d.year}"

def normalize(s):
    return " ".join(s.split())

def validate(p, roster, prior):
    rows=p["rows"]
    expected={(x["vote_id"],x["vote_date"]) for x in roster["remaining_roster"]
              if "2016-01-01"<=x["vote_date"]<"2023-01-01" and x["usable_summary"]=="False"}
    require(len(rows)==len(expected)==7 and {(x["vote_id"],x["vote_date"]) for x in rows}==expected,"scope mismatch")
    require(len({x["vote_date"] for x in rows})==5,"date count")
    require(sum(x["physical_pages"] for x in rows)==62,"page budget")
    for x in rows:
        n=int(x["vote_id"])
        require(n%10==0 and x["url"]==f"https://swissvotes.ch/vote/{n//10}.00/abstimmungstext-de.pdf","unsafe URL")
        require(re.fullmatch(r"https://swissvotes\.ch/attachments/[a-f0-9]{64}",x["observed_attachment_url"]),"attachment")
        require(not x["admitted"],"unexpected admission")
        require(x["blank_terminal"] in (None,x["physical_pages"]),"blank position")
        require(x["act_date"]<x["vote_date"],"act chronology")
        if x["publication_date"]:
            require(x["act_date"]<=x["publication_date"]<x["vote_date"],"publication chronology")
            if x["prior_act"]:
                require(any(y["page"]==x["prior_fr_page"] and y["vote_date"]==x["vote_date"] and any(a["act"]==x["prior_act"] and a["date"]==x["publication_date"] and a["docDate"]==x["act_date"] for a in y["matches"]) for y in prior["rows"]),"prior mismatch")
            else:
                require(x["publication_physical_page"] is not None,"no publication proof")
        else:
            require(x["vote_id"]=="6170" and not x["prior_act"],"unexpected missing publication")
    return rows

def load():
    p=json.loads((ROOT/"V30.5k-validation-candidates.json").read_text())
    a=(ROOT/"V30.5f-readback-results.json").read_bytes()
    b=pathlib.Path("data/external/fedlex_v182/pdf_r1_results.json").read_bytes()
    require(blob(a)==p["roster_blob"]=="b90bf0de2543140ae749016823b9f233faa5f3df","roster pin")
    require(blob(b)==p["prior_fedlex_blob"]=="4586a1e3d2891ee3914b19ddfa6d81d8ace21f14","prior pin")
    return p,json.loads(a),json.loads(b)

def self_test(p,a,b):
    rows=validate(p,a,b)
    assert len(rows)==7
    assert german_date("2017-03-28")=="28. März 2017"
    assert normalize("a \n b")=="a b"
    for field,value in [("vote_date","2023-01-01"),("url","https://example.org/a.pdf"),("publication_date","2020-01-01"),("admitted",True),("blank_terminal",1)]:
        bad=json.loads(json.dumps(p));bad["rows"][0][field]=value
        try: validate(bad,a,b)
        except ValueError: pass
        else: raise AssertionError(field)
    return 8

def inspect(x,out):
    b,final=download(x["url"])
    require(final in (x["url"],x["observed_attachment_url"]),"attachment route changed")
    out.update(pdf_sha256=sha(b),pdf_bytes=len(b),final_url=final)
    with tempfile.TemporaryDirectory() as d:
        pdf=pathlib.Path(d)/"act.pdf";pdf.write_bytes(b)
        info=cmd("pdfinfo",str(pdf)).decode(errors="replace")
        m=re.search(r"^Pages:\s+(\d+)\s*$",info,re.M)
        require(m and int(m.group(1))==x["physical_pages"],"page count mismatch")
        pages=[]; texts=[]
        for i in range(1,x["physical_pages"]+1):
            t=cmd("pdftotext","-f",str(i),"-l",str(i),"-layout",str(pdf),"-").decode("utf-8",errors="replace")
            n=x["bbl_ref"]+i-1
            numbered=(footer(t,n) if x["vote_id"]!="6530" else
                      (footer(t,1494) if i==1 else re.search(rf"\b{i}\s*/\s*4\b",t) is not None))
            blank_expected=i==x["blank_terminal"]
            pages.append(dict(page=i,words=words(t),text_sha256=sha(t.encode()),numbered=numbered,
                              expected_blank_terminal=blank_expected,density_ok=words(t)>=30,
                              blank_density_corroborated=blank_expected and words(t)<30))
            texts.append(t)
        first=normalize(texts[0])
        require(x["title_anchor"] in first and german_date(x["act_date"]) in first,"first-page identity mismatch")
        if x["publication_physical_page"]:
            k=x["publication_physical_page"]-1
            require("Datum der Veröffentlichung: "+german_date(x["publication_date"]) in normalize(texts[k]),"publication date mismatch")
        # Keep every page including the three header-only pages. No automatic omission or admission.
        text="\n".join(texts)
        mechanical=all(p["numbered"] and (p["density_ok"] or p["blank_density_corroborated"]) for p in pages)
        out.update(pages=pages,mechanical_checks_pass=mechanical,text_sha256=sha(text.encode()),candidate_words=words(text),
                   status="candidate_review_required" if x["publication_date"] else "quarantine_missing_publication")
        return dict(vote_id=x["vote_id"],vote_date=x["vote_date"],publication_date=x["publication_date"],
                    language="de",pdf_sha256=sha(b),text_sha256=sha(text.encode()),legal_text=text,
                    mechanical_checks_pass=mechanical,admitted=False,status=out["status"])

def main():
    parser=argparse.ArgumentParser();parser.add_argument("--self-test",action="store_true");args=parser.parse_args()
    p,a,b=load();tests=self_test(p,a,b)
    print("self-tests",tests,flush=True)
    if args.self_test:return
    results=[];corpus=[]
    dest=pathlib.Path("artifacts/v305k");dest.mkdir(parents=True,exist_ok=True)
    for x in validate(p,a,b):
        out=dict(x)
        try: corpus.append(inspect(x,out))
        except Exception as e: out.update(status="blocked",error_type=type(e).__name__,error=str(e)[:300])
        results.append(out)
        raw="".join(json.dumps(z,ensure_ascii=False,sort_keys=True)+"\n" for z in corpus).encode()
        (dest/"candidate_legal_text.jsonl").write_bytes(raw)
        (dest/"manifest.json").write_text(json.dumps(dict(version="V30.5k",rows=results,candidate_count=len(corpus),
               candidate_corpus_sha256=sha(raw),tests=tests,new_admissions=0,new_fits=0,new_scores=0,reserved_targets_opened=False),indent=2)+"\n")
        print(x["vote_id"],out["status"],flush=True)
if __name__=="__main__":main()
