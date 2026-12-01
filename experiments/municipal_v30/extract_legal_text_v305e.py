import hashlib, json, pathlib, re, subprocess, tempfile, urllib.request
from urllib.parse import urlsplit
from datetime import date

def sha(b):
    return hashlib.sha256(b).hexdigest()

def require(ok, message):
    if not ok:
        raise ValueError(message)

def cmd(*args):
    return subprocess.check_output(args, stderr=subprocess.DEVNULL, timeout=90)

def words(text):
    return len(re.findall(r"[^\W\d_]{2,}", text, flags=re.UNICODE))

def footer(text, n):
    lines = [line for line in text.splitlines() if line.strip()]
    return any(re.search(r"(?<!\d)" + str(n) + r"(?!\d)", line)
               for line in lines[:3] + lines[-4:])

def validate(rows):
    require(len(rows) == 8, "wrong candidate count")
    require([x["swissvotes_id"] for x in rows] ==
            [f"{i}.00" for i in range(365, 373)], "wrong candidate identity")
    require(len({x["archive_id"] for x in rows}) == 8, "duplicate archive")
    require(len({x["vote_date"] for x in rows}) == 3, "wrong date count")
    for x in rows:
        require(date.fromisoformat(x["publication_date"]) <
                date.fromisoformat(x["vote_date"]) < date(2016, 1, 1),
                "invalid chronology")
        require(x["url"] == "https://swissvotes.ch/vote/" +
                x["swissvotes_id"] + "/abstimmungstext-de.pdf", "non-pinned URL")
        require(x["last_page"] - x["first_page"] + 1 ==
                x["physical_legal_pages"] == x["archive_metadata_page"] - 1,
                "invalid page range")
        require(not x["admitted"], "unexpected admission")

def attachment(url):
    u = urlsplit(url)
    return (u.scheme == "https" and u.netloc == "swissvotes.ch" and
            not u.query and not u.fragment and
            re.fullmatch(r"/attachments/[0-9a-f]{64}", u.path) is not None)

class AttachmentRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        require(not attachment(req.full_url) and attachment(newurl),
                "redirect outside pinned attachment route")
        return super().redirect_request(req, fp, code, msg, headers, newurl)

def archive_ref(text, n):
    pattern = r"(?<!\d)" + r"[ \t\u00a0]*".join(n) + r"(?!\d)"
    return any(re.search(pattern, line) for line in text.splitlines())

def download(url):
    opener = urllib.request.build_opener(AttachmentRedirect())
    req = urllib.request.Request(url, headers={"User-Agent": "Academic historical document audit"})
    with opener.open(req, timeout=25) as response:
        final = response.geturl()
        require(final == url or attachment(final), "invalid response origin")
        b = response.read(20 * 1024 * 1024 + 1)
    require(len(b) <= 20 * 1024 * 1024 and b.startswith(b"%PDF-"), "not bounded PDF")
    return b, final

def page_text(pdf, page, tmp):
    t = cmd("pdftotext", "-f", str(page), "-l", str(page),
            "-layout", str(pdf), "-").decode("utf-8", errors="replace")
    if words(t) >= 30:
        return t, "embedded"
    stem = tmp / f"page-{page}"
    cmd("pdftoppm", "-f", str(page), "-l", str(page), "-r", "250",
        "-singlefile", "-png", str(pdf), str(stem))
    t = cmd("tesseract", str(stem)+".png", "stdout", "-l", "deu",
            "--psm", "3").decode("utf-8", errors="replace")
    return t, "ocr_deu"


# V30.5d measured immutable PDF hashes (artifact 15323131248).
PINS = {"365.00":"7d5e026108722a4a33b421c5a03b31d4a734004358dc93524d52f6e04018d6c4","366.00":"997104a4e721b365f9826e96d6227b325ea44fcb5a8982aec4370549aa83be2d","367.00":"6e5466c9284da445586851ed02f463a823ae6b98c83e629b48a5f98d6039b9b1","368.00":"5e04eb90d5208489d65afe0b7331e6e1a25c32f2f9016b86a008f0b5b40b868d","369.00":"6ccd1577b7c729bf444e6d899426ccf3ec09cc56d14010bde1bca54221435a08","370.00":"e9b4d02f3d679b1bab7378baaf89e6a7fbd31c6086f7f43c04706eae7e36bd02","371.00":"9f30e3c88324791869c48d6de17f66f0757c873e6de82c53c6abfc0d53d086d6","372.00":"9a147c347549f18d62704b0536d7b2666e096a6e872cf95aebf87aa3eb294062"}
# Only these visually reviewed terminal pages may be omitted, and only
# if the extraction has exactly the previously measured digest.
CLOSURE = {
    ("368.00", 949): "9af91b3b0e7c4d1b6573f4a11542e36bed61b0ba41283b36c68a2603ff0828f8",
    ("372.00", 562): "d864d38a90c2157c54b01e39c05da8c06bfb7eedce41b877cdfcbced0c7e6d6b",
}

def page_role(x, n, text, digest, terminal):
    require(footer(text, n), "printed page not corroborated")
    if (x["swissvotes_id"], n) in CLOSURE:
        require(terminal and digest == CLOSURE[(x["swissvotes_id"], n)],
                "terminal closure evidence mismatch")
        return "excluded_verified_closure"
    require(words(text) >= 30, "insufficient page density")
    return "candidate_legal_text"

def check_pdf(x, b):
    require(sha(b) == PINS[x["swissvotes_id"]], "PDF changed since V30.5d")

def examine(x, out):
    b, final = download(x["url"])
    check_pdf(x, b)
    out.update(pdf_sha256=sha(b), pdf_bytes=len(b), final_url=final)
    with tempfile.TemporaryDirectory() as d:
        tmp = pathlib.Path(d)
        pdf = tmp / "act.pdf"
        pdf.write_bytes(b)
        info = cmd("pdfinfo", str(pdf)).decode("utf-8", errors="replace")
        match = re.search(r"^Pages:\s+(\d+)\s*$", info, re.M)
        require(match is not None, "unknown PDF page count")
        count = int(match.group(1))
        require(count == x["archive_metadata_page"], "unexpected physical pages")
        pages, texts = [], []
        for i in range(1, x["physical_legal_pages"] + 1):
            t, method = page_text(pdf, i, tmp)
            n = x["first_page"] + i - 1
            digest = sha(t.encode())
            role = page_role(x, n, t, digest, i == x["physical_legal_pages"])
            pages.append({"page": i, "printed_page": n, "method": method,
                          "words": words(t), "text_sha256": digest, "role": role})
            if role == "candidate_legal_text":
                texts.append(t)
        meta, _ = page_text(pdf, count, tmp)
        require(archive_ref(meta, x["archive_id"]), "archive reference mismatch")
        require(bool(texts), "no candidate legal text")
        text = "\n".join(texts)
        out.update(legal_pages=pages, archive_id_corroborated=True,
                   candidate_text_sha256=sha(text.encode()),
                   candidate_words=words(text), status="candidate_text_not_admitted")
        return {"vote_id": str(int(x["swissvotes_id"].split(".")[0])*10),
                "vote_date": x["vote_date"], "publication_date": x["publication_date"],
                "archive_id": x["archive_id"], "language": "de",
                "pdf_sha256": sha(b), "text_sha256": sha(text.encode()),
                "admitted": False, "legal_text": text}

def self_test():
    def rejects(f):
        try:
            f()
        except ValueError:
            return
        raise AssertionError("invalid input accepted")
    x = {"swissvotes_id": "365.00"}
    t = "1597\n" + "Bundesbeschluss " * 31
    assert page_role(x, 1597, t, sha(t.encode()), True) == "candidate_legal_text"
    rejects(lambda: page_role(x, 1597, "1597\nkurz", "x", True))
    rejects(lambda: page_role(x, 1598, t, sha(t.encode()), True))
    rejects(lambda: check_pdf(x, b"wrong PDF"))
    y = {"swissvotes_id": "368.00"}
    h = CLOSURE[("368.00", 949)]
    assert page_role(y, 949, "949\nkurz", h, True) == "excluded_verified_closure"
    rejects(lambda: page_role(y, 949, "949\nkurz", h, False))
    rejects(lambda: page_role(y, 949, "949\nkurz", "bad", True))
    assert attachment("https://swissvotes.ch/attachments/" + "a"*64)
    assert not attachment("https://example.org/attachments/" + "a"*64)
    assert archive_ref("Ref. No 10 051 379", "10051379")
    return 10

def main():
    checks = self_test()
    raw = pathlib.Path("reports/experiments/v30_campaign/V30.5a-historical-legal-candidates.json").read_bytes()
    git_blob = hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest()
    require(git_blob == "8eb487de717d7daf90f28cccb1711c7c04c80c68", "candidate manifest changed")
    rows = json.loads(raw)["rows"]
    validate(rows)
    result = {"version": "V30.5e", "source_git_blob": git_blob,
              "prior_artifact": 15323131248, "self_checks": checks,
              "reserved_targets_opened": False, "new_admissions": 0,
              "new_fits": 0, "new_scores": 0, "rows": []}
    corpus = []
    for x in rows:
        out = {"swissvotes_id": x["swissvotes_id"], "vote_date": x["vote_date"],
               "url": x["url"], "admitted": False}
        try:
            corpus.append(examine(x, out))
        except Exception as e:
            out.update(status="blocked", error_type=type(e).__name__, error=str(e)[:300])
        result["rows"].append(out)
    result["candidate_count"] = len(corpus)
    result["excluded_closure_pages"] = sum(
        p["role"] == "excluded_verified_closure" for x in result["rows"]
        for p in x.get("legal_pages", []))
    dest = pathlib.Path("artifacts/v305e")
    dest.mkdir(parents=True, exist_ok=True)
    raw_corpus = "".join(json.dumps(x, ensure_ascii=False, sort_keys=True)+"\n" for x in corpus).encode()
    result["candidate_corpus_sha256"] = sha(raw_corpus)
    (dest / "candidate_legal_text.jsonl").write_bytes(raw_corpus)
    (dest / "manifest.json").write_text(json.dumps(result, indent=2)+"\n")
    print(json.dumps({k:v for k,v in result.items() if k != "rows"}, indent=2))

if __name__ == "__main__":
    main()
