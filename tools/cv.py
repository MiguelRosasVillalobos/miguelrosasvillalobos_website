"""Generate public one-page CVs from public data only. Requires XeLaTeX with TeX Gyre Heros."""
from subprocess import run
from tempfile import TemporaryDirectory
from pathlib import Path
import yaml
from build import WEB, email, profiles, papers, BASE


def text(s):
    return s.replace('&',r'\&').replace('%',r'\%').replace('_',r'\_')


for lang in ['en','es']:
    t = yaml.safe_load((WEB/f'{lang}.yaml').read_text())
    def tr(en,es):
        return en if lang == 'en' else es
    lines = [r"""\documentclass[11pt,a4paper]{article}
\usepackage[margin=19mm]{geometry}
\usepackage{fontspec,xcolor,hyperref}
\setmainfont{texgyreheros-regular.otf}[BoldFont=texgyreheros-bold.otf]
\definecolor{ink}{HTML}{1f221d}
\definecolor{dark}{HTML}{3b4034}
\definecolor{sage}{HTML}{a9b09a}
\hypersetup{colorlinks=true,urlcolor=dark,pdftitle={Miguel Rosas Villalobos | CV},pdfauthor={Miguel Rosas Villalobos}}
\pagestyle{empty}
\setlength{\parindent}{0pt}
\setlength{\parskip}{6pt}
\newcommand{\head}[1]{\par\vspace{14pt}{\color{sage}\hrule}\vspace{5pt}{\large\bfseries #1}\par}
\newcommand{\row}[2]{\par\noindent\makebox[52pt][l]{\color{dark}#1}\begin{minipage}[t]{\dimexpr\linewidth-52pt}\raggedright#2\end{minipage}\par}
\begin{document}\color{ink}\raggedright
{\fontsize{25pt}{30pt}\selectfont\bfseries Miguel Rosas Villalobos}\par""",
        tr('Mechanical engineering · Numerical simulation · Theoretical particle physics','Ingeniería mecánica · Simulación numérica · Física teórica de partículas')+r'\par',
        r'\href{mailto:'+email+'}{'+email+r'}\quad\href{'+BASE+r'}{miguelrosasvillalobos.com}\quad\href{'+profiles['ORCID']+r'}{ORCID 0000-0001-6424-984X}',
        r'\head{'+tr('Education and research stay','Formación y estancia de investigación')+'}']
    for year,degree,place in t['education']:
        lines.append(r'\row{'+year+r'}{\textbf{'+degree+'} · '+place+'}')
    for name,desc in [
        (t['nav']['research'], t['research'][0][2]+r'\par '+t['research'][1][2]),
        (tr('Professional and teaching experience','Experiencia profesional y docente'),t['experience']+r'\par CFD · SPH · DEM · OpenFOAM · DualSPHysics · Python · Julia · Bash · LaTeX')]:
        lines.append(r'\head{'+name+'}'+text(desc))
    lines.append(r'\head{'+tr('Selected publications','Publicaciones seleccionadas')+'}')
    for p in papers:
        authors = ', '.join(p['authors']) if len(p['authors']) < 6 else 'Milad Shadman et al. '+tr('(co-author)','(coautor)')
        lines.append(r'\row{'+p['year']+r'}{\href{'+p['link']+r'}{\textbf{'+text(p['title'])+r'}}\par '+text(authors)+r'.\par '+text(p['venue'])+r' · \href{'+p['link']+'}{'+text(p.get('doi','PDF').replace('https://doi.org/',''))+'}}')
    lines.append(r'\end{document}')
    with TemporaryDirectory() as tmp:
        path = Path(tmp)/'cv.tex'
        path.write_text('\n'.join(lines))
        run(['xelatex','-interaction=nonstopmode','-halt-on-error','cv.tex'],cwd=tmp,check=True)
        (WEB/'static'/f'cv-{lang}.pdf').write_bytes(path.with_suffix('.pdf').read_bytes())
