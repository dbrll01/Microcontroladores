#!/usr/bin/env python3
"""Testes dos codigos ORIGINAIS do livro "DSP para Comunidade Maker" na placa
Arduino UNO R4 REAL. Reproduz a bateria de executar_testes.py (PC + Cortex-M4
emulado), com os mesmos sinais, tamanhos, metricas e criterio de aprovacao.

Etapas
  [1] Integridade dos .ino (git + SHA-256 do conteudo versionado)
  [2] Compilacao com arduino-cli (sketches originais e executor de testes)
  [3] Sketches 100 % originais gravados na placa: log serial, tempos, espectro
  [4] 49 casos por rotina (03/04/05) contra numpy.fft.fft e DFT NumPy
  [4b] FFT fora da faixa de projeto
  [5] Tempo (micros) e ciclos reais da CPU (contador DWT) por N
  [5b] Custo de cosf+sinf em funcao do angulo
  [5c] Efeito da posicao do codigo na flash sobre o tempo (roda por ultimo)
  [6] Media Movel (06): exatidao e resposta em frequencia
  [7] Media Movel (07): 100 mil passagens
  [8] Figuras e relatorio

Cada execucao cria historico/<data>_<hora>_uno_r4_wifi/ e nunca sobrescreve
uma anterior. Os dados emulados de resultados/resultados.json sao so lidos,
para comparacao.

Requisitos: arduino-cli + core arduino:renesas_uno; pip install numpy matplotlib pyserial
Uso:  python executar_testes_placa.py --porta COM5        (cerca de 30 min)
      python executar_testes_placa.py --relatorio historico/<pasta>   (so refaz
          figuras e RELATORIO_TESTES.md a partir do JSON)
      python executar_testes_placa.py --posicionamento historico/<pasta>  (roda so
          o passo [5c] e acrescenta ao JSON da pasta)
O texto de analise fica em historico/<pasta>/analise.md e entra no relatorio.
"""
import argparse
import hashlib
import json
import os
import platform
import re
import shutil
import sys
import time

import numpy as np

import executar_testes as et
import relatorio_placa
import serial_parser as sp

AQUI = et.AQUI
HIST = os.path.join(AQUI, "historico")
BUILD = os.path.join(AQUI, "build", "placa")
SK = et.SKETCHES
SEGUNDOS = {"03": 110, "04": 40, "05": 80, "06": 30, "07": 45}
TAMANHOS = {"03": [8, 16, 32, 64, 128, 256, 512], "04": [8, 16, 32, 64, 128, 256, 512],
            "05": [16, 32, 64, 128, 256, 512, 1024]}


class Saida:
    """Repete no arquivo saida_console.txt tudo que vai para a tela."""

    def __init__(self, arq):
        self.tela, self.arq = sys.stdout, open(arq, "w", encoding="utf-8", newline="\n")

    def write(self, t):
        self.tela.write(t)
        self.arq.write(t)
        self.flush()

    def flush(self):
        self.tela.flush()
        self.arq.flush()


def fnv(palavras):
    h = 2166136261
    for w in palavras:
        h = ((h ^ (int(w) & 0xFFFFFFFF)) * 16777619) & 0xFFFFFFFF
    return h


# ============================================================ compilar / gravar
def integridade():
    print("[1] Integridade dos codigos originais")
    r = {"arquivos": {}}
    for nome in SK.values():
        rel = f"arduino/dsp_maker_codigos_originais/{nome}/{nome}.ino"
        # conteudo versionado (LF): nao depende do core.autocrlf do Windows
        blob = et.subprocess.run(["git", "show", f"HEAD:{rel}"], cwd=et.RAIZ, capture_output=True).stdout
        r["arquivos"][nome + ".ino"] = hashlib.sha256(blob).hexdigest()
    st = et.sh(["git", "status", "--porcelain", "--", et.ORIG], cwd=et.RAIZ)
    r["git_alteracoes"] = st.stdout.strip()
    r["git_commit"] = et.sh(["git", "rev-parse", "HEAD"], cwd=et.RAIZ).stdout.strip()
    r["inalterados"] = st.returncode == 0 and not st.stdout.strip()
    print("    originais inalterados no git:", r["inalterados"])
    if not r["inalterados"]:
        raise SystemExit("codigos originais alterados - teste cancelado")
    return r


def compila(fqbn):
    print("[2] Compilando com arduino-cli:", fqbn)
    r = {}
    for k, nome in SK.items():
        d = os.path.join(BUILD, f"runner_{k}")
        os.makedirs(d, exist_ok=True)
        shutil.copy(os.path.join(AQUI, "harness", "placa", "runner_placa.cpp"), d)
        with open(os.path.join(d, f"runner_{k}.ino"), "w") as f:
            f.write("// vazio: ver runner_placa.cpp\n")
        ino = os.path.join(et.ORIG, nome, nome + ".ino").replace("\\", "/")
        with open(os.path.join(d, "alvo.h"), "w", encoding="utf-8") as f:
            f.write(f'#define ALVO "{nome}"\n#define SKETCH "{ino}"\n')
            f.write(f"#define NUCLEO {et.NUCLEOS[k]}\n" if k in et.NUCLEOS else "#define MEDIA_MOVEL\n")
        for tipo, pasta in (("original", os.path.join(et.ORIG, nome)), ("runner", d)):
            p = et.sh(["arduino-cli", "compile", "-b", fqbn, "--warnings", "all", "--clean", "--build-path",
                       os.path.join(BUILD, f"{tipo}_{k}_out"), pasta], encoding="utf-8", errors="replace")
            if p.returncode:
                raise SystemExit(p.stdout + p.stderr)
            if tipo == "original":
                m = [int(v) for v in re.findall(r"uses? (\d+) bytes", p.stdout)]
                av = sorted({l.split("warning: ")[1] for l in p.stderr.splitlines()
                             if "warning: " in l and nome in l})
                r[k] = {"flash": m[0], "ram": m[1], "avisos": av}
                print(f"    {nome}: ok, flash {m[0]} B, RAM {m[1]} B, avisos: {av or 'nenhum'}")
    return r


def teste_posicionamento(a):
    """Mesmo codigo de maquina em enderecos diferentes da flash: o tempo muda?"""
    print("[5c] Efeito da posicao do codigo na flash (N=128)")
    res = {}
    for k in ("03", "04", "05"):
        x = et.senoides_livro(128, 1048) if k == "05" else et.prng_livro(128)
        alvo = os.path.join(BUILD, f"runner_{k}", "alvo.h")
        with open(alvo, encoding="utf-8") as f:
            base = f.read()
        res[k] = []
        for d in range(0, 32, 4):
            with open(alvo, "w", encoding="utf-8") as f:
                f.write(base + f"#define DESLOC {d}\n")
            shutil.copy(os.path.join(AQUI, "harness", "placa", "runner_placa.cpp"), os.path.dirname(alvo))
            p = et.sh(["arduino-cli", "compile", "-b", a.fqbn, "--build-path",
                       os.path.join(BUILD, f"runner_{k}_out"), os.path.dirname(alvo)],
                      encoding="utf-8", errors="replace")
            if p.returncode:
                raise SystemExit(p.stdout + p.stderr)
            pl = Placa(a, k)
            v = pl.bench(x, 128, 3)
            pl.fecha()
            res[k].append({"deslocamento": d, "us": float(np.median([i[0] for i in v])),
                           "ciclos": float(np.median([i[1] for i in v]))})
        with open(alvo, "w", encoding="utf-8") as f:
            f.write(base)
        us = [r["us"] for r in res[k]]
        print(f"    {et.NOMES[k]:22s} " + " ".join(f"{u:.0f}" for u in us) +
              f"  (variacao {100 * (max(us) / min(us) - 1):.1f} %)")
    return res


def grava(a, tipo, k):
    pasta = os.path.join(et.ORIG, SK[k]) if tipo == "original" else os.path.join(BUILD, f"runner_{k}")
    for _ in range(3):
        p = et.sh(["arduino-cli", "upload", "-p", a.porta, "-b", a.fqbn, "--input-dir",
                   os.path.join(BUILD, f"{tipo}_{k}_out"), pasta], encoding="utf-8", errors="replace")
        if p.returncode == 0:
            time.sleep(2)
            return
        time.sleep(3)
    raise SystemExit("falha ao gravar a placa: " + p.stdout + p.stderr)


# ============================================================ comunicacao com o runner
class Placa:
    def __init__(self, a, k):
        import serial
        grava(a, "runner", k)
        self.s = serial.Serial(a.porta, 115200, timeout=60)
        time.sleep(0.5)
        self.s.reset_input_buffer()
        self.s.write(b"\n")
        self.linha()
        self.info = self.cmd("I")
        if SK[k] not in self.info:
            raise SystemExit("runner inesperado: " + self.info)

    def linha(self):
        l = self.s.readline()
        if not l.endswith(b"\n"):
            raise RuntimeError(f"tempo esgotado na serial: {l!r}")
        return l.decode("utf-8", errors="replace").strip()

    def cmd(self, c):
        self.s.write((c + "\n").encode())
        return self.linha()

    def envia(self, letra, v):
        for i in range(0, len(v), 32):
            r = self.cmd(f"{letra} {i} " + " ".join(map(str, v[i:i + 32].tolist())))
            if r != "K":
                raise RuntimeError("resposta inesperada: " + r)

    def ate(self, prefixo):
        while True:
            l = self.linha()
            if l.startswith(prefixo):
                return l.split()

    def roda(self, x, n=None):
        """Envia x, roda o nucleo original e devolve Xr, Xi (float32 exatos), us, ciclos."""
        n = n or len(x)
        self.envia("X", x)
        self.s.write(f"R {n}\n".encode())
        o = self.ate("OUT")
        m = int(o[1])
        r, i = ([int(v, 16) for v in self.linha().split()] for _ in range(2))
        if int(self.ate("END")[1]) != fnv(r + i) or len(r) != m or (n == len(x) and int(o[4]) != fnv(x)):
            raise RuntimeError("erro de transmissao (soma de verificacao)")
        f = lambda v: np.array(v, np.uint32).view(np.float32)
        return f(r), f(i), int(o[2]), int(o[3])

    def bench(self, x, n, reps):
        self.envia("X", x)
        self.s.write(f"B {n} {reps}\n".encode())
        v = []
        while True:
            l = self.linha().split()
            if l[:1] == ["END"]:
                return v
            if l[:1] == ["BENCH"]:
                v.append((int(l[2]), int(l[3])))

    def texto(self, c):
        self.s.write((c + "\n").encode())
        self.ate("<<SERIAL")
        t = []
        while True:
            l = self.s.readline().decode("utf-8", errors="replace")
            if l.startswith("SERIAL>>"):
                return "".join(t).replace("\r", "")
            if not l:
                raise RuntimeError("tempo esgotado na serial")
            t.append(l)

    def adc(self, v):
        self.envia("A", v)
        if int(self.cmd(f"L {len(v)}").split()[1]) != fnv(v):
            raise RuntimeError("erro de transmissao do sinal do ADC")

    def fecha(self):
        self.s.close()


# ============================================================ 3. sketches originais
def captura_original(a, k, logs):
    import serial
    grava(a, "original", k)
    s = serial.Serial(a.porta, 115200, timeout=0.2)
    s.reset_input_buffer()
    dados, t0, t1, n0 = bytearray(), None, None, 0
    fim = time.time() + SEGUNDOS[k]
    while time.time() < fim:
        b = s.read(max(1, s.in_waiting))
        if b:
            dados += b
            t1 = time.perf_counter()
            if t0 is None:
                t0, n0 = t1, len(dados)
    s.close()
    txt = dados.decode("utf-8", errors="replace").replace("\r", "")
    with open(os.path.join(logs, SK[k] + "_placa.txt"), "w", encoding="utf-8", newline="\n") as f:
        f.write(txt)
    return txt, t1 - t0, dados[n0:].decode("utf-8", errors="replace")


def teste_sketches(a, logs):
    print("[3] Sketches 100 % originais na placa (ADC, esperas e relogio reais)")
    res = {}
    for k in SK:
        txt, dur, resto = captura_original(a, k, logs)
        if k in ("03", "04", "05"):
            txt = txt[:txt.rfind("\n") + 1]  # descarta linha cortada no fim da captura
            ciclos = sp.parse_dft_fft(txt)
            comp = [c for c in ciclos if c["Xi"] is not None]
            if not comp:
                raise SystemExit(f"{k}: nenhum ciclo completo no log")
            r = et.valida_log_dft_fft("Piscando o LED\n".join(
                [p for p in re.split(r"Piscando o LED[^\n]*\n", txt) if re.search("Imagin.*\\].*", p, re.S)][-1:]), k)
            t = {}
            for c in ciclos:
                for n, v in c["tempos"].items():
                    t.setdefault(n, []).append(v)
            r["tempos_us"] = t
            r["ciclos_loop_completos"] = len(comp)
            m = r["validacao_numpy_fft"]
            print(f"    {SK[k]} N={r['N_funcional']} ciclos completos={len(comp)} "
                  f"erro rel={m['erro_rel_max']:.2e} SNR={m['snr_db']:.1f} dB aprovado={m['aprovado']}")
        elif k == "06":
            y = sp.parse_media_movel(txt)[1:-1]  # 1a e ultima podem vir cortadas
            n = len(re.findall(r"\d+", resto))
            r = {"amostras": len(y), "min": int(y.min()), "max": int(y.max()), "media": float(y.mean()),
                 "desvio": float(y.std()), "taxa_amostras_s": n / dur, "entrada": a.entrada_a0}
            print(f"    {SK[k]}: {len(y)} amostras, y em [{r['min']}, {r['max']}], "
                  f"taxa real = {r['taxa_amostras_s']:.1f} amostras/s (A0: {a.entrada_a0})")
        else:
            t = sp.parse_media_movel_tempo(txt)[1:-1]
            r = {"tempos_100k_us": t.tolist(), "mediana": float(np.median(t))}
            print(f"    {SK[k]}: {len(t)} medicoes, mediana {r['mediana']:.0f} us (livro {et.LIVRO['R4_mm_100k']})")
        res[k] = r
    return res


# ============================================================ 4/5. nucleos DFT/FFT
def teste_nucleos(a, emulado):
    num, lim, tempo, cosf, setups, info = [], [], {}, [], {}, {}
    em = {(l["algoritmo"], l["N"], l["sinal"]): l["vs_numpy_fft"] for l in emulado["numerico"]
          if l["plataforma"] == "cortex_m4"}
    for k, Ns in TAMANHOS.items():
        p = Placa(a, k)
        info[k] = p.info
        print(f"[4] {et.NOMES[k]}: validacao contra NumPy |", p.info)
        setups[k] = p.texto("S").strip()
        for N in Ns:
            for nome, x in et.sinais_teste(N).items():
                xr, xi, us, cic = p.roda(x)
                X = xr.astype(np.float64) + 1j * xi.astype(np.float64)
                ref = np.fft.fft(x.astype(np.float64))
                m = et.metricas(X, ref, x)
                e = em[(k, N, nome)]
                num.append({"algoritmo": k, "N": N, "sinal": nome, "plataforma": "placa_uno_r4",
                            "vs_numpy_fft": m, "vs_numpy_dft": et.metricas(X, et.dft_numpy(x), x),
                            "tempo_us": us, "ciclos": cic, "emulado_erro_rel_max": e["erro_rel_max"],
                            "emulado_snr_db": e["snr_db"],
                            "numpy_fft_float32_erro_rel": float(
                                np.max(np.abs(np.fft.fft(x.astype(np.float32)) - ref)) / np.max(np.abs(ref)))})
        sel = [l for l in num if l["algoritmo"] == k]
        print(f"    {sum(l['vs_numpy_fft']['aprovado'] for l in sel)}/{len(sel)} aprovados; pior erro rel = "
              f"{max(l['vs_numpy_fft']['erro_rel_max'] for l in sel):.2e}")
        if k == "05":
            print("[4b] FFT: comportamento fora da faixa de projeto")
            for N in (8, 48, 96, 2048):
                x = np.random.default_rng(N).integers(-2048, 2048, N).astype(np.int32)
                xr, xi, _, _ = p.roda(x[:1048], N)
                r = {"N": N, "saida_nao_calculada": bool(np.all(np.isnan(xr)))}
                if not r["saida_nao_calculada"]:
                    X, ref = xr + 1j * xi.astype(np.float64), np.fft.fft(x)
                    r["erro_rel_max"] = float(np.max(np.abs(X - ref)) / np.max(np.abs(ref)))
                lim.append(r)
                print("   ", r)
        print("[5] Tempo e ciclos reais")
        tempo[k] = []
        instr = {t["N"]: t["instrucoes"] for t in emulado["instrucoes_cortex_m4"]["nucleos"][k]}
        livro = et.LIVRO[{"03": "R4_dft", "04": "R4_dft_ot", "05": "R4_fft"}[k]]
        for N in Ns:
            x = et.senoides_livro(N, 1048) if k == "05" else et.prng_livro(N)
            v = p.bench(x, N, 3 if N * N > 60000 and k == "03" else 5)
            us, cic = float(np.median([i[0] for i in v])), float(np.median([i[1] for i in v]))
            tempo[k].append({"N": N, "us": us, "ciclos": cic, "medidas_us": [i[0] for i in v],
                             "livro_us": livro.get(N), "instrucoes_emuladas": instr[N],
                             "ciclos_por_instr": cic / instr[N]})
            print(f"    N={N:4d} {us:>10.0f} us  {cic:>12.0f} ciclos  livro={livro.get(N)}  "
                  f"ciclos/instr={cic / instr[N]:.2f}")
        if k == "03":
            print("[5b] Ciclos por cosf(x)+sinf(x)")
            p.s.write(b"C\n")
            while True:
                l = p.linha().split()
                if l[0] == "END":
                    break
                cosf.append({"x": float(l[1]), "ciclos": float(l[2])})
            print("    " + "  ".join(f"{c['x']:g}:{c['ciclos']:.0f}" for c in cosf))
        p.fecha()
    return num, lim, tempo, cosf, setups, info


# ============================================================ 6/7. Media Movel
def roda_mm(p, x):
    p.cmd("Z")
    p.adc(x)
    txt = p.texto(f"G {len(x)}")
    y = sp.parse_media_movel(txt)
    if len(y) != len(x):
        raise RuntimeError(f"media movel: {len(y)} saidas para {len(x)} entradas")
    return y, txt


def teste_media_movel(a, logs):
    print("[6] Media Movel (06): exatidao e resposta em frequencia")
    p = Placa(a, "06")
    cab = p.texto("S")
    x = et.sinal_mm()
    y, txt = roda_mm(p, x)
    with open(os.path.join(logs, "06_filtro_media_movel_sinal_teste.txt"), "w", encoding="utf-8", newline="\n") as f:
        f.write(cab + txt)
    ref_int, ref_float = et.referencias_mm(x)
    e = (y - ref_float)[8:]
    r = {"amostras": len(y), "identico_referencia_inteira": bool(np.array_equal(y, ref_int)),
         "erro_vs_numpy_ideal": {"medio": float(e.mean()), "min": float(e.min()), "max": float(e.max()),
                                 "rms": float(np.sqrt(np.mean(e ** 2)))},
         "x": x.tolist(), "y": y.tolist(), "ref_float": ref_float.tolist()}
    print(f"    {len(y)} amostras, identico a numpy (inteira) = {r['identico_referencia_inteira']}, "
          f"erro medio vs ideal {e.mean():.2f} LSB [{e.min():.2f}, {e.max():.2f}]")
    M, Nf = 8, 1024
    fs, med, hnp = [], [], []
    for kb in range(0, 513, 8):  # mesmas frequencias de executar_testes.py (sem as repetidas)
        xs = np.round(512 + 400 * np.cos(2 * np.pi * kb / Nf * np.arange(Nf + 64))).astype(np.int32)
        ys = roda_mm(p, xs)[0][64:].astype(np.float64)
        xr = xs[64:].astype(np.float64)
        yn = np.convolve(xs.astype(np.float64), np.ones(M) / M)[:len(xs)][64:]
        if kb == 0:
            g, gn = ys.mean() / xr.mean(), yn.mean() / xr.mean()
        else:
            X, Y, YN = (np.fft.rfft(v - v.mean()) for v in (xr, ys, yn))
            g, gn = abs(Y[kb]) / abs(X[kb]), abs(YN[kb]) / abs(X[kb])
        fs.append(kb / Nf)
        med.append(float(g))
        hnp.append(float(gn))
    f = np.array(fs)
    with np.errstate(divide="ignore", invalid="ignore"):
        teo = np.where(f == 0, 1.0, np.abs(np.sin(np.pi * f * M) / (M * np.sin(np.pi * f))))
    r["resposta_freq"] = {"f": fs, "medido_original": med, "numpy": hnp, "teorico": teo.tolist(),
                          "desvio_max_vs_teorico": float(np.max(np.abs(np.array(med) - teo)))}
    print(f"    resposta em frequencia: desvio max x teoria = {r['resposta_freq']['desvio_max_vs_teorico']:.4f}")
    p.fecha()

    print("[7] Media Movel (07): 100 mil passagens, entrada constante 700")
    p = Placa(a, "07")
    cab = p.texto("S")
    p.cmd("Z")
    p.adc(np.array([700]))
    txt = cab + p.texto("G 15")
    with open(os.path.join(logs, "07_media_movel_tempo_sinal_teste.txt"), "w", encoding="utf-8", newline="\n") as fo:
        fo.write(txt)
    t = sp.parse_media_movel_tempo(txt)
    t7 = {"tempos_100k_us": t.tolist(), "mediana": float(np.median(t)),
          "y_final": int(p.cmd("Y").split()[1]), "y_esperado": 8 * (700 // 8)}
    print(f"    mediana {t7['mediana']:.0f} us, y final = {t7['y_final']} (esperado {t7['y_esperado']})")
    p.fecha()
    return r, t7


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--porta", default="COM5")
    ap.add_argument("--fqbn", default="arduino:renesas_uno:unor4wifi")
    ap.add_argument("--entrada-a0", default="nada conectado (entrada flutuante)",
                    help="o que esta ligado em A0 durante o sketch 06 original")
    ap.add_argument("--relatorio", metavar="PASTA")
    ap.add_argument("--posicionamento", metavar="PASTA")
    a = ap.parse_args()
    if a.relatorio:
        relatorio_placa.gera(a.relatorio)
        return
    if a.posicionamento:
        arq = os.path.join(a.posicionamento, "resultados.json")
        with open(arq, encoding="utf-8") as f:
            d = json.load(f)
        d["posicionamento"] = teste_posicionamento(a)
        with open(arq, "w", encoding="utf-8", newline="\n") as f:
            json.dump(d, f, indent=1, ensure_ascii=False)
        relatorio_placa.gera(a.posicionamento)
        return
    with open(os.path.join(et.RES, "resultados.json"), encoding="utf-8", errors="replace") as f:
        emulado = json.load(f)
    pasta = os.path.join(HIST, time.strftime("%Y-%m-%d_%H%M") + "_" + a.fqbn.split(":")[-1])
    logs = os.path.join(pasta, "logs_serial")
    os.makedirs(logs)
    os.makedirs(os.path.join(pasta, "figuras"))
    sys.stdout = Saida(os.path.join(pasta, "saida_console.txt"))
    inicio = time.strftime("%Y-%m-%d %H:%M")
    integ = integridade()
    comp = compila(a.fqbn)
    sketches = teste_sketches(a, logs)
    num, lim, tempo, cosf, setups, info = teste_nucleos(a, emulado)
    mm, mmt = teste_media_movel(a, logs)
    posic = teste_posicionamento(a)
    cores = json.loads(et.sh(["arduino-cli", "core", "list", "--json"], encoding="utf-8").stdout)
    core = next((c["installed_version"] for c in cores.get("platforms", []) if c["id"] == "arduino:renesas_uno"), "?")
    amb = {"data": inicio, "fim": time.strftime("%Y-%m-%d %H:%M"), "fqbn": a.fqbn, "core": core,
           "arduino_cli": et.sh(["arduino-cli", "version"]).stdout.strip(), "placa": info,
           "python": platform.python_version(), "numpy": np.__version__, "so": platform.platform()}
    saida = {"ambiente": amb, "integridade": integ, "compilacao": comp, "livro": et.LIVRO,
             "criterio_erro_rel": et.CRITERIO_ERRO_REL, "sketches": sketches, "setup": setups, "numerico": num,
             "limites_fft": lim, "tempo": tempo, "custo_cosf": cosf, "posicionamento": posic, "media_movel": mm, "media_movel_tempo": mmt}
    with open(os.path.join(pasta, "resultados.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(saida, f, indent=1, ensure_ascii=False, default=lambda o: o.item() if hasattr(o, "item") else str(o))
    relatorio_placa.gera(pasta)
    print("[9] Resultados em", os.path.relpath(pasta, AQUI))


if __name__ == "__main__":
    main()
