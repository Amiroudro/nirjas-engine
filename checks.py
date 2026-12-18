from pathlib import Path
from nirjas_engine.publishers import Site, CollectionPolicy, request
from nirjas_engine.discovery import _Story,_Headlines, extract_story
from collections import Counter
def shape(href):
    u=urlsplit(href)
    return (u.hostname, re.sub('[^a-zA-Z./_-]+','N',u.path)[:60],bool(u.query))
from urllib.parse import urlsplit
import json,re
rows=json.loads(Path('publishers/bangladesh.json').read_text())
policy=CollectionPolicy(Path('publishers/collection-policy.json'),{r['source_id']:r['host'] for r in rows})
def transport(url,reader):
    def wrap(r):
        print('status',r.status, 'redirect host',shape(r.headers.get('Location','')))
        return reader(r)
    result=request(url,wrap)
    if result[1] and isinstance(result[1],tuple):
        _,s=result[1]
        print('length',len(s))
        if mode=='links':
            h=_Headlines()
            h.feed(s)
            print('sample', [shape(x) for x in re.findall(r'<a [^>]*href="([^"]+)"',s)][:20], [shape(u) for u,_ in h.links[:8]])
            print('anchors',s.count('<a '),len(h.links),'top hosts',Counter(urlsplit(u).hostname for u,_ in h.links).most_common(3))
            print('type',s.count('__NEXT_DATA__'),s.count('"@type"'),s.count('application/rss+xml'))
        else:
            h=_Story()
            h.feed(s)
            print('sizes', [(len(p), p.endswith(('.', '।'))) for p in h.paragraphs[:10]], 'article length', [len(t) for t in re.findall('<article[^>]*>(.*?)</article>',s,re.S)][:5],'schema',re.findall(r'"@type"\s*:\s*"([A-Za-z]+)"',s)[:10])
            print('h1',h.heading,'article',h.article,'paragraphs',len(h.paragraphs),'length',sum(map(len,h.paragraphs)),'body',len(''.join(h.body_parts)),'ld',len(h.scripts),'meta',h.meta.get("og:type","")[:25])
            print('structure',list(dict.fromkeys(re.findall(r'(?:id|class)="([a-zA-Z0-9 _-]{0,25}(?:desc|article|detail|content|body|story|news-)[a-zA-Z0-9 _-]{0,32})"',s,re.I)))[:24])
    return result
for row in rows:
    if row['source_id'] not in ["source:thedailystar.net","source:jaijaidinbd.com","source:bonikbarta.net","source:amadershomoys.com"]:continue
    print('Host',row['host'])
    try:
        mode='links'
        site=Site(row,policy,transport)
        links=site.links(3)
        print('paths',[(len(u),u.count('/'),u.count('-'),bool(re.search(r'\d{4,}',u))) for u,_ in links])
        mode='article'
        site.article(links[0][0])
        print('success')
    except Exception as e:
        print('code',type(e).__name__,str(e)[:50] if type(e).__name__=='CollectionError' else '')
