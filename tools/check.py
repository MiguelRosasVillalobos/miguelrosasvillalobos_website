"""Check the complete build (Python or Hugo) without requests to external services."""
from pathlib import Path
from urllib.parse import urlsplit, parse_qs
import hashlib
import json
from datetime import date, datetime
import xml.etree.ElementTree as ET
from bs4 import BeautifulSoup
from build import PUBLIC, routes, BASE, email, folders, topics, assets, WEB
import yaml

paths = [path for urls in routes.values() for path in urls.values()]
sitemap = ET.parse(PUBLIC/'sitemap.xml')
ns={'v':'http://www.google.com/schemas/sitemap-video/1.1'}
video_entries={e.findtext('{*}loc'):e.find('v:video',ns) for e in sitemap.getroot()
               if e.find('v:video',ns) is not None}
assert len(video_entries)==len(routes)*len(folders)
assert sorted(e.text for e in sitemap.findall('.//{*}loc')) == sorted(BASE+p for p in paths)
assert f'Sitemap: {BASE}/sitemap.xml' in (PUBLIC/'robots.txt').read_text()
assert len(paths)==len(set(paths))
pages = {}
quote_subjects = set()
for lang, urls in routes.items():
    methods = yaml.safe_load((WEB/f'{lang}.yaml').read_text())['methods']
    for key, path in urls.items():
        markup = (PUBLIC / path.strip('/') / 'index.html').read_text()
        soup = BeautifulSoup(markup, 'html.parser')
        pages[path] = soup
        assert soup.html['lang']==lang and len(soup.find_all('h1'))==1
        ids = [el['id'] for el in soup.select('[id]')]
        assert len(ids)==len(set(ids)), path
        assert soup.select_one('[rel="canonical"]')['href']==BASE+path
        assert soup.select_one('[property="og:url"]')['content']==BASE+path
        assert soup.select_one('meta[name=description]')['content']
        assert (PUBLIC/urlsplit(soup.select_one('[property="og:image"]')['content']).path[1:]).is_file()
        for code,links in routes.items():
            assert soup.select_one(f'link[hreflang={code}]')['href']==BASE+links[key]
            assert soup.select_one(f'a[hreflang={code}]')['href']==links[key]
        graph=json.loads(soup.select_one('script[type="application/ld+json"]').string)['@graph']
        assert graph[0]['@type']=='Person'
        assert soup.select_one('link[hreflang=x-default]')['href']==BASE+routes['en'][key]
        if key in topics[lang]:
            topic = topics[lang][key]
            kind = 'TechArticle' if 'sections' in topic else 'Service'
            assert any(g['@type']==kind and g['url']==BASE+path for g in graph), path
            for other in topic['related']:
                assert soup.select_one(f'.topic-links a[href="{urls[other]}"]'), (path,other)
        if key in topics[lang] or key in ('services','cases') or soup.select_one('figure video'):
            draft = urlsplit(soup.select_one('#quote a.button')['href'])
            fields = parse_qs(draft.query)
            subject = fields['subject'][0]
            assert draft.scheme=='mailto' and draft.path==email and fields['body'][0]
            assert subject not in quote_subjects and soup.h1.get_text(strip=True) in subject, path
            quote_subjects.add(subject)
        assert soup.select_one('link[rel=stylesheet]')['href']=='/'+assets['site.css']
        assert soup.select_one('script[src]')['src']=='/'+assets['site.js']
        if key=='home':
            clips=soup.select('.stage video')
            assert len(clips)==len(folders)==len(soup.select('.reel button'))==len(soup.select('.caption a'))
            assert all(not v.has_attr('loop') for v in clips)
            assert {urlsplit(v['data-src']).path for v in clips}=={'/media/'+f.parent.name+'/clip.mp4' for f in folders}
            for video, thumb in zip(clips, soup.select('.reel img'), strict=True):
                poster = video.get('poster', video.get('data-poster'))
                clip_path = urlsplit(video['data-src']).path
                assert urlsplit(poster).path == clip_path.replace('clip.mp4','cover.webp')
                assert urlsplit(thumb['src']).path == clip_path.replace('clip.mp4','thumb.webp')
                for url in (video['data-src'], thumb['src'], poster):
                    target = urlsplit(url)
                    digest = hashlib.sha256((PUBLIC/target.path[1:]).read_bytes()).hexdigest()[:12]
                    assert target.query == 'v='+digest, url
        if key in ('home','services'):
            for code, name, _ in methods[:3]:
                tile = soup.select_one(f'.instruments a[href="{urls[code.lower()]}"]')
                assert tile.h3.get_text(strip=True)==code and tile.p.get_text(strip=True)==name, (path,code)
        if key=='research':
            assert len([g for g in graph if g['@type']=='ScholarlyArticle'])>=3
        if key=='contact':
            drafts=soup.select('a[href^="mailto:"][href*="subject="]')
            assert len(drafts)==5
        for a in soup.select('a[href^="mailto:"][href*="subject="]'):
            href=a['href']
            fields=parse_qs(urlsplit(href).query)
            assert len(href)<=250 and fields['subject'][0], (path,len(href))
            body=fields['body'][0]
            assert '\r\n' in body and body.splitlines()==body.split('\r\n'), path
            assert soup.select_one('.email-options .address')['href']=='mailto:'+email
            assert soup.select_one('#copy-email') and soup.select_one('.email-options [role=status]')
        for img in soup.select('img'):
            assert int(img['width'])>0 and int(img['height'])>0, path
        for tag in soup.find_all(['img','video']):
            assert tag.get('alt') or tag.get('aria-label') or (tag.get('alt')=='' and (tag.get('aria-hidden')=='true' or tag.parent.get('aria-label')))
        if soup.select_one('figure video'):
            assert graph[-1]['@type']=='VideoObject'
            info=graph[-1]
            uploaded = datetime.fromisoformat(info['uploadDate'].replace('Z', '+00:00'))
            assert 'T' in info['uploadDate'] and uploaded.utcoffset() is not None, path
            assert uploaded.date() >= date.fromisoformat(info['dateCreated']), path
            video=video_entries[BASE+path]
            player=soup.select_one('figure video')
            assert video.findtext('v:content_loc',namespaces=ns)==info['contentUrl']==BASE+player['src']
            assert video.findtext('v:thumbnail_loc',namespaces=ns)==info['thumbnailUrl']==BASE+player['poster']
            assert video.findtext('v:title',namespaces=ns)==info['name']
            assert video.findtext('v:description',namespaces=ns)==info['description']
            assert player['preload']=='metadata' and len(soup.select('video'))==1
            assert graph[-2]['mainEntity']['@id']==info['@id']==BASE+path+'#video'
            assert video.findtext('v:publication_date',namespaces=ns)==info['uploadDate']
            duration=float(info['duration'][2:-1])
            assert int(video.findtext('v:duration',namespaces=ns))==round(duration)
            assert soup.select_one('meta[property="og:video"]')['content']==info['contentUrl']
            assert player['title']==info['name']
            related = [a['href'] for a in soup.select('.related-videos a')]
            assert len(set(related))==len(related)>=2 and path not in related, path
            assert all(h in urls.values() and BASE+h in video_entries for h in related), path
            previous=-1
            expected_start=0
            assert len(info['hasPart'])>=3
            for link,clip in zip(soup.select('.chapters a'), info['hasPart'], strict=True):
                second=int(link['data-second'])
                assert previous<second<duration and clip['startOffset']==second
                assert clip['url']==BASE+path+link['href']==BASE+path+'?t='+str(second)
                assert link.get_text().endswith(clip['name'])
                assert second==expected_start and second<clip['endOffset']<=duration, path
                expected_start=clip['endOffset']
                previous=second
            assert expected_start==int(duration), path
            assert soup.select_one('.measure strong')
        assert '/home/' not in markup and 'resume.pdf' not in markup
        assert all(urlsplit(a['href']).path==email for a in soup.select('a[href^="mailto:"]'))

assert len({s.title.text for s in pages.values()})==len(paths)
assert len({s.select_one('meta[name=description]')['content'] for s in pages.values()})==len(paths)
for urls in routes.values():
    reached = set()
    todo = [urls['home']]
    while todo:
        current = todo.pop()
        if current in reached:
            continue
        reached.add(current)
        for a in pages[current].select('a[href]'):
            target = urlsplit(a['href']).path
            if target in urls.values():
                todo.append(target)
    assert reached==set(urls.values()), set(urls.values())-reached
count=0
for path,soup in pages.items():
    for attr in ('src','href','data-src','poster','data-poster'):
        for element in soup.select('['+attr+']'):
            u=urlsplit(element[attr])
            if u.scheme:
                assert u.scheme in ('https','mailto')
                continue
            dest=u.path or path
            if dest.endswith('/'):
                assert dest in pages,(path,dest)
                if u.fragment:
                    assert pages[dest].find(id=u.fragment),(path,dest,u.fragment)
            else:
                assert (PUBLIC/dest[1:]).is_file(),(path,dest)
            count+=1
for case in folders:
    for name in ['video.mp4','clip.mp4']:
        data=(PUBLIC/'media'/case.parent.name/name).read_bytes()
        assert 0<data.find(b'moov')<data.find(b'mdat')
assert not (PUBLIC/'uploads/resume.pdf').exists()
print(len(paths),'pages,',count,'internal references,',len(folders),'pairs of videos,',len(quote_subjects),'quote drafts OK')
