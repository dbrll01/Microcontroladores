// Demonstração da função DFT - Discret Fourier Transform
// Para plataforma Arduino UNO R4
// Arduino IDE 2.3.6
// Data da última revisão: 2025-05-26
// Autor: Paschoal Molinari
// Licença: MIT License

// Declaração de variáveis globais
unsigned long tempo_inicial, tempo_final;
const int tamanho_sinal = 512;  // tamanho do sinal de entrada
int N = tamanho_sinal;
int x[tamanho_sinal];           // sinal de entrada
// partes real e imaginária do espectro do sinal no domínio da frequência
float Xr[tamanho_sinal], Xi[tamanho_sinal];

// função de setup inicial do ambiente
void setup() {
  // Mensagems iniciais do programa de teste de DFT
  Serial.begin(115200);
  delay(500);              // esperando meio segundo
  Serial.println(" ");
  Serial.println(" Demonstração da DFT -Discret Fourier Transform");
  Serial.println(" versão basica");
  pinMode(LED_BUILTIN, OUTPUT);
}

// Função envia o arranjo "ARR" formatado (tipo inteiro e de tamanho N),
// para a linha serial, permitindo a monitoração
void dsp_print_int(int *ARR,int N){
  int n, ln;
  Serial.print("[ ");
  ln = 0;
  for(n=0;n<N;n++){
    Serial.print(" ");
    Serial.print(ARR[n]);
    if (n < N - 1) {Serial.print(",");}
    if(++ln == 16) {
      ln = 0;
      Serial.println(" ");}
  }
  Serial.print(" ]");
  Serial.println(" ");
}

// Função envia o arranjo "ARR" formatado (tipo ponto flutuante e de tamanho N),
// para a linha serial, permitindo a monitoração
void dsp_print_float(float *ARR,int N){
  int n, ln;
  Serial.print("[ ");
  ln = 0;
  for(n=0;n<N;n++){
    Serial.print(" ");
    Serial.print(ARR[n],4);
    if (n < N - 1) {Serial.print(",");}
    if(++ln == 16) {
      ln = 0;
      Serial.println(" ");}
  }
  Serial.print(" ]");
  Serial.println(" ");
}

// Função de geração de números pseudoaleatórios
// PRNG - Pseudo-random Number Generator
// Gera número inteiro 16 bits pseudoaleatório na faixa [0,65535]
int dsp_prng(int prn_seed){
  // prn é o número pseudoaleatório a ser atualizado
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
    // Calculando o somatorio de
    for(n=0; n<N; n++){
      radianos = (2*pi*k*n)/N;
      Xr[k] = Xr[k] + x[n]*cos(radianos);  // cálculo da parte real do X
      Xi[k] = Xi[k] - x[n]*sin(radianos);  // cálculo da parte imaginária do X
    }
  }
}

// Função de loop infinito
void loop() {
  // Parte principal do código que fica em loop indefinidamente
  int n;
  static int prng_seed= 1;

  Serial.println(" ");             // pula linha
  Serial.println("Piscando o LED - DFT basica");  // piscando o LED como indicativo de funcionamento
  digitalWrite(LED_BUILTIN, HIGH);  // Ligando o LED (HIGH is the voltage level)
  delay(5000);                      // esperando um segundo
  digitalWrite(LED_BUILTIN, LOW);   // Desligando o LED
  delay(1000);                      // esperando um segundo

  // Gera um sinal de entrada x com N números pseudoaleatórios
  x[0] = dsp_prng(prng_seed);
  for(n=1; n<tamanho_sinal; n++){
    x[n] = dsp_prng(x[n-1]);
  }
  prng_seed = x[tamanho_sinal-1];

  // Loop de amostras (N) com N variando no conjunto {8,16,32,64,128,256,512}
  for(N = 8; N < tamanho_sinal+1; N = N*2){
    Serial.print("N= ");
    Serial.print(N);
    tempo_inicial = micros();

    dsp_dft_basic(x,Xr,Xi,N); // chamando a função DFT

    // Medição do tempo de execução da DFT em microsegundos
    tempo_final = micros() - tempo_inicial;
    Serial.print("  tempo DFT microsec ");
    Serial.println(tempo_final);
  }

  N = 128;
  dsp_dft_basic(x,Xr,Xi,N); // chamando a função DFT

  // Envia o sinal de entrada x para a linha serial apenas para teste
  Serial.println(" ");
  Serial.print(" Sinal de entrada - inteiro");
  Serial.println(N);
  dsp_print_int(x,N); // Função de impressão de N dados inteiros

  Serial.println(" ");
  Serial.print(" Sinal de saída - Real ");
  Serial.println(N);
  dsp_print_float(Xr,N); // Função de impressão de N dados inteiros

  Serial.println(" ");
  Serial.print(" Sinal de saída - Imaginário ");
  Serial.println(N);
  dsp_print_float(Xi,N); // Função de impressão de N dados inteiros
  Serial.println(" ");
}
