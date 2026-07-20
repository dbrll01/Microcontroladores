// DEMONSTRAÇÃO DE FUNÇÃO GERADORA DE NÚMEROS PSEUDOALEATÓRIOS - PRNG
// Gerador Congruencial Linear (Linear Congruential Generator - LCG)
// VERSÃO ADAPTADA PARA ARDUINO UNO R3 (ATmega328P, int de 16 bits, 2KB SRAM)
// Baseado no código original de Paschoal Molinari (Licença: MIT License)
// Adaptações R3 documentadas no README da pasta
//
// MUDANÇAS EM RELAÇÃO AO ORIGINAL (R4):
// [R3-1] dsp_prng agora recebe e retorna "long": no R3 o tipo "int" tem 16
//        bits e não comporta a faixa [0,65536] gerada pelo LCG (65536 precisa
//        de 17 bits). No R4 (int de 32 bits) isso passava despercebido.
// [R3-2] Variável X passou de "int" para "long" pelo mesmo motivo.
// [R3-3] Strings literais envolvidas na macro F() para ficarem na memória
//        flash (PROGMEM) e não consumirem a escassa SRAM de 2KB.

// Declaração de variáveis globais
int i, j, linhas, colunas, x_12b;   // contadores de loop e variável condicionada "x_12b"
long X = 1 ;  // [R3-2] variável dos números pseudoaleatórios (PRN) com semente inicial (seed)

// função de setup inicial do ambiente
void setup() {
  Serial.begin(115200);      // seleção de velocidade de comunicação serial
  Serial.println(F(" "));    // [R3-3] Mensagem inicial do programa
  Serial.println(F(" "));
  Serial.println(F(" //  GERAÇÃO DE NÚMEROS PSEUDOALEATÓRIOS - PRNG (R3) //"));
  pinMode(LED_BUILTIN, OUTPUT);
  // configurando a quantidade e formato dos dados impressos por vez
  linhas = 5;
  colunas = 10;
}

// Função de geração de números pseudoaleatórios
// PRNG - Pseudo-random Number Generator
// [R3-1] Gera número inteiro pseudoaleatório na faixa [0,65536] em "long"
long dsp_prng(long prn_seed){
  // prn é o número pseudoaleatório atual
  // valores iniciais da geração pseudoaleatória
  long a = 75,  c = 74;   // constantes a e c da função linear aX + c
  long m = 65537;         // constante divisor da função resto
  long prn;               // número pseudoaleatório
  // Geração do novo número pseudoaleatório (PRN)
  prn = prn_seed;
  prn = a*prn + c;        // função linear aX + c
  prn = prn - m*(prn/m);  // Resto da divisão de prn por m
  return(prn);            // retorna novo número pseudoaleatório (PRN)
}

// Função de loop infinito
void loop() {
  // Código principal do programa em loop infinito
  digitalWrite(LED_BUILTIN, HIGH);  // Liga o LED (HIGH is the voltage level)
  Serial.println(F(" LED PISCA "));
  delay(5000);                      // espera cinco segundos
  digitalWrite(LED_BUILTIN, LOW);   // Desliga o LED
  delay(500);                       // espera meio segundo
  Serial.println(F(" 50 Números pseudoaleatórios gerados individualmente"));

  // Loop para gerar 50 números pseudoaleatórios
  Serial.print(F("["));
  for(i=0; i< linhas ;i++){
    for(j=0; j< colunas ;j++){
      // função gerando um único número pseudoaleatório a partir do número anterior
      X = dsp_prng(X);
      // Condicionamento da faixa para [0,4096], cabe no "int" de 16 bits do R3
      x_12b = int(X/16);
      // Impressão formatada do número na serial
      Serial.print(F(" "));
      Serial.print(x_12b);
      if(j < colunas-1)
        {Serial.print(F(","));}
      else
        {if(i < linhas-1)
          {Serial.print(F(","));}
        else
          {Serial.print(F("]"));}
        }
    }
    Serial.println(F(" "));
  }
  Serial.println(F(" "));
}
