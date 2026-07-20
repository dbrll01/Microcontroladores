// Programa para teste de tempo de Filtro Digital do tipo Média Móvel - MM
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
int cont_num;   // contador auxiliar do envio de tempo de execução via serial

int i; // Para uso no loop de avaliação de tempo
long tempo;

void setup() {
  // Inicializa a comunicação serial a 115200 bits por segundo (bps):
  Serial.begin(115200);
  Serial.println(" ");
  Serial.println("Iniciando o teste de tempo do Filtro MM");
  // Define o LED interno para sinalizar atividade do Arduino
  pinMode(LED_BUILTIN, OUTPUT);
}

void loop() {
  // controle do LED piscando
  ++conta_voltas;
  if(conta_voltas == 129){
    Serial.println(" ");
    Serial.println("Piscando o LED");  // piscando o LED como indicativo de funcionamento
    digitalWrite(LED_BUILTIN, HIGH); } // Ligando o LED (HIGH is the voltage level)
  if(conta_voltas == 257){
    digitalWrite(LED_BUILTIN, LOW);    // Desligando o LED
    conta_voltas = 0; }

  // Lê a entrada analógica do pin 0:
  // Aproximadamente 100 microsegundos de retardo no UNO R3
  int x_atual = analogRead(A0);

  // Loop para avaliação do tempo de execução do cálculo da Média Movel
  // total de 100 mil MM serão calculadas
  tempo = micros();
  for(i = 0; i < 10000; i++){
    // Calculo da Média Móvel com nova amostra
    // y[n] = y[n-1] + x[n]/M - (x[n-m])/M
    // 10 linhas iguais para diminuir o peso do loop de controle na medição do tempo
    y -= xm[x_pos]; xm[x_pos] = x_atual/M; y += xm[x_pos]; if(++x_pos == M){x_pos = 0;}
    y -= xm[x_pos]; xm[x_pos] = x_atual/M; y += xm[x_pos]; if(++x_pos == M){x_pos = 0;}
    y -= xm[x_pos]; xm[x_pos] = x_atual/M; y += xm[x_pos]; if(++x_pos == M){x_pos = 0;}
    y -= xm[x_pos]; xm[x_pos] = x_atual/M; y += xm[x_pos]; if(++x_pos == M){x_pos = 0;}
    y -= xm[x_pos]; xm[x_pos] = x_atual/M; y += xm[x_pos]; if(++x_pos == M){x_pos = 0;}
    y -= xm[x_pos]; xm[x_pos] = x_atual/M; y += xm[x_pos]; if(++x_pos == M){x_pos = 0;}
    y -= xm[x_pos]; xm[x_pos] = x_atual/M; y += xm[x_pos]; if(++x_pos == M){x_pos = 0;}
    y -= xm[x_pos]; xm[x_pos] = x_atual/M; y += xm[x_pos]; if(++x_pos == M){x_pos = 0;}
    y -= xm[x_pos]; xm[x_pos] = x_atual/M; y += xm[x_pos]; if(++x_pos == M){x_pos = 0;}
    y -= xm[x_pos]; xm[x_pos] = x_atual/M; y += xm[x_pos]; if(++x_pos == M){x_pos = 0;}
  }
  tempo = micros() - tempo; // calculo do tempo de execução do loop

  // Envia os tempos de execução para a serial
  Serial.print(" ");
  Serial.print(tempo);
  if (++cont_num == 10) // pula a linha a cada 10 numeros
    {cont_num=0;
    Serial.println(" ");}

  // retardo para permitir a leitura do tempo
  delay(1000);
}
