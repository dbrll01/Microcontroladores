// Executor de testes na placa Arduino UNO R4 REAL (Renesas RA4M1, Cortex-M4F).
// Equivalente fisico de harness/arm/runner_arm.cpp (QEMU).
//
// Inclui o sketch ORIGINAL (SKETCH, definido em alvo.h) sem alteracao. Apenas
// durante esse #include, macros renomeiam setup()/loop() e trocam:
//   analogRead(A0)            -> amostras do sinal de teste enviado pelo PC
//   delay/delayMicroseconds   -> nao esperam
// (mesma regra da emulacao). O sketch 100 % original, com ADC e esperas reais,
// e gravado e medido a parte pelo executar_testes_placa.py.
//
// Protocolo (texto, 115200 bps, uma linha por comando, resposta a cada linha):
//   I              -> INFO ...
//   X off v v ...  -> grava em x[off..]  (03/04/05)            -> K
//   R n            -> roda o nucleo 1 vez: OUT n us ciclos soma_x / Xr / Xi / END soma
//   B n reps       -> tempos: BENCH n us ciclos  (reps linhas) / END
//   A off v v ...  -> grava o sinal do ADC (06/07)             -> K
//   L n            -> tamanho do sinal do ADC; volta ao inicio -> K soma
//   Z              -> zera o estado global da Media Movel      -> K
//   S / G k        -> setup() / k vezes loop(), texto entre <<SERIAL e SERIAL>>
//   Y              -> valor da saida y (06/07)
//   C              -> ciclos de cosf+sinf em funcao do angulo (ver custo_cosf.c)
#include <Arduino.h>
#include "alvo.h"

static int16_t adc_proxima();

// Experimento [5c]: ocupa DESLOC bytes na flash antes do codigo original, que
// continua com as mesmas instrucoes, so que em outro endereco.
#ifdef DESLOC
#define RP_STR2(v) #v
#define RP_STR(v) RP_STR2(v)
__attribute__((noinline, used)) void rp_desloca() { __asm volatile("b 1f \n .space " RP_STR(DESLOC) " \n 1:"); }
#endif

#define setup sk_setup
#define loop sk_loop
#define analogRead(p) adc_proxima()
#define delay(ms) ((void)0)
#define delayMicroseconds(us) ((void)0)
#include SKETCH
#undef setup
#undef loop
#undef analogRead
#undef delay
#undef delayMicroseconds

#ifdef MEDIA_MOVEL
static int16_t rp_adc[2048];
static int rp_adc_n = 1, rp_adc_pos = 0;
static int16_t adc_proxima() {
  int16_t v = rp_adc[rp_adc_pos];
  if (++rp_adc_pos >= rp_adc_n) rp_adc_pos = 0;
  return v;
}
#else
static int16_t adc_proxima() { return 0; }
#endif

static char rp_lin[400];
static volatile float rp_sink;

// FNV-1a de 32 bits sobre palavras: confere a transmissao nos dois sentidos
static uint32_t fnv(uint32_t h, uint32_t v) { return (h ^ v) * 16777619u; }
static const uint32_t FNV0 = 2166136261u;

static void le_linha() {
  size_t p = 0;
  for (;;) {
    int c = Serial.read();
    if (c < 0) continue;
    if (c == '\n') break;
    if (c != '\r' && p < sizeof(rp_lin) - 1) rp_lin[p++] = (char)c;
  }
  rp_lin[p] = 0;
}

void setup() {
  Serial.begin(115200);
#ifdef DESLOC
  rp_desloca();
#endif
  CoreDebug->DEMCR |= CoreDebug_DEMCR_TRCENA_Msk;
  DWT->CYCCNT = 0;
  DWT->CTRL |= DWT_CTRL_CYCCNTENA_Msk;
}

#ifdef NUCLEO
static void mede(int n, uint32_t *us, uint32_t *cic) {
  uint32_t u0 = micros(), c0 = DWT->CYCCNT;
  NUCLEO(x, Xr, Xi, n);
  *cic = DWT->CYCCNT - c0;
  *us = micros() - u0;
}

static uint32_t envia_floats(const float *v, int n, uint32_t h) {
  char b[12];
  for (int j = 0; j < n; j++) {
    uint32_t w;
    memcpy(&w, &v[j], 4);
    h = fnv(h, w);
    snprintf(b, sizeof b, "%08lx ", (unsigned long)w);
    Serial.print(b);
  }
  Serial.println();
  return h;
}
#endif

void loop() {
  le_linha();
  char *p = rp_lin + 1;
  switch (rp_lin[0]) {
    case 'I':
      Serial.print("INFO sketch=" ALVO " sizeof(int)=");
      Serial.print((int)sizeof(int));
      Serial.print(" sizeof(long)=");
      Serial.print((int)sizeof(long));
      Serial.print(" sizeof(float)=");
      Serial.print((int)sizeof(float));
      Serial.print(" clock=");
      Serial.print((unsigned long)SystemCoreClock);
      Serial.println(" gcc=" __VERSION__);
      break;
#ifdef NUCLEO
    case 'X': {
      int off = strtol(p, &p, 10);
      const int cap = sizeof(x) / sizeof(x[0]);
      while (*p == ' ' && off < cap) x[off++] = strtol(p, &p, 10);
      Serial.println("K");
      break;
    }
    case 'R': {
      int n = strtol(p, &p, 10);
      const int cap = sizeof(x) / sizeof(x[0]);
      int m = n < cap ? n : cap;  // N=2048 nao cabe na RAM: devolve so o que existe
      for (int j = 0; j < cap; j++) { Xr[j] = NAN; Xi[j] = NAN; }
      uint32_t h = FNV0, us, cic;
      for (int j = 0; j < m; j++) h = fnv(h, (uint32_t)x[j]);
      mede(n, &us, &cic);
      Serial.println();
      Serial.print("OUT "); Serial.print(m);
      Serial.print(" "); Serial.print((unsigned long)us);
      Serial.print(" "); Serial.print((unsigned long)cic);
      Serial.print(" "); Serial.println((unsigned long)h);
      h = envia_floats(Xr, m, FNV0);
      h = envia_floats(Xi, m, h);
      Serial.print("END "); Serial.println((unsigned long)h);
      break;
    }
    case 'B': {
      int n = strtol(p, &p, 10), reps = strtol(p, &p, 10);
      for (int r = 0; r < reps; r++) {
        uint32_t us, cic;
        Serial.flush();
        mede(n, &us, &cic);
        Serial.println();
        Serial.print("BENCH "); Serial.print(n);
        Serial.print(" "); Serial.print((unsigned long)us);
        Serial.print(" "); Serial.println((unsigned long)cic);
      }
      Serial.println("END");
      break;
    }
#endif
#ifdef MEDIA_MOVEL
    case 'A': {
      int off = strtol(p, &p, 10);
      while (*p == ' ' && off < 2048) rp_adc[off++] = strtol(p, &p, 10);
      Serial.println("K");
      break;
    }
    case 'L': {
      rp_adc_n = strtol(p, &p, 10);
      rp_adc_pos = 0;
      uint32_t h = FNV0;
      for (int j = 0; j < rp_adc_n; j++) h = fnv(h, (uint32_t)(int32_t)rp_adc[j]);
      Serial.print("K "); Serial.println((unsigned long)h);
      break;
    }
    case 'Z':
      y = 0; x_pos = 0; conta_voltas = 0;
      for (int j = 0; j < 8; j++) xm[j] = 0;
      Serial.println("K");
      break;
    case 'Y':
      Serial.print("Y "); Serial.println(y);
      break;
#endif
    case 'S':
      Serial.println("<<SERIAL");
      sk_setup();
      Serial.println();
      Serial.println("SERIAL>>");
      break;
    case 'G': {
      int k = strtol(p, &p, 10);
      Serial.println("<<SERIAL");
      for (int j = 0; j < k; j++) sk_loop();
      Serial.println();
      Serial.println("SERIAL>>");
      break;
    }
    case 'C': {
      static const float xs[] = {1.f, 3.f, 50.f, 100.f, 119.f, 121.f, 150.f, 190.f,
                                 200.f, 202.f, 250.f, 400.f, 1000.f, 3200.f};
      for (unsigned q = 0; q < sizeof xs / sizeof xs[0]; q++) {
        float a = xs[q];
        uint32_t c0 = DWT->CYCCNT;
        for (int j = 0; j < 1000; j++) {
          rp_sink = cosf(a + j * 1e-4f);
          rp_sink = sinf(a + j * 1e-4f);
        }
        uint32_t c1 = DWT->CYCCNT;
        Serial.print("COSF "); Serial.print(a, 1);
        Serial.print(" "); Serial.println((c1 - c0) / 1000.0f, 1);
      }
      Serial.println("END");
      break;
    }
    default:
      Serial.println("?");
  }
}
