"""Fetch title, abstract, venue and citation count for every \\bibitem in refs.tex.
Sources: arXiv API for arXiv items, Crossref for DOIs, Crossref bibliographic search otherwise."""
import re, json, sys, time, urllib.request, urllib.parse, xml.etree.ElementTree as ET

A = '{http://www.w3.org/2005/Atom}'

def get(url):
    req = urllib.request.Request(url, headers={'User-Agent': 'survey-kg/0.1'})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read()

def main(refs_path, out_path):
    refs = open(refs_path).read()
    items = re.findall(r'\\bibitem\{([^}]*)\}(.*?)(?=\\bibitem|\Z)', refs, re.S)
    out = []
    for n, (key, txt) in enumerate(items, 1):
        t = ' '.join(txt.split())
        rec = {'n': n, 'key': key, 'ref': t}
        doi = re.search(r'doi\.org/(10\.[^\s}]+)', t)
        ax = re.search(r'arXiv[:.]\s*(\d{4}\.\d{4,5})', t) or re.search(r'10\.48550/arXiv\.(\d{4}\.\d{4,5})', t)
        try:
            if ax:
                e = ET.fromstring(get('https://export.arxiv.org/api/query?id_list=' + ax.group(1))).find(A + 'entry')
                if e is not None and e.find(A + 'title') is not None:
                    rec['src'] = 'arxiv'
                    rec['title'] = ' '.join(e.find(A + 'title').text.split())
                    rec['abstract'] = ' '.join(e.find(A + 'summary').text.split())
                time.sleep(3)
            elif doi:
                d = doi.group(1).rstrip('.')
                j = json.loads(get('https://api.crossref.org/works/' + urllib.parse.quote(d)))['message']
                rec.update(src='crossref', title=(j.get('title') or [''])[0],
                           abstract=re.sub('<[^>]+>', '', j.get('abstract', '')).strip(),
                           venue=(j.get('container-title') or [''])[0], type=j.get('type'),
                           year=(j.get('issued', {}).get('date-parts') or [[None]])[0][0],
                           cited_by=j.get('is-referenced-by-count'))
            else:
                q = urllib.parse.quote(t[:250])
                its = json.loads(get('https://api.crossref.org/works?rows=1&query.bibliographic=' + q))['message']['items']
                if its:
                    j = its[0]
                    rec.update(src='crossref-search', title=(j.get('title') or [''])[0],
                               abstract=re.sub('<[^>]+>', '', j.get('abstract', '')).strip(),
                               venue=(j.get('container-title') or [''])[0],
                               cited_by=j.get('is-referenced-by-count'), doi_found=j.get('DOI'))
        except Exception as ex:
            rec['err'] = str(ex)[:100]
        out.append(rec)
        print(n, key, rec.get('src'), len(rec.get('abstract', '')), file=sys.stderr)
    json.dump(out, open(out_path, 'w'), indent=1)

if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
