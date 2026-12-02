#!/usr/bin/env python3
"""Testes dos codigos ORIGINAIS do livro "DSP para Comunidade Maker"
(P. Molinari Neto, 2025) - DFT basica (03), DFT otimizada (04),
FFT bit-reverse (05), Media Movel (06) e tempo da Media Movel (07).

O que este script faz
  1. Integridade: confere (SHA-256 + git) que os .ino originais nao foram
     alterados. Os testes INCLUEM os .ino diretamente (#include), sem copia.
  2. Funcionamento: compila e executa os sketches completos (setup + loop)
     em duas plataformas:
       - PC x86-64 (g++), com emulacao minima da API Arduino;
       - Cortex-M4F emulado (QEMU mps2-an386, arm-none-eabi-g++ -Os,
         FPU de precisao simples e newlib), mesmo nucleo do UNO R4.
  3. Validacao numerica: compara as saidas com numpy.fft.fft e com uma DFT
     direta escrita em NumPy (produto matricial), para varios sinais e N.
  4. Tempo de execucao: mede no PC os nucleos originais, numpy.fft.fft e a
     DFT NumPy; compara com as medicoes do livro no UNO R4 / R3.

Uso:  python3 executar_testes.py            (gera resultados/ e figuras)
      python3 executar_testes.py --sem-arm  (pula o Cortex-M4 emulado)
"""
import argparse
import ctypes
import hashlib
import json
import os
import platform
import shutil
import subprocess
import sys
import time

import numpy as np

import serial_parser as sp

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.abspath(os.path.join(AQUI, "..", ".."))
ORIG = os.path.join(RAIZ, "arduino", "dsp_maker_codigos_originais")
BUILD = os.path.join(AQUI, "build")
RES = os.path.join(AQUI, "resultados")
FIG = os.path.join(RES, "figuras")
LOGS = os.path.join(RES, "logs_serial")

SKETCHES = {
    "03": "03_dft_basica",
    "04": "04_dft_otimizada",
    "05": "05_fft_bitreverse",
    "06": "06_filtro_media_movel",
    "07": "07_media_movel_tempo",
}
NUCLEOS = {"03": "dsp_dft_basic", "04": "dsp_dft_opt", "05": "dsp_FFT_br"}
NOMES = {"03": "DFT basica (03)", "04": "DFT otimizada (04)", "05": "FFT bit-reverse (05)"}

# Medicoes publicadas no livro (microssegundos) - Cap. III, IV e V
LIVRO = {
    "R3_dft": {8: 16284, 16: 66572, 32: 268432, 64: 1083788, 128: 4377880},
    "R4_dft": {8: 662, 16: 2803, 32: 11430, 64: 104650, 128: 815569, 256: 4598355, 512: 22185840},
    "R4_dft_ot": {8: 445, 16: 1837, 32: 7415, 64: 29732, 128: 119029, 256: 476180, 512: 1904580},
    "R4_fft": {32: 3340, 64: 6825, 128: 14009, 256: 28779, 512: 59129, 1024: 121460},
    "R3_mm_100k": 161430,
    "R4_mm_100k": 18385,
}

CRITERIO_ERRO_REL = 1e-3  # aprovado se erro maximo < 0,1 % do pico do espectro

# Paleta de referencia (validada para daltonismo nos pares adjacentes)
COR = {"azul": "#257de0", "laranja": "#f47230", "agua": "#00b894", "amarelo": "#f2a600",
       "magenta": "#ee7fac", "verde": "#008a17", "violeta": "#6a4ce2", "cinza": "#8c8c8c"}
TXT, TXT2, GRADE = "#191919", "#666666", "#e6e6e6"

CPU_ARM = ["-mcpu=cortex-m4", "-mthumb", "-mfloat-abi=hard", "-mfpu=fpv4-sp-d16"]


# ============================================================ utilidades
def sh(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, **kw)


def sha256(caminho):
    with open(caminho, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def ptr(a):
    return a.ctypes.data_as(ctypes.c_void_p)


def prng_livro(n, semente=1):
    """Mesma sequencia gerada em loop() dos sketches 03/04 (LCG a=75, c=74, m=65537)."""
    x = np.empty(n, dtype=np.int32)
    v = (75 * semente + 74) % 65537
    for i in range(n):
        x[i] = v
        v = (75 * v + 74) % 65537
    return x


def senoides_livro(n, n_total=None):
    """Sinal de teste do sketch 05: 3 senoides somadas com truncamento int()."""
    n_total = n_total or n
    x = np.zeros(n, dtype=np.int64)
    k = np.arange(n, dtype=np.float32)
    for amp, freq, fase in ((20.0, 10.0, 1.5707963268), (50.0, 5.0, -1.0), (5.0, 35.0, -2.0)):
        kk = np.float32(6.283185307) * np.float32(freq) / np.float32(n_total)
        v = np.float32(amp) * np.sin((kk * k + np.float32(fase)).astype(np.float32))
        x += np.trunc(v).astype(np.int64)
    return x.astype(np.int32)


def sinais_teste(n):
    rng = np.random.default_rng(2025 + n)
    t = np.arange(n)
    imp = np.zeros(n, np.int32)
    imp[0] = 1000
    return {
        "prng_livro": prng_livro(n),
        "senoides_livro": senoides_livro(n),
        "impulso": imp,
        "dc": np.full(n, 1000, np.int32),
        "cosseno_bin3": np.round(1000 * np.cos(2 * np.pi * 3 * t / n)).astype(np.int32),
        "adc_12bits": rng.integers(0, 4096, n).astype(np.int32),
        "ruido_bipolar": rng.integers(-2048, 2048, n).astype(np.int32),
    }


def dft_numpy(x, dtype=np.complex128):
    """DFT direta em NumPy: X = W x, W[k,n] = exp(-j 2 pi k n / N)."""
    n = len(x)
    idx = np.arange(n)
    w = np.exp(-2j * np.pi * np.outer(idx, idx) / n).astype(dtype)
    return w @ x.astype(dtype)


def metricas(X, ref, x):
    erro = X - ref
    pico = np.max(np.abs(ref))
    norma = np.linalg.norm(ref)
    finito = bool(np.all(np.isfinite(X)))
    out = {
        "finito": finito,
        "erro_abs_max": float(np.max(np.abs(erro))) if finito else float("nan"),
        "erro_rel_max": float(np.max(np.abs(erro)) / pico) if finito else float("nan"),
        "snr_db": float(20 * np.log10(norma / max(np.linalg.norm(erro), 1e-300))) if finito else float("nan"),
    }
    if finito:
        xr = np.fft.ifft(X).real
        out["reconstrucao_erro_max"] = float(np.max(np.abs(xr - x)))
    out["aprovado"] = bool(finito and out["erro_rel_max"] < CRITERIO_ERRO_REL)
    return out


def mediana_tempo(fn, minimo_s=0.15, repeticoes=5):
    """Mede o tempo medio por chamada (segundos), mediana de varias rodadas."""
    fn()
    reps = 1
    while True:
        t = time.perf_counter()
        for _ in range(reps):
            fn()
        dt = time.perf_counter() - t
        if dt > minimo_s / repeticoes or reps > 1e6:
            break
        reps *= 4
    amostras = []
    for _ in range(repeticoes):
        t = time.perf_counter()
        for _ in range(reps):
            fn()
        amostras.append((time.perf_counter() - t) / reps)
    return float(np.median(amostras))


# ============================================================ 1. integridade e compilacao
def integridade():
    print("[1] Integridade dos codigos originais")
    r = {"arquivos": {}}
    for k, nome in SKETCHES.items():
        caminho = os.path.join(ORIG, nome, nome + ".ino")
        r["arquivos"][nome + ".ino"] = sha256(caminho)
    st = sh(["git", "status", "--porcelain", "--", ORIG], cwd=RAIZ)
    r["git_alteracoes"] = st.stdout.strip()
    r["git_commit"] = sh(["git", "rev-parse", "HEAD"], cwd=RAIZ).stdout.strip()
    r["inalterados"] = st.returncode == 0 and st.stdout.strip() == ""
    print("    originais inalterados no git:", r["inalterados"])
    return r


def compila_pc():
    print("[2] Compilando no PC (g++ -Os, mesmo nivel de otimizacao do core Arduino)")
    os.makedirs(BUILD, exist_ok=True)
    avisos, libs = {}, {}
    for k in SKETCHES:
        so = os.path.join(BUILD, f"lib_{k}.so")
        p = sh(["g++", "-std=c++17", "-Os", "-Wall", "-Wextra", "-shared", "-fPIC",
                "-I", os.path.join(AQUI, "harness", "shim"),
                os.path.join(AQUI, "harness", f"w_{k}.cpp"), "-o", so])
        if p.returncode != 0:
            print(p.stderr)
            raise SystemExit(f"falha ao compilar {k}")
        avisos[k] = [l.split("warning: ")[1] for l in p.stderr.splitlines() if "warning:" in l]
        libs[k] = ctypes.CDLL(so)
        if hasattr(libs[k], "t_run"):
            libs[k].t_run.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int]
        if hasattr(libs[k], "t_bench"):
            libs[k].t_bench.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_int]
            libs[k].t_bench.restype = ctypes.c_double
        libs[k].shim_serial_len.restype = ctypes.c_long
        print(f"    {SKETCHES[k]}: ok, avisos: {avisos[k] or 'nenhum'}")
    return libs, avisos, sh(["g++", "--version"]).stdout.splitlines()[0]


def compila_arm():
    if not shutil.which("arm-none-eabi-g++") or not shutil.which("qemu-system-arm"):
        print("[2b] toolchain ARM/QEMU ausente - pulando Cortex-M4")
        return None
    print("[2b] Compilando para Cortex-M4F (arm-none-eabi-g++ -Os, FPU simples, newlib)")
    d = os.path.join(BUILD, "arm")
    os.makedirs(d, exist_ok=True)
    h = os.path.join(AQUI, "harness")
    sh(["arm-none-eabi-gcc", *CPU_ARM, "-Os", "-c", os.path.join(h, "arm", "startup.c"),
        "-o", os.path.join(d, "startup.o")])
    elfs, tamanhos = {}, {}
    for k, nome in SKETCHES.items():
        extra = [f"-DNUCLEO={NUCLEOS[k]}"] if k in NUCLEOS else ["-DMEDIA_MOVEL"]
        elf = os.path.join(d, f"t{k}.elf")
        p = sh(["arm-none-eabi-g++", *CPU_ARM, "-Os", "-std=gnu++17", "-DSHIM_ARM",
                "-I", os.path.join(h, "shim"), f'-DSKETCH="{os.path.join(ORIG, nome, nome + ".ino")}"',
                *extra, os.path.join(h, "arm", "runner_arm.cpp"), os.path.join(d, "startup.o"),
                "-T", os.path.join(h, "arm", "link.ld"), "--specs=rdimon.specs", "-lm", "-o", elf])
        if p.returncode != 0:
            print(p.stderr)
            raise SystemExit(f"falha ARM {k}")
        elfs[k] = elf
    versao = sh(["arm-none-eabi-gcc", "--version"]).stdout.splitlines()[0]
    qemu = sh(["qemu-system-arm", "--version"]).stdout.splitlines()[0]
    print("    ok:", versao, "|", qemu)
    return {"elfs": elfs, "gcc": versao, "qemu": qemu, "dir": d}


def roda_arm(arm, k, comandos, timeout=900, icount=False):
    """Executa o sketch k no Cortex-M4 emulado com a lista de comandos.
    icount=True: modo deterministico do QEMU (1 instrucao = 1 ns virtual),
    usado para contar instrucoes executadas."""
    d = arm["dir"]
    with open(os.path.join(d, "entrada_arm.txt"), "w") as f:
        f.write("\n".join(comandos) + "\n")
    saida = os.path.join(d, "saida_arm.txt")
    if os.path.exists(saida):
        os.remove(saida)
    p = sh(["qemu-system-arm", "-M", "mps2-an386", "-nographic",
            "-semihosting-config", "enable=on,target=native",
            *(["-icount", "shift=0,sleep=off"] if icount else []), "-kernel", arm["elfs"][k]],
           cwd=d, timeout=timeout)
    if not os.path.exists(saida):
        raise SystemExit(f"QEMU sem saida para {k}: {p.stdout} {p.stderr}")
    with open(saida, encoding="utf-8", errors="replace") as f:
        txt = f.read()
    outs, seriais = [], []
    linhas = txt.split("\n")
    i = 0
    info = linhas[0]
    while i < len(linhas):
        l = linhas[i]
        if l.startswith("OUT "):
            r = np.array([int(v, 16) for v in linhas[i + 1].split()], dtype=np.uint32).view(np.float32)
            im = np.array([int(v, 16) for v in linhas[i + 2].split()], dtype=np.uint32).view(np.float32)
            outs.append((r, im))
            i += 3
            continue
        if l.startswith("SERIAL "):
            j = linhas.index("ENDSERIAL", i)
            seriais.append("\n".join(linhas[i + 1:j]))
            i = j + 1
            continue
        i += 1
    extras = [l.split() for l in linhas if l.split()[:1] and l.split()[0] in ("BENCH", "BLOOP", "CALIB")]
    return outs, seriais, info, extras


# ============================================================ helpers PC
def roda_pc(lib, x):
    n = len(x)
    xr = np.full(n, np.nan, np.float32)
    xi = np.full(n, np.nan, np.float32)
    lib.t_run(ptr(np.ascontiguousarray(x, np.int32)), ptr(xr), ptr(xi), n)
    return xr, xi


def serial_pc(lib):
    n = lib.shim_serial_len()
    buf = ctypes.create_string_buffer(n + 1)
    lib.shim_serial_read(buf, n + 1)
    lib.shim_serial_clear()
    return buf.value.decode("utf-8", errors="replace")


# ============================================================ 3. DFT/FFT: execucao dos sketches
def valida_log_dft_fft(texto, k):
    ciclos = sp.parse_dft_fft(texto)
    c = ciclos[-1]
    x = c["x"].astype(np.int64)
    X = c["Xr"] + 1j * c["Xi"]
    ref = np.fft.fft(x)
    m = metricas(X, ref, x)
    return {
        "tempos_impressos_us": c["tempos"],
        "N_funcional": c["N"],
        "valores_lidos": [len(c["x"]), len(c["Xr"]), len(c["Xi"])],
        "tokens_invalidos(nan/inf/ovf)": c["tokens_invalidos"],
        "validacao_numpy_fft": m,
        "x": x.tolist(), "Xr": c["Xr"].tolist(), "Xi": c["Xi"].tolist(),
    }


def teste_sketches_dft_fft(libs, arm):
    print("[3] Execucao completa dos sketches 03/04/05 (setup + 1 volta de loop)")
    res = {}
    for k in ("03", "04", "05"):
        lib = libs[k]
        lib.shim_serial_clear()
        lib.t_setup()
        lib.t_loop()
        txt = serial_pc(lib)
        with open(os.path.join(LOGS, f"{SKETCHES[k]}_pc.txt"), "w", encoding="utf-8") as f:
            f.write(txt)
        res[k] = {"pc": valida_log_dft_fft(txt, k)}
        if arm:
            _, seriais, _, _ = roda_arm(arm, k, ["LOOP 1"])
            with open(os.path.join(LOGS, f"{SKETCHES[k]}_cortex_m4.txt"), "w", encoding="utf-8") as f:
                f.write("# Saida serial do sketch original no Cortex-M4F emulado (QEMU).\n"
                        "# ATENCAO: os tempos impressos vem do relogio do emulador e NAO\n"
                        "# representam a placa; ver a contagem de instrucoes no relatorio.\n")
                f.write(seriais[0])
            res[k]["cortex_m4"] = valida_log_dft_fft(seriais[0], k)
        for plat, r in res[k].items():
            m = r["validacao_numpy_fft"]
            print(f"    {SKETCHES[k]} [{plat}] N={r['N_funcional']} tempos p/ N={list(r['tempos_impressos_us'])} "
                  f"erro rel={m['erro_rel_max']:.2e} aprovado={m['aprovado']}")
    return res


# ============================================================ 4. DFT/FFT: validacao numerica
def teste_numerico(libs, arm):
    print("[4] Validacao numerica contra NumPy (FFT e DFT direta)")
    tamanhos = {"03": [8, 16, 32, 64, 128, 256, 512], "04": [8, 16, 32, 64, 128, 256, 512],
                "05": [16, 32, 64, 128, 256, 512, 1024]}
    linhas = []
    casos_arm = {k: [] for k in tamanhos}
    for k, Ns in tamanhos.items():
        for N in Ns:
            for nome, x in sinais_teste(N).items():
                xr, xi = roda_pc(libs[k], x)
                X = xr.astype(np.float64) + 1j * xi.astype(np.float64)
                ref_fft = np.fft.fft(x.astype(np.float64))
                ref_dft = dft_numpy(x)
                piso32 = np.fft.fft(x.astype(np.float32))  # numpy em precisao simples
                l = {"algoritmo": k, "N": N, "sinal": nome, "plataforma": "pc",
                     "vs_numpy_fft": metricas(X, ref_fft, x),
                     "vs_numpy_dft": metricas(X, ref_dft, x),
                     "numpy_fft_float32_erro_rel": float(np.max(np.abs(piso32 - ref_fft)) / np.max(np.abs(ref_fft))),
                     "numpy_dft_vs_fft_erro_rel": float(np.max(np.abs(ref_dft - ref_fft)) / np.max(np.abs(ref_fft)))}
                linhas.append(l)
                casos_arm[k].append((N, nome, x, X))
    if arm:
        for k, casos in casos_arm.items():
            cmds = []
            for N, nome, x, _ in casos:
                cmds.append(f"RUN {N}")
                cmds.append(" ".join(map(str, x.tolist())))
            outs, _, info, _ = roda_arm(arm, k, cmds)
            for (N, nome, x, Xpc), (r, im) in zip(casos, outs):
                X = r.astype(np.float64) + 1j * im.astype(np.float64)
                ref_fft = np.fft.fft(x.astype(np.float64))
                linhas.append({"algoritmo": k, "N": N, "sinal": nome, "plataforma": "cortex_m4",
                               "vs_numpy_fft": metricas(X, ref_fft, x),
                               "vs_numpy_dft": metricas(X, dft_numpy(x), x),
                               "diferenca_vs_pc_rel": float(np.max(np.abs(X - Xpc)) / np.max(np.abs(ref_fft))),
                               "bits_identicos_pc": bool(np.array_equal(X, Xpc))})
        print("    Cortex-M4:", info)
    for k in tamanhos:
        for plat in ("pc", "cortex_m4"):
            sel = [l for l in linhas if l["algoritmo"] == k and l["plataforma"] == plat]
            if not sel:
                continue
            ok = sum(l["vs_numpy_fft"]["aprovado"] for l in sel)
            pior = max(l["vs_numpy_fft"]["erro_rel_max"] for l in sel)
            print(f"    {NOMES[k]:22s} [{plat:9s}] {ok}/{len(sel)} casos aprovados; pior erro rel = {pior:.2e}")
    return linhas


def teste_limites_fft(libs, arm):
    """Comportamento da FFT original fora da faixa projetada (N=16..1024, potencia de 2)."""
    print("[4b] FFT: comportamento fora da faixa de projeto")
    res = []
    for N in (8, 48, 96, 2048):
        x = np.random.default_rng(N).integers(-2048, 2048, N).astype(np.int32)
        xr, xi = roda_pc(libs["05"], x)
        X = xr + 1j * xi.astype(np.float64)
        inalterado = bool(np.all(np.isnan(xr)))
        ref = np.fft.fft(x)
        r = {"N": N, "saida_nao_calculada": inalterado}
        if not inalterado:
            r["erro_rel_max"] = float(np.max(np.abs(X - ref)) / np.max(np.abs(ref)))
        res.append(r)
        print("   ", r)
    return res


# ============================================================ 5. tempo de execucao (PC)
def teste_tempo_dft_fft(libs):
    print("[5] Tempo de execucao no PC (mediana de 5 rodadas)")
    tab = []
    for N in (8, 16, 32, 64, 128, 256, 512, 1024):
        x = prng_livro(N) if N <= 512 else senoides_livro(N)
        xf = x.astype(np.float64)
        l = {"N": N}
        for k in ("03", "04", "05"):
            if (k != "05" and N > 512) or (k == "05" and N < 16):
                continue
            xc = np.ascontiguousarray(x, np.int32)
            reps = max(3, int(2e7 / (N * N if k != "05" else N * 64)))
            l[k] = np.median([libs[k].t_bench(ptr(xc), N, reps) for _ in range(5)]) / 1e3  # us
        l["numpy_fft"] = mediana_tempo(lambda: np.fft.fft(xf)) * 1e6
        l["numpy_dft"] = mediana_tempo(lambda: dft_numpy(xf)) * 1e6
        tab.append(l)
        print("    N=%4d " % N + " ".join(f"{c}={l[c]:.2f}us" for c in l if c != "N"))
    return tab


# ============================================================ 5b. instrucoes no Cortex-M4
def teste_instrucoes_arm(arm):
    """Conta instrucoes executadas pelos nucleos originais no Cortex-M4F emulado
    e compara com os tempos medidos no livro (UNO R4 a 48 MHz)."""
    if not arm:
        return None
    print("[5b] Instrucoes executadas no Cortex-M4F (QEMU -icount, deterministico)")
    _, _, _, cal = roda_arm(arm, "04", ["CALIB 1000000", "CALIB 3000000"], icount=True)
    t1, t3 = int(cal[0][1]), int(cal[1][1])
    instr_por_tick = (2 * 3000000 - 2 * 1000000) / (t3 - t1)
    print(f"    calibracao: {instr_por_tick:.3f} instrucoes por tick do timer")
    r = {"instr_por_tick": instr_por_tick, "f_clock_R4_hz": 48e6, "nucleos": {}}
    planos = {"03": ([8, 16, 32, 64, 128, 256, 512], prng_livro, "R4_dft"),
              "04": ([8, 16, 32, 64, 128, 256, 512], prng_livro, "R4_dft_ot"),
              "05": ([16, 32, 64, 128, 256, 512, 1024], lambda n: senoides_livro(n, 1048), "R4_fft")}
    for k, (Ns, sinal, chave) in planos.items():
        cmds = []
        for N in Ns:
            cmds += [f"BENCH {N}", " ".join(map(str, sinal(N).tolist()))]
        _, _, _, ext = roda_arm(arm, k, cmds, icount=True)
        tab = []
        for e in ext:
            N, instr = int(e[1]), int(e[2]) * instr_por_tick
            livro = LIVRO[chave].get(N)
            tab.append({"N": N, "instrucoes": instr, "instr_por_N2": instr / N / N,
                        "livro_R4_us": livro,
                        "ciclos_por_instr_implicito": (livro * 48 / instr) if livro else None})
        r["nucleos"][k] = tab
        cpis = [t["ciclos_por_instr_implicito"] for t in tab if t["ciclos_por_instr_implicito"]]
        print(f"    {NOMES[k]:22s} instr(N max)={tab[-1]['instrucoes']:.3g}  ciclos/instr implicito "
              f"(livro) = {min(cpis):.2f} a {max(cpis):.2f}")
    _, _, _, ext = roda_arm(arm, "07", ["RESET", "ADC 1", "700", "BLOOP 1", "BLOOP 1", "BLOOP 1"], icount=True)
    instr_loop = float(np.median([int(e[2]) for e in ext])) * instr_por_tick
    r["mm_instr_por_loop"] = instr_loop
    r["mm_instr_por_passagem"] = instr_loop / 1e5
    r["mm_ciclos_livro_por_passagem"] = LIVRO["R4_mm_100k"] * 48 / 1e5
    print(f"    Media Movel (07): {r['mm_instr_por_passagem']:.2f} instrucoes/passagem; livro: "
          f"{r['mm_ciclos_livro_por_passagem']:.2f} ciclos/passagem a 48 MHz")
    return r


# ============================================================ 6. Media Movel
def roda_mm_pc(lib, sinal):
    lib.t_reset()
    lib.shim_serial_clear()
    xa = np.ascontiguousarray(sinal, np.int32)
    lib.shim_set_adc(ptr(xa), len(xa))
    for _ in range(len(xa)):
        lib.t_loop()
    return sp.parse_media_movel(serial_pc(lib))


def sinal_mm(n=2048):
    """Sinal de ADC 10 bits (0..1023): senoide lenta + ruido + degrau."""
    rng = np.random.default_rng(42)
    t = np.arange(n)
    s = 400 + 150 * np.sin(2 * np.pi * 3 * t / 256) + rng.normal(0, 40, n)
    s[n // 2:] += 250
    return np.clip(np.round(s), 0, 1023).astype(np.int32)


def referencias_mm(x, M=8):
    ref_int = np.convolve(x // M, np.ones(M, np.int64))[: len(x)]          # mesma aritmetica inteira
    ref_float = np.convolve(x.astype(np.float64), np.ones(M) / M)[: len(x)]  # media movel ideal
    return ref_int, ref_float


def teste_media_movel(libs, arm):
    print("[6] Media Movel (06): exatidao e resposta em frequencia")
    lib = libs["06"]
    lib.shim_serial_clear()
    lib.t_setup()
    cab = serial_pc(lib)
    x = sinal_mm()
    y = roda_mm_pc(lib, x)
    ref_int, ref_float = referencias_mm(x)
    with open(os.path.join(LOGS, "06_filtro_media_movel_pc.txt"), "w") as f:
        f.write(cab + " ".join(map(str, y.tolist())))
    erro = y - ref_float
    r = {"amostras": int(len(y)),
         "pc_identico_referencia_inteira": bool(np.array_equal(y, ref_int)),
         "erro_vs_numpy_ideal": {"medio": float(np.mean(erro[8:])), "min": float(np.min(erro[8:])),
                                 "max": float(np.max(erro[8:])), "rms": float(np.sqrt(np.mean(erro[8:] ** 2)))},
         "x": x.tolist(), "y": y.tolist(), "ref_float": ref_float.tolist()}
    print(f"    PC: {len(y)} amostras, identico a numpy (aritmetica inteira) = {r['pc_identico_referencia_inteira']}, "
          f"erro vs media ideal: medio {r['erro_vs_numpy_ideal']['medio']:.2f} LSB "
          f"[{r['erro_vs_numpy_ideal']['min']:.2f}, {r['erro_vs_numpy_ideal']['max']:.2f}]")
    if arm:
        _, seriais, _, _ = roda_arm(arm, "06", ["RESET", f"ADC {len(x)}", " ".join(map(str, x.tolist())),
                                             f"LOOP {len(x)}"])
        ya = sp.parse_media_movel(seriais[0])
        with open(os.path.join(LOGS, "06_filtro_media_movel_cortex_m4.txt"), "w") as f:
            f.write(seriais[0])
        r["cortex_m4_identico_referencia_inteira"] = bool(np.array_equal(ya, ref_int))
        r["cortex_m4_identico_pc"] = bool(np.array_equal(ya, y))
        print(f"    Cortex-M4: identico a numpy (inteira) = {r['cortex_m4_identico_referencia_inteira']}, "
              f"identico ao PC = {r['cortex_m4_identico_pc']}")

    # resposta em frequencia: senoides puras atraves do codigo original
    M, Nf = 8, 1024
    freqs, h_med, h_np = [], [], []
    for kb in list(range(0, 513, 8)) + [128, 256, 384, 512]:
        f = kb / Nf
        t = np.arange(Nf + 64)
        xs = np.round(512 + 400 * np.cos(2 * np.pi * f * t)).astype(np.int32)
        ys = roda_mm_pc(lib, xs)[64:].astype(np.float64)
        xr = xs[64:].astype(np.float64)
        yn = np.convolve(xs.astype(np.float64), np.ones(M) / M)[: len(xs)][64:]
        if kb == 0:
            g, gn = ys.mean() / xr.mean(), yn.mean() / xr.mean()
        else:
            X, Y, YN = np.fft.rfft(xr - xr.mean()), np.fft.rfft(ys - ys.mean()), np.fft.rfft(yn - yn.mean())
            g, gn = abs(Y[kb]) / abs(X[kb]), abs(YN[kb]) / abs(X[kb])
        freqs.append(f)
        h_med.append(g)
        h_np.append(gn)
    o = np.argsort(freqs)
    freqs, h_med, h_np = np.array(freqs)[o], np.array(h_med)[o], np.array(h_np)[o]
    with np.errstate(divide="ignore", invalid="ignore"):
        h_teo = np.where(freqs == 0, 1.0, np.abs(np.sin(np.pi * freqs * M) / (M * np.sin(np.pi * freqs))))
    r["resposta_freq"] = {"f": freqs.tolist(), "medido_original": h_med.tolist(),
                          "numpy": h_np.tolist(), "teorico": h_teo.tolist(),
                          "desvio_max_vs_teorico": float(np.max(np.abs(h_med - h_teo))),
                          "desvio_max_numpy_vs_teorico": float(np.max(np.abs(h_np - h_teo)))}
    print(f"    resposta em frequencia: desvio max original x teoria = {r['resposta_freq']['desvio_max_vs_teorico']:.4f}")
    return r


def teste_media_movel_tempo(libs, arm):
    print("[7] Tempo da Media Movel (07): 100 mil passagens por medicao")
    lib = libs["07"]
    lib.shim_serial_clear()
    lib.t_setup()
    cab = serial_pc(lib)
    lib.t_reset()
    xa = np.array([700], np.int32)
    lib.shim_set_adc(ptr(xa), 1)
    for _ in range(15):
        lib.t_loop()
    txt = cab + serial_pc(lib)
    with open(os.path.join(LOGS, "07_media_movel_tempo_pc.txt"), "w") as f:
        f.write(txt)
    tempos = sp.parse_media_movel_tempo(txt)
    r = {"tempos_100k_us_pc": tempos.tolist(), "y_final": int(lib.t_get_y()), "y_esperado": 8 * (700 // 8)}
    r["mediana_100k_us_pc"] = float(np.median(tempos))
    r["ns_por_passagem_pc"] = r["mediana_100k_us_pc"] * 1e3 / 1e5
    if arm:
        _, seriais, _, _ = roda_arm(arm, "07", ["RESET", "ADC 1", "700", "LOOP 3"])
        r["cortex_m4_executou"] = len(sp.parse_media_movel_tempo(seriais[0])) == 3
    # NumPy: mesma operacao (media movel M=8) sobre 100 mil amostras
    x = np.full(100000, 700, np.int64)
    r["numpy_convolve_100k_us"] = mediana_tempo(lambda: np.convolve(x, np.ones(8) / 8)) * 1e6
    r["numpy_cumsum_100k_us"] = mediana_tempo(
        lambda: (lambda c: (c[8:] - c[:-8]) / 8)(np.cumsum(np.concatenate(([0], x))))) * 1e6

    def laco_python():
        xm, pos, y = [0] * 8, 0, 0
        for v in x[:10000].tolist():
            y -= xm[pos]
            xm[pos] = v // 8
            y += xm[pos]
            pos = 0 if pos == 7 else pos + 1
        return y
    r["python_puro_100k_us"] = mediana_tempo(laco_python, repeticoes=3) * 10 * 1e6
    print(f"    PC: {r['ns_por_passagem_pc']:.2f} ns/passagem (livro UNO R4: {LIVRO['R4_mm_100k'] / 1e5 * 1e3:.0f} ns), "
          f"y final = {r['y_final']} (esperado {r['y_esperado']})")
    return r


# ============================================================ 7. figuras
def estilo(ax, titulo, xl, yl):
    ax.set_title(titulo, loc="left", fontsize=11, color=TXT, pad=10)
    ax.set_xlabel(xl, color=TXT2, fontsize=9)
    ax.set_ylabel(yl, color=TXT2, fontsize=9)
    ax.grid(True, color=GRADE, linewidth=0.6, which="major")
    ax.tick_params(colors=TXT2, labelsize=8)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color("#bdbdbd")


def rotulo_fim(ax, xs, ys, texto, cor, dy=0):
    ax.annotate(texto, (xs[-1], ys[-1]), xytext=(6, dy), textcoords="offset points",
                fontsize=8, color=TXT, va="center")


def figuras(tempo, num, sketches, mm, mmt, instr):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.family": "DejaVu Sans", "figure.dpi": 100})
    salva = lambda fig, nome: (fig.savefig(os.path.join(FIG, nome), dpi=200, bbox_inches="tight",
                                           facecolor="white"), plt.close(fig))

    # --- F1: tempo PC vs livro (dois paineis, cada um com seu eixo)
    fig, axs = plt.subplots(1, 2, figsize=(11, 4.2))
    series_livro = [("R4_dft", "DFT básica", COR["azul"]), ("R4_dft_ot", "DFT otimizada", COR["laranja"]),
                    ("R4_fft", "FFT", COR["agua"])]
    for chave, nome, cor in series_livro:
        d = LIVRO[chave]
        xs, ys = list(d), [v / 1e3 for v in d.values()]
        axs[0].plot(xs, ys, "-o", color=cor, lw=1.6, ms=5, label=nome, mec="white", mew=1)
        rotulo_fim(axs[0], xs, ys, nome, cor)
    estilo(axs[0], "UNO R4 — medições publicadas no livro", "N (amostras)", "tempo (ms)")
    series_pc = [("03", "DFT básica", COR["azul"]), ("04", "DFT otimizada", COR["laranja"]),
                 ("05", "FFT", COR["agua"]), ("numpy_dft", "NumPy DFT (matriz)", COR["amarelo"]),
                 ("numpy_fft", "NumPy FFT", COR["magenta"])]
    for chave, nome, cor in series_pc:
        pts = [(l["N"], l[chave]) for l in tempo if chave in l]
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        axs[1].plot(xs, ys, "-o", color=cor, lw=1.6, ms=5, label=nome, mec="white", mew=1)
        rotulo_fim(axs[1], xs, ys, nome, cor, dy={"03": 7, "04": -7}.get(chave, 0))
    estilo(axs[1], "PC x86-64 — códigos originais e NumPy (este teste)", "N (amostras)", "tempo (us)")
    for ax in axs:
        ax.set_xscale("log", base=2)
        ax.set_yscale("log")
        ax.set_xticks([8, 16, 32, 64, 128, 256, 512, 1024])
        ax.set_xticklabels([8, 16, 32, 64, 128, 256, 512, 1024])
        ax.set_xlim(6, 4000)
        ax.legend(frameon=False, fontsize=8, loc="upper left")
    fig.tight_layout()
    salva(fig, "f1_tempo_dft_fft.png")

    # --- F2: erro relativo vs N (sinal PRNG do livro)
    fig, ax = plt.subplots(figsize=(7.5, 4.2))
    for k, nome, cor in (("03", "DFT básica", COR["azul"]), ("04", "DFT otimizada", COR["laranja"]),
                         ("05", "FFT", COR["agua"])):
        sel = sorted([(l["N"], l["vs_numpy_fft"]["erro_rel_max"]) for l in num
                      if l["algoritmo"] == k and l["sinal"] == "adc_12bits" and l["plataforma"] == "cortex_m4"]
                     or [(l["N"], l["vs_numpy_fft"]["erro_rel_max"]) for l in num
                         if l["algoritmo"] == k and l["sinal"] == "adc_12bits" and l["plataforma"] == "pc"])
        xs, ys = [s[0] for s in sel], [s[1] for s in sel]
        ax.plot(xs, ys, "-o", color=cor, lw=1.6, ms=5, mec="white", mew=1, label=nome)
        rotulo_fim(ax, xs, ys, nome, cor)
    sel = sorted({l["N"]: l["numpy_fft_float32_erro_rel"] for l in num
                  if l["sinal"] == "adc_12bits" and l["plataforma"] == "pc"}.items())
    ax.plot([s[0] for s in sel], [s[1] for s in sel], "--", color=COR["cinza"], lw=1.4,
            label="NumPy FFT em float32 (referência de precisão)")
    ax.axhline(CRITERIO_ERRO_REL, color="#c0392b", lw=1, ls=":")
    ax.annotate("critério de aprovação (0,1 %)", (8, CRITERIO_ERRO_REL), xytext=(0, 4),
                textcoords="offset points", fontsize=8, color=TXT2)
    ax.set_xscale("log", base=2)
    ax.set_yscale("log")
    ax.set_xticks([8, 16, 32, 64, 128, 256, 512, 1024])
    ax.set_xticklabels([8, 16, 32, 64, 128, 256, 512, 1024])
    ax.set_xlim(6, 3000)
    estilo(ax, "Erro relativo máximo vs numpy.fft.fft (sinal ADC 12 bits, Cortex-M4)",
           "N (amostras)", "erro máx. / pico do espectro")
    ax.legend(frameon=False, fontsize=8, loc="upper right", bbox_to_anchor=(1.0, 0.9))
    fig.tight_layout()
    salva(fig, "f2_erro_dft_fft.png")

    # --- F3: espectro do sinal de teste da FFT (N=128) - original x NumPy
    r = sketches["05"].get("cortex_m4", sketches["05"]["pc"])
    x = np.array(r["x"])
    X = np.array(r["Xr"]) + 1j * np.array(r["Xi"])
    ref = np.fft.fft(x)
    k = np.arange(len(x))
    fig, ax = plt.subplots(figsize=(7.5, 3.8))
    ax.plot(k, np.abs(ref), color=COR["azul"], lw=1.6, label="numpy.fft.fft")
    ax.plot(k, np.abs(X), "o", color=COR["laranja"], ms=4, mec="white", mew=0.6,
            label="dsp_FFT_br (original, saída serial)")
    for kb, txt in ((5, "k=5 (A=50)"), (10, "k=10 (A=20)"), (35, "k=35 (A=5)")):
        ax.annotate(txt, (kb, abs(ref[kb])), xytext=(6, 4), textcoords="offset points", fontsize=8, color=TXT)
    estilo(ax, "Espectro |X[k]| do sinal de teste do sketch 05 (N=128)", "k (índice de frequência)", "|X[k]|")
    ax.legend(frameon=False, fontsize=8)
    fig.tight_layout()
    salva(fig, "f3_espectro_fft128.png")

    # --- F4: Media Movel no tempo
    x, y, yf = np.array(mm["x"]), np.array(mm["y"]), np.array(mm["ref_float"])
    sl = slice(900, 1250)
    t = np.arange(len(x))[sl]
    fig, ax = plt.subplots(figsize=(9, 3.8))
    ax.plot(t, x[sl], color=COR["cinza"], lw=0.9, alpha=0.8, label="entrada x[n] (ADC 10 bits)")
    ax.plot(t, yf[sl], color=COR["azul"], lw=2.2, label="NumPy (convolução, média ideal)")
    ax.plot(t, y[sl], color=COR["laranja"], lw=1.2, label="original (06), saída serial")
    estilo(ax, "Filtro Média Móvel M=8 — trecho com degrau", "n (amostra)", "valor (LSB)")
    ax.legend(frameon=False, fontsize=8, loc="upper left")
    fig.tight_layout()
    salva(fig, "f4_media_movel_tempo.png")

    # --- F5: resposta em frequencia
    rf = mm["resposta_freq"]
    f = np.array(rf["f"])
    fd = np.linspace(0, 0.5, 600)
    with np.errstate(divide="ignore", invalid="ignore"):
        ht = np.where(fd == 0, 1, np.abs(np.sin(np.pi * fd * 8) / (8 * np.sin(np.pi * fd))))
    fig, ax = plt.subplots(figsize=(7.5, 3.8))
    ax.plot(fd, ht, color=COR["azul"], lw=1.6, label="teoria |sen(πfM) / (M·sen(πf))|")
    ax.plot(f, rf["numpy"], "s", color=COR["agua"], ms=6, mfc="none", mew=1.2, label="NumPy (convolução)")
    ax.plot(f, rf["medido_original"], "o", color=COR["laranja"], ms=4, mec="white", mew=0.6,
            label="original (06), medido")
    estilo(ax, "Resposta em frequência da Média Móvel M=8", "f (ciclos/amostra)", "|H(f)|")
    ax.legend(frameon=False, fontsize=8)
    fig.tight_layout()
    salva(fig, "f5_media_movel_freq.png")
    # --- F6: instrucoes no Cortex-M4 x tempo medido no livro
    if instr:
        fig, ax = plt.subplots(figsize=(7.5, 4.4))
        ref = np.logspace(3.5, 9.2, 50)
        for cpi in (1, 2, 3):
            ax.plot(ref, ref * cpi / 48, color="#d9d9d9", lw=1, zorder=0, ls=(0, (4, 3)) if cpi != 2 else "-")
        ax.annotate("linhas cinza: 1, 2 e 3 ciclos por instrução a 48 MHz", (0.99, 0.03),
                    xycoords="axes fraction", ha="right", fontsize=8, color=TXT2)
        for k, nome, cor in (("03", "DFT básica", COR["azul"]), ("04", "DFT otimizada", COR["laranja"]),
                             ("05", "FFT", COR["agua"])):
            pts = [(t["instrucoes"], t["livro_R4_us"], t["N"]) for t in instr["nucleos"][k] if t["livro_R4_us"]]
            ax.plot([p[0] for p in pts], [p[1] for p in pts], "-o", color=cor, lw=1.4, ms=6,
                    mec="white", mew=1, label=nome)
            xi_, yi_, n_ = pts[-1]
            ax.annotate(f"N={n_}", (xi_, yi_), xytext=(7, -3), textcoords="offset points", fontsize=7, color=TXT2)
        mmx, mmy = instr["mm_instr_por_loop"], LIVRO["R4_mm_100k"]
        ax.plot([mmx], [mmy], "D", color=COR["violeta"], ms=7, mec="white", mew=1, label="Média Móvel (100 mil passagens)")
        ax.set_xscale("log")
        ax.set_yscale("log")
        estilo(ax, "Instruções no Cortex-M4 (emulado) × tempo medido no UNO R4 (livro)",
               "instruções executadas pelo código original (QEMU)", "tempo medido no livro (us)")
        ax.legend(frameon=False, fontsize=8, loc="upper left")
        fig.tight_layout()
        salva(fig, "f6_instrucoes_vs_livro.png")
    print("[8] Figuras geradas em", FIG)


# ============================================================ principal
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sem-arm", action="store_true")
    a = ap.parse_args()
    for d in (BUILD, RES, FIG, LOGS):
        os.makedirs(d, exist_ok=True)

    integ = integridade()
    libs, avisos, gxx = compila_pc()
    arm = None if a.sem_arm else compila_arm()
    sketches = teste_sketches_dft_fft(libs, arm)
    num = teste_numerico(libs, arm)
    lim = teste_limites_fft(libs, arm)
    tempo = teste_tempo_dft_fft(libs)
    instr = teste_instrucoes_arm(arm)
    mm = teste_media_movel(libs, arm)
    mmt = teste_media_movel_tempo(libs, arm)
    figuras(tempo, num, sketches, mm, mmt, instr)

    ambiente = {"data": time.strftime("%Y-%m-%d %H:%M"), "python": sys.version.split()[0],
                "numpy": np.__version__, "cpu": platform.processor() or platform.machine(),
                "so": platform.platform(), "gxx": gxx,
                "arm": {k: v for k, v in (arm or {}).items() if k in ("gcc", "qemu")}}
    try:
        ambiente["cpu"] = [l.split(":")[1].strip() for l in open("/proc/cpuinfo") if "model name" in l][0]
    except Exception:
        pass
    saida = {"ambiente": ambiente, "integridade": integ, "avisos_compilador": avisos,
             "livro": {k: v for k, v in LIVRO.items()}, "criterio_erro_rel": CRITERIO_ERRO_REL,
             "sketches": sketches, "numerico": num, "limites_fft": lim, "tempo": tempo,
             "instrucoes_cortex_m4": instr, "media_movel": mm, "media_movel_tempo": mmt}
    with open(os.path.join(RES, "resultados.json"), "w") as f:
        json.dump(saida, f, indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o))
    print("[9] Resultados em", os.path.join(RES, "resultados.json"))


if __name__ == "__main__":
    main()
