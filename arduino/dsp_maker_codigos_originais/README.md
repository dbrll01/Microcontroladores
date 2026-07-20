# DSP para Comunidade Maker - Codigos Originais

Transcricao fiel dos programas-fonte do livro "DSP para Comunidade Maker",
1a edicao, 2025, de Paschoal Molinari Neto (Editora Amplamente,
ISBN 978-65-5321-040-0, DOI 10.47538/AC-2025.61).

Os codigos foram extraidos do PDF do livro sem nenhuma modificacao de logica,
nomes ou comentarios. Bugs e limitacoes conhecidos do original foram
intencionalmente preservados nesta pasta, que serve como referencia. Versoes
corrigidas e otimizadas devem ser mantidas em pasta separada.

## Licenca

Todos os programas sao distribuidos pelo autor sob a licenca MIT, conforme
declarado no proprio livro. Copyright (c) 2025 Paschoal Molinari Neto.
O cabecalho de cada arquivo preserva a atribuicao original.

## Creditos

- Paschoal Molinari Neto - autor do livro, orientador do projeto de pesquisa
  e detentor do copyright dos codigos-fonte (licenca MIT)
- Daniel Brasileiro de Jesus - membro do projeto de pesquisa, programacao e
  testes de funcoes para a plataforma Arduino UNO R4, incluindo funcoes de
  Machine Learning voltadas a analise, predicao e classificacao de sinais

Projeto de pesquisa "DSP para comunidade Maker", do Instituto Federal de
Educacao, Ciencia e Tecnologia do Parana (IFPR - Campus Telemaco Borba), no
ambito do Edital de Fluxo Continuo de Pesquisa e Inovacao (PROEPPI).

A autoria e o copyright dos codigos-fonte deste diretorio permanecem do autor
do livro, conforme a licenca MIT acima. Os creditos referem-se a participacao
no projeto de pesquisa que deu origem ao trabalho.

## Plataforma alvo

- Placa: Arduino UNO R4 (WiFi ou Minima), microcontrolador Renesas RA4M1,
  ARM Cortex-M4F de 32 bits
- Ambiente: Arduino IDE 2.3.x
- Comunicacao serial: 115200 bps (selecionar tambem no Serial Monitor do IDE)
- Alguns programas foram tambem executados pelo autor no Arduino UNO R3
  para comparacao de desempenho; o R3 nao possui RAM suficiente para as
  DFTs com N maior ou igual a 256

## Conteudo dos arquivos

### 01_prng_individual.ino (Capitulo II)
Gerador de numeros pseudoaleatorios (PRNG) do tipo Gerador Congruencial
Linear (LCG) com parametros a=75, c=74, m=65537. A funcao dsp_prng gera um
numero por chamada. O programa imprime blocos de 50 numeros condicionados
para a faixa [0,4095] (12 bits) no Serial Monitor.

### 02_prng_sequencia.ino (Capitulo II)
Variante que gera uma sequencia inteira de N numeros pseudoaleatorios por
chamada (funcao dsp_prng_seq), com opcionais de divisao para condicionamento
(xdiv) e de adicao ou substituicao sobre o arranjo de destino (xadd). A
sequencia gerada serve como simulacro de ruido branco.

### 03_dft_basica.ino (Capitulo III)
Implementacao didatica direta da Transformada Discreta de Fourier
(dsp_dft_basic), calculando as partes real e imaginaria com cos e sin.
O programa mede o tempo de execucao para N em {8,16,32,64,128,256,512}
e imprime os resultados. Complexidade O(N^2).

### 04_dft_otimizada.ino (Capitulo III)
DFT otimizada (dsp_dft_opt) com duas melhorias: reducao do angulo ao
intervalo [0,2PI) antes do calculo trigonometrico e obtencao do seno a
partir do cosseno pela relacao sen = sqrt(1 - cos^2). Segundo o livro,
ganho de 1,5 a 12 vezes sobre a versao basica no UNO R4. Inclui o mesmo
benchmark de tempo do codigo 03.

### 05_fft_bitreverse.ino (Capitulo IV)
Transformada Rapida de Fourier (dsp_FFT_br) no estilo Cooley-Tukey,
usando permutacao bit-reverse (tabela BR_list de 64 posicoes), DFTs
iniciais de 16 pontos com espacamento (dsp_DFT_space) e estagios de
borboleta subsequentes. Inclui gerador de sinal senoidal de teste
(dsp_sig_gen), benchmark de tempo para N de 32 a 1024 e demonstracao de
funcionalidade com N=128. Complexidade O(N log N); segundo o livro, ate
375 vezes mais rapida que a DFT no UNO R4.

### 06_filtro_media_movel.ino (Capitulo V)
Filtro FIR passa-baixa do tipo Media Movel com M=8, na forma recursiva
otimizada y[n] = y[n-1] + x[n]/M - x[n-M]/M, com buffer circular. Le o
sinal de entrada no pino analogico A0 a aproximadamente 256 amostras por
segundo e envia o sinal filtrado pela serial.

### 07_media_movel_tempo.ino (Capitulo V)
Versao de benchmark do filtro Media Movel: executa 100 mil passagens do
filtro por medicao (loop de 10 mil iteracoes com 10 passagens desenroladas
por iteracao) e reporta o tempo em microssegundos. Segundo o livro,
aproximadamente 0,18 microssegundo por passagem no UNO R4.

## Observacoes gerais

- Os arquivos usam a extensao .ino. Para compilar no Arduino IDE, cada
  sketch deve ficar dentro de uma pasta com o mesmo nome do arquivo
  (por exemplo, 01_prng_individual/01_prng_individual.ino)
- Cada sketch e independente e autocontido; funcoes auxiliares comuns
  (dsp_prng, dsp_print_int, dsp_print_float) sao repetidas nos arquivos
  em que aparecem, exatamente como no livro
- O LED interno (LED_BUILTIN) pisca em todos os programas como indicador
  de atividade
- A saida serial usa formato de arranjo entre colchetes, separado por
  virgulas, para facilitar a copia dos dados para outras ferramentas
