"""Look up each title on arXiv (title search) and Crossref; print best match with authors, year, id."""
import json, sys, time, re, urllib.request, urllib.parse, xml.etree.ElementTree as ET, difflib
A = '{http://www.w3.org/2005/Atom}'
def get(u):
    with urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'survey-kg/0.1'}), timeout=30) as r:
        return r.read()
def norm(s): return re.sub(r'[^a-z0-9 ]', '', s.lower())
out = []
for title in [l.strip() for l in open(sys.argv[1]) if l.strip()]:
    rec = {'query': title}
    try:
        q = urllib.parse.quote('ti:"' + re.sub(r'[:\-—]', ' ', title)[:120] + '"')
        x = ET.fromstring(get(f'https://export.arxiv.org/api/query?search_query={q}&max_results=3'))
        best = None
        for e in x.findall(A + 'entry'):
            t = ' '.join(e.find(A + 'title').text.split())
            sc = difflib.SequenceMatcher(None, norm(t), norm(title)).ratio()
            if not best or sc > best[0]:
                best = (sc, t, e.find(A + 'id').text.split('/abs/')[-1], e.find(A + 'published').text[:10],
                        [a.find(A + 'name').text for a in e.findall(A + 'author')][:3])
        if best: rec['arxiv'] = dict(score=round(best[0], 2), title=best[1], id=best[2], date=best[3], authors=best[4])
    except Exception as ex: rec['arxiv_err'] = str(ex)[:80]
    time.sleep(3.5)
    try:
        j = json.loads(get('https://api.crossref.org/works?rows=2&query.bibliographic=' + urllib.parse.quote(title)))['message']['items']
        best = max(j, key=lambda i: difflib.SequenceMatcher(None, norm((i.get('title') or [''])[0]), norm(title)).ratio()) if j else None
        if best:
            rec['crossref'] = dict(score=round(difflib.SequenceMatcher(None, norm((best.get('title') or [''])[0]), norm(title)).ratio(), 2),
                                   title=(best.get('title') or [''])[0], doi=best.get('DOI'), venue=(best.get('container-title') or [''])[0],
                                   year=(best.get('issued', {}).get('date-parts') or [[None]])[0][0],
                                   authors=[a.get('family') for a in best.get('author', [])][:3])
    except Exception as ex: rec['cr_err'] = str(ex)[:80]
    out.append(rec)
    a, c = rec.get('arxiv', {}), rec.get('crossref', {})
    print(f"{title[:60]}\n   AX {a.get('score')} {a.get('id')} {a.get('date')} {a.get('authors')} | {str(a.get('title'))[:70]}\n   CR {c.get('score')} {c.get('doi')} {c.get('year')} {c.get('venue','')[:40]} {c.get('authors')}", flush=True)
json.dump(out, open(sys.argv[2], 'w'), indent=1)
