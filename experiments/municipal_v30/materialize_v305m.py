"""Materialise only explicitly admitted historical German legal texts from pinned ZIPs.
No network, no target files, no training. Swissvotes (2026), APS, Universität Bern;
official acts only, no scans or archive notices. Historical exploratory use only.
"""
import argparse
import hashlib
import io
import json
from datetime import date
from pathlib import Path
from zipfile import ZipFile

# artifact id: (ZIP SHA256, manifest SHA256, corpus SHA256)
ARTIFACTS = {
    15338522806: ('62f898bc26f76add33cf11d4dec3d74fe39e5a0e3696009d705101c5dc6645e9', 'd1a3be18107210ae1426eadddf7182a7ef2c8a0a27201f40cfbe63e0ddd4be84', 'de6e332394ea15b816835a0690bcdcf7b8067e450a9b90371e5dc39984047517'),
    15343263047: ('e53b37ece6fa9b7971c4c6e0e7fdc814103513a8ee635471c86b37f9229cbf30', '87165e16699bcac690d86033cd1585c1bc762867714a7304266927262d7abba3', '791ab045e5c8249527e0443656dbef63a6108e3dac9cc0fff88df29284a5b6a3'),
}
# id: (artifact id, partition, vote date, publication date, PDF hash, text hash)
ALLOW = {
    '4050': (15338522806, 'initial_train', '1994-02-20', '1993-07-06', 'cda322687be4470084b3484f6e8b487bda6440120a9ef635423054e13be7c78b', '1382cdf23ec95edb236771c96671161f5b0764fe99a21946940e739f12dc0618'),
    '4270': (15338522806, 'initial_train', '1996-03-10', '1995-04-04', 'ce4ac2e23369e2f55562b46bd79e4165088669999558f7a116632b45483255c3', '33a9486741cb306cddd92218b66d7ac55a91460c3f3364ee3f6018201ed2553f'),
    '6130': (15343263047, 'historical_validation', '2017-09-24', '2017-03-28', '0994f2fce6aa40c66b8dae4804906affac5319bacd0aeaae5095aabede8c05a6', 'b8cb82682a5aed8697d53726f59af3fdd3e57feedde285c0ba741d1ff61ea445'),
    '6140': (15343263047, 'historical_validation', '2017-09-24', '2017-03-28', 'a6aded1748e618e19b403a085576abf346a38b95953d182ade612ebd66a36799', '8c63c73b34351bbceba7cf7bf36c1124cb6a086a9d1f01af208acecd123bdace'),
    '6530': (15343263047, 'historical_validation', '2022-02-13', '2021-06-29', '8bd0fc66f1912ee96b79ed7f55e2f84a89567de253f2b97f7ab8d873efb1115d', 'f3b83106a14fe94af94289cd1cad1e04b0c80aa5ca2410ccd763bce513c7c7a8'),
}

def sha(data):
    return hashlib.sha256(data).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def unique(rows):
    result = {r['vote_id']: r for r in rows}
    require(len(result) == len(rows), 'duplicate vote id')
    return result


def materialize(paths):
    output = []
    for aid, (zh, mh, ch) in ARTIFACTS.items():
        raw = Path(paths[aid]).read_bytes()
        require(sha(raw) == zh, f'ZIP hash mismatch {aid}')
        with ZipFile(io.BytesIO(raw)) as z:
            require(sorted(z.namelist()) == ['candidate_legal_text.jsonl', 'manifest.json'], 'unexpected ZIP members')
            manifest, corpus = z.read('manifest.json'), z.read('candidate_legal_text.jsonl')
        require(sha(manifest) == mh and sha(corpus) == ch, 'member hash mismatch')
        m = json.loads(manifest)
        require(m['candidate_corpus_sha256'] == ch and m['reserved_targets_opened'] is False, 'manifest mismatch')
        mr, cr = unique(m['rows']), unique([json.loads(line) for line in corpus.splitlines()])
        for vid, (source, partition, vote, pub, pdf, th) in ALLOW.items():
            if source != aid:
                continue
            require(date.fromisoformat(pub) < date.fromisoformat(vote) < date(2023, 1, 1), 'invalid chronology')
            for row in (mr[vid], cr[vid]):
                require((row['vote_date'], row['publication_date'], row['pdf_sha256'], row['text_sha256']) == (vote, pub, pdf, th), f'identity mismatch {vid}')
                require(row['mechanical_checks_pass'] is True and row['admitted'] is False, f'candidate status mismatch {vid}')
            row = cr[vid]
            require(row['language'] == 'de' and sha(row['legal_text'].encode()) == th, f'text mismatch {vid}')
            output.append(dict(vote_id=vid, vote_date=vote, publication_date=pub, language='de', legal_text=row['legal_text'], text_sha256=th, pdf_sha256=pdf, artifact_id=aid, partition=partition))
    require(set(unique(output)) == set(ALLOW), 'incomplete allowlist')
    return ''.join(json.dumps(r, ensure_ascii=False, sort_keys=True) + '\n' for r in sorted(output, key=lambda r: r['vote_id'])).encode()


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--train-zip', required=True)
    p.add_argument('--validation-zip', required=True)
    p.add_argument('--output', required=True)
    a = p.parse_args()
    data = materialize({15338522806: a.train_zip, 15343263047: a.validation_zip})
    out = Path(a.output)
    with out.open('xb') as f:
        f.write(data)
    require(out.read_bytes() == data, 'output readback mismatch')
    print(json.dumps({'rows': len(ALLOW), 'sha256': sha(data)}))
