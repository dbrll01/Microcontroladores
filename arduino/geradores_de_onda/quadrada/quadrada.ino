// Gerador de onda quadrada
// Plataforma: Arduino UNO / UNO R4
// Usa a funcao tone() para gerar uma onda quadrada de 60 Hz no pino de saida.
// A onda quadrada ja e digital: nao precisa de filtro RC.

const int pinoSaida = 6;   // pino de saida da onda quadrada

void setup() {
  Serial.begin(9600);
  pinMode(pinoSaida, OUTPUT);
}

void loop() {
  Serial.println("A frequencia eh de: 60 Hz");
  tone(pinoSaida, 60);   // onda quadrada de 60 Hz
  delay(10000);          // mantem por 10 segundos
}
