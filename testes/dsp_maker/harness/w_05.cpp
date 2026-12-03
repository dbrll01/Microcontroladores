// Wrapper de teste para 05_fft_bitreverse.ino (codigo ORIGINAL incluido sem alteracao).
// Apenas expoe a funcao-nucleo e setup()/loop() para o script Python.
#include "Arduino.h"
#include "../../../arduino/dsp_maker_codigos_originais/05_fft_bitreverse/05_fft_bitreverse.ino"

extern "C" {
// Executa o nucleo original uma vez: entrada inteira x[0..n-1] -> Xr, Xi
void t_run(const int *xin, float *xr, float *xi, int n) {
  std::vector<int> buf(xin, xin + n);
  dsp_FFT_br(buf.data(), xr, xi, n);
}
// Mede o tempo medio (ns) de 'reps' chamadas ao nucleo original
double t_bench(const int *xin, int n, int reps) {
  std::vector<int> buf(xin, xin + n);
  std::vector<float> r(n), i(n);
  volatile float sink = 0;
  auto a = std::chrono::steady_clock::now();
  for (int k = 0; k < reps; k++) { dsp_FFT_br(buf.data(), r.data(), i.data(), n); sink += r[k % n]; }
  auto b = std::chrono::steady_clock::now();
  return std::chrono::duration<double, std::nano>(b - a).count() / reps;
}
void t_setup() { setup(); }
void t_loop() { loop(); }
}
