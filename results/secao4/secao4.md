# Seção IV replicada: reportado × replicado

Gerado em 2026-11-10T11:00:57 por `scripts/secao4.py`. Pareamento: guloso por IoU decrescente, IoU >= 0,5 (D-26).
Arquivos de anotação: ver `results/verificacao/`. As diferenças de contagem herdam o achado A-02 (os arquivos publicados têm 298 caixas de N a mais do que o texto do artigo).

## Resumo

| Medida | Artigo | Replicado | Diferença | Diferença (%) |
|---|---|---|---|---|
| Total de caixas O (texto) | 74.903 | 74.904 | 1 | 0,00% |
| Total de caixas N (texto) | 263.263 | 263.561 | 298 | 0,11% |
| Total de caixas N (Figura 3, total impresso) | 263.279 | 263.561 | 282 | 0,11% |
| Total de caixas N (Figura 3, soma das classes) | 263.270 | 263.561 | 291 | 0,11% |
| Tab. 1: total O (sem caixas de área zero) | 74.903 | 74.903 | 0 | 0,00% |
| Tab. 1: total N (sem caixas de área zero) | 263.263 | 263.540 | 277 | 0,11% |
| Tab. 1: pequenos O (1920×1080) | 522 | 522 | 0 | 0,00% |
| Tab. 1: médios O (1920×1080) | 15.757 | 15.757 | 0 | 0,00% |
| Tab. 1: grandes O (1920×1080) | 58.624 | 58.624 | 0 | 0,00% |
| Tab. 1: pequenos N (1920×1080) | 73.601 | 73.546 | -55 | -0,07% |
| Tab. 1: médios N (1920×1080) | 86.632 | 86.763 | 131 | 0,15% |
| Tab. 1: grandes N (1920×1080) | 103.030 | 103.231 | 201 | 0,20% |
| Peixes O | 13.091 | 13.091 | 0 | 0,00% |
| Peixes N | 108.960 | 109.002 | 42 | 0,04% |
| Corais O | 8.883 | 8.883 | 0 | 0,00% |
| Corais N | 48.636 | 48.774 | 138 | 0,28% |
| Tab. 2: pares (TP) | 66.877 | 66.942 | 65 | 0,10% |
| Tab. 2: TP (% de O) | 89,280 | 89,370 | 0,090 | 0,10% |
| Tab. 2: só em O (FP) | 8.026 | 7.962 | -64 | -0,80% |
| Tab. 2: só em N (FN) | 196.386 | 196.619 | 233 | 0,12% |
| Tab. 2: IoU médio dos pares | 0,830 | 0,828 | -0,002 | -0,25% |
| Tab. 2: IoU mediano dos pares | 0,850 | 0,847 | -0,003 | -0,34% |
| Fig. 7: diagonal (pares da mesma classe) | 66.872 | 66.937 | 65 | 0,10% |
| Fig. 7: fora da diagonal | 441 | 430 | -11 | -2,49% |
| Fig. 7: FP | 7.591 | 7.537 | -54 | -0,71% |
| Fig. 7: FN | 195.957 | 196.194 | 237 | 0,12% |
| Subconjunto pareado: imagens | 2.998 | 2.976 | -22 | -0,73% |
| Subconjunto pareado: instâncias | 7.447 | 7.368 | -79 | -1,06% |
| Subconjunto pareado: imagens de teste | 1.187 | 1.164 | -23 | -1,94% |

As linhas da Tabela 1 usam as caixas reescaladas para 1920×1080, recortadas na borda e sem as de área zero, que é a regra que reproduz o artigo; a legenda dele diz 800×600 (achado A-13; as variantes estão na seção da Tabela 1).

### Afirmações aproximadas do texto

Valores que o artigo dá de forma aproximada são conferidos pelo critério da própria frase, não por diferença percentual. Os aumentos vêm da Tabela 1 e as medianas, da Figura 6, as duas em 1920×1080, a escala que o artigo usou nelas (A-13). As medianas da Figura 6 por faixa de área estão na seção da Figura 6; a curva replicada acompanha a do artigo (cerca de 0,7 em 10³, 0,8 em 10⁴, 0,9 em 10⁵ e 0,97 em 10⁶).

| Afirmação do artigo | Replicado | Confere? |
|---|---|---|
| Aumento de pequenos "≈ 141×" | 140,9× | sim |
| Médios "≈ 5,5×" | 5,51× | sim |
| Grandes "≈ 1,8×" | 1,76× | sim |
| Total "≈ 3,5×" | 3,52× | sim |
| Peixes: 17,5% → 41,4% do total | 17,5% → 41,4% | sim |
| Corais: 11,9% → 18,5% do total | 11,9% → 18,5% | sim |
| Mais da metade das imagens de O com até 4 caixas | 63,4% | sim |
| Cerca de 13% das imagens de N com 31 caixas ou mais | 13,5% | sim |
| Fig. 8: TP nunca passa de 28% de N | 25,4% a IoU 0,5 | sim |
| Fig. 9: FP ≈ 11% de O a IoU 0,5 | 10,6% | sim |
| Fig. 6: IoU mediano ≈ 0,65 para áreas de 10² a 10³ | 0,68 | sim |
| Fig. 6: de 10³ a 10⁴ a mediana sobe e passa de 0,80 | 0,71 em 10³ → 0,80 em 10⁴ | sim |
| Fig. 6: acima de 10⁵ a mediana passa de 0,95 | 0,949 (faixa de 10⁵ a 10⁶) | aproximadamente |

## Tabela 1: caixas por tamanho (achado A-13)

O texto e a legenda do artigo dizem que as imagens foram redimensionadas para 800×600, e a Figura 5 do artigo foi de fato feita em 800×600. Mas os números da Tabela 1 só são reproduzidos com as caixas na escala de 1920×1080, a resolução usada na reanotação (Seção III-A), recortadas na borda e sem as caixas que ficam com área zero (opção `drop_tiny` de `anno_utils.coco.resize` dos autores). No RUOD, essa regra reproduz os quatro números do artigo, inclusive o total de 74.903: a caixa descartada é a da imagem com EXIF (A-05), que fica fora da imagem. Evidências em `verificacao_a13.md`.

| Anotações | Pequenos | Médios | Grandes | Total |
|---|---|---|---|---|
| RUOD (O), artigo | 522 | 15.757 | 58.624 | 74.903 |
| RUOD (O), 1920×1080, sem área zero (principal) | 522 | 15.757 | 58.624 | 74.903 |
| RUOD (O), 1920×1080, com área zero | 523 | 15.757 | 58.624 | 74.904 |
| RUOD (O), 800×600 (como diz a legenda) | 6.844 | 34.631 | 33.429 | 74.904 |
| RUOD-R (N), artigo | 73.601 | 86.632 | 103.030 | 263.263 |
| RUOD-R (N), 1920×1080, sem área zero (principal) | 73.546 | 86.763 | 103.231 | 263.540 |
| RUOD-R (N), 1920×1080, com área zero | 73.567 | 86.763 | 103.231 | 263.561 |
| RUOD-R (N), 800×600 (como diz a legenda) | 131.193 | 82.154 | 50.214 | 263.561 |

## Figura 3: caixas por classe

| Classe | O artigo | O replicado | N artigo | N replicado | N: % do total (replicado) |
|---|---|---|---|---|---|
| holothurian | 7.626 | 7.626 | 13.069 | 13.101 | 5,0% |
| echinus | 11.292 | 11.292 | 19.799 | 19.812 | 7,5% |
| scallop | 7.411 | 7.411 | 29.194 | 29.207 | 11,1% |
| starfish | 8.118 | 8.118 | 12.763 | 12.782 | 4,8% |
| fish | 13.091 | 13.091 | 108.960 | 109.002 | 41,4% |
| corals | 8.883 | 8.883 | 48.636 | 48.774 | 18,5% |
| diver | 6.390 | 6.390 | 7.091 | 7.115 | 2,7% |
| cuttlefish | 5.328 | 5.328 | 5.664 | 5.673 | 2,2% |
| turtle | 4.120 | 4.120 | 4.198 | 4.198 | 1,6% |
| jellyfish | 2.645 | 2.645 | 13.896 | 13.897 | 5,3% |

## Figura 4: caixas por imagem

| Domínio | Sem caixa | Até 4 caixas | 31 ou mais | Máximo | Média |
|---|---|---|---|---|---|
| O | 0 | 63,4% | 0,8% | 195 | 5,4 |
| N | 11 | 33,0% | 13,5% | 1.668 | 18,8 |

![Figura 4](figuras/fig4_caixas_por_imagem.png)

## Figura 5: distribuição das áreas (800×600, como no artigo)

Mesmas 29 faixas do artigo, de 10 px a 480.000 px (a área de uma imagem inteira de 800×600). A comparação barra a barra com a figura do artigo está em `verificacao_a13.md`.

![Figura 5](figuras/fig5_areas.png)

## Tabela 2: pareamento global a IoU ≥ 0,5 (mesma classe)

|  | Pares (TP) | Só em O (FP) | Só em N (FN) | IoU médio | IoU mediano |
|---|---|---|---|---|---|
| Artigo | 66.877 (89,28%) | 8.026 (10,71%) | 196.386 | 0,830 | 0,850 |
| Replicado (guloso) | 66.942 (89,37%) | 7.962 (10,63%) | 196.619 | 0,828 | 0,847 |
| Sensibilidade (húngaro) | 66.944 | 7.960 | 196.617 | 0,828 | 0,847 |

## Figura 6: IoU mediano dos pares por faixa de área da caixa nova

| Faixa de área (pixels) | Pares (1920×1080) | IoU mediano (1920×1080) | Pares (800×600) | IoU mediano (800×600) |
|---|---|---|---|---|
| 1×10^2-1×10^3 | 491 | 0,685 | 5.866 | 0,743 |
| 1×10^3-1×10^4 | 14.762 | 0,769 | 30.652 | 0,806 |
| 1×10^4-1×10^5 | 32.122 | 0,833 | 22.770 | 0,904 |
| 1×10^5-1×10^6 | 17.299 | 0,949 | 7.551 | 0,975 |

Texto do artigo: mediana de cerca de 0,65 entre 10² e 10³; acima de 0,80 entre 10³ e 10⁴; acima de 0,95 para áreas acima de 10⁵. A figura do artigo está em 1920×1080 (o eixo vai até cerca de 2×10⁶, impossível em 800×600; A-13), e a replicada também.

![Figura 6](figuras/fig6_iou_por_area.png)

## Figura 7: matriz de confusão (qualquer classe)

| Classe | Diagonal artigo | Diagonal replicada | FN artigo | FN replicado | FP artigo | FP replicado |
|---|---|---|---|---|---|---|
| holothurian | 6.605 | 6.630 | 6.424 | 6.434 | 947 | 924 |
| echinus | 10.230 | 10.231 | 9.447 | 9.460 | 1.022 | 1.021 |
| scallop | 6.002 | 6.012 | 23.156 | 23.161 | 1.366 | 1.356 |
| starfish | 7.520 | 7.526 | 5.177 | 5.190 | 499 | 502 |
| fish | 12.527 | 12.541 | 96.366 | 96.396 | 521 | 507 |
| corals | 6.102 | 6.104 | 42.499 | 42.637 | 2.725 | 2.720 |
| diver | 6.219 | 6.220 | 848 | 868 | 156 | 155 |
| cuttlefish | 5.157 | 5.162 | 475 | 479 | 136 | 132 |
| turtle | 4.048 | 4.049 | 134 | 136 | 54 | 55 |
| jellyfish | 2.462 | 2.462 | 11.431 | 11.433 | 165 | 165 |

Matriz completa em `confusao_fig7.csv` (linhas = classe em N; colunas = classe em O).

![Figura 7](figuras/fig7_confusao.png)

## Figuras 8 e 9: pareamento por limiar de IoU (mesma classe)

| Limiar | TP | TP (% de N) | FN (% de N) | FP (% de O) |
|---|---|---|---|---|
| 0,50 | 66.942 | 25,4 | 74,6 | 10,6 |
| 0,55 | 65.372 | 24,8 | 75,2 | 12,7 |
| 0,60 | 63.159 | 24,0 | 76,0 | 15,7 |
| 0,65 | 60.113 | 22,8 | 77,2 | 19,7 |
| 0,70 | 55.693 | 21,1 | 78,9 | 25,6 |
| 0,75 | 49.708 | 18,9 | 81,1 | 33,6 |
| 0,80 | 42.064 | 16,0 | 84,0 | 43,8 |
| 0,85 | 32.925 | 12,5 | 87,5 | 56,0 |
| 0,90 | 23.168 | 8,8 | 91,2 | 69,1 |
| 0,95 | 12.782 | 4,8 | 95,2 | 82,9 |
| 1,00 | 35 | 0,0 | 100,0 | 100,0 |

![Figuras 8 e 9](figuras/fig8_9_limiares.png)

## Tabela 3: subconjunto pareado

Imagens em que O e N têm o mesmo número de caixas e todas pareiam um-para-um (IoU ≥ 0,5, mesma classe). Replicado: 2.976 imagens (1.812 de treino e 1.164 de teste), 7.368 instâncias. Com o pareamento húngaro: 2.977 imagens. Lista de IDs em `subconjunto_pareado.json`.

| Classe | Imagens artigo | Imagens replicado | Instâncias artigo | Instâncias replicado | IoU médio artigo | IoU médio replicado |
|---|---|---|---|---|---|---|
| turtle | 964 | 955 | 1.699 | 1.684 | 0,94 | 0,94 |
| diver | 938 | 935 | 1.695 | 1.691 | 0,91 | 0,91 |
| cuttlefish | 794 | 789 | 1.503 | 1.487 | 0,94 | 0,94 |
| jellyfish | 551 | 551 | 666 | 666 | 0,92 | 0,91 |
| fish | 398 | 392 | 735 | 713 | 0,88 | 0,88 |
| holothurian | 184 | 186 | 344 | 345 | 0,80 | 0,80 |
| starfish | 154 | 152 | 299 | 295 | 0,82 | 0,82 |
| echinus | 127 | 126 | 248 | 247 | 0,77 | 0,77 |
| corals | 116 | 111 | 175 | 160 | 0,89 | 0,90 |
| scallop | 33 | 31 | 83 | 80 | 0,82 | 0,83 |
