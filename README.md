# microcontroladores

Coletânea de códigos de estudo para microcontroladores, organizados por plataforma e tema.
Cada sketch é pequeno, focado e comentado — pensado para aprendizado e referência.

## Estrutura

```
microcontroladores/
└── arduino/
    ├── geradores_de_onda/            # Geração de formas de onda via PWM (senoidal, triangular, dente de serra, quadrada)
    ├── dsp_maker_codigos_originais/  # Códigos originais do livro "DSP para Comunidade Maker" (PRNG, DFT, FFT, filtro Média Móvel)
    └── dsp_maker_adaptacoes_r3/      # Portes das rotinas de DSP para o Arduino UNO R3 (8 bits), com correções de segurança numérica
testes/
└── dsp_maker/                        # Testes (funcionamento, tempo e validação NumPy) da DFT, FFT e Média Móvel originais
```

A pasta `dsp_maker_codigos_originais` é uma transcrição fiel dos programas-fonte do
livro "DSP para Comunidade Maker" (Paschoal Molinari Neto, 2025, licença MIT), mantida
como referência — ver o README da pasta para créditos e detalhes.

Os testes desses códigos (DFT, FFT e Média Móvel), com validação contra NumPy e comparação
de tempo de execução, estão em [`testes/dsp_maker`](testes/dsp_maker/) — ver o
[relatório de testes](testes/dsp_maker/RELATORIO_TESTES.md). Os testes repetidos na placa UNO R4
real ficam no [histórico de testes](testes/dsp_maker/historico/README.md).

> Novas áreas (eletrônica de potência, versões corrigidas/otimizadas dos códigos de DSP, etc.) serão adicionadas como novas subpastas seguindo a mesma lógica.

## Plataforma

Os códigos foram escritos para a família **Arduino UNO / UNO R4** usando a **Arduino IDE**.

## Licença

Distribuído sob a licença [MIT](LICENSE).
