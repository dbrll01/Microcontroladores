# -*- coding: utf-8 -*-
"""Gera o PDF do relatorio de uma rodada na placa, no padrao visual dos
relatorios do projeto (capa do IFPR, resumo, sumario, listas, apendices).

Uso:  python relatorio_pdf.py historico/<pasta>

Todas as tabelas, numeros e figuras vem de <pasta>/RELATORIO_TESTES.md. Os textos
proprios do PDF (resumo e conclusao) ficam em <pasta>/resumo.md e
<pasta>/conclusao.md. Saida: <pasta>/RELATORIO_TESTES.pdf

Requisitos: Microsoft Edge ou Google Chrome (impressao em PDF) e pymupdf.
"""
import html
import os
import re
import subprocess
import sys
import tempfile

import pymupdf

AQUI = os.path.dirname(os.path.abspath(__file__))
ORIG = os.path.join(AQUI, "..", "..", "arduino", "dsp_maker_codigos_originais")
REPO = "https://github.com/dbrll01/microcontroladores"
RAMO = REPO + "/tree/testes-dsp-maker-dft-fft-mm/testes/dsp_maker"
NAVEGADORES = [r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
               r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
               r"C:\Program Files\Google\Chrome\Application\chrome.exe"]
MESES = ("Janeiro Fevereiro Março Abril Maio Junho Julho Agosto Setembro Outubro "
         "Novembro Dezembro").split()
G3 = [("DFT básica (03)", 3), ("DFT otimizada (04)", 3), ("FFT (05)", 3)]

# cabecalho da tabela no .md (inicio) -> (legenda, classe, grupos, titulos das colunas)
TABELAS = [
    ("Rotina|1. Funciona", "Resumo dos resultados por rotina", "texto", None, None),
    ("Etapa|O que roda", "Etapas do teste na placa", "texto", None, None),
    ("Sketch|Erro relativo", "Validação do espectro impresso na serial (N = 128)", "", None, None),
    ("N|DFT básica: erro", "Erro relativo máximo frente à `numpy.fft.fft` — sinal `adc_12bits`, placa", "mini",
     [("DFT básica (03)", 2), ("DFT otimizada (04)", 2), ("FFT (05)", 2), ("NumPy FFT", 1)],
     ["N"] + ["erro rel.", "SNR"] * 3 + ["`float32`"]),
    ("Rotina|Aprovados", "Pior caso entre os 49 sinais e tamanhos de cada rotina", "mini", None, None),
    ("N|DFT básica — placa", "Tempo impresso pelo *sketch* original na placa × livro (µs)", "mini", G3,
     ["N"] + ["placa", "livro", "placa÷livro"] * 3),
    ("N|DFT básica — µs", "Tempo, ciclos da CPU e ciclos por instrução emulada (executor)", "mini", G3,
     ["N"] + ["µs", "ciclos", "ciclos/instr"] * 3),
    ("Rotina|Placa (ciclos)", "Expoente de crescimento do tempo (inclinação log-log, N = 64 a 512)", "", None, None),
    ("Ângulo x", "Custo de `cosf(x)+sinf(x)` na placa em função do ângulo", "mini", None, None),
    ("Deslocamento", "Efeito da posição do código na flash (N = 128, µs)", "mini", None, None),
    ("Bin|", "Picos do espectro impresso pela placa (*sketch* 05, N = 128)", "", None, None),
    ("N|DFT otimizada ÷ FFT", "Ganho da FFT sobre as DFTs (ciclos na placa)", "", None, None),
    ("N|Comportamento", "Comportamento da FFT original fora da faixa de projeto", "", None, None),
    ("Comparação|", "Validação da Média Móvel", "texto", None, None),
    ("Medida|Resultado|Entrada A0", "*Sketch* 06 original com ADC real", "texto", None, None),
    ("Medida|Resultado|Sketch original", "Tempo da Média Móvel", "texto", None, None),
    ("Arquivo|SHA-256", "Hashes SHA-256 dos arquivos testados", "mini", None, None),
    ("Sketch|Flash", "Compilação dos códigos originais", "mini texto", None, None),
    ("Item|Versão", "Ambiente de teste", "texto", None, None),
]
FIGURAS = {
    "f1": "Tempo de execução medido na placa e no livro",
    "f2": "Erro relativo máximo frente à `numpy.fft.fft` em função de N (placa)",
    "f3": "Espectro do sinal de teste do *sketch* 05: FFT original na placa × `numpy.fft.fft`",
    "f4": "Média Móvel M = 8 no domínio do tempo: código original na placa × NumPy",
    "f5": "Resposta em frequência da Média Móvel M = 8: código original, NumPy e teoria",
    "f6": "Ciclos medidos na placa × instruções contadas no emulador",
}
CODIGOS = [("DFT básica — `dsp_dft_basic`", "03_dft_basica", 78, 94),
           ("DFT otimizada — `dsp_dft_opt`", "04_dft_otimizada", 79, 103),
           ("FFT — `dsp_DFT_space` e `dsp_FFT_br`", "05_fft_bitreverse", 90, 186),
           ("Média Móvel — trecho de `loop()` do *sketch* 06", "06_filtro_media_movel", 38, 44)]
REFERENCIAS = f"""MOLINARI NETO, P. *DSP para Comunidade Maker*. 1. ed. Editora Amplamente, 2025. ISBN 978-65-5321-040-0. DOI 10.47538/AC-2025.61.
MOLINARI NETO, P. *Relatório de acompanhamento de pesquisa: DSP para comunidade Maker* (em andamento). IFPR, set. 2024.
OPPENHEIM, A. V.; SCHAFER, R. W. *Discrete-Time Signal Processing*. 3. ed. Pearson, 2010.
HARRIS, C. R. et al. Array programming with NumPy. *Nature*, v. 585, p. 357–362, 2020.
ARM LIMITED. *Cortex-M4 Technical Reference Manual*. ARM, 2010.
BRASILEIRO DE JESUS, D. *microcontroladores*: códigos de estudo para microcontroladores e testes do projeto DSP para comunidade Maker. Repositório GitHub. Disponível em: {REPO}.
ARDUINO. *Arduino UNO R4 WiFi — documentação*. Disponível em: https://docs.arduino.cc/hardware/uno-r4-wifi."""

CSS = """
@page { size: A4; margin: 29mm 20mm 25mm 30mm }
* { box-sizing: border-box }
body { font: 12pt/1.49 'TeX Gyre Termes','Times New Roman',serif; margin: 0; color: #000; text-align: justify; hyphens: auto }
p { margin: 0 0 1.5mm; text-indent: 12.5mm; orphans: 2; widows: 2 }
p.si, td p, li p { text-indent: 0 }
code { font: .82em Consolas,'Courier New',monospace; overflow-wrap: anywhere }
a { color: #1d5799; text-decoration: none; overflow-wrap: anywhere }
h1, h2 { font-weight: bold; break-after: avoid; text-align: left; line-height: 1.25 }
h1 { font-size: 17.3pt; margin: 8mm 0 4mm } h2 { font-size: 14.4pt; margin: 6mm 0 3mm }
h1 b, h2 b { margin-right: 5mm } .nova { break-before: page; margin-top: 0 }
ul, ol { margin: 1mm 0 3mm; padding-left: 8mm } li { margin-bottom: 1.5mm }
.capa { height: 238mm; text-align: center; position: relative; break-after: page; hyphens: none }
.capa div { position: absolute; left: 0; right: 0 }
.caixa { border: .6pt solid #2f6ba8; border-radius: 2pt; background: #f2f6fa; padding: 2mm 3mm; margin: 4mm 0; font-size: 11pt; break-inside: avoid; text-align: left }
.ref { text-indent: 0; text-align: left; margin-bottom: 3mm } .junto { break-after: avoid }
ul ul { list-style: '–  ' }
figure { margin: 5mm 0; text-align: center; break-inside: avoid } figure img { max-width: 100%; max-height: 95mm }
figcaption { font-size: 11pt; line-height: 1.3; text-align: center; margin: 2mm 0; hyphens: none }
table { border-collapse: collapse; margin: 0 auto; border-top: 1.1pt solid #000; border-bottom: 1.1pt solid #000; font-size: 11pt; line-height: 1.35; hyphens: none }
th { font-weight: normal; vertical-align: bottom } th, td { padding: 1mm 1.8mm; text-align: left }
thead tr:last-child th { border-bottom: .6pt solid #000 } th.g { text-align: center; padding-bottom: .5mm }
th.g span { display: block; border-bottom: .4pt solid #000 }
.r { text-align: right } td.r { white-space: nowrap } td:first-child code { white-space: nowrap } .texto td { vertical-align: top } .texto table { width: 100% }
.mini table { font-size: 8.3pt } .mini th, .mini td { padding: .6mm 1.1mm }
.ok { color: #00805a; font-weight: bold }
pre { background: #f2f6fa; border: .4pt solid #d5dde5; font: 7.6pt/1.45 Consolas,monospace; padding: 1mm 2mm; margin: 2mm 0; text-align: left; white-space: pre-wrap }
pre i { color: #666 } pre s { text-decoration: none; color: #888; display: inline-block; width: 7mm; font-size: 6pt }
.ind { hyphens: none; text-align: left; line-height: 1.4; margin-top: .8mm } .ind a { display: flex }
.ind .n { flex: none; width: 9mm } .ind .t { flex: 0 1 auto } .ind .p { flex: none; color: #000; width: 9mm; text-align: right; align-self: flex-end }
.ind .d { flex: 1 1 8mm; height: 1em; align-self: flex-end; margin: 0 0 1.5mm 2mm; border-bottom: 1pt dotted #777 }
.n1 { font-weight: bold; margin-top: 3mm } .n1 .d { border: 0 } .n2 { padding-left: 6mm }
sup { font-size: .7em; line-height: 0 }
"""


def inline(t):
    """Markdown de linha -> HTML. Links relativos viram texto (o PDF circula fora do repositorio)."""
    guarda = []

    def g(h):
        guarda.append(h)
        return f"\x00{len(guarda) - 1}\x00"
    t = t.replace("\\|", "|")
    t = re.sub(r"\[([^\]]+)\]\((?!http)[^)]+\)", r"\1", t)
    t = re.sub(r"`([^`]+)`", lambda m: g("<code>" + html.escape(m[1]) + "</code>"), t)
    t = re.sub(r"https?://[^\s)]*[^\s).,]", lambda m: g(f'<a href="{m[0]}"><code>{m[0]}</code></a>'), t)
    t = html.escape(t, quote=False)
    t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
    t = re.sub(r"\*(.+?)\*", r"<i>\1</i>", t)

    def sci(m):
        e = int(m[2])
        return m[1] if e == 0 else f"{m[1]}&nbsp;×&nbsp;10<sup>{str(e).replace('-', '−')}</sup>"
    t = re.sub(r"(\d,\d+)e(-?\d+)", sci, t)
    t = re.sub(r"(?<![\w-])-(?=\d)", "−", t)
    t = re.sub(r"(APROVADO|49/49 casos aprovados)", r'<span class="ok">\1</span>', t)
    return re.sub("\x00(\\d+)\x00", lambda m: guarda[int(m[1])], t)


class Doc:
    def __init__(self, pasta):
        self.pasta, self.sai = pasta, []
        self.sum, self.figs, self.tabs = [], [], []

    def titulo(self, num, txt, nivel, nova=False):
        i = f"s{len(self.sum)}"
        self.sum.append((i, num, txt, nivel))
        b = f"<b>{num}</b>" if num else ""
        self.sai.append(f'<h{nivel} id="{i}" class="{"nova" if nova else ""}">{b}{inline(txt)}</h{nivel}>')

    def tabela(self, linhas):
        cel = [[c.strip() for c in re.split(r"(?<!\\)\|", l.strip()[1:-1])] for l in linhas]
        cab, alin, corpo = cel[0], cel[1], cel[2:]
        chave = "|".join(cab + corpo[0]).replace("*", "").replace("`", "")
        achou = [t for t in TABELAS if chave.startswith(t[0])]
        if len(achou) != 1:
            sys.exit(f"tabela sem legenda definida em TABELAS: {chave[:80]}")
        _, leg, cls, grupos, tit = achou[0]
        if tit and len(tit) != len(cab):
            sys.exit(f"colunas diferentes do previsto: {chave[:80]}")
        c = [' class="r"' if a.endswith(":") else "" for a in alin]
        h = ""
        if grupos:
            h = "<tr><th></th>" + "".join(f'<th class="g" colspan="{n}"><span>{g}</span></th>' for g, n in grupos) + "</tr>"
        h += "<tr>" + "".join(f"<th{k}>{inline(x)}</th>" for k, x in zip(c, tit or cab)) + "</tr>"
        b = "".join("<tr>" + "".join(f"<td{k}>{inline(x)}</td>" for k, x in zip(c, l)) + "</tr>" for l in corpo)
        i = f"t{len(self.tabs)}"
        self.tabs.append((i, leg))
        self.sai.append(f'<figure id="{i}" class="{cls}"><figcaption><b>Tabela {len(self.tabs)}:</b> {inline(leg)}'
                        f"</figcaption><table><thead>{h}</thead><tbody>{b}</tbody></table></figure>")

    def figura(self, rel):
        arq = os.path.join(self.pasta, rel)
        leg = FIGURAS[os.path.basename(rel)[:2]]
        i = f"f{len(self.figs)}"
        self.figs.append((i, leg))
        uri = "file:///" + os.path.abspath(arq).replace("\\", "/").replace(" ", "%20")
        self.sai.append(f'<figure id="{i}"><img src="{uri}"><figcaption><b>Figura {len(self.figs)}:</b> '
                        f"{inline(leg)}</figcaption></figure>")

    def lista(self, linhas):
        """Listas com ate dois niveis; linhas recuadas continuam o item anterior."""
        itens = []
        for l in linhas:
            m = re.match(r"( *)(-|\d+\.) +(.*)", l)
            if m:
                itens.append([len(m[1]) >= 2, m[2] != "-", m[3]])
            else:
                itens[-1][2] += " " + l.strip()
        tag = "ol" if itens[0][1] else "ul"
        h, sub = f"<{tag}>", False
        for k, (rec, _, t) in enumerate(itens):
            if rec and not sub:
                h += "<ul>"
            if not rec and sub:
                h += "</ul>"
            if not rec and k:
                h += "</li>"
            sub = rec
            h += f"<li>{inline(t)}" + ("</li>" if rec else "")
        self.sai.append(h + ("</ul>" if sub else "") + f"</li></{tag}>")

    def corpo(self, md):
        L, i = md.split("\n"), 0

        def junta(cond):
            nonlocal i
            b = []
            while i < len(L) and cond(L[i]):
                b.append(L[i])
                i += 1
            return b
        while i < len(L):
            l = L[i]
            if not l.strip() or l.strip() == "---":
                i += 1
            elif l.startswith("#"):
                m = re.match(r"(#+) (?:Anexo (\w) — |([\d.]+?)\.? )?(.*)", l)
                self.titulo(m[2] or m[3] or "", m[4], len(m[1]) - 1)
                i += 1
            elif l.startswith("|"):
                self.tabela(junta(lambda x: x.startswith("|")))
            elif l.startswith("!["):
                self.figura(re.search(r"\((.+?)\)", l)[1])
                i += 1
            elif l.startswith("```"):
                i += 1
                self.sai.append("<pre>" + html.escape("\n".join(junta(lambda x: not x.startswith("```")))) + "</pre>")
                i += 1
            elif l.startswith(">"):
                t = " ".join(x.lstrip("> ") for x in junta(lambda x: x.startswith(">")))
                self.sai.append(f'<div class="caixa">{inline(t)}</div>')
            elif re.match(r"(-|\d+\.) ", l):
                self.lista(junta(lambda x: re.match(r" *(-|\d+\.) ", x) or x.startswith("  ")))
            else:
                t = " ".join(junta(lambda x: x.strip() and not re.match(r"(\||!\[|#|>|```|- |\d+\. )", x)))
                self.sai.append(f'<p class="{"si" if t.startswith("**") else ""}{" junto" if t.rstrip("*").endswith(":") else ""}">{inline(t)}</p>')


def le(*p):
    with open(os.path.join(*p), encoding="utf-8") as f:
        return f.read()


def indice(itens, pag):
    s = ""
    for i, num, txt, niv in itens:
        n = f'<span class="n">{num}</span>' if num else ""
        s += (f'<div class="ind n{niv}"><a href="#{i}">{n}<span class="t">{inline(txt)}</span>'
              f'<span class="d"></span><span class="p">{pag.get(i, "00")}</span></a></div>')
    return s


def monta(pasta, pag):
    md = le(pasta, "RELATORIO_TESTES.md")
    data = re.search(r"\*\*Data:\*\* (\d{4})-(\d\d)-(\d\d)", md)
    aviso = " ".join(x.lstrip("> ") for x in md.split("\n## ", 1)[0].split("\n") if x.startswith(">"))
    principal, anexos = ("\n## " + md.split("\n## ", 1)[1]).split("\n## Anexo A", 1)
    d = Doc(pasta)
    d.titulo("", "Resumo", 1, True)
    d.corpo(le(pasta, "resumo.md"))
    d.sai.append(f'<p class="si"><b>Repositório do projeto:</b> {inline(REPO)}</p>')
    resumo, d.sai = d.sai, []
    d.corpo(principal.replace("## 1. Objetivo\n", "## 1. Introdução e objetivos\n", 1))
    d.sai[0] = d.sai[0].replace('class=""', 'class="nova"', 1)
    d.sai.insert(1, f'<div class="caixa">{inline(aviso)}</div><div class="caixa">'
                 f"<b>Códigos originais testados:</b> {inline(REPO + '/tree/main/arduino/dsp_maker_codigos_originais')}<br>"
                 f"<b>Testes</b> (<i>branch</i> <code>testes-dsp-maker-dft-fft-mm</code>): {inline(RAMO)}<br>"
                 f"<b>Pasta desta rodada:</b> <code>historico/{os.path.basename(pasta)}</code></div>")
    ult = max(int(s[1]) for s in d.sum if s[1].isdigit())
    d.titulo(str(ult + 1), "Conclusão", 1)
    d.corpo(le(pasta, "conclusao.md"))
    d.titulo("", "Referências", 1)
    d.sai += [f'<p class="ref">{inline(r)}</p>' for r in REFERENCIAS.split("\n")]
    d.corpo("## Anexo A" + anexos)
    letra = chr(max(ord(s[1]) for s in d.sum if len(s[1]) == 1 and s[1].isalpha()) + 1)
    d.titulo(letra, "Funções-núcleo dos códigos originais", 1, True)
    d.sai.append("<p class=\"ref\">Trechos lidos diretamente dos arquivos da pasta <code>arduino/dsp_maker_codigos_originais</code>, "
                 "sem alteração. Copyright (c) 2025 Paschoal Molinari Neto, licença MIT.</p>")
    for k, (t, sk, a, b) in enumerate(CODIGOS, 1):
        d.titulo(f"{letra}.{k}", t, 2)
        ls = le(ORIG, sk, sk + ".ino").split("\n")[a - 1:b]
        d.sai.append("<pre>" + "\n".join(
            f"<s>{n}</s>" + re.sub(r"(//.*)", r"<i>\1</i>", html.escape(x, quote=False)) for n, x in enumerate(ls, a)) + "</pre>")
    pre = [(i, str(k), t, 3) for k, (i, t) in enumerate(d.figs, 1)], [(i, str(k), t, 3) for k, (i, t) in enumerate(d.tabs, 1)]
    capa = f"""<div class="capa"><div style="top:0;font-size:14pt"><b>INSTITUTO FEDERAL DE EDUCAÇÃO, CIÊNCIA E TECNOLOGIA<br>DO PARANÁ</b><br>
Campus Telêmaco Borba<br><span style="font-size:12pt;line-height:2.6">Projeto de Pesquisa “DSP para comunidade Maker” — PROEPPI</span></div>
<div style="top:74mm"><b style="font-size:20pt">Relatório de Testes na Placa</b><br><b style="font-size:17pt;line-height:1.7">DFT, FFT e Média Móvel do livro<br><i>DSP para Comunidade Maker</i></b>
<br><br><span style="font-size:14pt">Funcionamento, tempo de execução e validação numérica contra NumPy<br>dos códigos originais, medidos no Arduino UNO R4 WiFi real</span></div>
<div style="top:170mm;left:72mm;text-align:left;font-size:11pt"><b>Responsável pelos testes:</b> Daniel Brasileiro de Jesus<br><b>Orientador:</b> Prof. Paschoal Molinari Neto<br>
<b>Códigos testados:</b> livro <i>DSP para Comunidade Maker</i>, 1ª ed., 2025 (licença MIT)</div>
<div style="bottom:0">Telêmaco Borba — PR<br>{MESES[int(data[2]) - 1]} de {data[1]}</div></div>"""
    h = (f'<!DOCTYPE html><html lang="pt-BR"><meta charset="utf-8"><title>Relatório de Testes na placa</title><style>{CSS}</style>'
         + capa + "\n".join(resumo) + '<h1 class="nova">Sumário</h1>' + indice(d.sum, pag)
         + '<h1 class="nova">Lista de Figuras</h1>' + indice(pre[0], pag)
         + "<h1>Lista de Tabelas</h1>" + indice(pre[1], pag) + "\n".join(d.sai) + "</html>")
    return h, d


def imprime(h, tmp, nome):
    nav = next((n for n in NAVEGADORES if os.path.exists(n)), None)
    if not nav:
        sys.exit("Edge ou Chrome nao encontrado")
    fh, fp = os.path.join(tmp, nome + ".html"), os.path.join(tmp, nome + ".pdf")
    with open(fh, "w", encoding="utf-8") as f:
        f.write(h)
    subprocess.run([nav, "--headless=new", "--disable-gpu", "--no-first-run", "--user-data-dir=" + os.path.join(tmp, "perfil"),
                    "--no-pdf-header-footer", "--print-to-pdf=" + fp, "file:///" + fh.replace("\\", "/")],
                   capture_output=True, timeout=180)
    return pymupdf.open(stream=open(fp, "rb").read(), filetype="pdf")


def paginas(doc):
    """id do titulo -> numero impresso (a capa nao conta)"""
    return {k: v["page"] for k, v in doc.resolve_names().items() if v.get("page", -1) >= 0}


def gera(pasta):
    pasta = os.path.abspath(pasta)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        h, _ = monta(pasta, {})
        pag = paginas(imprime(h, tmp, "a"))
        h, d = monta(pasta, pag)
        doc = imprime(h, tmp, "b")
    corpo = {round(s["size"], 1) for b in doc[1].get_text("dict")["blocks"] for l in b.get("lines", []) for s in l["spans"]}
    if 12.0 not in corpo:
        sys.exit(f"o navegador reduziu a pagina (conteudo largo demais): fontes {sorted(corpo)}")
    ids = [x[0] for x in d.sum + d.figs + d.tabs]
    falta = [i for i in ids if i not in pag]
    if falta or paginas(doc) != pag:
        sys.exit(f"numeros de pagina inconsistentes: faltam {falta}")
    fonte = r"C:\Windows\Fonts\times.ttf"
    F = pymupdf.Font(fontfile=fonte)
    mm, cinza = 72 / 25.4, (.4, .4, .4)
    for n, p in enumerate(doc):
        if n == 0:
            continue
        p.insert_font("tm", fontfile=fonte)
        x0, x1, dir_ = 30 * mm, 190 * mm, "Relatório de testes na placa — DFT, FFT e Média Móvel"
        p.insert_text((x0, 19.5 * mm), "IFPR — DSP para comunidade Maker", fontname="tm", fontsize=10, color=cinza)
        p.insert_text((x1 - F.text_length(dir_, 10), 19.5 * mm), dir_, fontname="tm", fontsize=10, color=cinza)
        p.draw_line((x0, 21 * mm), (x1, 21 * mm), color=cinza, width=.4)
        r = f"{n} de {len(doc) - 1}"
        p.insert_text(((x0 + x1 - F.text_length(r, 11)) / 2, 284 * mm), r, fontname="tm", fontsize=11)
    doc.set_metadata({"title": "Relatório de Testes na placa UNO R4: DFT, FFT e Média Móvel do livro DSP para Comunidade Maker",
                      "author": "Daniel Brasileiro de Jesus"})
    limpa = lambda t: re.sub(r"[*`]", "", t)
    doc.set_toc([[niv, f"{num} {limpa(t)}".strip(), pag[i] + 1] for i, num, t, niv in d.sum])
    saida = os.path.join(pasta, "RELATORIO_TESTES.pdf")
    doc.subset_fonts()
    doc.save(saida, garbage=4, deflate=True)
    print(saida, len(doc), "paginas;", len(d.tabs), "tabelas;", len(d.figs), "figuras")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    gera(sys.argv[1])
