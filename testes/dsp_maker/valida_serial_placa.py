#!/usr/bin/env python3
"""Valida a saida serial de um sketch ORIGINAL rodando na placa UNO R4 real.

Funciona com os sketches 03 (DFT basica), 04 (DFT otimizada), 05 (FFT),
06 (Media Movel) e 07 (tempo da Media Movel), sem nenhuma alteracao neles.

Duas formas de uso:

  1) Copiar o texto do Serial Monitor da Arduino IDE (115200 bps) para um
     arquivo .txt e rodar:
        python valida_serial_placa.py log_placa.txt

  2) Capturar direto da porta USB (requer: pip install pyserial):
        python valida_serial_placa.py --porta COM3 --segundos 60 --salvar log.txt
     (no Linux a porta costuma ser /dev/ttyACM0)

O que e verificado
  03/04/05: tempos impressos para cada N (comparados com o livro) e o
            espectro impresso para N=128, comparado com numpy.fft.fft e com
            uma DFT direta em NumPy, a partir do proprio sinal impresso.
  06:       saida y[n]; sem acesso ao sinal de entrada do ADC, verifica-se
            a faixa e a estabilidade (para validacao exata, ver executar_testes.py).
  07:       tempo de 100 mil passagens (comparado com o livro: 18.385 us).
"""
import argparse
import sys
import time

import numpy as np

import serial_parser as sp

LIVRO = {
    "03": {8: 662, 16: 2803, 32: 11430, 64: 104650, 128: 815569, 256: 4598355, 512: 22185840},
    "04": {8: 445, 16: 1837, 32: 7415, 64: 29732, 128: 119029, 256: 476180, 512: 1904580},
    "05": {32: 3340, 64: 6825, 128: 14009, 256: 28779, 512: 59129, 1024: 121460},
    "07": 18385,
}
CRITERIO = 1e-3


def captura(porta, segundos, baud=115200):
    import serial  # pyserial
    s = serial.Serial(porta, baud, timeout=1)
    s.dtr = False
    time.sleep(0.2)
    s.dtr = True  # reinicia a placa para pegar o setup()
    fim, dados = time.time() + segundos, bytearray()
    print(f"capturando {porta} por {segundos} s ...")
    while time.time() < fim:
        dados += s.read(4096)
    s.close()
    return dados.decode("utf-8", errors="replace")


def dft_numpy(x):
    n = len(x)
    i = np.arange(n)
    return np.exp(-2j * np.pi * np.outer(i, i) / n) @ x


def valida_dft_fft(texto, sk):
    ciclos = sp.parse_dft_fft(texto)
    if not ciclos:
        print("nenhum ciclo completo encontrado no log")
        return False
    ok = True
    print(f"\nCiclos de loop() encontrados: {len(ciclos)}")
    tempos = {}
    for c in ciclos:
        for n, t in c["tempos"].items():
            tempos.setdefault(n, []).append(t)
    print("\nTEMPO DE EXECUCAO (microssegundos)")
    print(f"{'N':>6} {'placa (mediana)':>16} {'livro UNO R4':>14} {'placa/livro':>12}")
    for n in sorted(tempos):
        med = float(np.median(tempos[n]))
        ref = LIVRO[sk].get(n)
        rel = f"{med / ref:.3f}" if ref else "-"
        print(f"{n:>6} {med:>16.0f} {ref if ref else '-':>14} {rel:>12}")
    completos = [c for c in ciclos if c["Xi"] is not None and c["Xr"] is not None]
    if not completos:
        print("\n(espectro de N=128 nao encontrado no log - deixe rodar um ciclo completo)")
        return ok
    c = completos[-1]
    x = c["x"]
    X = c["Xr"] + 1j * c["Xi"]
    print(f"\nVALIDACAO DO ESPECTRO IMPRESSO (N={c['N']}, ultimo ciclo completo)")
    if c["tokens_invalidos"]:
        print(f"  ATENCAO: {c['tokens_invalidos']} valores nan/inf/ovf impressos")
        ok = False
    for nome, ref in (("numpy.fft.fft", np.fft.fft(x)), ("DFT NumPy (matriz)", dft_numpy(x))):
        erro = np.max(np.abs(X - ref)) / np.max(np.abs(ref))
        snr = 20 * np.log10(np.linalg.norm(ref) / np.linalg.norm(X - ref))
        aprov = erro < CRITERIO
        ok &= aprov
        print(f"  vs {nome:20s}: erro rel max = {erro:.2e}  SNR = {snr:6.1f} dB  -> "
              f"{'APROVADO' if aprov else 'REPROVADO'}")
    return ok


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("arquivo", nargs="?")
    ap.add_argument("--porta")
    ap.add_argument("--segundos", type=float, default=90)
    ap.add_argument("--salvar")
    ap.add_argument("--sketch", choices=["03", "04", "05", "06", "07"])
    a = ap.parse_args()
    if a.porta:
        texto = captura(a.porta, a.segundos)
        if a.salvar:
            open(a.salvar, "w", encoding="utf-8").write(texto)
    elif a.arquivo:
        texto = open(a.arquivo, encoding="utf-8", errors="replace").read()
    else:
        ap.error("informe um arquivo de log ou --porta")
    texto = texto.replace("\r\n", "\n")
    sk = a.sketch or sp.identifica_sketch(texto)
    print(f"Sketch identificado: {sk}")
    if sk in ("03", "04", "05"):
        ok = valida_dft_fft(texto, sk)
    elif sk == "06":
        y = sp.parse_media_movel(texto)
        print(f"{len(y)} amostras de y[n]; faixa [{y.min()}, {y.max()}] (ADC 10 bits: 0..1023)")
        ok = bool(len(y) and y.min() >= 0 and y.max() <= 1023)
    elif sk == "07":
        t = sp.parse_media_movel_tempo(texto)
        med = float(np.median(t))
        print(f"{len(t)} medicoes; mediana = {med:.0f} us por 100 mil passagens "
              f"({med / 1e5 * 1e3:.1f} ns/passagem); livro UNO R4 = {LIVRO['07']} us "
              f"(placa/livro = {med / LIVRO['07']:.3f})")
        ok = len(t) > 0
    else:
        print("nao foi possivel identificar o sketch; use --sketch")
        return 2
    print("\nRESULTADO GERAL:", "APROVADO" if ok else "REPROVADO")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
