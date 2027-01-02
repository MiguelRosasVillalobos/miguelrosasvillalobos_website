"""Render bilingual pages and Hugo inputs from the same Jinja templates."""
from pathlib import Path
from urllib.parse import quote
import argparse
import hashlib
import json
import re
import shutil
import subprocess
import xml.etree.ElementTree as ET
import yaml
from jinja2 import Environment, FileSystemLoader, StrictUndefined

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / 'web'
PUBLIC = ROOT / 'public'
GENERATED = ROOT / '.generated'
BASE = yaml.safe_load((ROOT / 'config/_default/hugo.yaml').read_text())['baseURL'].rstrip('/')
env = Environment(loader=FileSystemLoader(WEB/'templates'), autoescape=True,
                  undefined=StrictUndefined, trim_blocks=True, lstrip_blocks=True)


def asset_name(name):
    source = WEB/'static'/name
    version = hashlib.sha256(source.read_bytes()).hexdigest()[:12]
    return f'{source.stem}-{version}{source.suffix}'


assets = {name:asset_name(name) for name in ('site.css', 'site.js', 'miguel.webp')}


def front(path):
    return yaml.safe_load(path.read_text().split('---', 2)[1])


email = front(ROOT/'content/_index.md')['email']
profile = front(ROOT/'content/authors/admin/_index.md')
names = {'graduation-cap':'Google Scholar', 'github':'GitHub', 'orcid':'ORCID', 'linkedin':'LinkedIn'}
profiles = {names[p['icon']]:p['link'] for p in profile['social'] if p['icon'] in names}
person = {'@type':'Person', '@id':BASE+'/#miguel', 'name':profile['title'], 'url':BASE+'/',
          'image':BASE+'/'+assets['miguel.webp'], 'sameAs':list(profiles.values())}
papers = []
for path in (ROOT/'content/publication').glob('*/index.md'):
    p = front(path)
    p.update(year=p['date'][:4], venue=p['publication'].replace('*',''), slug=path.parent.name,
             link=p.get('doi') or p['url_pdf'])
    papers.append(p)
papers.sort(key=lambda p:p['date'], reverse=True)

routes = {
    'en': dict(home='', services='services/', cases='case-studies/', research='research/', about='about/', contact='contact/', cv='cv/'),
    'es': dict(home='', services='servicios/', cases='casos/', research='investigacion/', about='sobre-mi/', contact='contacto/', cv='cv/')
}
folders = [WEB/'cases'/slug/'meta.yaml' for slug in (WEB/'public-cases.txt').read_text().splitlines()]
chapters = yaml.safe_load((WEB/"chapters.yaml").read_text())
topics = {lang:yaml.safe_load((WEB/f'topics-{lang}.yaml').read_text()) for lang in routes}
for lang, urls in routes.items():
    urls.update({key:topic['path']+'/' for key, topic in topics[lang].items()})
    for key, path in list(urls.items()):
        urls[key] = ('/' if lang=='en' else '/es/') + path
    for f in folders:
        urls[f.parent.name] = urls['cases'] + f.parent.name + '/'


def preview_url(folder, name):
    version = hashlib.sha256((folder/name).read_bytes()).hexdigest()[:12]
    return f'/media/{folder.name}/{name}?v={version}'


def load_case(path, lang):
    folder = path.parent
    info = yaml.safe_load(path.read_text())
    data = json.loads((folder/'results.json').read_text())
    fields = yaml.safe_load((folder/f'{lang}.yaml').read_text())
    def number(value):
        return re.sub(r'(?<=\d)\.(?=\d)', ',', value) if lang == 'es' else value
    for k, field in fields.items():
        if isinstance(field, str):
            fields[k] = number(field.format(**data))
    plots = []
    for spec, labels in zip(info['charts'], fields.pop('plots'), strict=True):
        key, unit, maximum, precision = spec
        title, categories = labels
        bars = []
        for i, (value, label) in enumerate(zip(data[key], categories, strict=True)):
            assert 0 <= value <= maximum
            detail = ''
            if key == 'p':
                detail = f"{data['hang'][i]}/{data['n'][i]} · {data['lo'][i]:.0f}–{data['hi'][i]:.0f}%"
            bars.append((label, number(f'{value:.{precision}f}{unit}'), round(100 * value/maximum, 4), detail))
        plots.append((title, bars))
    scenes = [(0, fields['title'])] + [(t, es if lang == 'es' else en)
                                      for t, es, en in chapters[folder.name]]
    return dict(chapters=scenes, **fields, **info, plots=plots, slug=folder.name, media='/media/'+folder.name+'/',
                thumb_url=preview_url(GENERATED/'static'/'media'/folder.name, 'thumb.webp'),
                clip_url=preview_url(folder, 'clip.mp4'), cover_url=preview_url(folder, 'cover.webp'),
                playback=number(str(info['speed']))+'×')


# Link only public demonstrations with comparable equipment or flow mechanisms.
video_groups = [
    ('ball-mill','trommel','transfer-chute-wear'),
    ('bucket-elevator','grain-auger','bin-dumper','disc-conveyor'),
    ('agitated-tank','ibc-mixer','seismic-sloshing'),
    ('ore-pass-hang-ups','ore-stockpile','transfer-chute-wear','trommel'),
    ('intake-screen','suction-pipe','water-screw','flood-gate'),
    ('thickener-feedwell','slurry-pump','lithium-column'),
    ('haul-truck-berm','bucket','grab-bucket','orange-peel'),
    ('cohesive-concentrate','disc-conveyor','transfer-chute-wear'),
]


def clips(item, url):
    scenes = item['chapters']
    ends = [t for t,_ in scenes[1:]] + [int(float(item['duration'][2:-1]))]
    return [{'@type':'Clip', 'name':label, 'startOffset':t, 'endOffset':end,
             'url':f'{url}?t={t}'} for (t,label),end in zip(scenes, ends, strict=True)]


def schema(key, item, t, url, topic):
    graph = [person]
    if topic:
        entry = {'name':topic['title'], 'description':topic['description'], 'url':url}
        if 'sections' in topic:
            entry.update({'@type':'TechArticle', 'headline':topic['title'], 'author':{'@id':person['@id']}})
        else:
            entry.update({'@type':'Service', 'provider':{'@id':person['@id']}})
        graph.append(entry)
    if key=='services':
        graph += [{'@type':'Service', 'name':s[0], 'description':s[1]+' '+s[3],
                   'provider':{'@id':person['@id']}, 'url':url+'#service-'+str(i)}
                  for i,s in enumerate(t['services'],1)]
    if key in ('research','cv'):
        graph += [{'@type':'ScholarlyArticle','headline':p['title'], 'url':p['link'],
                   'datePublished':p['year'], 'isPartOf':{'@type':'CreativeWork','name':p['venue']},
                   'author':[{'@type':'Person','name':a} for a in p['authors']]} for p in papers]
    if item:
        graph.append({'@type':'WebPage','@id':url,'url':url,'name':item['seo'],
                      'mainEntity':{'@id':url+'#video'}})
        graph.append({'@type':'VideoObject','@id':url+'#video',
                      'hasPart':clips(item,url), 'name':item['seo'], 'description':item['summary'],
                      'uploadDate':item['upload_date'], 'mainEntityOfPage':url,
                      'thumbnailUrl':BASE+item['media']+'poster.webp','duration':item['duration'],
                      'contentUrl':BASE+item['media']+'video.mp4', 'inLanguage':'en',
                      'dateCreated':item['date'], 'creator':{'@id':person['@id']}})
    return {'@context':'https://schema.org','@graph':graph}


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


def render(lang, preview, sitemap):
    t = yaml.safe_load((WEB/f'{lang}.yaml').read_text())
    cases = sorted([load_case(f,lang) for f in folders],key=lambda c:c['order'])
    urls = routes[lang]
    guides = topics[lang]
    labels = {key:topic['title'] for key, topic in guides.items()}
    labels.update({c['slug']:c['title'] for c in cases})
    def tr(en, es):
        return en if lang=='en' else es
    def mail(topic):
        return 'mailto:'+email+'?subject='+quote(topic, safe='')+'&body='+quote(t['body'].replace('\n', '\r\n'), safe='')
    for key, path in urls.items():
        item = next((c for c in cases if c['slug']==key),None)
        topic = guides.get(key)
        if item:
            title, description, page = item['title'], item['summary'], 'case'
        elif topic:
            title, description = topic['title'], topic['description']
            page = 'note' if 'sections' in topic else 'specialty'
        else:
            title, description = t['pages'][key]
            page = key
        alternate = {l:r[key] for l,r in routes.items()}
        active = {'case':'cases','note':'cases','specialty':'services'}.get(page,page)
        template = 'topic' if topic else page
        metadata = schema(key,item,t,BASE+path,topic)
        entry = ET.SubElement(sitemap, 'url')
        ET.SubElement(entry, 'loc').text = BASE+path
        if item:
            video = ET.SubElement(entry, 'video:video')
            info = metadata['@graph'][-1]
            for tag, field in [('thumbnail_loc','thumbnailUrl'),('title','name'),
                               ('description','description'),('content_loc','contentUrl'),('publication_date','uploadDate')]:
                ET.SubElement(video, 'video:'+tag).text = info[field]
            ET.SubElement(video, 'video:duration').text = str(round(float(info['duration'][2:-1])))
        html = env.get_template(template+'.html').render(
            lang=lang, t=t, tr=tr, urls=urls, page=page, active=active,
            assets=assets, key=key, topic=topic, labels=labels, seo_title=item['seo'] if item else title,
            related_videos=list(dict.fromkeys(slug for group in video_groups if key in group
                                              for slug in group if slug != key and slug in urls))[:3],
            item=item, cases=cases, featured=sorted(cases,key=lambda c:c['feature']),
            papers=papers, email=email, profiles=profiles, mail=mail, title=title,
            description=description, base=BASE, alternate=alternate, canonical=BASE+path,
            image=BASE+(item['media'] if item else '/')+'share-'+lang+'.jpg',
            schema=metadata)
        if preview:
            write(PUBLIC / path.strip('/') / 'index.html', html)
        # Hugo receives rendered documents. Explicit URLs preserve translated slugs.
        meta = {'title':title, 'translationKey':key}
        if key != 'home':
            meta['url'] = path
        name = '_index' if key=='home' else key
        write(GENERATED/'content'/f'{name}.{lang}.html', '---\n'+yaml.safe_dump(meta,allow_unicode=True)+'---\n'+html)


def build(preview=True):
    for folder in ([PUBLIC, GENERATED] if preview else [GENERATED]):
        if folder.exists():
            shutil.rmtree(folder)
    static = GENERATED/'static'
    shutil.copytree(WEB/'static',static)
    for name, versioned in assets.items():
        shutil.copyfile(static/name, static/versioned)
    for f in folders:
        for filename in ['cover.webp','clip.mp4','poster.webp','video.mp4','share-en.jpg','share-es.jpg']:
            target=static/'media'/f.parent.name/filename
            target.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(f.parent/filename, target)
        # The selector displays covers at ~60 CSS pixels, including high-DPI screens.
        convert = shutil.which('magick') or shutil.which('convert')
        thumb = target.parent/'thumb.webp'
        if convert:
            subprocess.run([convert, str(f.parent/'cover.webp'), '-thumbnail', '192x192>',
                            '-strip', '-quality', '78', str(thumb)], check=True)
        else:
            shutil.copyfile(f.parent/'cover.webp', thumb)
    sitemap = ET.Element('urlset', {'xmlns':'http://www.sitemaps.org/schemas/sitemap/0.9',
                                    'xmlns:video':'http://www.google.com/schemas/sitemap-video/1.1'})
    for lang in routes:
        render(lang, preview, sitemap)
    for slug in ['',*[p['slug']+'/' for p in papers]]:
        url='/research/#'+(slug.rstrip('/') or 'publications')
        write(static/'publication'/slug/'index.html', f'<!doctype html><html lang="en"><meta charset="utf-8"><title>Research · Miguel Rosas</title><link rel="canonical" href="{BASE}/research/"><meta http-equiv="refresh" content="0; url={url}"><a href="{url}">Research</a></html>')
    write(static/'robots.txt',f'User-agent: *\nAllow: /\nSitemap: {BASE}/sitemap.xml\n')
    ET.indent(sitemap)
    ET.ElementTree(sitemap).write(static/'sitemap.xml', encoding='utf-8', xml_declaration=True)
    if preview:
        shutil.copytree(static,PUBLIC,dirs_exist_ok=True)
    print('Built',sum(map(len,routes.values())),'pages in', PUBLIC if preview else GENERATED)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--prepare',action='store_true',help='Only prepare the input tree for Hugo')
    build(preview=not parser.parse_args().prepare)
