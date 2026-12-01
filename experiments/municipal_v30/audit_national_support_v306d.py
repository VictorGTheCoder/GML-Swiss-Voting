"""V30.6d: coverage and redundancy only; no electoral target or error values used."""
import csv
import hashlib
import io
import json
import sys
from collections import Counter
from datetime import date
from pathlib import Path
from zipfile import ZipFile


def digest(data):
    return hashlib.sha256(data).hexdigest()


def checked(path, expected):
    if digest(Path(path).read_bytes()) != expected:
        raise ValueError('Changed ZIP')
    return ZipFile(path)


def rows(data, fields):
    return [{k: r[k] for k in fields} for r in csv.DictReader(io.StringIO(data.decode()))]


def audit(replay, acquisition, candidates):
    with checked(replay, '92af3a8fa72aacd6458917e1d7c2378fbc795b835dec033d1e73239b8f2aed69') as z:
        raw = z.read('v296_replay/audit_roster.csv')
        assert digest(raw) == 'bca1429bc69cedf3fc4d759ce33d8a97be200bf26745e2c0df3a8c5f2fb93cb4'
        roster = rows(raw, ['vote_id', 'vote_date'])
        flags = [r for r in rows(z.read('v296_replay/object_metrics.csv'),
                 ['variant', 'vote_id', 'vote_date', 'fold', 'national_available']) if r['variant'] == 'replay']
    with checked(acquisition, '957bc315c3c674c2e5d0d70b120b24388538f6e36dd30211e01faf9a15c3eae6') as z:
        m = json.loads(z.read('manifest.json'))
        for name in ('national_latest.csv', 'national_pairs.csv'):
            assert digest(z.read(name)) == m['hashes'][name]
        latest = rows(z.read('national_latest.csv'), ['vote_key', 'vote_date', 'srg_yes'])
        pairs = rows(z.read('national_pairs.csv'), ['vote_key', 'last_yes', 'last_published_date'])
    rmap = {r['vote_id']: r['vote_date'] for r in roster}
    fmap = {r['vote_id']: r for r in flags}
    lmap = {r['vote_key']: r for r in latest}
    pmap = {r['vote_key']: r for r in pairs}
    assert len(roster) == len(rmap) == 306 and max(rmap.values()) < '2023-01-01'
    assert len(flags) == len(fmap) == 66 and len({r['vote_date'] for r in flags}) == 23
    assert all(rmap[k] == r['vote_date'] for k, r in fmap.items())
    assert len(latest) == len(lmap) == 66 and len(pairs) == len(pmap) == 17
    assert all(rmap[k] == r['vote_date'] for k, r in lmap.items())
    assert set(pmap) <= set(lmap)
    seen, explicit_train, explicit_val, duplicates = set(), [], [], []
    for c in candidates:
        k, day = str(c['vote_key']), c['vote_date']
        assert k not in seen and rmap[k] == day
        seen.add(k)
        assert c['admission_status'] == 'quarantine'
        assert (date.fromisoformat(day) - date.fromisoformat(c['published_date'])).days == 11
        if c.get('numeric_status', 'explicit') != 'explicit':
            continue
        y, n, u = (c[f] for f in ('yes_intention_pct', 'no_intention_pct', 'undecided_pct'))
        assert all(0 <= v <= 100 for v in (y, n, u)) and y + n + u == 100
        if k not in fmap:
            explicit_train.append(k)
        else:
            explicit_val.append(k)
            assert fmap[k]['national_available'] == 'False'
            if k in pmap:
                assert float(lmap[k]['srg_yes']) == float(pmap[k]['last_yes']) == y
                assert pmap[k]['last_published_date'] == c['published_date']
                duplicates.append(k)
    return {'candidates': len(seen), 'explicit_train': len(explicit_train),
            'explicit_validation': len(explicit_val), 'duplicate_v8_yes_pairs': duplicates,
            'folds': dict(Counter(r['fold'] for r in flags)),
            'national_covered': dict(Counter(r['fold'] for r in flags if r['national_available'] == 'True')),
            'uncovered_by_date': dict(Counter(r['vote_date'] for r in flags if r['national_available'] == 'False')),
            'candidate_train_support': [sum(rmap[k] < cutoff for k in explicit_train + explicit_val)
                                        for cutoff in ('2016-01-01', '2019-01-01', '2021-01-01')]}


if __name__ == '__main__':
    a, b, *manifests = sys.argv[1:]
    candidates = [r for p in manifests for r in json.loads(Path(p).read_text())['rows']]
    print(json.dumps(audit(a, b, candidates), indent=2))
