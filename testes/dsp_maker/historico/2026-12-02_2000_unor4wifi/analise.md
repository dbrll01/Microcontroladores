## 7. Análise

1. **As três rotinas de espectro foram aprovadas nos 147 casos na placa.** O erro relativo máximo
   coincide com o do Cortex-M4 emulado nos 147 casos (6 algarismos). Isso indica que a emulação
   previu bem a numérica da placa, mesmo com compiladores diferentes.
2. **Média Móvel (06):** saída idêntica à do NumPy com a mesma aritmética inteira. O viés de
   truncamento (−3,55 LSB em média) é o mesmo do relatório emulado.
3. **Tempos da 03, 05 e 07:** a placa reproduz o livro. A diferença é de até 0,2 % na 03 (1,1 % com
   N = 8) e praticamente nula na 05 e na 07. Isso atende à recomendação 2 da seção 7 do relatório
   emulado, de medir de novo o sketch 03 atual na placa.
4. **`cosf`/`sinf` lentas acima de ≈ 201 rad, confirmado na placa.** O par `cosf+sinf` passa de 479
   ciclos (200 rad) para 5.141 ciclos (202 rad). É a causa do salto de tempo da DFT básica entre
   N = 32 e N = 64.
5. **Tempo da DFT otimizada (04): 11 % menor que o do livro em quase todos os N. Causa não
   identificada.**
   - Os tempos são estáveis: 106.013 µs (N = 128) também na rodada prévia.
   - Testei se a posição do código na flash explicaria a diferença. **Não explica:** deslocar o código
     de 0 a 28 bytes muda o tempo em no máximo 1,3 %.
   - Hipóteses em aberto, não testadas: a tabela do livro pode ter sido medida com outra versão do
     código ou do core Arduino. Recomendo verificar com o autor.
6. **Etapa A × etapa B:** o mesmo código original roda até cerca de 4 % mais rápido no executor na 03
   e na 04, e 2,3 % mais lento na 07. Por isso a comparação com o livro usa só a etapa A, que é o
   sketch sem alteração. A causa dessa diferença não foi isolada.
7. **Taxa de amostragem da 06:** 233 amostras/s, 9 % abaixo das 256 previstas. Quem usar o filtro com
   frequência de corte em Hz deve considerar a taxa real.
8. **`setup()`:** a placa não reinicia quando o PC abre a serial, então o cabeçalho de `setup()` não
   aparece nos logs da etapa A. Ele foi executado e conferido na etapa B.

**Rodada prévia:** os logs em [`logs_serial/rodada_previa/`](logs_serial/rodada_previa/) são de uma
captura feita antes, no mesmo dia, com `valida_serial_placa.py`. Os cinco sketches também foram
aprovados. Os tempos da 03 diferem em até 0,2 % entre as duas rodadas; os da 04, 05 e 07 são iguais,
com diferença máxima de 1 µs.

**Ordem de execução:** o passo [5c] (posição na flash) e a compilação limpa do Anexo B rodaram logo
depois do restante da bateria, na mesma placa.
