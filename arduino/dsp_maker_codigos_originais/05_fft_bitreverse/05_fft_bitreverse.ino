// Demonstração da função FFT - Fast Fourier Transform
// Para plataforma Arduino UNO R4
// Arduino IDE 2.3.6
// Data da última revisão: 2025-05-26
// Autor: Paschoal Molinari
// Licença: MIT License

// Declaração de variáveis globais
unsigned long tempo_inicial, tempo_final;
const int tamanho_sinal = 1048;  // tamanho maximo do sinal de entrada
int N = tamanho_sinal;           // tamanho do sinal de entrada multiplo de 2
int x[tamanho_sinal];            // sinal de entrada
// partes real e imaginária do sinal no domínio da frequência
float Xr[tamanho_sinal], Xi[tamanho_sinal];

// função de setup inicial do ambiente
void setup() {
  // Mensagems iniciais do programa de teste de DFT
  Serial.begin(115200);    // setando a velocidade da comunicação serial
  delay(500);              // esperando meio segundo
  Serial.println(" ");
  Serial.println(" ");
  Serial.println(" Demonstração de tempo - FFT - Fast Fourier Transform");
  Serial.println(" versão com Bit-Reverse e DFT");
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

// Gerador de sinal senoidal
void dsp_sig_gen(int* x,int N_samples,float amplitude,float frequency,float phase){
  float _2PI =  6.283185307, k;
  int n;

  k = _2PI*frequency/N_samples;
  for(n = 0; n < N_samples; n++){
    x[n] += int(amplitude*sin(k*n + phase));
  }
}

// função DFT (Discret Fourier Transform) com espaçamento
// Versão com duas otmizações: limitação de intervalo radiano [0,2PI),
//                relação trigonométrica seno-cosseno
void dsp_DFT_space(int *x,float *Xr,float *Xi,int n_start,int n_space,int N,int kX) {
  float cosseno, seno, _2PI =  6.283185307 , pre_radianos, k_N;
  int k,n,n_x;

  // Loop do cálculo da DFT
  for(k=0; k<N; k++){
    Xr[kX] = .0;             // zerando as variaveis Xr e Xi da DFT
    Xi[kX] = .0;
    n_x = n_start;
    k_N = float(k)/N;        // precalculando k/N
    for(n=0; n < N; n++) {
      pre_radianos = k_N*n;
      pre_radianos -= long(pre_radianos); // limitando pre_radianos no intervalo [0.0,1.0)

      // Calculando cosseno e seno
      cosseno = cos(_2PI*pre_radianos);  // calculando radianos e o cosseno
      seno  = sqrt(1-sq(cosseno));       // obtendo o seno a partir do cosseno
      if (pre_radianos > 0.5) { seno = -seno;}  // ajuste do sinal do seno conforme o radiano

      // Calculando o Xk
      Xr[kX] += x[n_x]*cosseno;      // cálculo da parte real Xr do X
      Xi[kX] -= x[n_x]*seno;         // cálculo da parte imaginária Xi do X
      n_x += n_space;
    }
    kX++;
  }
}

// função FFT - Fast Fourier Transform
// Versão com Bit-Reverse e DFTs com espaçamento
//
void dsp_FFT_br(int *x,float *Xr,float *Xi, int N) {
  float _2PI =  6.283185307 , pre_radianos;
  float x_even_r, x_even_i, x_odd_r, x_odd_i, Wk_N_r, Wk_N_i, Wx_odd_r, Wx_odd_i;
  int k,n,kr,k_dist,space,levels;
  int ft_N=16; // minimal Fourier Transform size
  // Bit-Reverse list
  int BR_i, BR_list_size = 64;
  int BR_list[] = {0, 32, 16, 48, 8, 40, 24, 56, 4, 36, 20, 52, 12, 44, 28, 60, 2,
    34, 18, 50, 10, 42, 26, 58, 6, 38, 22, 54, 14, 46, 30, 62, 1, 33,
    17, 49, 9, 41, 25, 57, 5, 37, 21, 53, 13, 45, 29, 61, 3, 35, 19,
    51, 11, 43, 27, 59, 7, 39, 23, 55, 15, 47, 31, 63};

  if(N == ft_N){
    Serial.println(" DFT only ");
    dsp_DFT_space(x,Xr,Xi,0,1,ft_N,0); // Somente uma DFT - Fourier Transform
    return; }

  if(N > ft_N*BR_list_size){ // FFT maior que o possível para computar
    return; }

  // Calculando os níveis de borboletas FFT Butterfly após FTs iniciais
  space = N/ft_N;
  levels = space;
  for(n=0; levels > 1;){
    levels = levels/2;
    n++;}
  levels = n;

  for(k=0; k < space; k++){
    BR_i = k*(BR_list_size/space);
    dsp_DFT_space(x,Xr,Xi,BR_list[BR_i],space,ft_N,k*ft_N); //  calculando DFTs iniciais
  }

  // Loop do cálculo da FFT
  while(space > 1){
    space = space/2;
    k_dist = 0;
    // Calculating a BT level
    for(n=0; n < space; n++){
      for(k=0; k < ft_N; k++) {
        kr = k_dist + k;
        // Calculando cosseno (parte real) e seno (parte imaginária)
        pre_radianos = float(k)/(2*ft_N);
        pre_radianos -= long(pre_radianos);
        Wk_N_r = cos(_2PI*pre_radianos);   // calculando radianos e a parte real (cosseno)
        Wk_N_i = sqrt(1-sq(Wk_N_r));       // calculando valor da parte imaginária (seno) a partir da parte real (cosseno)
        if (pre_radianos < 0.5) { Wk_N_i = - Wk_N_i;}  // ajuste do sinal da parte imaginária (seno) conforme o radiano
        x_even_r = Xr[kr];
        x_even_i = Xi[kr];
        x_odd_r = Xr[kr+ft_N];
        x_odd_i = Xi[kr+ft_N];
        Wx_odd_r = Wk_N_r*x_odd_r - Wk_N_i*x_odd_i;
        Wx_odd_i = Wk_N_r*x_odd_i + Wk_N_i*x_odd_r;
        Xr[kr] = x_even_r + Wx_odd_r;
        Xi[kr] = x_even_i + Wx_odd_i;
        Xr[kr+ft_N] = x_even_r - Wx_odd_r;
        Xi[kr+ft_N] = x_even_i - Wx_odd_i;
      }
      k_dist += 2*ft_N;
    }
    ft_N = 2*ft_N;
  }
}

// FUNÇÃO PRINCIPAL - LOOP INFINITO
// Parte principal do código que fica em loop indefinidamente
void loop() {
  int n, ln;
  static long prng_seed= 1;

  Serial.println(" ");             // pula linha
  Serial.println("Piscando o LED");  // piscando o LED como indicativo de funcionamento
  digitalWrite(LED_BUILTIN, HIGH);  // Ligando o LED (HIGH is the voltage level)
  delay(2000);                      // esperando um segundo
  digitalWrite(LED_BUILTIN, LOW);   // Desligando o LED
  delay(2000);                      // esperando um segundo

  /* Gera um sinal de entrada x com N números pseudoaleatórios
  for(n=0; n<tamanho_sinal; n++){
    x[n] = int(prng_seed - 32768);
    prng_seed = DSP_prng(prng_seed);
  } */

  // Zerando o sinal x[]
  for(n=0; n<tamanho_sinal; n++){
    x[n] = 0;
  }

  dsp_sig_gen(x,tamanho_sinal,20.0,10.0,1.5707963268);
  dsp_sig_gen(x,tamanho_sinal,50.0,5.0,-1.0);
  dsp_sig_gen(x,tamanho_sinal,5.0,35.0,-2.0);

  // TESTE DE TEMPO DE EXECUÇÃO DE DFT
  // Loop de DFTs com (N) amostras, N variando no conjunto {8,16,32,64,128,256,512,1024}
  for(N = 32; N < tamanho_sinal+1; N = N*2){
    Serial.print("N= ");
    Serial.print(N);
    tempo_inicial = micros();

    dsp_FFT_br(x, Xr, Xi, N); // chamando a função FFT

    // Medição do tempo de execução da DFT em microsegundos
    tempo_final = micros() - tempo_inicial;
    Serial.print("  tempo FFT microsec ");
    Serial.println(tempo_final);
  }

  // TESTE DE FUNCIONALIDADE
  N = 128;
  // Zerando o sinal x[]
  for(n=0; n<N; n++){
    x[n] = 0;
  }
  // gerando sinal de teste
  dsp_sig_gen(x,N,20.0,10.0,1.5707963268);
  dsp_sig_gen(x,N,50.0,5.0,-1.0);
  dsp_sig_gen(x,N,5.0,35.0,-2.0);

  // Teste de funcionalidade
  Serial.println(" ");
  Serial.println(" Demonstração de funcionalidade ");
  Serial.println(" ");

  dsp_FFT_br(x, Xr, Xi, N);
  //  dsp_DFT_space(x,Xamp,Xfas,0,1,N,0); // chamando a função DFT dsp_DFT_space(int *x,float *Xr,float *Xi,int nx,int n_space,int N,int kX)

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

  // retardo para vizualização
  delay(30000);
}
