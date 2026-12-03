# Testes dos códigos originais — DSP para Comunidade Maker

Testes de funcionamento, tempo de execução e validação numérica (contra NumPy) das rotinas
**DFT básica (03), DFT otimizada (04), FFT bit-reverse (05) e Média Móvel (06/07)** do livro
*DSP para Comunidade Maker* (P. Molinari Neto, 2025).

📄 **Relatório emulado (PC e Cortex-M4 no QEMU):** [`RELATORIO_TESTES.md`](RELATORIO_TESTES.md)

🔌 **Testes na placa UNO R4 real:** [`historico/`](historico/README.md)

## Regra principal

Os sketches em [`arduino/dsp_maker_codigos_originais`](../../arduino/dsp_maker_codigos_originais/)
**não são copiados nem alterados**. Cada teste faz `#include` do `.ino` original, e uma camada
mínima emula a API Arduino (`harness/shim/Arduino.h`). O script confere a integridade com o
git e com hashes SHA-256.

## Estrutura

```
testes/dsp_maker/
├── RELATORIO_TESTES.md      # relatório com resultados e análise
├── executar_testes.py       # roda tudo: compila, testa, mede, gera figuras e JSON
├── executar_testes_placa.py # a mesma bateria na placa UNO R4 REAL (grava, testa, mede)
├── relatorio_placa.py       # gera relatório, figuras e o índice do histórico
├── relatorio_pdf.py         # gera o PDF de uma rodada (Edge/Chrome e pymupdf)
├── historico/               # acervo: uma pasta por execução na placa real
├── valida_serial_placa.py   # valida o log serial de uma placa UNO R4 real contra o NumPy
├── serial_parser.py         # leitura da saída serial dos sketches (usado pelos dois scripts)
├── harness/
│   ├── shim/Arduino.h       # emulação mínima da API Arduino (Serial, micros, analogRead...)
│   ├── w_03.cpp ... w_07.cpp# wrappers do PC: #include do .ino original
│   ├── placa/               # executor que roda na placa UNO R4 real
│   └── arm/                 # execução no Cortex-M4F emulado (QEMU mps2-an386)
└── resultados/
    ├── resultados.json      # todos os números
    ├── saida_console.txt    # resumo da última execução
    ├── figuras/             # gráficos do relatório
    └── logs_serial/         # saídas seriais emuladas (PC e Cortex-M4)
```

## Como rodar

Requisitos (Linux ou WSL): `g++`, Python 3, `numpy` e `matplotlib`.

```bash
pip install numpy matplotlib
```

Opcional, para os testes no Cortex-M4 emulado:

```bash
sudo apt-get install gcc-arm-none-eabi libnewlib-arm-none-eabi qemu-system-arm
```

Executar (cerca de 1 minuto):

```bash
python3 executar_testes.py
```

Sem o Cortex-M4:

```bash
python3 executar_testes.py --sem-arm
```

## Bateria completa na placa UNO R4 real

Requisitos: `arduino-cli` com o core `arduino:renesas_uno` e `pip install numpy matplotlib pyserial`.
O script **grava vários programas na placa**, substituindo o que estiver nela.

```bash
python executar_testes_placa.py --porta COM5
```

Dura cerca de 30 minutos e cria `historico/<data>_<hora>_<placa>/` com relatório, figuras, logs e
`resultados.json`, sem sobrescrever execuções anteriores. Se algo estiver ligado em A0, informe com
`--entrada-a0 "descrição"`. Comentários manuais vão em `analise.md`, na pasta da execução; depois rode
`python executar_testes_placa.py --relatorio historico/<pasta>`.

## Validando um log serial avulso da placa

1. Carregue o sketch original (por exemplo, `05_fft_bitreverse.ino`) pela Arduino IDE.
2. Abra o Serial Monitor a 115200 bps, deixe rodar pelo menos um ciclo completo e salve o
   texto em um arquivo.
3. Rode:

```bash
python valida_serial_placa.py log_placa.txt
```

Ou capture direto pela USB (requer `pip install pyserial`):

```bash
python valida_serial_placa.py --porta COM3 --segundos 120 --salvar log_placa.txt
```

O script identifica o sketch, compara os tempos com as tabelas do livro e valida o espectro
impresso contra `numpy.fft.fft` e contra uma DFT direta em NumPy.
