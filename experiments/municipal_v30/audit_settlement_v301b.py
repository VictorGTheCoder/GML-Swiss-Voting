"""Compare historical settlement margins to publisher PDF; no model fitting."""
import csv
import hashlib
import io
import json
import sys
import zipfile
from pathlib import Path

ZIP_SHA = '957bc315c3c674c2e5d0d70b120b24388538f6e36dd30211e01faf9a15c3eae6'
FIELDS = ['yes_certain', 'yes_lean', 'undecided', 'no_lean', 'no_certain']
ORDER = [('rural', 1), ('rural', 2), ('medium', 1), ('medium', 2), ('large', 1), ('large', 2)]
VALUES = {
    '6380': [[45,16,3,12,24],[41,14,6,9,30],[42,14,4,12,28],[41,10,2,10,37],[37,17,3,11,32],[33,12,2,13,40]],
    '6390': [[27,29,7,17,20],[24,20,5,18,33],[27,24,14,18,17],[22,20,4,20,34],[25,27,10,19,19],[20,20,5,20,35]],
    '6400': [[21,32,11,18,18],[24,24,7,17,28],[25,27,15,17,16],[29,24,7,18,22],[21,27,11,23,18],[26,26,8,17,23]],
}
DAY = '2021-03-07'
EXPECTED_MISSING = {('6390', 2, region) for region in ('rural', 'medium', 'large')}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def audit(rows):
    expected = {(vote, wave, region): v for vote, values in VALUES.items()
                for (region, wave), v in zip(ORDER, values, strict=True)}
    found = {}
    for r in rows:
        if r['vote_date'] != DAY:
            continue
        key = (r['vote_key'], int(r['wave']), r['region'])
        require(key not in found, 'Duplicate key')
        require(r['survey_end'] <= r['published_at'][:10] < DAY, 'Late publication')
        require(r['published_at'][:10] == {1:'2021-01-29',2:'2021-02-24'}[key[1]], 'Publication date mismatch')
        found[key] = r
    require(set(found) == set(expected)-EXPECTED_MISSING, 'Population mismatch')
    mismatches = []
    for key, r in found.items():
        v = expected[key]
        for field, b in zip(FIELDS+['yes_total','no_total'], v+[sum(v[:2]),sum(v[3:])], strict=True):
            a = float(r[field])
            if a != b:
                mismatches.append(dict(key=key, field=field, stored=a, source=b))
    candidates = [dict(vote_key=k[0], wave=k[1], region=k[2], vote_date=DAY,
                       published_at='2021-02-24T06:00:00+01:00',
                       **dict(zip(FIELDS, expected[k], strict=True)),
                       yes_total=sum(expected[k][:2]), no_total=sum(expected[k][3:]),
                       historical_version_verified=False) for k in sorted(EXPECTED_MISSING)]
    return dict(total_rows=len(rows), matched_rows=len(found), numeric_cells=len(found)*5,
                derived_totals=len(found)*2, mismatches=mismatches,
                matched_post_vote_chart_updates=sum(r['chart_updated_at'][:10]>=DAY for r in found.values()),
                all_post_vote_chart_updates=sum(r['chart_updated_at'][:10]>=r['vote_date'] for r in rows if r['chart_updated_at']),
                candidates=candidates, new_model_rows_admitted=0, new_fits=0, new_scores=0)


def main():
    archive = Path(sys.argv[1]).read_bytes()
    require(hashlib.sha256(archive).hexdigest() == ZIP_SHA, 'ZIP hash mismatch')
    with zipfile.ZipFile(io.BytesIO(archive)) as z:
        manifest = json.loads(z.read('manifest.json'))
        raw = z.read('settlement_polls.csv')
    require(hashlib.sha256(raw).hexdigest() == manifest['hashes']['settlement_polls.csv'], 'CSV hash mismatch')
    rows = list(csv.DictReader(io.StringIO(raw.decode('utf-8'))))
    result = audit(rows)
    require(not result['mismatches'], 'Numeric discordance')
    i = next(i for i,r in enumerate(rows) if r['vote_date']==DAY)
    bad = [dict(r) for r in rows]
    bad[i]['yes_certain'] = str(float(bad[i]['yes_certain'])+1)
    require(len(audit(bad)['mismatches'])==1, 'Mutation not detected')
    late = [dict(r) for r in rows]
    late[i]['published_at'] = DAY
    for invalid in (rows[:i]+rows[i+1:], rows+[rows[i]], late):
        try:
            audit(invalid)
        except ValueError:
            pass
        else:
            raise AssertionError('Invalid rows accepted')
    result['tests'] = ['zip_hash','csv_hash','real_comparison','numeric_mutation','missing','duplicate','late_publication']
    print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == '__main__':
    main()
