#!/usr/bin/env python3
"""levels_data.dart -> icerik/levels.json (uygulamanın sunucudan okuyacağı biçim).

Seviye biçimi: [harfler, genişlik, yükseklik, [[kelime, x, y, dikey], ...], [bonus...], şehir]
Kullanım: python3 dart2json.py levels_data.dart icerik/levels.json
"""
import json, re, sys, hashlib, datetime

TOK = re.compile(r"\s*(?:(//[^\n]*)|('(?:[^'\\]|\\.)*')|(-?\d+)|(true|false)|([A-Za-z_]\w*)|(<[^>{}]*>+)|(.))", re.S)

def tokens(src):
    for m in TOK.finditer(src):
        com, s, num, b, ident, gen, ch = m.groups()
        if com or gen: continue
        if s is not None: yield ('s', s[1:-1].replace("\\'", "'"))
        elif num is not None: yield ('n', int(num))
        elif b is not None: yield ('b', b == 'true')
        elif ident is not None: yield ('i', ident)
        elif ch and not ch.isspace(): yield ('c', ch)

class P:
    def __init__(self, src): self.t = list(tokens(src)); self.k = 0
    def peek(self): return self.t[self.k] if self.k < len(self.t) else (None, None)
    def eat(self, v=None):
        tok = self.t[self.k]; self.k += 1
        if v is not None and tok[1] != v: raise SyntaxError(f'{v} beklendi, {tok} geldi')
        return tok
    def value(self):
        kind, v = self.peek()
        if kind in ('s', 'n', 'b'): self.eat(); return v
        if kind == 'c' and v == '[': return self.seq('[', ']')
        if kind == 'c' and v == '{': return self.brace()
        if kind == 'i' and v in ('L', 'P'):
            self.eat(); args = self.seq('(', ')')
            if v == 'P': return [args[0], args[1], args[2], bool(args[3])]
            return [args[0], args[1], args[2], args[3], args[4], args[5] if len(args) > 5 else '']
        raise SyntaxError(f'beklenmeyen {self.peek()}')
    def seq(self, o, c):
        self.eat(o); out = []
        while self.peek()[1] != c:
            out.append(self.value())
            if self.peek()[1] == ',': self.eat(',')
        self.eat(c); return out
    def brace(self):
        self.eat('{'); items = []; is_map = False
        while self.peek()[1] != '}':
            k = self.value()
            if self.peek()[1] == ':':
                self.eat(':'); is_map = True; items.append((k, self.value()))
            else: items.append(k)
            if self.peek()[1] == ',': self.eat(',')
        self.eat('}')
        return {str(k): v for k, v in items} if is_map else items

def parse(path):
    src = open(path, encoding='utf-8').read()
    out = {}
    for m in re.finditer(r'^const (\w+) = ', src, re.M):
        p = P(src[m.end():]); out[m.group(1)] = p.value()
    return out

if __name__ == '__main__':
    data = parse(sys.argv[1])
    # Kalıcı seviye kimlikleri (plaka.kademe.sıra). Oyuncu ilerlemesi bu kimliklerle saklanır:
    # bir kez verilen kimlik değişmez; yeni seviyeler yeni kimlik alır.
    for plate, tiers in data['levelTiers'].items():
        for t, lst in enumerate(tiers):
            for i, lv in enumerate(lst):
                lv.append(f'{plate}.{t}.{i}')
    body = json.dumps(data, ensure_ascii=False, separators=(',', ':'))
    data_hash = hashlib.sha256(body.encode()).hexdigest()[:12]
    doc = {'format': 1, 'version': datetime.datetime.now(datetime.UTC).strftime('%Y%m%d%H%M'), 'hash': data_hash, **data}
    open(sys.argv[2], 'w', encoding='utf-8').write(json.dumps(doc, ensure_ascii=False, separators=(',', ':')))
    n = sum(len(t) for tiers in data['levelTiers'].values() for t in tiers)
    print(f"iller={len(data['levelTiers'])} seviye={n} gunluk_il={len(data['dailyCity'])} gunluk={len(data['dailyData'])} sozluk={len(data['dictionary'])} hash={data_hash}")
