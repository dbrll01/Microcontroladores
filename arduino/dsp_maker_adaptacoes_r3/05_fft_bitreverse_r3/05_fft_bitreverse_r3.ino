// Demonstração da função FFT - Fast Fourier Transform
// VERSÃO ADAPTADA PARA ARDUINO UNO R3 (ATmega328P, int de 16 bits, 2KB SRAM)
// Baseado no código original de Paschoal Molinari (Licença: MIT License)
//
// MUDANÇAS EM RELAÇÃO AO ORIGINAL (R4):
// [R3-1] tamanho_sinal reduzido de 1048 para 128. Memória no R3:
//        x[128] int = 256B, Xr[128]+Xi[128] float = 1024B, total ~1280B dos
//        2048B de SRAM. Com 1048 amostras seriam ~10KB, impossível no R3.
//        Observação: 128 é potência de 2, ao contrário do 1048 original.
// [R3-2] Tabela bit-reverse BR_list movida para a memória flash (PROGMEM)
//        como "static const uint8_t". No original ela era um arranjo int
//        local, copiado para a pilha a cada chamada da FFT (128 bytes, cerca
//        de 6% de toda a SRAM do R3). A leitura passa a usar pgm_read_byte.
// [R3-3] Proteção anti-NaN nos dois pontos que calculam seno via
//        sqrt(1 - cos^2): por arredondamento o argumento pode ficar
//        levemente negativo quando cos ~ +-1. Vale para R3 e R4.
// [R3-4] Validação de N potência de 2 na entrada da FFT (um N inválido
//        produzia resultado silenciosamente errado).
// [R3-5] Removido o cálculo da variável "levels", que não era utilizada
//        em nenhum ponto do original (código morto).
// [R3-6] Faixa do teste de tempo reduzida para N em {32,64,128}.
// [R3-7] Strings literais na macro F() para poupar SRAM.

#include <avr/pgmspace.h>   // [R3-2] acesso a dados em PROGMEM

// Declaração de variáveis globais
unsigned long tempo_inicial, tempo_final;
const int tamanho_sinal = 128;   // [R3-1] tamanho maximo do sinal de entrada
int N = tamanho_sinal;           // tamanho do sinal de entrada multiplo de 2
int x[tamanho_sinal];            // sinal de entrada
// partes real e imaginária do sinal no domínio da frequência
float Xr[tamanho_sinal], Xi[tamanho_sinal];

// [R3-2] Tabela Bit-Reverse em memória flash (PROGMEM), fora da SRAM
static const uint8_t BR_list[64] PROGMEM = {
   0, 32, 16, 48,  8, 40, 24, 56,  4, 36, 20, 52, 12, 44, 28, 60,
   2, 34, 18, 50, 10, 42, 26, 58,  6, 38, 22, 54, 14, 46, 30, 62,
   1, 33, 17, 49,  9, 41, 25, 57,  5, 37, 21, 53, 13, 45, 29, 61,
   3, 35, 19, 51, 11, 43, 27, 59,  7, 39, 23, 55, 15, 47, 31, 63};

// função de setup inicial do ambiente
void setup() {
  Serial.begin(115200);
  delay(500);
  Serial.println(F(" "));
  Serial.println(F(" "));
  Serial.println(F(" Demonstração de tempo - FFT - Fast Fourier Transform"));
  Serial.println(F(" versão com Bit-Reverse e DFT adaptada para UNO R3"));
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
  float cosseno, seno, s2, _2PI =  6.283185307 , pre_radianos, k_N;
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
      cosseno = cos(_2PI*pre_radianos);
      // [R3-3] proteção anti-NaN
      s2 = 1.0 - sq(cosseno);
      seno = (s2 > 0.0) ? sqrt(s2) : 0.0;  // obtendo o seno a partir do cosseno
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
  float x_even_r, x_even_i, x_odd_r, x_odd_i, Wk_N_r, Wk_N_i, Wx_odd_r, Wx_odd_i, s2;
  int k,n,kr,k_dist,space;
  int ft_N=16; // minimal Fourier Transform size
  // [R3-2] tabela BR_list agora é global em PROGMEM
  int BR_i, BR_list_size = 64;

  // [R3-4] validação: N deve ser potência de 2
  if ((N & (N - 1)) != 0) { return; }

  if(N == ft_N){
    Serial.println(F(" DFT only "));
    dsp_DFT_space(x,Xr,Xi,0,1,ft_N,0); // Somente uma DFT - Fourier Transform
    return; }

  if(N > ft_N*BR_list_size){ // FFT maior que o possível para computar
    return; }

  // [R3-5] cálculo de "levels" removido (não utilizado no original)

  space = N/ft_N;

  for(k=0; k < space; k++){
    BR_i = k*(BR_list_size/space);
    // [R3-2] leitura da tabela em PROGMEM via pgm_read_byte
    dsp_DFT_space(x,Xr,Xi,pgm_read_byte(&BR_list[BR_i]),space,ft_N,k*ft_N); // calculando DFTs iniciais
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
        // [R3-3] proteção anti-NaN
        s2 = 1.0 - sq(Wk_N_r);
        Wk_N_i = (s2 > 0.0) ? sqrt(s2) : 0.0;  // parte imaginária (seno) a partir da parte real
        if (pre_radianos < 0.5) { Wk_N_i = - Wk_N_i;}  // ajuste do sinal conforme o radiano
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
  int n;

  Serial.println(F(" "));
  Serial.println(F("Piscando o LED"));
  digitalWrite(LED_BUILTIN, HIGH);
  delay(2000);
  digitalWrite(LED_BUILTIN, LOW);
  delay(2000);

  // Zerando o sinal x[]
  for(n=0; n<tamanho_sinal; n++){
    x[n] = 0;
  }

  dsp_sig_gen(x,tamanho_sinal,20.0,10.0,1.5707963268);
  dsp_sig_gen(x,tamanho_sinal,50.0,5.0,-1.0);
  dsp_sig_gen(x,tamanho_sinal,5.0,35.0,-2.0);

  // TESTE DE TEMPO DE EXECUÇÃO DE FFT
  // [R3-6] Loop de FFTs com N variando no conjunto {32,64,128}
  for(N = 32; N < tamanho_sinal+1; N = N*2){
    Serial.print(F("N= "));
    Serial.print(N);
    tempo_inicial = micros();

    dsp_FFT_br(x, Xr, Xi, N); // chamando a função FFT

    // Medição do tempo de execução da FFT em microsegundos
    tempo_final = micros() - tempo_inicial;
    Serial.print(F("  tempo FFT microsec "));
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
  Serial.println(F(" "));
  Serial.println(F(" Demonstração de funcionalidade "));
  Serial.println(F(" "));

  dsp_FFT_br(x, Xr, Xi, N);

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

  // retardo para vizualização
  delay(30000);
}
