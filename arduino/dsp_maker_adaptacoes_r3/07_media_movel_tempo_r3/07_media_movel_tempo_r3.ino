// Programa para teste de tempo de Filtro Digital do tipo Média Móvel - MM
// Obtêm o sinal x[n] na interface analógica gerando um sinal y[n] filtrado
// VERSÃO ADAPTADA PARA ARDUINO UNO R3 (ATmega328P, int de 16 bits, 2KB SRAM)
// Baseado no código original de Paschoal Molinari (Licença: MIT License)
//
// MUDANÇAS EM RELAÇÃO AO ORIGINAL (R4):
// [R3-1] Nenhuma mudança de lógica foi necessária: valores e contadores já
//        cabem nos tipos do R3 ("long" para tempo, "int" para amostras).
// [R3-2] Strings literais na macro F() para poupar SRAM.
// [R3-3] Observação: no R3 o micros() tem resolução de 4 us. Como o loop
//        mede 100 mil passagens agregadas, a resolução não afeta o
//        resultado de forma perceptível. O valor de referência do livro
//        para o R3 é ~161.430 us por lote (~1,6 us por passagem de MM).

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
  Serial.println(F(" "));
  Serial.println(F("Iniciando o teste de tempo do Filtro MM (R3)"));
  // Define o LED interno para sinalizar atividade do Arduino
  pinMode(LED_BUILTIN, OUTPUT);
}

void loop() {
  // controle do LED piscando
  ++conta_voltas;
  if(conta_voltas == 129){
    Serial.println(F(" "));
    Serial.println(F("Piscando o LED"));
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
  Serial.print(F(" "));
  Serial.print(tempo);
  if (++cont_num == 10) // pula a linha a cada 10 numeros
    {cont_num=0;
    Serial.println(F(" "));}

  // retardo para permitir a leitura do tempo
  delay(1000);
}
