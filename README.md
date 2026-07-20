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
```

A pasta `dsp_maker_codigos_originais` é uma transcrição fiel dos programas-fonte do
livro "DSP para Comunidade Maker" (Paschoal Molinari Neto, 2025, licença MIT), mantida
como referência — ver o README da pasta para créditos e detalhes.

> Novas áreas (eletrônica de potência, versões corrigidas/otimizadas dos códigos de DSP, etc.) serão adicionadas como novas subpastas seguindo a mesma lógica.

## Plataforma

Os códigos foram escritos para a família **Arduino UNO / UNO R4** usando a **Arduino IDE**.

## Licença

Distribuído sob a licença [MIT](LICENSE).
