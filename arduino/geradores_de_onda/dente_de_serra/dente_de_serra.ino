// Gerador de onda dente de serra via PWM
// Plataforma: Arduino UNO / UNO R4
// A saida PWM (pino 3) deve passar por um filtro RC para suavizar o sinal.
//
// Como funciona:
//   - Rampa de subida lenta (0 -> 254) define o dente
//   - Descida rapida (254 -> 1) reinicia o ciclo quase instantaneamente

const int saidaPWM = 3;   // pino PWM de saida
int x;                    // valor atual do duty (0-255)

void setup() {
  pinMode(saidaPWM, OUTPUT);
}

void loop() {
  for (x = 0; x < 255; x++) {   // rampa de subida
    analogWrite(saidaPWM, x);
    delay(10);
  }
  for (x = 255; x > 0; x--) {   // descida rapida (retorno)
    analogWrite(saidaPWM, x);
  }
}
