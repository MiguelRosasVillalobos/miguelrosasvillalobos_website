"""Typeset 1200 × 630 social previews using the supplied simulation footage."""
from subprocess import check_output,run
import yaml
from build import folders, WEB


def font(weight):
    return check_output(['kpsewhich',f'texgyreheros-{weight}.otf'],text=True).strip()


for lang in ['en','es']:
    t=yaml.safe_load((WEB/f'{lang}.yaml').read_text())
    for f in [None,*folders]:
        out = f.parent if f else WEB/'static'
        cover = f.parent if f else WEB/'cases/transfer-chute-wear'
        title = yaml.safe_load((f.parent/f'{lang}.yaml').read_text())['title'] if f else '\n'.join(t['headline'])
        run(['magick','-size','1200x630','xc:#eceee6','(',cover/'cover.webp','-resize','570x530',')',
             '-gravity','East','-composite','-gravity','NorthWest','-fill','#1f221d','-font',font('bold'),
             '-pointsize','30','-annotate','+54+42','Miguel Rosas',
             '-font',font('regular'),'-pointsize','25','-fill','#3b4034','-annotate','+54+530',t['brand'],
             '(','-background','none','-font',font('bold'),'-fill','#1f221d','-pointsize','60',
             '-interline-spacing','-10','-kerning','-2','-size','565x','caption:'+title,')',
             '-gravity','West','-geometry','+50+0','-composite','-quality','90',out/f'share-{lang}.jpg'],check=True)
