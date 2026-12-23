#!/usr/bin/env python3
"""Minimal markdown->LaTeX converter for this manuscript.
NOTE: the distributed paper.tex is the authoritative LaTeX source;
this script is a lightweight fallback, writes paper/paper_fallback.tex
(never the authoritative paper.tex), and may not reproduce all formatting."""
import re
md=open('paper/paper.md').read().splitlines()
out=[r'\documentclass[11pt]{article}',r'\usepackage[utf8]{inputenc}',r'\usepackage[T1]{fontenc}',r'\usepackage{amsmath,amssymb,booktabs,hyperref,graphicx}',
r'\title{Stajic: An Annealed Gibbs Search Algorithm for Low-Depth XOR Circuit Synthesis}',
r'\author{Uglje\v{s}a Staji\'{c} \\ Independent researcher \\ ugljesa@faturify.com}',r'\date{December 2026}',r'\begin{document}',r'\maketitle']
def esc(s):
    s=re.sub(r'!\[[^\]]*\]\(([^)]+)\)',r'@@FIG@@\1@@',s)
    s=s.replace('\\','\\textbackslash{}').replace('&','\\&').replace('%','\\%').replace('#','\\#').replace('_','\\_')
    s=re.sub(r'\*\*(.+?)\*\*',r'\\textbf{\1}',s); s=re.sub(r'`([^`]+)`',r'\\texttt{\1}',s)
    s=re.sub(r'(?<!\*)\*([^*]+)\*(?!\*)',r'\\textit{\1}',s)
    for a,b in [('×',r'$\times$'),('≤',r'$\le$'),('≥',r'$\ge$'),('⊕',r'$\oplus$'),('△',r'$\triangle$'),
                ('∪',r'$\cup$'),('∈',r'$\in$'),('·',r'$\cdot$'),('→',r'$\to$'),('≠',r'$\neq$'),
                ('∝',r'$\propto$'),('β',r'$\beta$'),('≈',r'$\approx$'),
                ('−','-'),('–','--'),('—','---'),('∎',r'$\blacksquare$')]: s=s.replace(a,b)
    s=re.sub(r'@@FIG@@([^@]+)@@',lambda m:r'\includegraphics[width=0.9\textwidth]{'+m.group(1).replace(r'\_','_')+'}',s)
    return s
skip=True; in_list=False; in_table=False
for line in md:
    if skip:
        if line.startswith('**Uglje'): skip=False
        continue
    if line.startswith('## Abstract'): out.append(r'\begin{abstract}'); continue
    if line.startswith('## '):
        if r'\begin{abstract}' in out and r'\end{abstract}' not in out: out.append(r'\end{abstract}')
        title=re.sub(r'^\d+\.\s*','',line[3:].strip())
        out.append(r'\section{'+esc(title)+'}'); continue
    if line.startswith('|'):
        cells=[c.strip() for c in line.strip('|').split('|')]
        if all(set(c)<=set('-: ') for c in cells): continue
        if not in_table:
            out.append(r'\begin{tabular}{'+'l'*len(cells)+'}'); in_table=True
            out.append(' & '.join(esc(c) for c in cells)+r' \\ \hline'); continue
        out.append(' & '.join(esc(c) for c in cells)+r' \\'); continue
    if in_table:
        out.append(r'\end{tabular}'); in_table=False
    if line.startswith('- '):
        if not in_list: out.append(r'\begin{itemize}'); in_list=True
        out.append(r'\item '+esc(line[2:])); continue
    if in_list and line.strip() and not line.startswith('  '):
        out.append(r'\end{itemize}'); in_list=False
    out.append(esc(line))
if in_table: out.append(r'\end{tabular}')
if in_list: out.append(r'\end{itemize}')
out.append(r'\end{document}')
if len(out) < 100:
    raise SystemExit('md2tex: refusing to write a stub '
                     f'({len(out)} lines); manuscript start not found')
open('paper/paper_fallback.tex','w').write('\n'.join(out)+'\n')
print('tex ok', len(out), 'lines')
