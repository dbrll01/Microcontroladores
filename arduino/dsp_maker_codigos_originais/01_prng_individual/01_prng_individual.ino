// DEMONSTRAÇÃO DE FUNÇÃO GERADORA DE NÚMEROS PSEUDOALEATÓRIOS - PRNG
// Gerador Congruencial Linear (Linear Congruential Generator - LCG)
// Para plataforma Arduino UNO R4
// Arduino IDE 2.3.6
// Data da última revisão: 2025-05-26
// Autor: Paschoal Molinari
// Licença: MIT License

// Declaração de variáveis globais
int i, j, linhas, colunas, x_12b;   // contadores de loop e variável condicionada "x_12b"
int X = 1 ;  // variável dos números pseudoaleatórios (PRN) com semente inicial (seed)

// função de setup inicial do ambiente
void setup() {
  Serial.begin(115200);      // seleção de velocidade de comunicação serial
  Serial.println(" ");       // Mensagem inicial do programa
  Serial.println(" ");
  Serial.println(" //  GERAÇÃO DE NÚMEROS PSEUDOALEATÓRIOS - PRNG  //");
  pinMode(LED_BUILTIN, OUTPUT);
  // configurando a quantidade e formato dos dados impressos por vez
  linhas = 5;
  colunas = 10;
}

// Função de geração de números pseudoaleatórios
// PRNG - Pseudo-random Number Generator
// Gera número inteiro 16 bits pseudoaleatório na faixa [0,65535]
int dsp_prng(int prn_seed){
  // prn é o número pseudoaleatório atual
  // valores iniciais da geração pseudoaleatória
  long a = 75,  c = 74;   // constantes a e c da função linear aX + c
  long m = 65537;         // constante divisor da função resto
  long prn;               // número pseudoaleatório
  // Geração do novo número pseudoaleatório (PRN)
  prn = long(prn_seed);
  prn = a*prn + c;        // função linear aX + c
  prn = prn - m*(prn/m);  // Resto da divisão de prn por m
  return(prn);            // retorna novo número pseudoaleatório (PRN)
}

// Função de loop infinito
void loop() {
  // Código principal do programa em loop infinito
  digitalWrite(LED_BUILTIN, HIGH);  // Liga o LED (HIGH is the voltage level)
  Serial.println(" LED PISCA ");
  delay(5000);                      // espera dois segundos
  digitalWrite(LED_BUILTIN, LOW);   // Desliga o LED
  delay(500);                       // espera meio segundo
  Serial.println(" 50 Números pseudoaleatórios gerados individualmente");

  // Loop para gerar 50 números pseudoaleatórios
  Serial.print("[");
  for(i=0; i< linhas ;i++){
    for(j=0; j< colunas ;j++){
      // função gerando um único número pseudoaleatório a partir do número anterior
      X = dsp_prng(X);
      // Condicionamento da faixa para [0,4095], equivalente a número de 12 bits
      x_12b = int(X/16);
      // Impressão formatada do número na serial
      Serial.print(" ");
      Serial.print(x_12b);
      if(j < colunas-1)
        {Serial.print(",");}
      else
        {if(i < linhas-1)
          {Serial.print(",");}
        else
          {Serial.print("]");}
        }
    }
    Serial.println(" ");
  }
  Serial.println(" ");
}
