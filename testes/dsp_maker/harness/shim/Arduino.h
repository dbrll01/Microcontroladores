// Arduino.h - camada MINIMA de emulacao da API Arduino para testes no PC.
//
// Objetivo: compilar os sketches ORIGINAIS do livro "DSP para Comunidade
// Maker" (pasta arduino/dsp_maker_codigos_originais) SEM ALTERAR NENHUMA
// LINHA deles. O .ino e incluido diretamente pelo wrapper de teste
// (#include "...ino"), e as funcoes da API Arduino que ele usa sao
// fornecidas aqui:
//
//   Serial.begin/print/println -> texto acumulado em memoria (lido pelo Python)
//   micros()                   -> relogio monotono do PC (microssegundos)
//   delay/delayMicroseconds    -> nao esperam (apenas contabilizam)
//   analogRead(A0)             -> devolve amostras de um sinal de teste
//   pinMode/digitalWrite       -> sem efeito (contam piscadas do LED)
//   sq(x)                      -> mesma macro do Arduino: ((x)*(x))
//
// Tipos: no UNO R4 (ARM Cortex-M4F) int = 32 bits e float = IEEE-754 de
// 32 bits, igual ao PC x86-64. As funcoes cos/sin/sqrt chamadas com float
// usam as sobrecargas float do C++ (cosf/sinf/sqrtf), como no core Arduino.
//
// Autor dos testes: projeto de pesquisa "DSP para comunidade Maker" (IFPR)
// Licenca: MIT
#pragma once

#include <math.h>
#include <cmath>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#include <string>
#include <chrono>
#include <vector>
#include <algorithm>

using std::cos;
using std::sin;
using std::sqrt;

// ---------------------------------------------------------------- constantes
#define HIGH 0x1
#define LOW  0x0
#define INPUT  0x0
#define OUTPUT 0x1
#define LED_BUILTIN 13
#define A0 14
#define sq(x) ((x)*(x))

// ---------------------------------------------------------------- estado
namespace shim {
inline std::string serial_buf;                 // tudo que o sketch "enviou" pela serial
inline std::vector<int> adc;                   // sinal entregue por analogRead
inline size_t adc_pos = 0;
inline unsigned long long delay_total_us = 0;  // tempo de espera solicitado (nao executado)
inline long led_toggles = 0;
#ifndef SHIM_ARM
inline const auto t0 = std::chrono::steady_clock::now();
#endif
}

// ---------------------------------------------------------------- tempo
#ifdef SHIM_ARM
// No Cortex-M4 emulado (QEMU) o tempo NAO representa a placa real:
// usa-se clock() da newlib apenas para o programa rodar.
#include <time.h>
inline unsigned long micros() { return (unsigned long)(clock() * (1000000.0 / CLOCKS_PER_SEC)); }
#else
inline unsigned long micros() {
  return (unsigned long)std::chrono::duration_cast<std::chrono::microseconds>(
      std::chrono::steady_clock::now() - shim::t0).count();
}
#endif
inline unsigned long millis() { return micros() / 1000UL; }
inline void delay(unsigned long ms) { shim::delay_total_us += 1000ULL * ms; }
inline void delayMicroseconds(unsigned int us) { shim::delay_total_us += us; }

// ---------------------------------------------------------------- GPIO / ADC
inline void pinMode(int, int) {}
inline void digitalWrite(int pin, int) { if (pin == LED_BUILTIN) shim::led_toggles++; }
inline int analogRead(int) {
  if (shim::adc.empty()) return 0;
  int v = shim::adc[shim::adc_pos];
  shim::adc_pos = (shim::adc_pos + 1) % shim::adc.size();
  return v;
}

// ---------------------------------------------------------------- Serial
// Reproduz a formatacao da classe Print do Arduino (inclusive printFloat).
class SerialShim {
 public:
  void begin(unsigned long) {}
  void print(const char *s) { shim::serial_buf += s; }
  void print(char c) { shim::serial_buf += c; }
  void print(int v) { shim::serial_buf += std::to_string(v); }
  void print(unsigned int v) { shim::serial_buf += std::to_string(v); }
  void print(long v) { shim::serial_buf += std::to_string(v); }
  void print(unsigned long v) { shim::serial_buf += std::to_string(v); }
  void print(double v, int digits = 2) { printFloat(v, digits); }

  void println() { shim::serial_buf += "\r\n"; }
  template <typename T> void println(T v) { print(v); println(); }
  void println(double v, int digits) { print(v, digits); println(); }

 private:
  // Copia do algoritmo de Print::printFloat do core Arduino
  void printFloat(double number, int digits) {
    if (std::isnan(number)) { print("nan"); return; }
    if (std::isinf(number)) { print("inf"); return; }
    if (number > 4294967040.0) { print("ovf"); return; }
    if (number < -4294967040.0) { print("ovf"); return; }
    if (number < 0.0) { print('-'); number = -number; }
    double rounding = 0.5;
    for (int i = 0; i < digits; ++i) rounding /= 10.0;
    number += rounding;
    unsigned long int_part = (unsigned long)number;
    double remainder = number - (double)int_part;
    print(int_part);
    if (digits > 0) print('.');
    while (digits-- > 0) {
      remainder *= 10.0;
      unsigned int toPrint = (unsigned int)remainder;
      print(toPrint);
      remainder -= toPrint;
    }
  }
};
inline SerialShim Serial;

// ---------------------------------------------------------------- API C para o Python
// Disponivel em todas as bibliotecas de teste (uma por sketch).
// (cada biblioteca de teste e uma unica unidade de compilacao)
extern "C" {
long shim_serial_len() { return (long)shim::serial_buf.size(); }
void shim_serial_read(char *out, long max) {
  long n = std::min<long>(max - 1, (long)shim::serial_buf.size());
  memcpy(out, shim::serial_buf.data(), n);
  out[n] = 0;
}
void shim_serial_clear() { shim::serial_buf.clear(); }
void shim_set_adc(const int *v, int n) {
  shim::adc.assign(v, v + n);
  shim::adc_pos = 0;
}
unsigned long long shim_delay_total_us() { return shim::delay_total_us; }
long shim_led_toggles() { return shim::led_toggles; }
}
