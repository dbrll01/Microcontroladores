# Geradores de onda (Arduino)

Quatro sketches que geram formas de onda básicas usando a saída **PWM** do Arduino.
Exceto a onda quadrada (que já é digital), todas precisam de um **filtro RC** na saída
para reconstruir o sinal analógico a partir do PWM.

| Sketch | Forma de onda | Pino de saída | Precisa de filtro RC? |
|--------|---------------|:-------------:|:---------------------:|
| [`senoidal`](senoidal/senoidal.ino) | Senoidal | 3 (PWM) | Sim |
| [`triangular`](triangular/triangular.ino) | Triangular | 3 (PWM) | Sim |
| [`dente_de_serra`](dente_de_serra/dente_de_serra.ino) | Dente de serra | 3 (PWM) | Sim |
| [`quadrada`](quadrada/quadrada.ino) | Quadrada (60 Hz) | 6 (`tone`) | Não |

## Filtro RC de saída

O PWM alterna entre 0 V e 5 V; o filtro RC (passa-baixas) faz a média desse chaveamento
e entrega a forma de onda desejada. Um ponto de partida típico:

```
saída PWM ──[ R ]──┬── sinal filtrado
                   │
                 [ C ]
                   │
                  GND
```

Escolha R e C de modo que a frequência de corte `fc = 1 / (2·π·R·C)` fique **acima** da
frequência do seu sinal e **bem abaixo** da frequência de chaveamento do PWM (~490 Hz no UNO).

## Como usar

1. Abra o `.ino` desejado na Arduino IDE (o arquivo deve permanecer na pasta de mesmo nome).
2. Selecione a placa (UNO / UNO R4) e a porta.
3. Faça o upload e observe a saída no pino indicado (osciloscópio ou filtro RC + carga).
