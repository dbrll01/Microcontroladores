"""Leitura (parsing) da saida serial dos sketches originais do livro
"DSP para Comunidade Maker".

Serve tanto para o texto produzido pela emulacao (PC ou Cortex-M4 no QEMU)
quanto para o texto copiado do Serial Monitor da Arduino IDE rodando na
placa UNO R4 real. Nenhuma suposicao alem do formato impresso pelos proprios
sketches (dsp_print_int / dsp_print_float / mensagens de tempo).
"""
import re

import numpy as np

RE_TEMPO = re.compile(r"N=\s*(\d+)\s+tempo\s+(DFT|FFT)\s+microsec\s+(\d+)")
RE_NUM = re.compile(r"-?\d+(?:\.\d+)?|nan|inf|ovf")
CABECALHOS = {
    "entrada": re.compile(r"Sinal de entrada - inteiro\s*(\d+)"),
    "real": re.compile(r"Sinal de sa\S*da - Real\s*(\d+)"),
    "imag": re.compile(r"Sinal de sa\S*da - Imagin\S*rio\s*(\d+)"),
}


def identifica_sketch(texto):
    """Descobre qual sketch gerou o log a partir das mensagens de setup/loop."""
    if "teste de tempo do Filtro MM" in texto:
        return "07"
    if "teste do Filtro MM" in texto:
        return "06"
    if "FFT" in texto:
        return "05"
    if "otimizada" in texto:
        return "04"
    if "DFT" in texto:
        return "03"
    return None


def _arranjo_apos(texto, pos):
    """Le o arranjo '[ v0, v1, ... ]' que comeca depois da posicao pos."""
    ini = texto.find("[", pos)
    fim = texto.find("]", ini)
    if ini < 0 or fim < 0:
        return None, pos
    vals = []
    for tok in RE_NUM.findall(texto[ini + 1:fim]):
        vals.append(float("nan") if tok in ("nan", "inf", "ovf") else float(tok))
    return np.array(vals), fim + 1


def parse_dft_fft(texto):
    """Retorna lista de ciclos de loop(); cada ciclo tem tempos e arranjos.

    ciclo = {"tempos": {N: microssegundos}, "x": array, "Xr": array,
             "Xi": array, "N": int, "tokens_invalidos": int}
    """
    ciclos = []
    partes = re.split(r"Piscando o LED[^\n]*\n", texto)
    for parte in partes[1:] if len(partes) > 1 else partes:
        c = {"tempos": {}, "N": None, "x": None, "Xr": None, "Xi": None}
        for m in RE_TEMPO.finditer(parte):
            c["tempos"][int(m.group(1))] = int(m.group(3))
        pos = 0
        for chave, nome in (("entrada", "x"), ("real", "Xr"), ("imag", "Xi")):
            m = CABECALHOS[chave].search(parte, pos)
            if not m:
                break
            c["N"] = int(m.group(1))
            c[nome], pos = _arranjo_apos(parte, m.end())
        c["tokens_invalidos"] = len(re.findall(r"\bnan\b|\binf\b|\bovf\b", parte))
        if c["tempos"] or c["x"] is not None:
            ciclos.append(c)
    return ciclos


def parse_media_movel(texto):
    """Sketch 06: sequencia de y[n] impressa (inteiros separados por espaco)."""
    corpo = texto.split("Iniciando o teste do Filtro MM", 1)[-1]
    corpo = corpo.replace("Piscando o LED", " ")
    return np.array([int(t) for t in re.findall(r"-?\d+", corpo)], dtype=np.int64)


def parse_media_movel_tempo(texto):
    """Sketch 07: tempos (us) de 100 mil passagens da Media Movel."""
    corpo = texto.split("Iniciando o teste de tempo do Filtro MM", 1)[-1]
    corpo = corpo.replace("Piscando o LED", " ")
    return np.array([int(t) for t in re.findall(r"-?\d+", corpo)], dtype=np.int64)
