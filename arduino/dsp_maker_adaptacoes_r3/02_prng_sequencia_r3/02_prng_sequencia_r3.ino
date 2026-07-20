// DEMONSTRAÇÃO DE FUNÇÃO GERADORA SEQUÊNCIA DE NÚMEROS PSEUDOALEATÓRIOS - PRNG
// Gerador Congruencial Linear (Linear Congruential Generator - LCG)
// VERSÃO ADAPTADA PARA ARDUINO UNO R3 (ATmega328P, int de 16 bits, 2KB SRAM)
// Baseado no código original de Paschoal Molinari (Licença: MIT License)
//
// MUDANÇAS EM RELAÇÃO AO ORIGINAL (R4):
// [R3-1] IMPORTANTE: no R3 o arranjo x[] é "int" de 16 bits. O PRN bruto vai
//        até 65536 e NÃO cabe em int de 16 bits. Portanto o parâmetro xdiv
//        DEVE ser >= 2 nesta plataforma (com xdiv=16, faixa [0,4096], seguro).
//        Foi adicionada uma proteção que força xdiv mínimo de 2 no R3.
// [R3-2] Correção do contador "count", que no original nunca era incrementado
//        (o cabeçalho era impresso em todas as voltas, não só na primeira).
// [R3-3] Strings literais na macro F() para poupar SRAM.
// A função dsp_prng_seq já usava "long" internamente no original e não
// precisou de mudança de tipos.

// Declaração de variáveis globais
int count=0;        // contador de números para impressão na serial
int x_comp = 50;    // comprimento da sequência de números pseudoaleatórios (PRN)
long prn_seed = 1;  // A semente de cada sequência de números
int x_signal[50];   // Sinal gerado com 50 números PRN em sequência

// função de setup inicial do ambiente
void setup() {
  Serial.begin(115200);      // seleção de velocidade de comunicação serial
  Serial.println(F(" "));    // Mensagem inicial do programa
  Serial.println(F(" "));
  Serial.println(F(" // GERAÇÃO SEQUENCIAL DE NÚMEROS PSEUDOALEATÓRIOS - PRN (R3) //"));
  pinMode(LED_BUILTIN, OUTPUT);
}

// Função de geração de sequência de números pseudoaleatórios (PRN) inteiros
long dsp_prng_seq(int *x,int N, long prn, int xdiv, int xadd){
  // x é um arranjo ao qual se adiciona o PRN gerado
  // N é o comprimento do arranjo x
  // prn é a variável semente e também temporária da sequência pseudoaleatória
  // xdiv é um opcional de divisão/condicionamento dos PRN gerados
  // xadd é um opcional de adição (1) ou substituição (0) do arranjo x original

  // valores iniciais da geração pseudoaleatória
  long a = 75,  c = 74;  // constantes a e c da função linear aX + c
  long m = 65537;        // constante divisor da função resto
  int n;                 // contador de loop da sequência

  // [R3-1] Proteção obrigatória no R3: com xdiv < 2 o PRN condicionado
  // (até 65536) não cabe no "int" de 16 bits e transbordaria silenciosamente
  if (xdiv < 2) { xdiv = 2; }

  // Geração de sinal X pseudoaleatório --- PRNG Pseudo-random Number Generator
  for(n=0; n < N ;++n){
    prn = a*prn + c;                     // cálculo da função linear aX + c
    prn = prn - m*(prn/m);               // PRN final como o resto da divisão de prn por m
    x[n] = x[n]*xadd + int(prn/xdiv);    // eventual adição do PRN condicionado a sequência
  }
  return(prn);  // retorna pseudoaleatório semente para geração das próximas sequências
}

// Função de loop infinito
void loop() {
  int i;

  // código principal que fica em loop infinito

  digitalWrite(LED_BUILTIN, HIGH);  // Ligando o LED (HIGH is the voltage level)
  delay(200);
  digitalWrite(LED_BUILTIN, LOW);   // Desligando o LED
  delay(100);

  // [R3-2] cabeçalho impresso apenas na primeira volta
  if (count++ == 0) {
    Serial.println(F(" Números gerados sequencialmente"));
  }

  // geração de uma sequência finita (x_signal) de números pseudoaleatórios (PRN)
  prn_seed = dsp_prng_seq(x_signal, x_comp, prn_seed, 16, 0);

  // Impressão de números na serial em formato de arranjo
  Serial.print(F(" "));
  Serial.print(F("["));
  for(i=0;i<x_comp;i++){
    if ((i!=0)&&(i%10 == 0)){ Serial.println(F(" "));}
    Serial.print(F(" "));
    Serial.print(x_signal[i]);
    if(i < x_comp-1) {Serial.print(F(","));}
  }
  Serial.print(F("]"));
  Serial.println(F(" "));
  Serial.println(F(" "));
  delay(6000);
}
