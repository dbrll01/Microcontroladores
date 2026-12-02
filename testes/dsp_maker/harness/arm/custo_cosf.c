/* Micro-teste: custo (instrucoes) de cosf+sinf da newlib no Cortex-M4F em funcao do angulo.
   Compilar/rodar: ver secao 4.3 do RELATORIO_TESTES.md (mesmas flags do runner_arm). */
#include <math.h>
#include <stdio.h>
#include <stdint.h>
#define TMR_CTRL   (*(volatile uint32_t *)0x40000000)
#define TMR_VALUE  (*(volatile uint32_t *)0x40000004)
#define TMR_RELOAD (*(volatile uint32_t *)0x40000008)
volatile float sink;
int main(){
  TMR_RELOAD=0xFFFFFFFFu; TMR_VALUE=0xFFFFFFFFu; TMR_CTRL=1;
  float xs[]={1.f,3.f,50.f,100.f,119.f,121.f,150.f,190.f,200.f,202.f,250.f,400.f,1000.f,3200.f};
  for(unsigned i=0;i<sizeof xs/sizeof xs[0];i++){
    float x=xs[i];
    uint32_t a=TMR_VALUE; for(int j=0;j<1000;j++){ sink=cosf(x+j*1e-4f); sink=sinf(x+j*1e-4f);} uint32_t b=TMR_VALUE;
    printf("x=%7.1f  instr por (cosf+sinf) = %.0f\n", x, (a-b)*40.0/1000);
  }
  return 0;
}
