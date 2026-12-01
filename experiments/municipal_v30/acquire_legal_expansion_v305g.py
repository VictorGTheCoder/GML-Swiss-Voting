"""Acquire additional AFS legal candidates; never load voting outcomes."""
import json, pathlib, re, tempfile
from datetime import date
from extract_legal_text_v305e import sha, require, cmd, words, footer, archive_ref, download, page_text

ROOT = pathlib.Path("reports/experiments/v30_campaign")
def read_inputs():
    m = json.loads((ROOT / "V30.5g-expansion-candidates.json").read_text())
    r = json.loads((ROOT / "V30.5f-readback-results.json").read_text())
    roster = {(x["vote_id"], x["vote_date"]) for x in r["remaining_roster"] if x["usable_summary"] == "False"}
    rows = m["rows"]
    require(len(rows) == 7 and len({x["vote_id"] for x in rows}) == 7, "unexpected batch")
    require(len({x["archive_id"] for x in rows}) == 7, "duplicate AFS ID")
    require(len({x["vote_date"] for x in rows}) == 6, "unexpected dates")
    require(sum(x["physical_legal_pages"] for x in rows) == 71, "unexpected page budget")
    for x in rows:
        require((x["vote_id"], x["vote_date"]) in roster, "outside gap roster")
        require(x["vote_id"] == str(int(x["swissvotes_id"].split(".")[0])*10) and x["swissvotes_id"].endswith(".00"), "ID mismatch")
        require(date.fromisoformat(x["publication_date"]) < date.fromisoformat(x["vote_date"]) < date(2016,1,1), "chronology")
        require(x["url"] == f'https://swissvotes.ch/vote/{x["swissvotes_id"]}/abstimmungstext-de.pdf', "unapproved URL")
        require(not x["admitted"] and 1 <= x["physical_legal_pages"] <= 49 and x["last_page"]-x["first_page"]+1 == x["physical_legal_pages"] == x["archive_metadata_page"]-1, "page or admission gate")
    return rows

def inspect(x, result):
    b, final = download(x["url"])
    result.update(pdf_sha256=sha(b), pdf_bytes=len(b), final_url=final)
    with tempfile.TemporaryDirectory() as d:
        tmp = pathlib.Path(d)
        pdf = tmp / "act.pdf"
        pdf.write_bytes(b)
        info = cmd("pdfinfo", str(pdf)).decode("utf-8", errors="replace")
        count = re.search(r"^Pages:\s+(\d+)\s*$", info, re.M)
        require(count and int(count.group(1)) == x["archive_metadata_page"], "physical page count mismatch")
        meta, _ = page_text(pdf, x["archive_metadata_page"], tmp)
        require(archive_ref(meta, x["archive_id"]), "AFS reference mismatch")
        date_printed = date.fromisoformat(x["publication_date"]).strftime("%d.%m.%Y")
        require(date_printed in meta, "publication date not corroborated")
        result["archive_metadata_verified"] = True
        pages, texts = [], []
        for i in range(1, x["physical_legal_pages"]+1):
            t, method = page_text(pdf, i, tmp)
            n = x["first_page"] + i - 1
            pages.append({"page":i,"expected_printed_page":n,"method":method,"words":words(t),"text_sha256":sha(t.encode()),"edge_number_corroborated":footer(t,n),"density_ok":words(t)>=30})
            texts.append(t)
        text = "\n".join(texts)
        ok = all(p["edge_number_corroborated"] and p["density_ok"] for p in pages)
        result.update(pages=pages, candidate_words=words(text), text_sha256=sha(text.encode()), mechanical_checks_pass=ok, status="candidate_not_admitted" if ok else "candidate_quarantine_page_review")
        return {"vote_id":x["vote_id"],"vote_date":x["vote_date"],"publication_date":x["publication_date"],"archive_id":x["archive_id"],"language":"de","pdf_sha256":sha(b),"text_sha256":sha(text.encode()),"mechanical_checks_pass":ok,"legal_text":text,"admitted":False}

def main():
    rows = read_inputs()
    results, corpus = [], []
    for x in rows:
        result = {k:x[k] for k in ("vote_id","vote_date","publication_date","archive_id","url","admitted")}
        try:
            corpus.append(inspect(x,result))
        except Exception as e:
            result.update(status="blocked", error_type=type(e).__name__,error=str(e)[:300])
        results.append(result)
    out = pathlib.Path("artifacts/v305g")
    out.mkdir(parents=True,exist_ok=True)
    raw = "".join(json.dumps(x,ensure_ascii=False,sort_keys=True)+"\n" for x in corpus).encode()
    manifest = {"version":"V30.5g","requested":len(rows),"candidate_count":len(corpus),"mechanically_complete":sum(x["mechanical_checks_pass"] for x in corpus),"candidate_corpus_sha256":sha(raw),"rows":results,"new_admissions":0,"new_fits":0,"new_scores":0,"reserved_targets_opened":False}
    (out/"candidate_legal_text.jsonl").write_bytes(raw)
    (out/"manifest.json").write_text(json.dumps(manifest,indent=2)+"\n")
    print(json.dumps({k:v for k,v in manifest.items() if k!="rows"},indent=2))
if __name__ == "__main__":
    main()
