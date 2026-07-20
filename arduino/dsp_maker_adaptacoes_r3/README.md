# DSP no Arduino UNO R3 - Adaptações de 8 para 32 bits

Portes de rotinas de DSP (PRNG, DFT, FFT e filtro Média Móvel) para o
Arduino UNO R3 (ATmega328P, 8 bits), com correções de segurança numérica.

Adaptação e testes: Daniel Brasileiro de Jesus, no âmbito do projeto de
pesquisa "DSP para comunidade Maker" (IFPR - Campus Telêmaco Borba, PROEPPI).
Os programas de partida são os do livro "DSP para Comunidade Maker"
(P. Molinari Neto, 2025, licença MIT), transcritos em
[`dsp_maker_codigos_originais`](../dsp_maker_codigos_originais/); esta pasta
é distribuída sob a mesma licença MIT.

Rodar DSP num microcontrolador de 8 bits sem FPU e com 2 KB de RAM é um
exercício de engenharia por si só: cada mudança aqui existe por causa de um
limite real de hardware, está marcada no código com etiquetas `[R3-n]` e
explicada no cabeçalho de cada arquivo.

## Por que o R3 exige adaptação

| Característica        | UNO R4 (RA4M1)         | UNO R3 (ATmega328P)  |
|-----------------------|------------------------|----------------------|
| Arquitetura           | ARM Cortex-M4F 32 bits | AVR 8 bits           |
| Clock                 | 48 MHz                 | 16 MHz               |
| SRAM                  | 32 KB                  | 2 KB                 |
| Flash                 | 256 KB                 | 32 KB                |
| Tipo `int`            | 32 bits                | 16 bits              |
| FPU (ponto flutuante) | Sim (precisão simples) | Não (por software)   |

Consequências práticas:

1. **`int` de 16 bits**: valores acima de 32767 transbordam silenciosamente.
   O PRNG gera até 65536, que não cabe; produtos como `k*n` na DFT também
   podem transbordar. Solução: tipos `long` e casts explícitos.
2. **2 KB de SRAM**: arranjos de 512 e 1048 amostras não cabem. Solução:
   tamanho máximo de 128 amostras.
3. **Strings literais ocupam SRAM no AVR** por padrão. Solução: macro `F()`,
   que mantém as strings na memória flash.
4. **Dados constantes grandes** (tabela bit-reverse da FFT) também devem ir
   para a flash via `PROGMEM`, com leitura por `pgm_read_byte`.

## Conteúdo e mudanças aplicadas

### 01_prng_individual_r3.ino
- `dsp_prng` passou a receber e retornar `long` (faixa [0,65536] não cabe
  em `int` de 16 bits)
- Variável global `X` passou de `int` para `long`
- Macro `F()` nas strings

### 02_prng_sequencia_r3.ino
- Proteção que força `xdiv` mínimo de 2: com `xdiv=1` o valor condicionado
  não cabe no arranjo `int` de 16 bits
- Correção do contador `count`, que nunca era incrementado e fazia o
  cabeçalho ser impresso em todas as voltas
- Macro `F()` nas strings

### 03_dft_basica_r3.ino
- `tamanho_sinal` reduzido de 512 para 128 (limite de SRAM)
- Cast para `long` no produto `k*n` dentro do cálculo do ângulo
- `dsp_prng` em `long`; sinal de entrada condicionado para [-16384,16384]
- Macro `F()` nas strings

### 04_dft_otimizada_r3.ino
- Mesmas reduções e tipos do código 03
- Proteção anti-NaN no cálculo do seno via `sqrt(1 - cos^2)`: por
  arredondamento de `float` o argumento pode ficar negativo quando o
  cosseno se aproxima de +1 ou -1, e raiz de negativo retorna NaN.
  Esta correção vale também para a versão de 32 bits
- Macro `F()` nas strings

### 05_fft_bitreverse_r3.ino
- `tamanho_sinal` reduzido de 1048 para 128 (potência de 2, ao contrário
  do valor de partida)
- Tabela `BR_list` movida para `PROGMEM` como `static const uint8_t`;
  antes era um arranjo `int` local copiado para a pilha a cada chamada
  (128 bytes, cerca de 6% de toda a SRAM do R3)
- Proteção anti-NaN nos dois pontos de cálculo de seno
- Validação de N potência de 2 na entrada da FFT
- Remoção do cálculo da variável `levels`, que não era utilizada
- Faixa do teste de tempo reduzida para N em {32, 64, 128}
- Macro `F()` nas strings

### 06_filtro_media_movel_r3.ino
- Nenhuma mudança de lógica: único programa já plenamente portável
  (valores de 10 bits do `analogRead` cabem em `int` de 16 bits)
- Macro `F()` nas strings e observação sobre a taxa de amostragem efetiva

### 07_media_movel_tempo_r3.ino
- Nenhuma mudança de lógica
- Macro `F()` nas strings e observação sobre a resolução de 4 us do
  `micros()` no R3

## O que ficou de fora (de propósito)

Para manter esta pasta focada em portabilidade, os pontos abaixo foram
mantidos como estão e ficam para uma eventual pasta de versões otimizadas:

- Truncamento por amostra (`x/M`) no filtro Média Móvel, que introduz um
  pequeno viés para baixo na saída
- Recálculo dos twiddles dentro do loop interno da FFT (custo de
  desempenho, não de correção)
- Ausência de tabela de cossenos pré-calculada
- Temporização da amostragem por `delayMicroseconds` fixo em vez de
  agendamento por `micros()`

## Desempenho esperado no R3

Valores de referência no UNO R3 (relatados no livro que serviu de base):

- DFT básica: 16.284 us (N=8) a 4.377.880 us (N=128); N >= 256 não executa
  por falta de RAM
- Média Móvel: aproximadamente 1,6 us por passagem

A FFT não tem medição de referência no R3; espera-se tempo bem inferior ao
da DFT para o mesmo N, mas ainda cerca de uma ordem de grandeza acima do
R4, pelo clock menor e pela ausência de FPU.

## Como compilar

1. No Arduino IDE, selecionar a placa "Arduino Uno"
2. Cada sketch deve ficar em uma pasta com o mesmo nome do arquivo
   (por exemplo, `03_dft_basica_r3/03_dft_basica_r3.ino`)
3. Serial Monitor em 115200 bps
4. Após compilar, conferir no relatório do IDE o uso de memória dinâmica:
   nos sketches de DFT e FFT o uso global fica próximo de 1,3 KB dos 2 KB
   disponíveis, o que é esperado
