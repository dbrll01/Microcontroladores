"""Gera figuras/ e RELATORIO_TESTES.md de uma execucao na placa UNO R4 real,
a partir do resultados.json da pasta, e atualiza historico/README.md.
Todos os numeros das tabelas vem do JSON. Comentarios manuais ficam em
analise.md (opcional), incluido no relatorio como secao 7."""
import glob
import json
import os

import numpy as np

import executar_testes as et

K3 = ("03", "04", "05")
NS = (8, 16, 32, 64, 128, 256, 512, 1024)
CORES = {"03": et.COR["azul"], "04": et.COR["laranja"], "05": et.COR["agua"]}
CURTO = {"03": "DFT básica", "04": "DFT otimizada", "05": "FFT"}


def le_json(caminho):
    with open(caminho, encoding="utf-8", errors="replace") as f:
        return json.load(f)


def mil(v, casas=0):
    if v is None:
        return "—"
    return f"{v:,.{casas}f}".replace(",", "_").replace(".", ",").replace("_", ".")


def sci(v):
    m, e = f"{v:.1e}".split("e")
    return f"{m.replace('.', ',')}e{int(e)}"


def tabela(cab, linhas, alinha=None):
    al = alinha or ["---:"] * len(cab)
    return "\n".join("| " + " | ".join(map(str, l)) + " |" for l in [cab, al, *linhas])


def expoente(pts):
    p = [(n, v) for n, v in pts if 64 <= n <= 512 and v]
    return float(np.polyfit(np.log([i[0] for i in p]), np.log([i[1] for i in p]), 1)[0])


# ============================================================ figuras
def figuras(d, fig_dir):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.family": "DejaVu Sans"})

    def salva(fig, nome):
        fig.tight_layout()
        fig.savefig(os.path.join(fig_dir, nome), dpi=200, bbox_inches="tight", facecolor="white")
        plt.close(fig)

    def eixo_n(ax):
        ax.set_xscale("log", base=2)
        ax.set_yscale("log")
        ax.set_xticks(NS)
        ax.set_xticklabels(NS)
        ax.set_xlim(6, 3500)

    fig, ax = plt.subplots(figsize=(7.5, 4.4))
    for k in K3:
        t = d["tempo"][k]
        xs, ys = [i["N"] for i in t], [i["us"] / 1e3 for i in t]
        ax.plot(xs, ys, "-o", color=CORES[k], lw=2, ms=6, mec="white", mew=1, label=CURTO[k] + " — placa")
        et.rotulo_fim(ax, xs, ys, CURTO[k], CORES[k])
        l = [(i["N"], i["livro_us"] / 1e3) for i in t if i["livro_us"]]
        ax.plot(*zip(*l), "x", color=et.TXT, ms=6, mew=1, label="livro (UNO R4)" if k == "05" else None)
    eixo_n(ax)
    et.estilo(ax, "Tempo medido na placa UNO R4 real e no livro", "N (amostras)", "tempo (ms)")
    ax.legend(frameon=False, fontsize=8, loc="upper left")
    salva(fig, "f1_tempo_dft_fft.png")

    fig, ax = plt.subplots(figsize=(7.5, 4.4))
    for k in K3:
        s = [l for l in d["numerico"] if l["algoritmo"] == k and l["sinal"] == "adc_12bits"]
        xs = [l["N"] for l in s]
        ys = [l["vs_numpy_fft"]["erro_rel_max"] for l in s]
        ax.plot(xs, ys, "-o", color=CORES[k], lw=2, ms=6, mec="white", mew=1, label=CURTO[k])
        et.rotulo_fim(ax, xs, ys, CURTO[k], CORES[k])
    s = {l["N"]: l["numpy_fft_float32_erro_rel"] for l in d["numerico"] if l["sinal"] == "adc_12bits"}
    ax.plot(sorted(s), [s[n] for n in sorted(s)], "--", color=et.COR["cinza"], lw=1.4, label="NumPy FFT em float32")
    ax.axhline(et.CRITERIO_ERRO_REL, color="#c0392b", lw=1, ls=":")
    ax.annotate("critério de aprovação (0,1 %)", (8, et.CRITERIO_ERRO_REL), xytext=(0, 4),
                textcoords="offset points", fontsize=8, color=et.TXT2)
    eixo_n(ax)
    et.estilo(ax, "Erro relativo máximo vs numpy.fft.fft (ADC 12 bits, placa real)", "N (amostras)",
              "erro máx. / pico do espectro")
    ax.legend(frameon=False, fontsize=8, loc="upper right", bbox_to_anchor=(1.0, 0.9))
    salva(fig, "f2_erro_dft_fft.png")

    r = d["sketches"]["05"]
    X, ref = np.array(r["Xr"]) + 1j * np.array(r["Xi"]), np.fft.fft(r["x"])
    fig, ax = plt.subplots(figsize=(7.5, 3.8))
    ax.plot(np.abs(ref), color=CORES["03"], lw=1.6, label="numpy.fft.fft")
    ax.plot(np.abs(X), "o", color=CORES["04"], ms=4, mec="white", mew=0.6, label="dsp_FFT_br (placa, saída serial)")
    for kb, t in ((5, "k=5 (A=50)"), (10, "k=10 (A=20)"), (35, "k=35 (A=5)")):
        ax.annotate(t, (kb, abs(ref[kb])), xytext=(6, 4), textcoords="offset points", fontsize=8, color=et.TXT)
    et.estilo(ax, "Espectro |X[k]| impresso pelo sketch 05 na placa (N=128)", "k (índice de frequência)", "|X[k]|")
    ax.legend(frameon=False, fontsize=8)
    salva(fig, "f3_espectro_fft128.png")

    mm = d["media_movel"]
    x, y, yf = (np.array(mm[c]) for c in ("x", "y", "ref_float"))
    t = np.arange(900, 1250)
    fig, ax = plt.subplots(figsize=(9, 3.8))
    ax.plot(t, x[t], color=et.COR["cinza"], lw=0.9, alpha=0.8, label="entrada x[n] (sinal de teste, 10 bits)")
    ax.plot(t, yf[t], color=CORES["03"], lw=2.2, label="NumPy (convolução, média ideal)")
    ax.plot(t, y[t], color=CORES["04"], lw=1.2, label="original (06) na placa")
    et.estilo(ax, "Filtro Média Móvel M=8 na placa — trecho com degrau", "n (amostra)", "valor (LSB)")
    ax.legend(frameon=False, fontsize=8, loc="upper left")
    salva(fig, "f4_media_movel_tempo.png")

    rf = mm["resposta_freq"]
    fd = np.linspace(1e-6, 0.5, 600)
    fig, ax = plt.subplots(figsize=(7.5, 3.8))
    ax.plot(fd, np.abs(np.sin(np.pi * fd * 8) / (8 * np.sin(np.pi * fd))), color=CORES["03"], lw=1.6,
            label="teoria |sen(πfM) / (M·sen(πf))|")
    ax.plot(rf["f"], rf["numpy"], "s", color=CORES["05"], ms=6, mfc="none", mew=1.2, label="NumPy (convolução)")
    ax.plot(rf["f"], rf["medido_original"], "o", color=CORES["04"], ms=4, mec="white", mew=0.6,
            label="original (06), medido na placa")
    et.estilo(ax, "Resposta em frequência da Média Móvel M=8 (placa real)", "f (ciclos/amostra)", "|H(f)|")
    ax.legend(frameon=False, fontsize=8)
    salva(fig, "f5_media_movel_freq.png")

    fig, ax = plt.subplots(figsize=(7.5, 4.4))
    ref = np.logspace(3.5, 9.2, 50)
    for cpi in (1, 2, 3):
        ax.plot(ref, ref * cpi, color="#d9d9d9", lw=1, zorder=0, ls="-" if cpi == 2 else (0, (4, 3)))
    ax.annotate("linhas cinza: 1, 2 e 3 ciclos por instrução", (0.99, 0.03), xycoords="axes fraction",
                ha="right", fontsize=8, color=et.TXT2)
    for k in K3:
        t = d["tempo"][k]
        ax.plot([i["instrucoes_emuladas"] for i in t], [i["ciclos"] for i in t], "-o", color=CORES[k], lw=1.6,
                ms=6, mec="white", mew=1, label=CURTO[k])
        ax.annotate(f"N={t[-1]['N']}", (t[-1]["instrucoes_emuladas"], t[-1]["ciclos"]), xytext=(7, -3),
                    textcoords="offset points", fontsize=7, color=et.TXT2)
    ax.set_xscale("log")
    ax.set_yscale("log")
    et.estilo(ax, "Ciclos medidos na placa × instruções no Cortex-M4 emulado", "instruções (QEMU)",
              "ciclos da CPU (contador DWT da placa)")
    ax.legend(frameon=False, fontsize=8, loc="upper left")
    salva(fig, "f6_ciclos_vs_instrucoes.png")


# ============================================================ relatorio
def resumo_k(d, k):
    s = [l for l in d["numerico"] if l["algoritmo"] == k]
    p = max(s, key=lambda l: l["vs_numpy_fft"]["erro_rel_max"])
    return {"ok": sum(l["vs_numpy_fft"]["aprovado"] and l["vs_numpy_dft"]["aprovado"] for l in s), "n": len(s),
            "pior": p["vs_numpy_fft"]["erro_rel_max"], "onde": f"{p['sinal']}, N={p['N']}",
            "snr": min(l["vs_numpy_fft"]["snr_db"] for l in s),
            "rec": max(l["vs_numpy_fft"]["reconstrucao_erro_max"] for l in s)}


def gera(pasta):
    d = le_json(os.path.join(pasta, "resultados.json"))
    em = le_json(os.path.join(et.RES, "resultados.json"))
    os.makedirs(os.path.join(pasta, "figuras"), exist_ok=True)
    figuras(d, os.path.join(pasta, "figuras"))
    print("[8] Figuras geradas")

    amb, sk, mm, mt = d["ambiente"], d["sketches"], d["media_movel"], d["media_movel_tempo"]
    R = {k: resumo_k(d, k) for k in K3}
    ee, rf, s6, s7 = mm["erro_vs_numpy_ideal"], mm["resposta_freq"], sk["06"], sk["07"]
    t_nat = {k: {int(n): float(np.median(v)) for n, v in sk[k]["tempos_us"].items()} for k in K3}
    livro = {k: {i["N"]: i["livro_us"] for i in d["tempo"][k]} for k in K3}
    razao = {k: [t_nat[k][n] / livro[k][n] for n in t_nat[k] if livro[k].get(n)] for k in K3}
    o = []
    A = o.append
    A(f"""# Relatório de Testes na placa UNO R4 real — DFT, FFT e Média Móvel do livro *DSP para Comunidade Maker*

**Projeto de pesquisa:** DSP para comunidade Maker — IFPR Campus Telêmaco Borba (PROEPPI)
**Códigos testados:** transcrição fiel do livro *DSP para Comunidade Maker*, 1ª ed., 2025,
de Paschoal Molinari Neto (licença MIT), pasta [`arduino/dsp_maker_codigos_originais`](../../../../arduino/dsp_maker_codigos_originais/)
**Testes:** Daniel Brasileiro de Jesus · **Orientação:** Prof. Paschoal Molinari Neto
**Data:** {amb['data']} a {amb['fim']} · **Placa:** `{amb['fqbn']}` · **Versão do repositório:** commit `{d['integridade']['git_commit'][:7]}`

> Os resultados deste relatório foram **medidos na placa física**. É a repetição, com os mesmos
> sinais, tamanhos e critérios, da bateria do [relatório emulado](../../RELATORIO_TESTES.md)
> (PC e Cortex-M4 no QEMU). Valores do emulador e do livro aparecem só para comparação e estão
> identificados.

---

## 1. Objetivo

Responder, na placa real e **sem alterar o código original**, às três perguntas do relatório
emulado: **funciona?**, **quanto tempo leva?** e **está correto** frente ao NumPy?

## 2. Resumo dos resultados
""")
    A(tabela(["Rotina", "1. Funciona", "2. Tempo (sketch original ÷ livro)", "3. Validação NumPy"],
             [[f"{CURTO[k]} ({k})", f"Sim, {sk[k]['ciclos_loop_completos']} ciclo(s) completo(s) de `loop()`",
               f"{mil(min(razao[k]), 3)} a {mil(max(razao[k]), 3)}",
               f"{R[k]['ok']}/{R[k]['n']} casos aprovados. Pior erro {sci(R[k]['pior'])} "
               f"(SNR ≥ {int(R[k]['snr'])} dB)"] for k in K3] +
             [["Média Móvel (06/07)", "Sim", mil(s7["mediana"] / et.LIVRO["R4_mm_100k"], 3),
               ("**Idêntica** à" if mm["identico_referencia_inteira"] else "**DIFERENTE** da") +
               f" média móvel inteira em NumPy ({mm['amostras']} amostras)"]], ["---"] * 4))
    A(f"""
## 3. Metodologia

| Etapa | O que roda na placa | Entrada | Esperas (`delay`) |
|---|---|---|---|
| **A. Sketch original** | O `.ino` do livro, compilado e gravado sem nenhuma mudança | A da própria rotina. Em A0: {s6['entrada']} | Reais |
| **B. Executor** ([`runner_placa.cpp`](../../harness/placa/runner_placa.cpp)) | `#include` do mesmo `.ino`, sem alteração, comandado pela USB | Os mesmos sinais do teste emulado | Não esperam, como na emulação |

- A etapa A dá o tempo impresso pelo próprio sketch. A etapa B permite os 49 casos por rotina e o
  sinal conhecido na Média Móvel, com `analogRead(A0)` devolvendo as amostras enviadas pelo PC.
  Portanto, **na etapa B o ADC não é usado**.
- `Xr` e `Xi` voltam como os 32 bits exatos de cada `float`. Uma soma de verificação confere a
  transmissão nos dois sentidos.
- O tempo da etapa B é medido com `micros()` e com o contador de ciclos **DWT** da CPU.
- Sinais, métricas e critério (**erro relativo máximo < 0,1 %**, sem `nan`/`inf`) são importados de
  [`executar_testes.py`](../../executar_testes.py). A descrição está na seção 3.3 do relatório emulado.

---

## 4. Resultados — DFT básica (03) e DFT otimizada (04)

### 4.1 Funcionamento (sketches originais, etapa A)

Espectro impresso na serial pela placa (N = 128), comparado com `numpy.fft.fft`:
""")
    lin = []
    for k in K3:
        m = sk[k]["validacao_numpy_fft"]
        lin.append([f"{k} {CURTO[k]}", sci(m["erro_rel_max"]), f"{m['snr_db']:.0f} dB",
                    sci(em["sketches"][k]["cortex_m4"]["validacao_numpy_fft"]["erro_rel_max"]),
                    sk[k]["tokens_invalidos(nan/inf/ovf)"], "APROVADO" if m["aprovado"] else "REPROVADO"])
    A(tabela(["Sketch", "Erro relativo — placa", "SNR — placa", "Erro relativo — emulado", "nan/inf/ovf",
              "Resultado"], lin, ["---"] + ["---:"] * 4 + ["---"]))
    A("""
Nos sketches 03 e 04 o sinal muda a cada ciclo de `loop()`. A placa foi avaliada no último ciclo
completo e o emulador no primeiro, por isso os erros não são iguais. Os logs estão em
[`logs_serial/`](logs_serial/).

### 4.2 Validação contra NumPy (etapa B)

Erro relativo máximo frente ao `numpy.fft.fft`, com o sinal `adc_12bits`:
""")
    idx = {(l["algoritmo"], l["N"]): l for l in d["numerico"] if l["sinal"] == "adc_12bits"}
    lin = []
    for N in NS:
        l = [N]
        for k in K3:
            c = idx.get((k, N))
            l += [sci(c["vs_numpy_fft"]["erro_rel_max"]), f"{c['vs_numpy_fft']['snr_db']:.0f} dB"] if c else ["—", "—"]
        lin.append(l + [sci(next(v for (_, n), v in idx.items() if n == N)["numpy_fft_float32_erro_rel"])])
    A(tabela(["N", "DFT básica: erro rel.", "SNR", "DFT otimizada: erro rel.", "SNR", "FFT: erro rel.", "SNR",
              "NumPy FFT float32"], lin))
    A("\nPior caso entre todos os sinais e tamanhos de cada rotina:\n")
    lin = []
    for k in K3:
        s = [l for l in d["numerico"] if l["algoritmo"] == k]
        ig = sum(abs(l["vs_numpy_fft"]["erro_rel_max"] - l["emulado_erro_rel_max"])
                 <= 1e-6 * l["emulado_erro_rel_max"] + 1e-13 for l in s)
        lin.append([f"{CURTO[k]} ({k})", f"{R[k]['ok']}/{R[k]['n']}", f"{sci(R[k]['pior'])} ({R[k]['onde']})",
                    f"{R[k]['snr']:.0f} dB", mil(R[k]["rec"], 2), sci(max(l["emulado_erro_rel_max"] for l in s)),
                    f"{ig}/{len(s)}"])
    A(tabela(["Rotina", "Aprovados", "Pior erro rel. (sinal, N)", "Menor SNR", "Erro máx. de reconstrução",
              "Pior erro no emulador", "Casos com o mesmo erro do emulador"], lin, ["---"] + ["---:"] * 6))
    A("""
"Mesmo erro" = o erro relativo máximo coincide com o do Cortex-M4 emulado em 6 algarismos. É uma
comparação indireta, pois os bits da saída emulada não foram guardados.

![Erro relativo](figuras/f2_erro_dft_fft.png)

### 4.3 Tempo de execução

**Etapa A — tempo impresso pelo sketch original (µs, mediana dos ciclos) e livro:**
""")
    lin = []
    for N in NS:
        l = [N]
        for k in K3:
            t, b = t_nat[k].get(N), livro[k].get(N)
            l += [mil(t), mil(b), mil(t / b, 3) if t and b else "—"]
        lin.append(l)
    A(tabela(["N"] + [c for k in K3 for c in (f"{CURTO[k]} — placa", "livro", "placa÷livro")], lin))
    A("\n**Etapa B — tempo (µs), ciclos da CPU (contador DWT) e ciclos por instrução emulada:**\n")
    lin = []
    for N in NS:
        l = [N]
        for k in K3:
            t = next((i for i in d["tempo"][k] if i["N"] == N), None)
            l += [mil(t["us"]), mil(t["ciclos"]), mil(t["ciclos_por_instr"], 2)] if t else ["—"] * 3
        lin.append(l)
    A(tabela(["N"] + [c for k in K3 for c in (f"{CURTO[k]} — µs", "ciclos", "ciclos/instr")], lin))
    A("""
`ciclos/instr` = ciclos medidos na placa ÷ instruções contadas no QEMU. As instruções são de um binário
gerado por outro compilador (gcc 13.2; a placa usa gcc 7.2.1), então o valor é aproximado. Na FFT com
N = 16, o tempo inclui a impressão de `" DFT only "`.

![Tempo](figuras/f1_tempo_dft_fft.png)
![Ciclos × instruções](figuras/f6_ciclos_vs_instrucoes.png)

**Expoente de crescimento** (inclinação log-log, N = 64 a 512):
""")
    A(tabela(["Rotina", "Placa (ciclos)", "Livro UNO R4", "Instruções emuladas"],
             [[CURTO[k]] + [mil(expoente([(i["N"], i[c]) for i in d["tempo"][k]]), 2)
                            for c in ("ciclos", "livro_us", "instrucoes_emuladas")] for k in K3],
             ["---"] + ["---:"] * 3))
    A("\n**Custo de `cosf(x)+sinf(x)` em função do ângulo** (placa, mesmo laço de "
      "[`custo_cosf.c`](../../harness/arm/custo_cosf.c)):\n")
    A(tabela(["Ângulo x (rad)"] + [f"{c['x']:g}" for c in d["custo_cosf"]],
             [["Ciclos"] + [mil(c["ciclos"]) for c in d["custo_cosf"]]], ["---"] + ["---:"] * len(d["custo_cosf"])))
    P = d.get("posicionamento")
    if P:
        A("""
**Efeito da posição do código na flash** (N = 128, µs). O executor é recompilado com 0 a 28 bytes
extras antes do código original. As instruções da rotina são as mesmas; só o endereço muda:
""")
        A(tabela(["Deslocamento (bytes)"] + [i["deslocamento"] for i in P["03"]] + ["Variação máx."],
                 [[CURTO[k]] + [mil(i["us"]) for i in P[k]] +
                  [mil(100 * (max(i["us"] for i in P[k]) / min(i["us"] for i in P[k]) - 1), 1) + " %"] for k in K3],
                 ["---"] + ["---:"] * (len(P["03"]) + 1)))
    A("""
---

## 5. Resultados — FFT com bit-reverse (05)

Picos do espectro impresso pelo sketch original na placa (N = 128):
""")
    X, ref = np.array(sk["05"]["Xr"]) + 1j * np.array(sk["05"]["Xi"]), np.fft.fft(sk["05"]["x"])
    A(tabela(["Bin", "Amplitude da senoide", "\\|X[k]\\| placa", "\\|X[k]\\| NumPy"],
             [[f"k = {b}", f"A = {a}", mil(abs(X[b]), 1), mil(abs(ref[b]), 1)] for b, a in ((5, 50), (10, 20), (35, 5))]))
    A("\n![Espectro N=128](figuras/f3_espectro_fft128.png)\n\n**Ganho da FFT** (ciclos na placa, etapa B):\n")
    c = {k: {i["N"]: i["ciclos"] for i in d["tempo"][k]} for k in K3}
    A(tabela(["N", "DFT otimizada ÷ FFT", "DFT básica ÷ FFT"],
             [[N, mil(c["04"][N] / c["05"][N], 1), mil(c["03"][N] / c["05"][N], 1)] for N in NS[2:7]]))
    A("\n**Fora da faixa de projeto** (a função aceita N potência de 2 entre 16 e 1024):\n")
    A(tabela(["N", "Comportamento na placa"],
             [[l["N"], "Retorna sem calcular e sem aviso" if l["saida_nao_calculada"]
               else f"Resultado inválido (erro de {sci(l['erro_rel_max'])} vezes o pico)"] for l in d["limites_fft"]],
             ["---:", "---"]))
    igual = mm["identico_referencia_inteira"]
    A(f"""
Na placa, a função lê o arranjo global `x` (1048 posições) além de N, e não a memória vizinha como no
teste emulado. Por isso o erro para N = 48 e 96 não é comparável entre os dois relatórios. Para
N = 2048 o sinal não cabe na RAM; só o retorno antecipado foi verificado.

---

## 6. Resultados — Média Móvel (06 e 07)

### 6.1 Validação com sinal de teste (06, etapa B)

| Comparação | Resultado |
|---|---|
| vs NumPy, mesma aritmética inteira | **{'Idêntica' if igual else 'DIFERENTE'}** nas {mm['amostras']} amostras |
| vs média móvel ideal em ponto flutuante | Erro médio {mil(ee['medio'], 2)} LSB, faixa [{mil(ee['min'], 2)}; {mil(ee['max'], 2)}], RMS {mil(ee['rms'], 2)} LSB |
| Resposta em frequência medida vs teoria | Desvio máximo {mil(rf['desvio_max_vs_teorico'], 4)} em {len(rf['f'])} frequências |

![Média Móvel no tempo](figuras/f4_media_movel_tempo.png)
![Resposta em frequência](figuras/f5_media_movel_freq.png)

### 6.2 Sketch 06 original com ADC real (etapa A)

| Medida | Resultado |
|---|---|
| Entrada A0 | {s6['entrada']} |
| Amostras capturadas | {mil(s6['amostras'])} |
| Saída y | {s6['min']} a {s6['max']}, média {mil(s6['media'], 1)}, desvio {mil(s6['desvio'], 2)} LSB |
| Taxa real de amostragem | **{mil(s6['taxa_amostras_s'], 1)} amostras/s** (o sketch prevê aproximadamente 256), medida pelo relógio do PC |

Sem um sinal conhecido em A0, este teste **não valida o filtro**: mostra só que o sketch roda de forma
contínua, com saída dentro da faixa do ADC, e mede a taxa. A validação do filtro é a da seção 6.1.

### 6.3 Tempo (07)

| Medida | Resultado |
|---|---|
| Sketch original na placa, 100 mil passagens | **{mil(s7['mediana'])} µs** (mediana de {len(s7['tempos_100k_us'])}; mín. {mil(min(s7['tempos_100k_us']))}, máx. {mil(max(s7['tempos_100k_us']))}) = {mil(s7['mediana'] * 48 / 1e5, 2)} ciclos por passagem |
| Livro: UNO R4 | {mil(et.LIVRO['R4_mm_100k'])} µs |
| Executor, entrada constante 700 | {mil(mt['mediana'])} µs (mediana de {len(mt['tempos_100k_us'])}) |
| Saída final do filtro | y = {mt['y_final']} (esperado {mt['y_esperado']}) |
| Cortex-M4 emulado | {mil(em['instrucoes_cortex_m4']['mm_instr_por_passagem'], 2)} instruções por passagem |

---
""")
    an = os.path.join(pasta, "analise.md")
    if os.path.exists(an):
        with open(an, encoding="utf-8") as f:
            A(f.read().strip() + "\n")
    A("""## 8. Limitações

- A etapa B não usa o ADC. Validar a cadeia completa da Média Móvel exige um gerador de sinal em A0.
- Os tempos no PC e do NumPy não foram refeitos; estão no relatório emulado.
- Os resultados são de um único exemplar de placa.

## 9. Como reproduzir

Requisitos: `arduino-cli` com o core `arduino:renesas_uno`, Python 3, `numpy`, `matplotlib` e `pyserial`.

```bash
cd testes/dsp_maker
python executar_testes_placa.py --porta COM5
```

Cada execução cria uma pasta nova em `historico/`.

---

## Anexo A — Integridade dos originais (SHA-256 do conteúdo no git)
""")
    A(tabela(["Arquivo", "SHA-256", "Igual ao relatório emulado"],
             [[f"`{n}`", f"`{h}`", "sim" if em["integridade"]["arquivos"][n] == h else "NÃO"]
              for n, h in d["integridade"]["arquivos"].items()], ["---"] * 3))
    A("\n## Anexo B — Compilação dos originais\n")
    A(tabela(["Sketch", "Flash (bytes)", "RAM global (bytes)", "Avisos (`--warnings all`)"],
             [[f"`{et.SKETCHES[k]}`", mil(v["flash"]), mil(v["ram"]), "; ".join(v["avisos"]) or "nenhum"]
              for k, v in d["compilacao"].items()], ["---", "---:", "---:", "---"]))
    A("\n## Anexo C — Ambiente\n")
    A(tabela(["Item", "Versão"],
             [["Placa", f"`{amb['fqbn']}`"], ["Core", f"arduino:renesas_uno {amb['core']}"],
              ["Informado pela placa", f"`{amb['placa']['03']}`"], ["arduino-cli", amb["arduino_cli"]],
              ["Python / NumPy", f"{amb['python']} / {amb['numpy']}"], ["PC", amb["so"]]], ["---", "---"]))
    with open(os.path.join(pasta, "RELATORIO_TESTES.md"), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(o) + "\n")
    print("[8] RELATORIO_TESTES.md gerado")
    indice(os.path.dirname(os.path.abspath(pasta)), em)


def indice(hist, em):
    """historico/README.md: uma linha por execucao."""
    def casos(num, plat):
        s = [[l for l in num if l["algoritmo"] == k and l["plataforma"] == plat] for k in K3]
        return " · ".join(f"{sum(l['vs_numpy_fft']['aprovado'] for l in v)}/{len(v)}" for v in s)

    lin = [[em["ambiente"]["data"], "Emulado: PC x86-64 e Cortex-M4F (QEMU)", casos(em["numerico"], "cortex_m4"),
            "sim" if em["media_movel"]["cortex_m4_identico_referencia_inteira"] else "NÃO", "—",
            "[relatório](../RELATORIO_TESTES.md)"]]
    for j in sorted(glob.glob(os.path.join(hist, "*", "resultados.json"))):
        d = le_json(j)
        p = os.path.basename(os.path.dirname(j))
        lin.append([d["ambiente"]["data"], f"**Placa real** `{d['ambiente']['fqbn'].split(':')[-1]}`",
                    casos(d["numerico"], "placa_uno_r4"),
                    "sim" if d["media_movel"]["identico_referencia_inteira"] else "NÃO",
                    mil(d["sketches"]["07"]["mediana"]), f"[relatório]({p}/RELATORIO_TESTES.md)"])
    with open(os.path.join(hist, "README.md"), "w", encoding="utf-8", newline="\n") as f:
        f.write("# Histórico de testes — DSP para Comunidade Maker\n\n"
                "Acervo das execuções da bateria de testes. Cada execução na placa fica em uma pasta própria, com\n"
                "relatório, figuras, logs seriais e `resultados.json`. Esta tabela é gerada por\n"
                "`relatorio_placa.py`.\n\n" +
                tabela(["Data", "Plataforma", "Casos aprovados (03 · 04 · 05)", "Média Móvel = NumPy inteiro",
                        "07: 100 mil passagens (µs)", "Relatório"], lin,
                       ["---", "---", "---", "---", "---:", "---"]) + "\n")
