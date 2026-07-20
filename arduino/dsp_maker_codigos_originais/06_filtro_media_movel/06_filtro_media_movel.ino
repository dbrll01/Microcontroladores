// Programa para teste de Filtro Digital do tipo Média Móvel
// Obtêm o sinal x[n] na interface analógica gerando um sinal y[n] filtrado
// Para plataforma Arduino UNO R4
// Arduino IDE 2.3.2
// Agosto de 2024
// Autor: Paschoal Molinari
// Licença: MIT License

// Inicialização das variáveis globais
int M = 8;      // numero de amostras (x) na média
int xm[8] = {}; // buffer circular de entrada com sinal amostrado normalizado x[n]/M
int x_pos = 0;  // posição do x mais antigo
int y = 0;      // sinal de saída filtrado
int conta_voltas = 0;  // contador auxiliar do LED piscando

void setup() {
  // Inicializa a comunicação serial a 115200 bits por segundo (bps):
  Serial.begin(115200);
  Serial.println(" ");
  Serial.println("Iniciando o teste do Filtro MM");
  // Define o LED interno para sinalizar atividade do Arduino
  pinMode(LED_BUILTIN, OUTPUT);
}

void loop() {
  // controle do LED piscando
  ++conta_voltas;
  if(conta_voltas == 129){
    Serial.println("Piscando o LED");  // piscando o LED como indicativo de funcionamento
    digitalWrite(LED_BUILTIN, HIGH); } // Ligando o LED (HIGH is the voltage level)
  if(conta_voltas == 257){
    digitalWrite(LED_BUILTIN, LOW);    // Desligando o LED
    conta_voltas = 0; }

  // Lê a entrada analógica do pin 0:
  // Aproximadamente 100 microsegundos de retardo no UNO R3
  int x_atual = analogRead(A0);

  // Calculo da Média Móvel com nova amostra
  // y[n] = y[n-1] + x[n]/M - (x[n-m])/M
  y = y - xm[x_pos];
  xm[x_pos] = x_atual/M;
  y = y + xm[x_pos];
  if (++x_pos == M) {x_pos = 0;}  // Calcula posição do último xm no buffer circular

  // Coloque aqui o código da sua aplicação
  //

  // Envia o sinal filtrado y para a linha serial apenas para teste
  Serial.print(" ");
  Serial.print(y);

  // retardo para ajustar aproximadamente 256 amostras/segundo
  delayMicroseconds(3800);
}
