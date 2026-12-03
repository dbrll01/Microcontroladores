/* Inicializacao minima para Cortex-M4F no QEMU (mps2-an386):
   habilita a FPU, copia .data e chama _start da newlib (semihosting/rdimon). */
#include <stdint.h>
extern uint32_t _etext, _sdata, _edata, __stack;
extern void _start(void);
void Reset_Handler(void) {
  *(volatile uint32_t *)0xE000ED88 |= (0xFu << 20);   /* CPACR: CP10/CP11 = FPU ligada */
  __asm volatile("dsb; isb");
  uint32_t *s = &_etext, *d = &_sdata;
  while (d < &_edata) *d++ = *s++;
  _start();
  for (;;) {}
}
static void Default_Handler(void) { for (;;) {} }
__attribute__((section(".vectors"), used))
const void *vectors[16] = { &__stack, Reset_Handler,
  Default_Handler, Default_Handler, Default_Handler, Default_Handler, Default_Handler };
/* stub exigido pela libc (nao ha fonte de entropia na placa emulada) */
int _getentropy(void *buf, unsigned len) { (void)buf; (void)len; return -1; }
