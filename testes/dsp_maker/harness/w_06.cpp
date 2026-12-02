// Wrapper de teste para 06_filtro_media_movel.ino (codigo ORIGINAL incluido sem alteracao).
// O filtro Media Movel esta dentro de loop(); cada chamada de t_loop()
// consome uma amostra de analogRead(A0) (sinal de teste do shim).
#include "Arduino.h"
#include "../../../arduino/dsp_maker_codigos_originais/06_filtro_media_movel/06_filtro_media_movel.ino"

extern "C" {
void t_setup() { setup(); }
void t_loop() { loop(); }
// Reinicia o estado global do filtro (equivale a dar reset na placa)
void t_reset() { y = 0; x_pos = 0; conta_voltas = 0; for (int j = 0; j < 8; j++) xm[j] = 0; }
int t_get_y() { return y; }
}
