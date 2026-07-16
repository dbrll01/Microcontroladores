// Gerador de onda senoidal via PWM
// Plataforma: Arduino UNO / UNO R4
// A saida PWM (pino 3) deve passar por um filtro RC para reconstruir a senoide.
//
// Como funciona:
//   - Percorre 255 amostras de um ciclo de seno
//   - Desloca para a faixa [0, 200] (100 +/- 100) para caber no duty do PWM
//   - Escreve cada amostra em analogWrite()

const int saidaPWM = 3;   // pino PWM de saida
int x;                    // indice da amostra dentro do ciclo
float seno;               // valor continuo do seno deslocado
int valor;                // valor inteiro enviado ao PWM (0-255)

void setup() {
  pinMode(saidaPWM, OUTPUT);
}

void loop() {
  for (x = 0; x < 255; x++) {
    seno = 100 + (100 * sin(x * (6.28 / 255)));  // 6.28 ~= 2*PI
    valor = int(seno);
    analogWrite(saidaPWM, valor);
    delay(10);
  }
}
