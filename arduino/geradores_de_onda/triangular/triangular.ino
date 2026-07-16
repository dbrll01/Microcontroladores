// Gerador de onda triangular via PWM
// Plataforma: Arduino UNO / UNO R4
// A saida PWM (pino 3) deve passar por um filtro RC para reconstruir o sinal.
//
// Como funciona:
//   - Rampa de subida lenta (0 -> 254)
//   - Rampa de descida lenta (254 -> 1), com o mesmo passo de tempo
//   - Subida e descida simetricas formam o triangulo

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
  for (x = 255; x > 0; x--) {   // rampa de descida
    analogWrite(saidaPWM, x);
    delay(10);
  }
}
