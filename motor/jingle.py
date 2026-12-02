"""Jingle próprio do Vydescontos, gerado por código (sem direitos de terceiros).
Sintetiza bateria, baixo, acordes e o tema "Vy-des-con-tos" no tamanho exato do Reels, com fade no fim.
python motor/jingle.py <variante> <segundos> <saida.wav>     (variantes: a, b, c)"""
import array, math, random, sys, wave

SR = 44100
NOTAS = {n: i for i, n in enumerate(["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"])}

# cada variante: andamento, tom, progressão (graus da escala maior) e o tema (grau, duração em colcheias)
VARIANTES = {
    # mais viva e alegre: pop dançante, bumbo em todo tempo, acordes saltitantes no contratempo,
    # baixo pulando de oitava, frase de sininho a cada 2 compassos e "plim" em cada troca de tela
    "alegre": {"nome": "Alegre", "estilo": "alegre", "bpm": 122, "tom": "G", "acordes": [0, 4, 5, 3],
               "frase": [(4, 1), (5, 1), (7, 2), (9, 1), (7, 1), (4, 2)], "corte": 9000, "volume": 0.62},
    # padrão do Vydescontos: base contínua e suave (piano elétrico, baixo, batida leve) que entra com a
    # digitação, e um "plim" curto de sininho em cada troca de tela
    "vitrine": {"nome": "Vitrine (suave)", "estilo": "suave", "bpm": 92, "tom": "D", "acordes": [0, 5, 3, 4], "corte": 8000, "volume": 0.6},
    "a": {"nome": "Achado (pop animado)", "bpm": 116, "tom": "C", "acordes": [0, 4, 5, 3],
          "tema": [(4, 1), (5, 1), (7, 1), (9, 3), (None, 2), (7, 1), (9, 1), (7, 2), (4, 2), (2, 4)],
          "lead": "sino_leve", "swing": 0.0, "oitava_lead": 4, "corte": 7000, "chimbal": 0.6, "palma": 0.6,
          "volume": 0.55},
    "b": {"nome": "Vitrine (marimba leve)", "bpm": 104, "tom": "F", "acordes": [5, 3, 0, 4],
          "tema": [(7, 1), (9, 1), (11, 1), (14, 3), (None, 2), (11, 1), (9, 1), (7, 2), (9, 2), (4, 4)],
          "lead": "marimba", "swing": 0.12},
    "c": {"nome": "Oferta (eletrônico)", "bpm": 124, "tom": "G", "acordes": [0, 3, 5, 4],
          "tema": [(7, 1), (7, 1), (9, 1), (11, 2), (9, 1), (7, 2), (None, 2), (4, 1), (7, 1), (9, 4)],
          "lead": "pluck", "swing": 0.0},
}
ESCALA = [0, 2, 4, 5, 7, 9, 11]


def _grau(g, tom, oitava):
    o, i = divmod(g, 7)
    return 12 * (oitava + o) + NOTAS[tom] + ESCALA[i] + 12  # MIDI


def _hz(midi):
    return 440.0 * 2 ** ((midi - 69) / 12)


class Mix:
    def __init__(self, seg):
        self.n = int(seg * SR); self.buf = [0.0] * self.n; self.rnd = random.Random(7)

    def add(self, t0, amostras, vol=1.0):
        i0 = int(t0 * SR); b = self.buf
        for k, v in enumerate(amostras):
            i = i0 + k
            if i < 0:
                continue
            if i >= self.n:
                break
            b[i] += v * vol


def _env(t, ataque, queda):
    return min(1.0, t / ataque) * math.exp(-t * queda) if ataque else math.exp(-t * queda)


def kick(dur=0.32):
    fase, out = 0.0, []
    for k in range(int(dur * SR)):
        t = k / SR; f = 48 + 110 * math.exp(-t * 28); fase += 2 * math.pi * f / SR
        out.append(math.sin(fase) * math.exp(-t * 9))
    return out


def ruido(rnd, dur, queda, passa_alta=0.0):
    out, ant, ant_s = [], 0.0, 0.0
    for k in range(int(dur * SR)):
        x = rnd.uniform(-1, 1)
        y = x - passa_alta * ant if passa_alta else x  # passa-alta simples
        ant = x; out.append(y * math.exp(-k / SR * queda))
    return out


def baixo(f, dur):
    out, lp = [], 0.0
    for k in range(int(dur * SR)):
        t = k / SR; x = math.tanh(2.5 * math.sin(2 * math.pi * f * t))
        lp += 0.08 * (x - lp)
        out.append(lp * _env(t, 0.005, 3.5))
    return out


def pad(freqs, dur):
    out = []
    for k in range(int(dur * SR)):
        t = k / SR; v = 0.0
        for f in freqs:
            for h, a in ((1, 1.0), (2, 0.35), (3, 0.15)):
                v += a * math.sin(2 * math.pi * f * h * t * (1.003 if h == 2 else 1))
        e = min(1.0, t / 0.08) * (1.0 if t < dur - 0.1 else max(0.0, (dur - t) / 0.1))
        out.append(v / len(freqs) * e * 0.55)
    return out


def lead(tipo, f, dur):
    out = []
    for k in range(int(dur * SR)):
        t = k / SR
        if tipo == "sino_leve":  # o sino agudo original, com menos "metal" e ataque um pouco mais macio
            v = math.sin(2 * math.pi * f * t + 1.4 * math.exp(-t * 7) * math.sin(2 * math.pi * f * 3.5 * t)) * _env(t, 0.006, 3.2)
        elif tipo == "sino_suave":  # sino mais redondo: menos harmônicos agudos, ataque macio
            v = math.sin(2 * math.pi * f * t + 0.7 * math.exp(-t * 8) * math.sin(2 * math.pi * f * 2 * t)) * _env(t, 0.012, 2.6)
        elif tipo == "sino":     # FM de sino
            v = math.sin(2 * math.pi * f * t + 2.2 * math.exp(-t * 6) * math.sin(2 * math.pi * f * 3.5 * t)) * _env(t, 0.003, 3.2)
        elif tipo == "marimba":
            v = (math.sin(2 * math.pi * f * t) + 0.3 * math.sin(2 * math.pi * f * 4 * t) * math.exp(-t * 30)) * _env(t, 0.002, 6)
        else:                  # pluck sintetizado
            v = sum(math.sin(2 * math.pi * f * h * t) / h * math.exp(-t * (4 + 6 * h)) for h in range(1, 6)) * min(1, t / 0.004)
        out.append(v)
    return out


def rhodes(f, dur):
    """Piano elétrico (FM leve): som redondo, sem agudo agressivo."""
    out = []
    for k in range(int(dur * SR)):
        t = k / SR
        v = math.sin(2 * math.pi * f * t + 1.1 * math.exp(-t * 4) * math.sin(2 * math.pi * f * t))
        out.append(v * min(1, t / 0.006) * math.exp(-t * 1.6) * (1 + 0.12 * math.sin(2 * math.pi * 4.5 * t)))
    return out


def celesta(f, dur=0.9):
    out = []
    for k in range(int(dur * SR)):
        t = k / SR
        out.append((math.sin(2 * math.pi * f * t) + 0.25 * math.sin(2 * math.pi * f * 4 * t) * math.exp(-t * 12))
                   * min(1, t / 0.003) * math.exp(-t * 4.5))
    return out


def sub(f, dur):
    out = []
    for k in range(int(dur * SR)):
        t = k / SR
        out.append((math.sin(2 * math.pi * f * t) + 0.2 * math.sin(4 * math.pi * f * t)) * min(1, t / 0.01) * math.exp(-t * 2.2))
    return out


def kick_leve(dur=0.25):
    fase, out = 0.0, []
    for k in range(int(dur * SR)):
        t = k / SR; f = 45 + 60 * math.exp(-t * 35); fase += 2 * math.pi * f / SR
        out.append(math.sin(fase) * math.exp(-t * 14))
    return out


def _suave(V, seg, cenas, teclas):
    mix = Mix(seg)
    batida = 60 / V["bpm"]; colch = batida / 2; compasso = 4 * batida
    inicio = next((t for t, tipo in cenas if tipo != "intro"), compasso)  # a batida entra com a digitação
    fim = next((t for t, tipo in cenas if tipo == "fim"), seg)
    # grade contínua alinhada para que um compasso comece exatamente quando a digitação começa
    t_ini = inicio - math.ceil(inicio / compasso) * compasso
    c = 0
    while t_ini + c * compasso < seg:
        t0 = t_ini + c * compasso; c += 1
        grau = V["acordes"][(c - 1) % 4]
        voz = [_hz(_grau(grau + d, V["tom"], 3)) for d in (0, 2, 4, 7)]
        for tb, vol in ((t0, 0.16), (t0 + 3 * colch, 0.10), (t0 + 2 * batida + colch, 0.08)):  # piano sincopado
            for f in voz:
                mix.add(tb, rhodes(f, 1.6), vol)
        if t0 + 0.01 < inicio:
            continue
        raiz = _hz(_grau(grau, V["tom"], 2))
        mix.add(t0, sub(raiz, batida * 1.4), 0.32); mix.add(t0 + 3 * colch, sub(raiz, batida), 0.22)
        mix.add(t0 + 2 * batida, sub(raiz, batida * 1.4), 0.28)
        for b in range(4):
            tb = t0 + b * batida
            if b in (0, 2):
                mix.add(tb, kick_leve(), 0.45)
            else:
                mix.add(tb, ruido(mix.rnd, 0.09, 45, 0.7), 0.07)  # aro suave
        for b in range(8):
            mix.add(t0 + b * colch, ruido(mix.rnd, 0.04, 90, 0.97), 0.025 if b % 2 else 0.018)  # shaker
    # "plim" de sininho em cada troca de tela (3 notas rápidas do acorde do momento)
    for t, tipo in cenas:
        if tipo in ("intro",):
            continue
        c = int((t - t_ini) // compasso)
        grau = V["acordes"][c % 4]
        notas = [_hz(_grau(grau + d, V["tom"], 5)) for d in (0, 2, 4)] + ([_hz(_grau(grau + 7, V["tom"], 5))] if tipo == "fim" else [])
        for j, f in enumerate(notas):
            mix.add(t + j * 0.075, celesta(f), 0.13)
    for t in teclas:  # toque discreto de teclado
        mix.add(t, ruido(mix.rnd, 0.02, 160, 0.9), 0.035)
    # acorde final soando até o fade
    grau = V["acordes"][0]
    for f in [_hz(_grau(grau + d, V["tom"], 3)) for d in (0, 2, 4, 7)]:
        mix.add(fim, rhodes(f, seg - fim + 0.1), 0.1)
    return mix


def plim(f, dur=0.35):
    """Notinha de sininho curta e pura (sem harmônico metálico)."""
    return [math.sin(2 * math.pi * f * k / SR) * min(1, k / (0.004 * SR)) * math.exp(-k / SR * 11) for k in range(int(dur * SR))]


def stab(f, dur=0.22):
    out = []
    for k in range(int(dur * SR)):
        t = k / SR
        v = math.sin(2 * math.pi * f * t + 0.9 * math.exp(-t * 10) * math.sin(4 * math.pi * f * t))
        out.append(v * min(1, t / 0.004) * math.exp(-t * 9))
    return out


def _alegre(V, seg, cenas, teclas):
    mix = Mix(seg)
    batida = 60 / V["bpm"]; colch = batida / 2; compasso = 4 * batida
    inicio = next((t for t, tipo in cenas if tipo != "intro"), compasso)
    fim = next((t for t, tipo in cenas if tipo == "fim"), seg)
    t_ini = inicio - math.ceil(inicio / compasso) * compasso
    c = 0
    while t_ini + c * compasso < seg:
        t0 = t_ini + c * compasso; c += 1
        grau = V["acordes"][(c - 1) % 4]
        voz = [_hz(_grau(grau + d, V["tom"], 4)) for d in (0, 2, 4)]
        cheio = t0 + 0.01 >= inicio
        for b in range(8):  # acordes saltitantes no contratempo
            if b % 2:
                for f in voz:
                    mix.add(t0 + b * colch, stab(f), 0.10 if cheio else 0.07)
        if not cheio:
            for b in range(8):
                mix.add(t0 + b * colch, ruido(mix.rnd, 0.04, 90, 0.97), 0.03)
            continue
        raiz = _hz(_grau(grau, V["tom"], 2))
        for b in range(8):  # baixo pulando de oitava
            mix.add(t0 + b * colch, sub(raiz * (2 if b % 2 else 1), colch * 0.9), 0.26 if b % 2 == 0 else 0.18)
        for b in range(4):
            tb = t0 + b * batida
            mix.add(tb, kick_leve(), 0.5)  # bumbo em todo tempo
            if b in (1, 3):
                mix.add(tb, ruido(mix.rnd, 0.16, 24, 0.6), 0.15)  # palma
            mix.add(tb + colch, ruido(mix.rnd, 0.10, 30, 0.95), 0.05)  # chimbal aberto no contratempo
        for b in range(16):
            mix.add(t0 + b * colch / 2, ruido(mix.rnd, 0.025, 140, 0.97), 0.018)
        if (c - 1) % 2 == 1 and t0 < fim:  # frase alegre de sininho a cada 2 compassos
            tt = t0
            for g, d in V["frase"]:
                mix.add(tt, celesta(_hz(_grau(g, V["tom"], 5)), 0.6), 0.09)
                tt += d * colch
    for t, tipo in cenas:  # "plim" leve (2 notinhas) em cada troca de tela
        if tipo == "intro":
            continue
        cc = int((t - t_ini) // compasso)
        grau = V["acordes"][cc % 4]
        for j, d in enumerate((4, 7)):
            mix.add(t + j * 0.05, plim(_hz(_grau(grau + d, V["tom"], 5))), 0.06)
    for t in teclas:
        mix.add(t, ruido(mix.rnd, 0.02, 160, 0.9), 0.03)
    for f in [_hz(_grau(V["acordes"][0] + d, V["tom"], 4)) for d in (0, 2, 4, 7)]:
        mix.add(fim + (seg - fim) * 0.5, rhodes(f, seg), 0.06)
    return mix


def gerar(variante, seg, cenas=None, teclas=()):
    """Música presa ao vídeo, sem mexer no tempo das telas.
    cenas: [(início em s, tipo)] com tipo "intro", "digitacao", "groove" ou "fim". Cada troca de tela cai num
    tempo forte (bumbo + troca de acorde); na digitação, cada letra ganha um chimbal e a batida começa na 1ª letra.
    teclas: instantes em que aparece cada letra digitada."""
    V = VARIANTES[variante]
    if V.get("estilo") == "alegre":
        return _master(_alegre(V, seg, cenas or [(0, "intro"), (240 / V["bpm"], "groove")], teclas), V)
    if V.get("estilo") == "suave":
        mix = _suave(V, seg, cenas or [(0, "intro"), (240 / V["bpm"], "groove")], teclas)
        return _master(mix, V)
    mix = Mix(seg)
    batida = 60 / V["bpm"]; colch = batida / 2
    cenas = cenas or [(0, "intro"), (4 * batida, "groove")]
    lim = [c[0] for c in cenas[1:]] + [seg]
    k_acorde = 0
    tema_curto = []; soma = 0
    for g, d in V["tema"]:  # o "Vy-des-con-tos": as 4 primeiras notas do tema
        tema_curto.append((g, d)); soma += 1 if g is not None else 0
        if soma == 4:
            break
    for (t0, tipo), t1 in zip(cenas, lim):
        dur = t1 - t0
        grau = V["acordes"][k_acorde % 4]
        if tipo != "intro":
            k_acorde += 1
        triade = [_hz(_grau(grau + d, V["tom"], 4)) for d in (0, 2, 4)]
        mix.add(t0, pad(triade, dur + 0.05), 0.20)
        nota_baixo = _hz(_grau(grau, V["tom"], 2))

        def ev(t, amostras, vol):
            if t < t1 - 0.01:
                mix.add(t, amostras[: int((t1 - t) * SR) + int(0.08 * SR)], vol)

        if tipo == "intro":
            n = int(dur / colch) + 1
            for b in range(n):
                ev(t0 + b * colch, ruido(mix.rnd, 0.05, 70, 0.95), (0.06 if b % 2 else 0.035) * V.get("chimbal", 1))
            continue
        if tipo == "digitacao":
            tecs = [t for t in teclas if t0 - 0.01 <= t < t1] or [t0]
            for j, t in enumerate(tecs):
                ev(t, ruido(mix.rnd, 0.05, 70, 0.95), 0.07 * V.get("chimbal", 1))
                if j % 2 == 0:
                    ev(t, kick(), 0.5 if j % 4 == 0 else 0.3)
                    ev(t, baixo(nota_baixo, 0.17), 0.25)
                if j % 4 == 2:
                    ev(t, ruido(mix.rnd, 0.18, 22, 0.6), 0.16 * V.get("palma", 1))
            # o "fin fin fin fin" começa junto com a digitação: uma nota a cada 2 letras
            notas = [g for g, _ in tema_curto if g is not None]
            for g, t in zip(notas, tecs[::2]):
                ev(t, lead(V["lead"], _hz(_grau(g, V["tom"], V.get("oitava_lead", 4))), 0.6), 0.22)
            continue
        # groove (resultados e achados) e fim: a grade recomeça em cada troca de tela
        n = int(dur / colch) + 1
        for b in range(n):
            tb = t0 + b * colch + (V["swing"] * colch if b % 2 else 0)
            ev(tb, ruido(mix.rnd, 0.05, 70, 0.95), (0.06 if b % 2 else 0.035) * V.get("chimbal", 1))
            ev(tb, baixo(nota_baixo, colch * 0.95), 0.30 if b % 2 == 0 else 0.2)
            if b % 4 == 0 or (b % 8 == 6):
                ev(tb, kick(), 0.55)
            if b % 4 == 2:
                ev(tb, ruido(mix.rnd, 0.18, 22, 0.6), 0.18 * V.get("palma", 1))
        tema = V["tema"] if tipo == "fim" else tema_curto
        tt = t0
        for g, d in tema:
            if g is not None and tt < t1 - 0.05:
                ev(tt, lead(V["lead"], _hz(_grau(g, V["tom"], V.get("oitava_lead", 4))), min(d * colch * 1.6, 1.2)), 0.22)
            tt += d * colch
    return _master(mix, V)


def _master(mix, V):
    # fade no começo (curto) e no fim (1,5 s), compressão suave e normalização
    b = mix.buf; n = len(b); fim = int(1.5 * SR)
    a = 1 - math.exp(-2 * math.pi * V.get("corte", 9000) / SR); lp = 0.0  # tira o excesso de agudo
    for k in range(n):
        g = min(1.0, k / (0.05 * SR)) * min(1.0, (n - k) / fim)
        lp += a * (b[k] - lp)
        b[k] = math.tanh(1.2 * lp * g)
    pico = max(1e-6, max(abs(x) for x in b))
    return [x / pico * V.get("volume", 0.85) for x in b]


def salvar(amostras, saida):
    dados = array.array("h", (int(x * 32767) for x in amostras))
    with wave.open(saida, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(dados.tobytes())
    return saida


if __name__ == "__main__":
    salvar(gerar(sys.argv[1], float(sys.argv[2])), sys.argv[3])
