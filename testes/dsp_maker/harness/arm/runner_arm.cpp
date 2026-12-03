// Executor de testes no Cortex-M4F emulado (QEMU mps2-an386).
// Inclui o sketch ORIGINAL (definido por -DSKETCH="caminho.ino") sem alteracao.
// Le comandos de entrada_arm.txt e grava resultados em saida_arm.txt
// via semihosting.
//   RUN N  x0 .. xN-1  -> executa o nucleo (DFT/FFT) e grava Xr, Xi (bits float em hex)
//   LOOP K             -> setup() (1a vez) + K chamadas de loop(); grava o texto da serial
//   ADC L  v0 .. vL-1  -> define o sinal que analogRead(A0) devolvera
//   RESET              -> zera o estado global da Media Movel (06/07)
//   BENCH N x0..xN-1   -> conta instrucoes executadas pelo nucleo (QEMU -icount)
//   BLOOP K            -> conta instrucoes de K chamadas de loop() (07)
//   CALIB K            -> laco de calibracao com 2*K instrucoes conhecidas
//
// Contagem de instrucoes: com "-icount shift=0" o QEMU avanca o relogio
// virtual 1 ns por instrucao executada; o timer CMSDK (0x40000000) da placa
// conta esse relogio. CALIB converte ticks do timer em instrucoes.
#include "Arduino.h"
#include SKETCH
#include <stdio.h>

#define TMR_CTRL   (*(volatile uint32_t *)0x40000000)
#define TMR_VALUE  (*(volatile uint32_t *)0x40000004)
#define TMR_RELOAD (*(volatile uint32_t *)0x40000008)
static void timer_init() { TMR_RELOAD = 0xFFFFFFFFu; TMR_VALUE = 0xFFFFFFFFu; TMR_CTRL = 1; }
static inline uint32_t ticks() { return 0xFFFFFFFFu - TMR_VALUE; }

static void dump_serial(FILE *fo) {
  fprintf(fo, "SERIAL %u\n", (unsigned)shim::serial_buf.size());
  fwrite(shim::serial_buf.data(), 1, shim::serial_buf.size(), fo);
  fprintf(fo, "\nENDSERIAL\n");
  shim::serial_buf.clear();
}

int main() {
  FILE *fi = fopen("entrada_arm.txt", "r");
  FILE *fo = fopen("saida_arm.txt", "w");
  if (!fi || !fo) { printf("erro abrindo arquivos\n"); return 1; }
  fprintf(fo, "INFO sizeof(int)=%u sizeof(long)=%u sizeof(float)=%u\n",
          (unsigned)sizeof(int), (unsigned)sizeof(long), (unsigned)sizeof(float));
  char cmd[16];
  bool did_setup = false;
  timer_init();
  while (fscanf(fi, "%15s", cmd) == 1) {
    if (!strcmp(cmd, "RUN")) {
#ifdef NUCLEO
      int n; fscanf(fi, "%d", &n);
      std::vector<int> xv(n); for (int j = 0; j < n; j++) fscanf(fi, "%d", &xv[j]);
      std::vector<float> r(n, NAN), im(n, NAN);
      NUCLEO(xv.data(), r.data(), im.data(), n);
      fprintf(fo, "OUT %d\n", n);
      for (int j = 0; j < n; j++) { uint32_t b; memcpy(&b, &r[j], 4); fprintf(fo, "%08lx ", (unsigned long)b); }
      fprintf(fo, "\n");
      for (int j = 0; j < n; j++) { uint32_t b; memcpy(&b, &im[j], 4); fprintf(fo, "%08lx ", (unsigned long)b); }
      fprintf(fo, "\n");
      shim::serial_buf.clear();   // ignora textos impressos pelo nucleo (ex.: " DFT only ")
#endif
    } else if (!strcmp(cmd, "BENCH")) {
#ifdef NUCLEO
      int n; fscanf(fi, "%d", &n);
      std::vector<int> xv(n); for (int j = 0; j < n; j++) fscanf(fi, "%d", &xv[j]);
      std::vector<float> r(n), im(n);
      uint32_t t0 = ticks();
      NUCLEO(xv.data(), r.data(), im.data(), n);
      uint32_t t1 = ticks();
      fprintf(fo, "BENCH %d %lu\n", n, (unsigned long)(t1 - t0));
      shim::serial_buf.clear();
#endif
    } else if (!strcmp(cmd, "BLOOP")) {
      int k; fscanf(fi, "%d", &k);
      if (!did_setup) { setup(); did_setup = true; }
      uint32_t t0 = ticks();
      for (int j = 0; j < k; j++) loop();
      uint32_t t1 = ticks();
      fprintf(fo, "BLOOP %d %lu\n", k, (unsigned long)(t1 - t0));
      shim::serial_buf.clear();
    } else if (!strcmp(cmd, "CALIB")) {
      int k; fscanf(fi, "%d", &k);
      uint32_t t0 = ticks();
      __asm volatile("1: subs %0, %0, #1 \n bne 1b" : "+r"(k) :: "cc");
      uint32_t t1 = ticks();
      fprintf(fo, "CALIB %lu\n", (unsigned long)(t1 - t0));
    } else if (!strcmp(cmd, "ADC")) {
      int n; fscanf(fi, "%d", &n);
      shim::adc.resize(n); for (int j = 0; j < n; j++) fscanf(fi, "%d", &shim::adc[j]);
      shim::adc_pos = 0;
    } else if (!strcmp(cmd, "RESET")) {
#ifdef MEDIA_MOVEL
      y = 0; x_pos = 0; conta_voltas = 0; for (int j = 0; j < 8; j++) xm[j] = 0;
#endif
    } else if (!strcmp(cmd, "LOOP")) {
      int k; fscanf(fi, "%d", &k);
      if (!did_setup) { setup(); did_setup = true; }
      for (int j = 0; j < k; j++) loop();
      dump_serial(fo);
    }
  }
  fprintf(fo, "FIM\n");
  fclose(fo); fclose(fi);
  return 0;
}
