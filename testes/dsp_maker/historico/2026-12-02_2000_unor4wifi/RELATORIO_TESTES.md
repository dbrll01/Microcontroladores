# Relatório de Testes na placa UNO R4 real — DFT, FFT e Média Móvel do livro *DSP para Comunidade Maker*

**Projeto de pesquisa:** DSP para comunidade Maker — IFPR Campus Telêmaco Borba (PROEPPI)
**Códigos testados:** transcrição fiel do livro *DSP para Comunidade Maker*, 1ª ed., 2025,
de Paschoal Molinari Neto (licença MIT), pasta [`arduino/dsp_maker_codigos_originais`](../../../../arduino/dsp_maker_codigos_originais/)
**Testes:** Daniel Brasileiro de Jesus · **Orientação:** Prof. Paschoal Molinari Neto
**Data:** 2026-12-02 20:00 a 2026-12-02 20:14 · **Placa:** `arduino:renesas_uno:unor4wifi` · **Versão do repositório:** commit `8238dd1`

> Os resultados deste relatório foram **medidos na placa física**. É a repetição, com os mesmos
> sinais, tamanhos e critérios, da bateria do [relatório emulado](../../RELATORIO_TESTES.md)
> (PC e Cortex-M4 no QEMU). Valores do emulador e do livro aparecem só para comparação e estão
> identificados.

---

## 1. Objetivo

Responder, na placa real e **sem alterar o código original**, às três perguntas do relatório
emulado: **funciona?**, **quanto tempo leva?** e **está correto** frente ao NumPy?

## 2. Resumo dos resultados

| Rotina | 1. Funciona | 2. Tempo (sketch original ÷ livro) | 3. Validação NumPy |
| --- | --- | --- | --- |
| DFT básica (03) | Sim, 2 ciclo(s) completo(s) de `loop()` | 0,998 a 1,011 | 49/49 casos aprovados. Pior erro 1,1e-4 (SNR ≥ 86 dB) |
| DFT otimizada (04) | Sim, 3 ciclo(s) completo(s) de `loop()` | 0,890 a 0,894 | 49/49 casos aprovados. Pior erro 5,9e-7 (SNR ≥ 122 dB) |
| FFT (05) | Sim, 2 ciclo(s) completo(s) de `loop()` | 1,000 a 1,000 | 49/49 casos aprovados. Pior erro 7,8e-7 (SNR ≥ 120 dB) |
| Média Móvel (06/07) | Sim | 1,000 | **Idêntica** à média móvel inteira em NumPy (2048 amostras) |

## 3. Metodologia

| Etapa | O que roda na placa | Entrada | Esperas (`delay`) |
|---|---|---|---|
| **A. Sketch original** | O `.ino` do livro, compilado e gravado sem nenhuma mudança | A da própria rotina. Em A0: nada conectado (entrada flutuante) | Reais |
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

| Sketch | Erro relativo — placa | SNR — placa | Erro relativo — emulado | nan/inf/ovf | Resultado |
| --- | ---: | ---: | ---: | ---: | --- |
| 03 DFT básica | 3,2e-6 | 102 dB | 4,2e-6 | 0 | APROVADO |
| 04 DFT otimizada | 7,1e-8 | 129 dB | 1,2e-7 | 0 | APROVADO |
| 05 FFT | 2,0e-7 | 133 dB | 2,0e-7 | 0 | APROVADO |

Nos sketches 03 e 04 o sinal muda a cada ciclo de `loop()`. A placa foi avaliada no último ciclo
completo e o emulador no primeiro, por isso os erros não são iguais. Os logs estão em
[`logs_serial/`](logs_serial/).

### 4.2 Validação contra NumPy (etapa B)

Erro relativo máximo frente ao `numpy.fft.fft`, com o sinal `adc_12bits`:

| N | DFT básica: erro rel. | SNR | DFT otimizada: erro rel. | SNR | FFT: erro rel. | SNR | NumPy FFT float32 |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 8 | 6,1e-7 | 123 dB | 7,9e-8 | 140 dB | — | — | 7,2e-9 |
| 16 | 6,8e-7 | 121 dB | 6,4e-8 | 136 dB | 6,4e-8 | 136 dB | 3,7e-9 |
| 32 | 9,2e-7 | 114 dB | 7,5e-8 | 134 dB | 5,0e-8 | 137 dB | 5,9e-9 |
| 64 | 4,4e-6 | 104 dB | 6,1e-8 | 132 dB | 6,6e-8 | 136 dB | 7,7e-9 |
| 128 | 2,8e-6 | 102 dB | 7,9e-8 | 129 dB | 5,6e-8 | 135 dB | 3,7e-9 |
| 256 | 7,4e-6 | 94 dB | 6,0e-8 | 127 dB | 5,5e-8 | 135 dB | 4,1e-9 |
| 512 | 1,0e-5 | 89 dB | 1,7e-7 | 123 dB | 5,9e-8 | 135 dB | 1,9e-9 |
| 1024 | — | — | — | — | 6,1e-8 | 134 dB | 1,6e-9 |

Pior caso entre todos os sinais e tamanhos de cada rotina:

| Rotina | Aprovados | Pior erro rel. (sinal, N) | Menor SNR | Erro máx. de reconstrução | Pior erro no emulador | Casos com o mesmo erro do emulador |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| DFT básica (03) | 49/49 | 1,1e-4 (ruido_bipolar, N=512) | 87 dB | 2,80 | 1,1e-4 | 49/49 |
| DFT otimizada (04) | 49/49 | 5,9e-7 (ruido_bipolar, N=512) | 123 dB | 0,50 | 5,9e-7 | 49/49 |
| FFT (05) | 49/49 | 7,8e-7 (cosseno_bin3, N=1024) | 120 dB | 0,02 | 7,8e-7 | 49/49 |

"Mesmo erro" = o erro relativo máximo coincide com o do Cortex-M4 emulado em 6 algarismos. É uma
comparação indireta, pois os bits da saída emulada não foram guardados.

![Erro relativo](figuras/f2_erro_dft_fft.png)

### 4.3 Tempo de execução

**Etapa A — tempo impresso pelo sketch original (µs, mediana dos ciclos) e livro:**

| N | DFT básica — placa | livro | placa÷livro | DFT otimizada — placa | livro | placa÷livro | FFT — placa | livro | placa÷livro |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 8 | 669 | 662 | 1,011 | 398 | 445 | 0,894 | — | — | — |
| 16 | 2.803 | 2.803 | 1,000 | 1.634 | 1.837 | 0,890 | — | — | — |
| 32 | 11.429 | 11.430 | 1,000 | 6.600 | 7.415 | 0,890 | 3.340 | 3.340 | 1,000 |
| 64 | 104.525 | 104.650 | 0,999 | 26.475 | 29.732 | 0,890 | 6.825 | 6.825 | 1,000 |
| 128 | 814.221 | 815.569 | 0,998 | 106.013 | 119.029 | 0,891 | 14.009 | 14.009 | 1,000 |
| 256 | 4.590.053 | 4.598.355 | 0,998 | 424.140 | 476.180 | 0,891 | 28.779 | 28.779 | 1,000 |
| 512 | 22.144.397 | 22.185.840 | 0,998 | 1.696.456 | 1.904.580 | 0,891 | 59.130 | 59.129 | 1,000 |
| 1024 | — | — | — | — | — | — | 121.460 | 121.460 | 1,000 |

**Etapa B — tempo (µs), ciclos da CPU (contador DWT) e ciclos por instrução emulada:**

| N | DFT básica — µs | ciclos | ciclos/instr | DFT otimizada — µs | ciclos | ciclos/instr | FFT — µs | ciclos | ciclos/instr |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 8 | 641 | 30.636 | 2,37 | 387 | 18.438 | 2,34 | — | — | — |
| 16 | 2.696 | 129.286 | 2,36 | 1.597 | 76.566 | 2,34 | 2.611 | 125.209 | 3,73 |
| 32 | 11.013 | 528.516 | 2,36 | 6.457 | 309.832 | 2,34 | 3.328 | 159.619 | 2,32 |
| 64 | 102.208 | 4.905.888 | 1,79 | 25.906 | 1.243.352 | 2,33 | 6.808 | 326.699 | 2,31 |
| 128 | 800.354 | 38.416.854 | 1,64 | 103.726 | 4.978.730 | 2,33 | 13.968 | 670.327 | 2,30 |
| 256 | 4.518.553 | 216.890.430 | 1,60 | 414.979 | 19.918.858 | 2,33 | 28.687 | 1.376.899 | 2,30 |
| 512 | 21.812.587 | 1.047.004.030 | 1,58 | 1.659.786 | 79.669.592 | 2,33 | 58.929 | 2.828.499 | 2,30 |
| 1024 | — | — | — | — | — | — | 121.019 | 5.808.777 | 2,30 |

`ciclos/instr` = ciclos medidos na placa ÷ instruções contadas no QEMU. As instruções são de um binário
gerado por outro compilador (gcc 13.2; a placa usa gcc 7.2.1), então o valor é aproximado. Na FFT com
N = 16, o tempo inclui a impressão de `" DFT only "`.

![Tempo](figuras/f1_tempo_dft_fft.png)
![Ciclos × instruções](figuras/f6_ciclos_vs_instrucoes.png)

**Expoente de crescimento** (inclinação log-log, N = 64 a 512):

| Rotina | Placa (ciclos) | Livro UNO R4 | Instruções emuladas |
| --- | ---: | ---: | ---: |
| DFT básica | 2,57 | 2,57 | 2,63 |
| DFT otimizada | 2,00 | 2,00 | 2,00 |
| FFT | 1,04 | 1,04 | 1,04 |

**Custo de `cosf(x)+sinf(x)` em função do ângulo** (placa, mesmo laço de [`custo_cosf.c`](../../harness/arm/custo_cosf.c)):

| Ângulo x (rad) | 1 | 3 | 50 | 100 | 119 | 121 | 150 | 190 | 200 | 202 | 250 | 400 | 1000 | 3200 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Ciclos | 381 | 483 | 475 | 483 | 482 | 517 | 484 | 517 | 479 | 5.141 | 4.818 | 5.147 | 5.141 | 4.815 |

**Efeito da posição do código na flash** (N = 128, µs). O executor é recompilado com 0 a 28 bytes
extras antes do código original. As instruções da rotina são as mesmas; só o endereço muda:

| Deslocamento (bytes) | 0 | 4 | 8 | 12 | 16 | 20 | 24 | 28 | Variação máx. |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| DFT básica | 800.343 | 800.420 | 800.344 | 800.422 | 800.342 | 800.424 | 800.344 | 800.419 | 0,0 % |
| DFT otimizada | 105.100 | 103.735 | 105.098 | 103.736 | 105.099 | 103.735 | 105.099 | 103.734 | 1,3 % |
| FFT | 13.972 | 13.968 | 13.972 | 13.968 | 13.972 | 13.969 | 13.972 | 13.969 | 0,0 % |

---

## 5. Resultados — FFT com bit-reverse (05)

Picos do espectro impresso pelo sketch original na placa (N = 128):

| Bin | Amplitude da senoide | \|X[k]\| placa | \|X[k]\| NumPy |
| ---: | ---: | ---: | ---: |
| k = 5 | A = 50 | 3.157,4 | 3.157,4 |
| k = 10 | A = 20 | 1.239,4 | 1.239,4 |
| k = 35 | A = 5 | 264,0 | 264,0 |

![Espectro N=128](figuras/f3_espectro_fft128.png)

**Ganho da FFT** (ciclos na placa, etapa B):

| N | DFT otimizada ÷ FFT | DFT básica ÷ FFT |
| ---: | ---: | ---: |
| 32 | 1,9 | 3,3 |
| 64 | 3,8 | 15,0 |
| 128 | 7,4 | 57,3 |
| 256 | 14,5 | 157,5 |
| 512 | 28,2 | 370,2 |

**Fora da faixa de projeto** (a função aceita N potência de 2 entre 16 e 1024):

| N | Comportamento na placa |
| ---: | --- |
| 8 | Retorna sem calcular e sem aviso |
| 48 | Resultado inválido (erro de 1,1e0 vezes o pico) |
| 96 | Resultado inválido (erro de 1,3e0 vezes o pico) |
| 2048 | Retorna sem calcular e sem aviso |

Na placa, a função lê o arranjo global `x` (1048 posições) além de N, e não a memória vizinha como no
teste emulado. Por isso o erro para N = 48 e 96 não é comparável entre os dois relatórios. Para
N = 2048 o sinal não cabe na RAM; só o retorno antecipado foi verificado.

---

## 6. Resultados — Média Móvel (06 e 07)

### 6.1 Validação com sinal de teste (06, etapa B)

| Comparação | Resultado |
|---|---|
| vs NumPy, mesma aritmética inteira | **Idêntica** nas 2048 amostras |
| vs média móvel ideal em ponto flutuante | Erro médio -3,55 LSB, faixa [-6,25; -1,00], RMS 3,64 LSB |
| Resposta em frequência medida vs teoria | Desvio máximo 0,0030 em 65 frequências |

![Média Móvel no tempo](figuras/f4_media_movel_tempo.png)
![Resposta em frequência](figuras/f5_media_movel_freq.png)

### 6.2 Sketch 06 original com ADC real (etapa A)

| Medida | Resultado |
|---|---|
| Entrada A0 | nada conectado (entrada flutuante) |
| Amostras capturadas | 6.992 |
| Saída y | 192 a 197, média 194,6, desvio 0,96 LSB |
| Taxa real de amostragem | **233,1 amostras/s** (o sketch prevê aproximadamente 256), medida pelo relógio do PC |

Sem um sinal conhecido em A0, este teste **não valida o filtro**: mostra só que o sketch roda de forma
contínua, com saída dentro da faixa do ADC, e mede a taxa. A validação do filtro é a da seção 6.1.

### 6.3 Tempo (07)

| Medida | Resultado |
|---|---|
| Sketch original na placa, 100 mil passagens | **18.384 µs** (mediana de 42; mín. 18.384, máx. 18.384) = 8,82 ciclos por passagem |
| Livro: UNO R4 | 18.385 µs |
| Executor, entrada constante 700 | 18.804 µs (mediana de 15) |
| Saída final do filtro | y = 696 (esperado 696) |
| Cortex-M4 emulado | 9,01 instruções por passagem |

---

## 7. Análise

1. **As três rotinas de espectro foram aprovadas nos 147 casos na placa.** O erro relativo máximo
   coincide com o do Cortex-M4 emulado nos 147 casos (6 algarismos). Isso indica que a emulação
   previu bem a numérica da placa, mesmo com compiladores diferentes.
2. **Média Móvel (06):** saída idêntica à do NumPy com a mesma aritmética inteira. O viés de
   truncamento (−3,55 LSB em média) é o mesmo do relatório emulado.
3. **Tempos da 03, 05 e 07:** a placa reproduz o livro. A diferença é de até 0,2 % na 03 (1,1 % com
   N = 8) e praticamente nula na 05 e na 07. Isso atende à recomendação 2 da seção 7 do relatório
   emulado, de medir de novo o sketch 03 atual na placa.
4. **`cosf`/`sinf` lentas acima de ≈ 201 rad, confirmado na placa.** O par `cosf+sinf` passa de 479
   ciclos (200 rad) para 5.141 ciclos (202 rad). É a causa do salto de tempo da DFT básica entre
   N = 32 e N = 64.
5. **Tempo da DFT otimizada (04): 11 % menor que o do livro em quase todos os N. Causa não
   identificada.**
   - Os tempos são estáveis: 106.013 µs (N = 128) também na rodada prévia.
   - Testei se a posição do código na flash explicaria a diferença. **Não explica:** deslocar o código
     de 0 a 28 bytes muda o tempo em no máximo 1,3 %.
   - Hipóteses em aberto, não testadas: a tabela do livro pode ter sido medida com outra versão do
     código ou do core Arduino. Recomendo verificar com o autor.
6. **Etapa A × etapa B:** o mesmo código original roda até cerca de 4 % mais rápido no executor na 03
   e na 04, e 2,3 % mais lento na 07. Por isso a comparação com o livro usa só a etapa A, que é o
   sketch sem alteração. A causa dessa diferença não foi isolada.
7. **Taxa de amostragem da 06:** 233 amostras/s, 9 % abaixo das 256 previstas. Quem usar o filtro com
   frequência de corte em Hz deve considerar a taxa real.
8. **`setup()`:** a placa não reinicia quando o PC abre a serial, então o cabeçalho de `setup()` não
   aparece nos logs da etapa A. Ele foi executado e conferido na etapa B.

**Rodada prévia:** os logs em [`logs_serial/rodada_previa/`](logs_serial/rodada_previa/) são de uma
captura feita antes, no mesmo dia, com `valida_serial_placa.py`. Os cinco sketches também foram
aprovados. Os tempos da 03 diferem em até 0,2 % entre as duas rodadas; os da 04, 05 e 07 são iguais,
com diferença máxima de 1 µs.

**Ordem de execução:** o passo [5c] (posição na flash) e a compilação limpa do Anexo B rodaram logo
depois do restante da bateria, na mesma placa.

## 8. Limitações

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

| Arquivo | SHA-256 | Igual ao relatório emulado |
| --- | --- | --- |
| `03_dft_basica.ino` | `6d7d956575d6a088681b33df93ca017bccfbcb3fc48631d609e22879f1465be0` | sim |
| `04_dft_otimizada.ino` | `9c5ead98b44309280068f265eb5b9ab7154fc6cb3791998a2c5cb05d1f277a67` | sim |
| `05_fft_bitreverse.ino` | `b246f4f3b5a4f0fa3f9a506e05421a198a4cc50e9437ff7460b9b2e914c41214` | sim |
| `06_filtro_media_movel.ino` | `a7f4c31161cfd62f60ac006ec8f8e86e3d56e52549f13a4341335f30f455e07e` | sim |
| `07_media_movel_tempo.ino` | `74a4a70edf78a613a61e8432062fcc9e79a04d2077ebe52b6bc81499d069cc61` | sim |

## Anexo B — Compilação dos originais

| Sketch | Flash (bytes) | RAM global (bytes) | Avisos (`--warnings all`) |
| --- | ---: | ---: | --- |
| `03_dft_basica` | 58.056 | 12.900 | nenhum |
| `04_dft_otimizada` | 58.152 | 12.900 | nenhum |
| `05_fft_bitreverse` | 59.220 | 19.328 | 'prng_seed' defined but not used [-Wunused-variable]; unused variable 'ln' [-Wunused-variable]; unused variable 'prng_seed' [-Wunused-variable] |
| `06_filtro_media_movel` | 52.236 | 6.788 | nenhum |
| `07_media_movel_tempo` | 52.668 | 6.800 | nenhum |

## Anexo C — Ambiente

| Item | Versão |
| --- | --- |
| Placa | `arduino:renesas_uno:unor4wifi` |
| Core | arduino:renesas_uno 1.6.0 |
| Informado pela placa | `INFO sketch=03_dft_basica sizeof(int)=4 sizeof(long)=4 sizeof(float)=4 clock=48000000 gcc=7.2.1 20170904 (release) [ARM/embedded-7-branch revision 255204]` |
| arduino-cli | arduino-cli  Version: 1.6.0 Commit: 50a0e80da Date: 2026-11-10T15:30:44Z |
| Python / NumPy | 3.12.10 / 2.5.5 |
| PC | Windows-11-10.0.26200-SP0 |
