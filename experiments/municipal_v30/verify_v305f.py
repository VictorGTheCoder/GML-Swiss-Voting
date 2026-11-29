"""Read back the historical candidate corpus; never open prediction or target files."""
import csv
import hashlib
import io
import json
import re
import sys
import zipfile
from datetime import date
from pathlib import Path

PINS = (
    '7c61d7c0842169a1fc2672187c2cffa60659caad6a98eda06b015b4f52d10952',
    '92af3a8fa72aacd6458917e1d7c2378fbc795b835dec033d1e73239b8f2aed69',
)
ROSTER_PIN = 'bca1429bc69cedf3fc4d759ce33d8a97be200bf26745e2c0df3a8c5f2fb93cb4'


def sha(b):
    return hashlib.sha256(b).hexdigest()


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def verify(candidate, replay):
    for path, pin in zip((candidate, replay), PINS, strict=True):
        require(sha(Path(path).read_bytes()) == pin, 'ZIP digest mismatch')
    with zipfile.ZipFile(candidate) as z:
        require(set(z.namelist()) == {'manifest.json', 'candidate_legal_text.jsonl'}, 'unexpected candidate members')
        mb, cb = z.read('manifest.json'), z.read('candidate_legal_text.jsonl')
    with zipfile.ZipFile(replay) as z:
        rb = z.read('v296_replay/audit_roster.csv')
    require(sha(rb) == ROSTER_PIN, 'roster digest mismatch')
    roster = list(csv.DictReader(io.StringIO(rb.decode())))
    require(len(roster) == len({r['vote_id'] for r in roster}) == 306, 'roster identity')
    require(all(set(r) == {'vote_id', 'vote_date', 'usable_summary'} and '1990-01-01' <= r['vote_date'] <= '2022-12-31' and r['usable_summary'] in {'True', 'False'} for r in roster), 'roster boundary')
    m = json.loads(mb)
    require(m['version'] == 'V30.5e' and sha(cb) == m['candidate_corpus_sha256'], 'manifest/corpus mismatch')
    require(not m['reserved_targets_opened'] and all(m[k] == 0 for k in ('new_admissions', 'new_fits', 'new_scores')), 'unexpected campaign state')
    rows = [json.loads(line) for line in cb.splitlines()]
    mm = {str(int(r['swissvotes_id'].split('.')[0])*10): r for r in m['rows']}
    require(len(rows) == len(mm) == m['candidate_count'] == 8 and len({r['vote_id'] for r in rows}) == 8, 'candidate identity')
    require(set(mm) == {r['vote_id'] for r in rows} == {str(i*10) for i in range(365, 373)}, 'candidate keys')
    missing = {r['vote_id']: r for r in roster if r['usable_summary'] == 'False'}
    details = []
    for r in rows:
        k = r['vote_id']; x = mm[k]
        require(k in missing and r['vote_date'] == x['vote_date'] == missing[k]['vote_date'], 'candidate not in historical gap')
        require(date.fromisoformat(r['publication_date']) < date.fromisoformat(r['vote_date']) < date(2016, 1, 1), 'publication chronology')
        require(r['admitted'] is False and x['admitted'] is False and r['language'] == 'de' and x['archive_id_corroborated'], 'candidate status')
        require(sha(r['legal_text'].encode()) == r['text_sha256'] == x['candidate_text_sha256'] and r['pdf_sha256'] == x['pdf_sha256'], 'text/pdf digest disagreement')
        n = len(re.findall(r'[^\W\d_]{2,}', r['legal_text'], flags=re.UNICODE))
        kept = [p for p in x['legal_pages'] if p['role'] == 'candidate_legal_text']
        removed = [p for p in x['legal_pages'] if p['role'] == 'excluded_verified_closure']
        require(n == x['candidate_words'] == sum(p['words'] for p in kept), 'word count mismatch')
        require(len(kept) + len(removed) == len(x['legal_pages']) and all(p['words'] >= 30 for p in kept), 'page role mismatch')
        details.append({'vote_id': k, 'vote_date': r['vote_date'], 'publication_date': r['publication_date'], 'words': n, 'kept_pages': len(kept), 'excluded_pages': len(removed), 'text_sha256': r['text_sha256']})
    require(sum(d['excluded_pages'] for d in details) == m['excluded_closure_pages'] == 2, 'closure count')
    remaining = sorted((r for k, r in missing.items() if k not in mm), key=lambda r: (r['vote_date'], int(r['vote_id'])))
    train = [r for r in remaining if r['vote_date'] < '2016-01-01']
    validation = [r for r in remaining if r['vote_date'] >= '2016-01-01']
    require(len(train) == 74 and len(validation) == 7 and len(missing) == 89, 'remaining population')
    return {'version': 'V30.5f', 'candidate_zip_sha256': PINS[0], 'replay_zip_sha256': PINS[1], 'manifest_sha256': sha(mb), 'corpus_sha256': sha(cb), 'roster_sha256': sha(rb), 'candidate_count': len(details), 'candidate_words': sum(d['words'] for d in details), 'kept_pages': sum(d['kept_pages'] for d in details), 'excluded_pages': 2, 'candidate_details': details, 'remaining_train': len(train), 'remaining_validation': len(validation), 'remaining_train_dates': len({r['vote_date'] for r in train}), 'remaining_validation_dates': len({r['vote_date'] for r in validation}), 'remaining_roster': remaining, 'new_admissions': 0, 'new_scores': 0, 'reserved_targets_opened': False}


if __name__ == '__main__':
    print(json.dumps(verify(*sys.argv[1:]), indent=2))
