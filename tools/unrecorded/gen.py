#!/usr/bin/env python3
"""Build reduced (unrecorded) chant pages for the Chantbook.

Usage: gen.py chants.json OUT_DIR
chants.json: [{slug, title, names, key, instruction, text}]
text: lines like "[C]Trust in [F]life"; a blank line starts a new stanza.
Chords are written as plain names (C, Am, Bb, F#m) and converted to degrees
of the key so the page's key stepper can move them.
"""
import json, re, sys, pathlib

HERE = pathlib.Path(__file__).parent
PC = {'C':0,'B#':0,'C#':1,'Db':1,'D':2,'D#':3,'Eb':3,'E':4,'Fb':4,'F':5,'E#':5,'F#':6,'Gb':6,
      'G':7,'G#':8,'Ab':8,'A':9,'A#':10,'Bb':10,'B':11,'Cb':11}
DEG = {(0,''):'I',(2,'m'):'ii',(4,'m'):'iii',(5,''):'IV',(7,''):'V',(9,'m'):'vi',(10,''):'bVII',
       (8,''):'bVI',(3,''):'bIII',(2,''):'II',(4,''):'III',(5,'m'):'iv',(7,'m'):'v',(0,'m'):'i'}

def degree(chord, key):
    if '/' in chord:
        top, bass = chord.split('/')
        return degree(top, key) + '/' + str((PC[bass.replace('♭','b').replace('♯','#')] - key) % 12)
    m = re.fullmatch(r'([A-G][b#]?)(m?)', chord.replace('♭','b').replace('♯','#'))
    if not m: raise SystemExit(f'Unsupported chord {chord!r} (only major/minor triads so far)')
    off = (PC[m.group(1)] - key) % 12
    d = DEG.get((off, m.group(2)))
    if not d: raise SystemExit(f'No degree for {chord!r} in key {key}')
    return d

def parse(text, key):
    stanzas, cur = [], []
    for raw in text.strip('\n').split('\n'):
        if not raw.strip():
            if cur: stanzas.append(cur); cur = []
            continue
        segs = []
        parts = re.split(r'\[([^\]]*)\]', raw)
        if parts[0]: segs.append(['', parts[0]])
        for i in range(1, len(parts), 2):
            segs.append([degree(parts[i], key) if parts[i] else '', parts[i+1] or '\u00a0'])
        cur.append(segs)
    if cur: stanzas.append(cur)
    return stanzas

def main():
    chants = json.load(open(sys.argv[1]))
    out = pathlib.Path(sys.argv[2])
    page, prn = (HERE/'page.tmpl.html').read_text(), (HERE/'print.tmpl.html').read_text()
    for c in chants:
        kn = c['key'].replace('♭','b').replace('♯','#')
        minor = kn.endswith('m')
        key = PC[kn.rstrip('m')]
        cfg = {'slug': c['slug'], 'title': c['title'], 'names': c['names'], 'key': key, 'minor': minor,
               'instruction': c.get('instruction',''), 'lyrics': parse(c['text'], key)}
        js = json.dumps(cfg, ensure_ascii=False, indent=2)
        for tmpl, name in ((page, c['slug'] + '.html'), (prn, c['slug'] + '-print.html')):
            (out/name).write_text(tmpl.replace('__CONFIG__', js).replace('__TITLE__', c['title']))
        print('wrote', c['slug'])

main()
