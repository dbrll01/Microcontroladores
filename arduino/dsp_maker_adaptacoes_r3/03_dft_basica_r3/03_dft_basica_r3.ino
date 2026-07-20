// Demonstração da função DFT - Discret Fourier Transform
// VERSÃO ADAPTADA PARA ARDUINO UNO R3 (ATmega328P, int de 16 bits, 2KB SRAM)
// Baseado no código original de Paschoal Molinari (Licença: MIT License)
//
// MUDANÇAS EM RELAÇÃO AO ORIGINAL (R4):
// [R3-1] tamanho_sinal reduzido de 512 para 128. Memória necessária no R3:
//        x[128] int  = 256 bytes
//        Xr[128] float = 512 bytes
//        Xi[128] float = 512 bytes
//        Total ~1280 bytes de 2048 disponíveis (o restante fica para pilha e
//        buffers da Serial). Com 512 amostras seriam ~5KB, impossível no R3.
//        O próprio livro relata que o R3 não executou N >= 256.
// [R3-2] Cast para long em k*n: no R3 "int" tem 16 bits e o produto k*n
//        transborda para N >= 256. Com N=128 o produto máximo (127*127=16129)
//        ainda cabe, mas o cast protege quem aumentar N no futuro.
// [R3-3] dsp_prng com assinatura "long" (faixa [0,65536] não cabe em int de
//        16 bits). O sinal de entrada x[] é preenchido com o PRN condicionado
//        para a faixa [-16384,16384], que cabe no int de 16 bits do R3.
// [R3-4] Strings literais na macro F() para poupar SRAM.

// Declaração de variáveis globais
unsigned long tempo_inicial, tempo_final;
const int tamanho_sinal = 128;  // [R3-1] tamanho do sinal de entrada
int N = tamanho_sinal;
int x[tamanho_sinal];           // sinal de entrada
// partes real e imaginária do espectro do sinal no domínio da frequência
float Xr[tamanho_sinal], Xi[tamanho_sinal];

// função de setup inicial do ambiente
void setup() {
  // Mensagems iniciais do programa de teste de DFT
  Serial.begin(115200);
  delay(500);
  Serial.println(F(" "));
  Serial.println(F(" Demonstração da DFT - Discret Fourier Transform"));
  Serial.println(F(" versão basica adaptada para UNO R3"));
  pinMode(LED_BUILTIN, OUTPUT);
}

// Função envia o arranjo "ARR" formatado (tipo inteiro e de tamanho N),
// para a linha serial, permitindo a monitoração
void dsp_print_int(int *ARR,int N){
  int n, ln;
  Serial.print(F("[ "));
  ln = 0;
  for(n=0;n<N;n++){
    Serial.print(F(" "));
    Serial.print(ARR[n]);
    if (n < N - 1) {Serial.print(F(","));}
    if(++ln == 16) {
      ln = 0;
      Serial.println(F(" "));}
  }
  Serial.print(F(" ]"));
  Serial.println(F(" "));
}

// Função envia o arranjo "ARR" formatado (tipo ponto flutuante e de tamanho N),
// para a linha serial, permitindo a monitoração
void dsp_print_float(float *ARR,int N){
  int n, ln;
  Serial.print(F("[ "));
  ln = 0;
  for(n=0;n<N;n++){
    Serial.print(F(" "));
    Serial.print(ARR[n],4);
    if (n < N - 1) {Serial.print(F(","));}
    if(++ln == 16) {
      ln = 0;
      Serial.println(F(" "));}
  }
  Serial.print(F(" ]"));
  Serial.println(F(" "));
}

// Função de geração de números pseudoaleatórios
// PRNG - Pseudo-random Number Generator
// [R3-3] Gera número inteiro pseudoaleatório na faixa [0,65536] em "long"
long dsp_prng(long prn_seed){
  // valores iniciais da geração pseudoaleatória
  long a = 75,  c = 74;   // constantes a e c da função linear aX + c
  long m = 65537;         // constante divisor da função resto
  long prn = prn_seed;    // número pseudoaleatório
  // Geração do novo número pseudoaleatório (PRN)
  prn = a*prn + c;        // função linear aX + c
  prn = prn - m*(prn/m);  // Resto da divisão de prn por m
  return(prn);            // retorna novo número pseudoaleatório (PRN)
}

// função DFT - Discret Fourier Transform
// DFT básica
void dsp_dft_basic(int *x,float *Xr,float *Xi, int N) {
  float pi=3.14159265 , radianos;
  int k,n;  // k é a frequência , n é o n-ésimo valor do sinal amostrado
  // Loop do cálculo da DFT
  for(k=0; k<N; k++){
    Xr[k] = .0;   // zerando as variáveis da DFT para k atual
    Xi[k] = .0;
    // Calculando o somatorio
    for(n=0; n<N; n++){
      // [R3-2] cast para long evita transbordo de k*n no int de 16 bits
      radianos = (2*pi*(long(k)*n))/N;
      Xr[k] = Xr[k] + x[n]*cos(radianos);  // cálculo da parte real do X
      Xi[k] = Xi[k] - x[n]*sin(radianos);  // cálculo da parte imaginária do X
    }
  }
}

// Função de loop infinito
void loop() {
  // Parte principal do código que fica em loop indefinidamente
  int n;
  static long prng_seed = 1;   // [R3-3] semente em long
  long prn;

  Serial.println(F(" "));
  Serial.println(F("Piscando o LED - DFT basica (R3)"));
  digitalWrite(LED_BUILTIN, HIGH);
  delay(5000);
  digitalWrite(LED_BUILTIN, LOW);
  delay(1000);

  // [R3-3] Gera um sinal de entrada x com números pseudoaleatórios
  // condicionados para a faixa [-16384,16384], que cabe em int de 16 bits
  prn = prng_seed;
  for(n=0; n<tamanho_sinal; n++){
    prn = dsp_prng(prn);
    x[n] = int(prn/2) - 16384;
  }
  prng_seed = prn;

  // Loop de amostras (N) com N variando no conjunto {8,16,32,64,128}
  for(N = 8; N < tamanho_sinal+1; N = N*2){
    Serial.print(F("N= "));
    Serial.print(N);
    tempo_inicial = micros();

    dsp_dft_basic(x,Xr,Xi,N); // chamando a função DFT

    // Medição do tempo de execução da DFT em microsegundos
    tempo_final = micros() - tempo_inicial;
    Serial.print(F("  tempo DFT microsec "));
    Serial.println(tempo_final);
  }

  N = 128;
  dsp_dft_basic(x,Xr,Xi,N); // chamando a função DFT

  // Envia o sinal de entrada x para a linha serial apenas para teste
  Serial.println(F(" "));
  Serial.print(F(" Sinal de entrada - inteiro"));
  Serial.println(N);
  dsp_print_int(x,N);

  Serial.println(F(" "));
  Serial.print(F(" Sinal de saída - Real "));
  Serial.println(N);
  dsp_print_float(Xr,N);

  Serial.println(F(" "));
  Serial.print(F(" Sinal de saída - Imaginário "));
  Serial.println(N);
  dsp_print_float(Xi,N);
  Serial.println(F(" "));
}
