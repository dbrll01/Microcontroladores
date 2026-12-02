# Relatório de Testes — DFT, FFT e Média Móvel do livro *DSP para Comunidade Maker*

**Projeto de pesquisa:** DSP para comunidade Maker — IFPR Campus Telêmaco Borba (PROEPPI)
**Códigos testados:** transcrição fiel do livro *DSP para Comunidade Maker*, 1ª ed., 2025,
de Paschoal Molinari Neto (licença MIT), pasta [`arduino/dsp_maker_codigos_originais`](../../arduino/dsp_maker_codigos_originais/)
**Testes:** Daniel Brasileiro de Jesus · **Orientação:** Prof. Paschoal Molinari Neto
**Data:** 02/12/2026 · **Versão do repositório testada:** commit `44a6ae4`

> **Atualização:** a bateria foi repetida na placa UNO R4 real. Ver o
> [histórico de testes](historico/README.md). Este relatório continua como registro da rodada emulada.

---

## 1. Objetivo

Testar três rotinas do livro, **sem alterar o código original**:

| Rotina | Arquivo | Capítulo |
|---|---|---|
| DFT básica | `03_dft_basica.ino` (`dsp_dft_basic`) | III |
| DFT otimizada | `04_dft_otimizada.ino` (`dsp_dft_opt`) | III |
| FFT com bit-reverse | `05_fft_bitreverse.ino` (`dsp_FFT_br`, `dsp_DFT_space`) | IV |
| Média Móvel (M = 8) | `06_filtro_media_movel.ino` e `07_media_movel_tempo.ino` | V |

Para cada uma, o teste responde a três perguntas:

1. **Funciona?** O código compila e roda, e as saídas são números válidos.
2. **Quanto tempo leva?** Tempo de execução, comparado com as medições do livro no UNO R4.
3. **Está correto?** Comparação com `numpy.fft.fft` e com uma DFT direta em NumPy.

## 2. Resumo dos resultados

| Rotina | 1. Funciona | 2. Tempo | 3. Validação NumPy |
|---|---|---|---|
| DFT básica (03) | **Sim.** Compila sem avisos e roda no PC e no Cortex-M4 | Crescimento acima de O(N²) no ARM (expoente 2,6), como no livro | **Aprovada**: 49/49 casos. Pior erro 1,1×10⁻⁴ do pico (SNR ≥ 87 dB) |
| DFT otimizada (04) | **Sim.** Compila sem avisos | O(N²) exato (expoente 2,00). Até 19× menos instruções que a 03 no Cortex-M4 | **Aprovada**: 49/49. Pior erro 6,7×10⁻⁷ (SNR ≥ 123 dB). É **mais precisa** que a 03 |
| FFT bit-reverse (05) | **Sim.** Dois avisos inofensivos (variáveis não usadas) | O(N log N) (expoente 1,04, igual ao livro). 28× menos instruções que a 04 com N=512 | **Aprovada**: 49/49. Pior erro 7,8×10⁻⁷ (SNR ≥ 120 dB) |
| Média Móvel (06/07) | **Sim.** Compila sem avisos | 9,0 instruções por passagem no Cortex-M4; o livro mediu 8,8 ciclos | **Idêntica bit a bit** à média móvel inteira em NumPy. Resposta em frequência igual à teoria |

> **Conclusão geral:** as quatro rotinas funcionam e produzem resultados corretos frente ao
> NumPy, dentro do esperado para precisão simples (`float` de 32 bits). Os tempos
> publicados no livro são coerentes com a quantidade de instruções que o código executa no
> processador do UNO R4.

## 3. Metodologia

### 3.1 Regra: o código original não pode mudar

Os testes **não copiam nem editam** os `.ino`. Cada arquivo de teste
([`harness/w_03.cpp`](harness/w_03.cpp) etc.) faz `#include` do sketch original. Uma camada
mínima ([`harness/shim/Arduino.h`](harness/shim/Arduino.h)) fornece as funções da API Arduino
que o sketch usa:

| Função Arduino | Comportamento no teste |
|---|---|
| `Serial.print / println` | Guarda o texto em memória, com a mesma formatação do Arduino (inclusive `printFloat` com 4 casas) |
| `micros()` | Relógio do computador |
| `delay`, `delayMicroseconds` | Não esperam, para o teste rodar rápido |
| `analogRead(A0)` | Devolve as amostras de um sinal de teste |
| `sq(x)` | Mesma macro do Arduino: `((x)*(x))` |

A integridade foi verificada de duas formas:

- O `git status` não mostra nenhuma alteração na pasta dos originais.
- O hash SHA-256 de cada `.ino` está registrado no Anexo A.

Também conferi, linha a linha, que todo o código dos arquivos 03 a 07 aparece no PDF do livro.

### 3.2 Plataformas de teste

| Plataforma | Para que serve | Detalhes |
|---|---|---|
| **PC x86-64** | Validação em massa e tempo no PC | g++ 13.3 `-Os`. `int` e `float` de 32 bits, como no UNO R4 |
| **Cortex-M4F emulado** | Mesma CPU e mesma biblioteca matemática da placa | `arm-none-eabi-g++ 13.2 -Os -mcpu=cortex-m4 -mfpu=fpv4-sp-d16 -mfloat-abi=hard`, newlib. Executado no QEMU 8.2, placa `mps2-an386` (Cortex-M4 com FPU). `sizeof(int)=sizeof(long)=4`, como no UNO R4 |
| **UNO R4 real** | Tempo absoluto na placa | Valores **publicados no livro** (Cap. III, IV e V). O script [`valida_serial_placa.py`](valida_serial_placa.py) permite refazer a medição na placa |

**Por que emular o Cortex-M4?** O microcontrolador RA4M1 do UNO R4 é um Cortex-M4F, e o
core Arduino usa o compilador `arm-none-eabi-gcc` com a biblioteca matemática newlib. As
funções `cos`, `sin` e `sqrt` da newlib são diferentes das do PC (glibc). Rodar no Cortex-M4
emulado reproduz a numérica e a contagem de instruções do código na arquitetura real.
O emulador **não** reproduz o tempo real em microssegundos.

### 3.3 Validação numérica

- **Referências:**
  - `numpy.fft.fft` em precisão dupla;
  - uma **DFT direta em NumPy**, X = W·x com W[k,n] = e^(−j2πkn/N).

  As duas referências concordam entre si em 8×10⁻¹⁴, então dá no mesmo usar qualquer uma.
- **Convenção:** o espectro original corresponde a `X = Xr + j·Xi`, a mesma do NumPy.
  O livro escreve `X = XR − i·XI`. É a mesma coisa, porque no código `Xi = −Σ x·sen(·)`.
- **Sinais de teste** (todos inteiros, como exige a assinatura `int *x`):

  | Sinal | Descrição |
  |---|---|
  | `prng_livro` | Mesma sequência pseudoaleatória gerada no `loop()` dos sketches 03/04, valores de 0 a 65536 |
  | `senoides_livro` | Sinal de teste do sketch 05: 3 senoides, A = 50, 20 e 5 |
  | `impulso`, `dc` | Impulso e nível constante |
  | `cosseno_bin3` | Cosseno exatamente no bin k = 3 |
  | `adc_12bits` | Valores aleatórios de 0 a 4095 |
  | `ruido_bipolar` | Valores aleatórios de −2048 a 2047 |

  Tamanhos: N = 8 a 512 para as DFTs (como no livro) e N = 16 a 1024 para a FFT.
  São 7 sinais × 7 tamanhos = 49 casos por rotina, em cada plataforma.
- **Métricas:**
  - erro relativo máximo = max|X − X_ref| / max|X_ref|;
  - SNR = 20·log₁₀(‖X_ref‖ / ‖X − X_ref‖);
  - erro de reconstrução: aplica-se a IFFT do NumPy ao espectro original e mede-se a
    diferença para o sinal de entrada.
- **Critério de aprovação:** erro relativo máximo **< 0,1 %** do pico do espectro e nenhum
  `nan`/`inf`.
- **Referência de precisão:** `numpy.fft.fft` em `float32`, mostrada nas tabelas. Indica o
  menor erro possível com precisão simples.

### 3.4 Tempo de execução

1. **Livro (UNO R4 real):** tabelas dos Cap. III, IV e V.
2. **Instruções no Cortex-M4:** o QEMU no modo determinístico (`-icount shift=0`) avança o
   relógio virtual 1 ns por instrução executada. Um timer de hardware da placa emulada,
   calibrado com um laço de instruções conhecidas, conta exatamente as instruções de cada
   chamada da função original.
   - Dividindo os ciclos medidos no livro (µs × 48 MHz) pelas instruções, obtém-se o
     **número de ciclos por instrução**.
   - Se esse número fica constante ao variar N, as medições do livro e o código são
     coerentes entre si.
3. **PC:** a mediana de 5 rodadas compara as funções originais com `numpy.fft.fft` e com a
   DFT NumPy.

---

## 4. Resultados — DFT básica (03) e DFT otimizada (04)

### 4.1 Funcionamento

Os sketches completos rodaram no PC e no Cortex-M4 emulado, com `setup()` e um ciclo de
`loop()`:

- imprimiram os tempos para N = 8, 16, 32, 64, 128, 256 e 512;
- imprimiram a entrada e o espectro com N = 128;
- não apareceu nenhum `nan`, `inf` ou `ovf`.

O espectro impresso na serial, lido de volta e comparado com o NumPy, deu:

| Sketch | Erro relativo — PC | Erro relativo — Cortex-M4 | SNR |
|---|---:|---:|---:|
| 03 DFT básica | 4,2e-6 | 4,2e-6 | 101 dB |
| 04 DFT otimizada | 8,9e-8 | 1,2e-7 | 129 dB |

Os logs estão em [`resultados/logs_serial/`](resultados/logs_serial/).

### 4.2 Validação contra NumPy

Erro relativo máximo frente ao `numpy.fft.fft`, com o sinal `adc_12bits`, no Cortex-M4:

| N | DFT básica: erro rel. | SNR | DFT otimizada: erro rel. | SNR | FFT: erro rel. | SNR | NumPy FFT float32 |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 8 | 6,1e-7 | 123 dB | 7,9e-8 | 140 dB | — | — | 7,2e-9 |
| 16 | 6,8e-7 | 121 dB | 6,4e-8 | 136 dB | 6,4e-8 | 136 dB | 3,7e-9 |
| 32 | 9,2e-7 | 114 dB | 7,5e-8 | 134 dB | 5,0e-8 | 137 dB | 5,9e-9 |
| 64 | 4,4e-6 | 104 dB | 6,1e-8 | 132 dB | 6,6e-8 | 136 dB | 7,7e-9 |
| 128 | 2,8e-6 | 102 dB | 7,9e-8 | 129 dB | 5,6e-8 | 135 dB | 3,7e-9 |
| 256 | 7,4e-6 | 94 dB | 6,0e-8 | 127 dB | 5,5e-8 | 135 dB | 4,1e-9 |
| 512 | 1,0e-5 | 89 dB | 1,7e-7 | 123 dB | 5,9e-8 | 135 dB | 1,9e-9 |
| 1024 | — | — | — | — | 6,1e-8 | 134 dB | 1,6e-9 |

Pior caso entre todos os 49 sinais e tamanhos de cada rotina:

| Rotina | Plataforma | Aprovados | Pior erro rel. (sinal, N) | Menor SNR | Erro máx. de reconstrução |
|---|---|---:|---|---:|---:|
| DFT básica (03) | PC x86-64 | 49/49 | 1,1e-4 (ruido_bipolar, N=512) | 87 dB | 2,79 |
| DFT básica (03) | Cortex-M4F | 49/49 | 1,1e-4 (ruido_bipolar, N=512) | 87 dB | 2,80 |
| DFT otimizada (04) | PC x86-64 | 49/49 | 6,7e-7 (ruido_bipolar, N=512) | 124 dB | 0,46 |
| DFT otimizada (04) | Cortex-M4F | 49/49 | 5,9e-7 (ruido_bipolar, N=512) | 123 dB | 0,50 |
| FFT bit-reverse (05) | PC x86-64 | 49/49 | 6,1e-7 (cosseno_bin3, N=512) | 125 dB | 0,02 |
| FFT bit-reverse (05) | Cortex-M4F | 49/49 | 7,8e-7 (cosseno_bin3, N=1024) | 120 dB | 0,02 |

O erro de reconstrução está em unidades do sinal de entrada. Os sinais vão até 4096, ou até
65536 no caso do PRNG.

![Erro relativo](resultados/figuras/f2_erro_dft_fft.png)

**Análise:**

- **As duas DFTs estão corretas.** Mesmo o pior caso da DFT básica (0,011 %) fica bem abaixo
  do critério de 0,1 %.
- **A DFT otimizada é mais precisa que a básica**, não menos. O livro diz que a otimização
  vem "sem degradação perceptível da exatidão". O teste mostra que ela na verdade melhora a
  exatidão: o erro da 04 é de 7 a 180 vezes menor que o da 03, conforme o sinal e o N.
  O motivo está nos ângulos:
  - Na DFT básica, `radianos = (2*pi*k*n)/N` é calculado em `float` com valores que crescem
    até cerca de 2πN, ou seja, ~3200 rad com N=512. Um `float` com valor ~3200 tem
    resolução de ~2×10⁻⁴ rad, e esse erro de fase vai para o seno e o cosseno.
  - A versão otimizada reduz o ângulo para [0, 1) antes de multiplicar por 2π
    (`pre_radianos -= long(pre_radianos)`). Com isso o ângulo é representado com toda a
    resolução.
- **O seno via `sqrt(1 − cos²)` não gerou NaN** em nenhum dos 98 casos das versões 04/05,
  nem no PC nem no Cortex-M4. Com `cosf` da newlib ou da glibc, |cos| ≤ 1 e então
  1 − cos² ≥ 0 em ponto flutuante. A proteção anti-NaN da adaptação para o R3 não é
  necessária no R4 com estas bibliotecas, mas também não atrapalha.
- **PC e Cortex-M4** dão resultados praticamente iguais: diferença ≤ 1,2×10⁻⁶ do pico.
  A diferença vem das implementações de `cosf`/`sinf` (glibc no PC, newlib no ARM).
  Os resultados são idênticos bit a bit em 7 dos 49 casos de cada rotina (o sinal impulso,
  em todos os N).

### 4.3 Tempo de execução

Comparação entre o tempo medido no livro (UNO R4) e as instruções executadas pelo mesmo
código no Cortex-M4 emulado:

| N | DFT básica — livro (µs) | instruções | ciclos/instr | DFT otimizada — livro (µs) | instruções | ciclos/instr | FFT — livro (µs) | instruções | ciclos/instr |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 8 | 662 | 12.920 | 2,46 | 445 | 7.880 | 2,71 | — | — | — |
| 16 | 2.803 | 54.760 | 2,46 | 1.837 | 32.680 | 2,70 | — | 33.600 | — |
| 32 | 11.430 | 223.840 | 2,45 | 7.415 | 132.600 | 2,68 | 3.340 | 68.720 | 2,33 |
| 64 | 104.650 | 2.744.800 | 1,83 | 29.732 | 532.840 | 2,68 | 6.825 | 141.440 | 2,32 |
| 128 | 815.569 | 23.468.880 | 1,67 | 119.029 | 2.135.200 | 2,68 | 14.009 | 291.120 | 2,31 |
| 256 | 4.598.355 | 135.941.520 | 1,62 | 476.180 | 8.546.560 | 2,67 | 28.779 | 598.880 | 2,31 |
| 512 | 22.185.840 | 663.061.200 | 1,61 | 1.904.580 | 34.193.920 | 2,67 | 59.129 | 1.231.280 | 2,31 |
| 1024 | — | — | — | — | — | — | 121.460 | 2.529.880 | 2,30 |

`ciclos/instr` = (tempo do livro × 48 MHz) ÷ instruções. Um valor constante ao longo de N
indica medição do livro e código coerentes.

![Instruções × tempo do livro](resultados/figuras/f6_instrucoes_vs_livro.png)

**Análise:**

- **DFT otimizada:** os ciclos por instrução ficam entre 2,67 e 2,71 de N=8 a N=512, quase
  constantes. As instruções por N² também são constantes (≈130). Isso confirma O(N²) e a
  coerência com as medições do livro.
- **DFT básica:** o livro mostra um salto anômalo entre N=32 e N=64. O tempo multiplica por
  9,2, quando O(N²) prevê 4. A contagem de instruções **reproduz esse salto** (×12,3) e
  mostra a causa:
  - O maior ângulo calculado é 2π(N−1)²/N: ≈189 rad com N=32 e ≈390 rad com N=64.
  - A `cosf`/`sinf` da newlib usa uma redução de argumento rápida até |x| ≈ 201 rad
    (2⁷·π/2). Acima disso, troca para um algoritmo de precisão estendida muito mais lento.
    Medi isso diretamente no Cortex-M4 emulado
    ([`harness/arm/custo_cosf.c`](harness/arm/custo_cosf.c)):

    | Ângulo x (rad) | 1 | 50 | 100 | 150 | 200 | **202** | 400 | 3200 |
    |---|---:|---:|---:|---:|---:|---:|---:|---:|
    | Instruções por `cosf(x)+sinf(x)` | 180 | 205 | 212 | 212 | 215 | **3309** | 3316 | 3098 |

  - Por isso as instruções por N² sobem de ≈219 (N ≤ 32) para ≈2529 (N = 512).
  - É justamente o efeito que a otimização (a) do livro elimina ao limitar o ângulo a
    [0, 2π).
- **Expoente de crescimento** (inclinação log-log, N = 64 a 512):

  | Rotina | Instruções Cortex-M4 | Livro UNO R4 | PC |
  |---|---:|---:|---:|
  | DFT básica | 2,63 | 2,57 | 2,03 |
  | DFT otimizada | 2,00 | 2,00 | 2,01 |
  | FFT | 1,04 | 1,04 | 1,04 |

- **No PC, a otimização da DFT quase não ajuda** (1,0 a 1,1×), porque a `cosf` da glibc não
  fica mais lenta com ângulos grandes. O ganho de 1,5 a 11,8× relatado no livro **depende da
  biblioteca matemática do ARM**. Isso é importante para quem portar o código para outras
  placas.

Tempos no PC (µs, mediana de 5 rodadas; Intel Xeon 2,3 GHz, um núcleo):

| N | DFT básica (03) | DFT otimizada (04) | FFT (05) | NumPy DFT (matriz) | NumPy FFT |
|---:|---:|---:|---:|---:|---:|
| 8 | 1,1 | 1,1 | — | 6,3 | 2,7 |
| 16 | 4,9 | 4,9 | 6,0 | 10,0 | 2,9 |
| 32 | 20,5 | 20,8 | 12,1 | 23,4 | 3,0 |
| 64 | 85,6 | 81,3 | 24,8 | 111,4 | 3,2 |
| 128 | 363,7 | 339,2 | 54,1 | 385,0 | 3,8 |
| 256 | 1.461,1 | 1.336,8 | 106,1 | 1.459,6 | 4,6 |
| 512 | 5.844,1 | 5.326,0 | 219,2 | 9.944,0 | 6,4 |
| 1024 | — | — | 452,4 | 48.653,4 | 9,6 |

![Tempo de execução](resultados/figuras/f1_tempo_dft_fft.png)

- As DFTs originais em C ficam **no mesmo nível ou mais rápidas que a DFT direta em NumPy**.
  Com N=512, a DFT NumPy precisa montar uma matriz W de 512×512 números complexos.
- A `numpy.fft.fft` (pocketfft, em C otimizado, vetorizado e de precisão dupla) é de 2 a 47
  vezes mais rápida que a FFT original no mesmo PC. A distância cresce com N. É a
  referência de desempenho de uma biblioteca profissional, não um alvo para um
  microcontrolador.

---

## 5. Resultados — FFT com bit-reverse (05)

### 5.1 Funcionamento

O sketch completo rodou e imprimiu os tempos para N = 32 a 1024. Com o sinal de teste do
livro e N = 128, o espectro impresso tem picos exatamente em:

| Bin | Amplitude da senoide | \|X[k]\| ≈ A·N/2 |
|---:|---:|---:|
| k = 5 | A = 50 | ≈ 3160 |
| k = 10 | A = 20 | ≈ 1240 |
| k = 35 | A = 5 | ≈ 260 |

Os espelhos aparecem em k = 123, 118 e 93. A diferença para o NumPy é 2×10⁻⁷ do pico
(SNR 133 dB no Cortex-M4).

![Espectro N=128](resultados/figuras/f3_espectro_fft128.png)

### 5.2 Validação

A FFT foi aprovada em **49/49 casos** nas duas plataformas, com N = 16 a 1024 (tabelas da
seção 4.2). O erro fica em ~6×10⁻⁸ do pico e praticamente não cresce com N, como se espera
de uma FFT. O erro de reconstrução é ≤ 0,02 unidade. A FFT é a rotina mais precisa das três.

### 5.3 Tempo

| N | DFT otimizada ÷ FFT — livro | — instruções | — PC | DFT básica ÷ FFT — livro | — PC |
|---:|---:|---:|---:|---:|---:|
| 32 | 2,2 | 1,9 | 1,7 | 3,4 | 1,7 |
| 64 | 4,4 | 3,8 | 3,3 | 15,3 | 3,5 |
| 128 | 8,5 | 7,3 | 6,3 | 58,2 | 6,7 |
| 256 | 16,5 | 14,3 | 12,6 | 159,8 | 13,8 |
| 512 | 32,2 | 27,8 | 24,3 | 375,2 | 26,7 |

- O ganho da FFT sobre a **DFT otimizada** (≈ N / 16) aparece nas três medições: livro,
  instruções no Cortex-M4 e PC.
- O "até 375 vezes" do livro é medido contra a **DFT básica** no UNO R4. Esse número soma
  dois ganhos: o da FFT (≈32×) e o da `cosf` lenta da DFT básica com ângulos grandes (≈12×).
- Os ciclos por instrução da FFT ficam entre 2,30 e 2,33 em todos os N. As medições do livro
  são coerentes com o código.

### 5.4 Comportamento fora da faixa de projeto

A `dsp_FFT_br` foi projetada para N potência de 2 entre 16 e 1024, já que a tabela
`BR_list` tem 64 posições e a DFT inicial tem 16 pontos. O próprio sketch 05 só usa N
dentro dessa faixa. Fora dela:

| N | Comportamento |
|---:|---|
| 8 (< 16) | A função retorna **sem calcular e sem aviso**. `Xr`/`Xi` mantêm o conteúdo anterior |
| 2048 (> 1024) | Idem |
| 48, 96 (não potência de 2) | Calcula um **resultado inválido** (erro de 10⁴ a 10⁶ vezes o pico) e lê posições além do fim do sinal. O resultado muda a cada execução |

Isso não é um defeito dentro do uso previsto. Mas vale registrar no livro ou na biblioteca
que N precisa ser potência de 2 entre 16 e 1024.

---

## 6. Resultados — Média Móvel (06 e 07)

### 6.1 Funcionamento e validação (sketch 06)

O `loop()` original rodou 2048 vezes, recebendo pelo `analogRead(A0)` um sinal de ADC de
10 bits: senoide lenta + ruído gaussiano + degrau de +250 LSB no meio. A saída `y[n]` foi
lida da serial e comparada com o NumPy:

| Comparação | Resultado |
|---|---|
| vs NumPy, mesma aritmética inteira: `np.convolve(x // 8, ones(8))` | **Idêntica bit a bit** nas 2048 amostras, no PC e no Cortex-M4 |
| Cortex-M4 vs PC | Idênticos |
| vs média móvel ideal em ponto flutuante: `np.convolve(x, ones(8)/8)` | Erro médio −3,55 LSB, faixa [−6,25; −1,00], RMS 3,6 LSB |
| Resposta em frequência medida vs teoria \|sen(πfM)/(M·sen(πf))\| | Desvio máximo 0,003. Zeros em f = 1/8, 2/8, 3/8 e 1/2 confirmados |

![Média Móvel no tempo](resultados/figuras/f4_media_movel_tempo.png)
![Resposta em frequência](resultados/figuras/f5_media_movel_freq.png)

**Análise:**

- **A forma recursiva do livro está correta**: y[n] = y[n−1] + x[n]/M − x[n−M]/M, com
  buffer circular. Ela dá exatamente a mesma soma que a convolução direta.
- **Existe um viés por truncamento.** Cada amostra é dividida por 8 *antes* de somar
  (`xm[x_pos] = x_atual/M`). Cada divisão inteira descarta até 7/8 de LSB, e a soma de 8
  termos dá um viés médio de ≈ −3,5 LSB. Isso corresponde a 0,35 % do fundo de escala no
  ADC de 10 bits. O viés não muda a forma do sinal filtrado nem a resposta em frequência.
  Fica registrado como característica da implementação inteira, já que o código não foi
  alterado.
- As primeiras M−1 = 7 saídas formam uma rampa a partir de zero, porque `xm` começa zerado.
  Isso também coincide com a convolução do NumPy com condição inicial nula.

### 6.2 Tempo (sketch 07)

| Medida | Resultado |
|---|---|
| Livro: UNO R4, 100 mil passagens | 18.385 µs → 184 ns = **8,82 ciclos** por passagem a 48 MHz |
| Livro: UNO R3, 100 mil passagens | 161.430 µs |
| Cortex-M4 emulado, código original | **9,01 instruções** por passagem. Com o livro, dá ≈ 0,98 ciclo/instrução, coerente com código inteiro simples |
| PC, código original | 0,5 ns por passagem. O compilador do PC simplifica o laço, então este número **não** é comparável com a placa |
| NumPy `np.convolve`, 100 mil amostras (PC) | ≈ 190 µs (1,9 ns/amostra) |
| Python puro, mesma fórmula recursiva (PC) | ≈ 7,9 ms (79 ns/amostra) |

Depois das 100 mil passagens com entrada constante 700, o valor final é `y = 696`, igual
ao esperado `8 × (700/8)`.

O tempo do livro (0,18 µs por passagem) é coerente com o código: ≈ 9 instruções a ≈ 1 ciclo
cada, a 48 MHz.

---

## 7. Observações sobre os códigos originais

Nenhum item abaixo foi alterado, conforme a regra do teste. Ficam registrados para o autor
avaliar:

1. **DFT básica (03):** a precisão e o tempo pioram para N ≥ 64 porque o ângulo cresce sem
   limite (seções 4.2 e 4.3). A versão otimizada resolve as duas coisas.
2. **Tabela do livro, coluna "Arduino UNO R4" da DFT básica:** os valores são os mesmos do
   relatório parcial de setembro de 2024. Lá a DFT usava `float x[]`, variáveis globais e
   serial a 9600 bps. O sketch 03 atual (2025) usa `int x[]` e função separada. Mesmo assim,
   a contagem de instruções do código atual segue o mesmo padrão. **Recomendo medir de novo
   o sketch 03 atual na placa** para confirmar.
3. **FFT (05):** `tamanho_sinal = 1048`, com o comentário "múltiplo de 2". Provavelmente a
   intenção era 1024. Não afeta os resultados, porque o laço de teste vai até N = 1024.
   Restrição de N: ver a seção 5.4.
4. **FFT (05):** as variáveis `ln` e `prng_seed` são declaradas e não usadas, e `levels` é
   calculada e não usada. Inofensivo.
5. **FFT (05) com N = 16:** imprime `" DFT only "` na serial a cada chamada. Isso pode
   atrapalhar quem usar a função em tempo real.
6. **Média Móvel (06/07):** viés de truncamento de ≈ −(M−1)/2 LSB (seção 6.1).

## 8. Limitações deste teste e próximos passos

- **Tempo absoluto no UNO R4:** não houve placa física nesta rodada. O tempo real na placa
  vem do livro. A contagem de instruções no Cortex-M4 emulado confirma a coerência e o
  crescimento, mas não substitui a medição na placa. Diferenças possíveis em relação à
  placa:
  - versão do compilador (o emulador usa gcc 13.2);
  - estados de espera da memória flash do RA4M1.
- **Próximo passo:** carregar cada sketch original no UNO R4, salvar a saída do Serial
  Monitor e rodar:

  ```bash
  python valida_serial_placa.py log_placa_03.txt
  ```

  ou capturar direto pela USB:

  ```bash
  python valida_serial_placa.py --porta COM3 --segundos 120 --salvar log_placa_05.txt
  ```

  O script valida o espectro impresso pela placa contra `numpy.fft.fft` e contra a DFT
  NumPy, e compara os tempos com os do livro.
- **Sketch 06:** a taxa real de ~256 amostras/s (que depende de `delayMicroseconds(3800)` +
  `analogRead` + serial) só pode ser medida na placa.

## 9. Como reproduzir

Requisitos (Linux ou WSL): `g++`, Python 3, `numpy` e `matplotlib`. Opcional: `gcc-arm-none-eabi`,
`libnewlib-arm-none-eabi` e `qemu-system-arm`, para os testes no Cortex-M4.

```bash
cd testes/dsp_maker
```

```bash
python3 executar_testes.py
```

Os resultados vão para `resultados/`:

- `resultados.json`: todos os números;
- `figuras/`: os gráficos deste relatório;
- `logs_serial/`: as saídas seriais emuladas;
- `saida_console.txt`: o resumo da execução.

A execução completa leva cerca de 1 minuto. Para rodar só no PC, use `--sem-arm`.

---

## Anexo A — Integridade dos originais (SHA-256)

| Arquivo | SHA-256 |
|---|---|
| `03_dft_basica.ino` | `6d7d956575d6a088681b33df93ca017bccfbcb3fc48631d609e22879f1465be0` |
| `04_dft_otimizada.ino` | `9c5ead98b44309280068f265eb5b9ab7154fc6cb3791998a2c5cb05d1f277a67` |
| `05_fft_bitreverse.ino` | `b246f4f3b5a4f0fa3f9a506e05421a198a4cc50e9437ff7460b9b2e914c41214` |
| `06_filtro_media_movel.ino` | `a7f4c31161cfd62f60ac006ec8f8e86e3d56e52549f13a4341335f30f455e07e` |
| `07_media_movel_tempo.ino` | `74a4a70edf78a613a61e8432062fcc9e79a04d2077ebe52b6bc81499d069cc61` |

O `git status` na pasta `arduino/dsp_maker_codigos_originais` não mostrou alterações.

## Anexo B — Ambiente

| Item | Versão |
|---|---|
| CPU (PC) | Intel Xeon @ 2,30 GHz (máquina virtual Linux) |
| Compilador PC | g++ 13.3.0 (`-Os -std=c++17`) |
| Compilador ARM | arm-none-eabi-gcc 13.2.1 (`-Os -mcpu=cortex-m4 -mthumb -mfpu=fpv4-sp-d16 -mfloat-abi=hard`), newlib 4.4 |
| Emulador | QEMU 8.2.2, placa `mps2-an386` (Cortex-M4F) |
| Python / NumPy | 3.13 / 2.5.3 |
