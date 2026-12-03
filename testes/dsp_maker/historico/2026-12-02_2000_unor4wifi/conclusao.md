Os códigos de DFT básica, DFT otimizada, FFT com *bit-reverse* e Média Móvel do livro *DSP para Comunidade Maker* funcionam na placa Arduino UNO R4 WiFi testada. As rotinas de espectro foram aprovadas em todos os 147 casos frente ao NumPy, e o erro relativo máximo de cada caso coincide, em 6 algarismos, com o do Cortex-M4 emulado. A Média Móvel reproduz a referência inteira e a resposta em frequência teórica com o sinal enviado pelo computador.

Os tempos medidos com os *sketches* originais reproduzem os do livro na DFT básica (diferença de até 0,2 %, ou 1,1 % com N = 8), na FFT e na Média Móvel. A exceção é a DFT otimizada, cerca de 11 % mais rápida que o publicado. A posição do código na flash não explica a diferença, que continua em aberto.

Falta validar a cadeia completa da Média Móvel com um gerador de sinal em A0 e verificar com o autor em que condições foi medida a tabela da DFT otimizada.
