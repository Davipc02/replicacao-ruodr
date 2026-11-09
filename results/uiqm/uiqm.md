# UIQM das imagens de teste (Tabela 9, D-20, A-11)

Gerado em 2026-11-09T13:41:14 por `scripts/uiqm.py`. Implementação: tradução vetorizada de FUnIE-GAN/Evaluation/uqim_utils.py.

|  | Artigo | 256×256 | Resolução original |
|---|---|---|---|
| Imagens no subconjunto (30%) | 1.260 | 1.260 | 1.260 |
| Limiar (percentil 30) | 0,095 | 2,248 | 1,744 |
| UIQM mínimo / mediano / máximo | — | 0,041 / 2,632 / 3,911 | 0,047 / 2,143 / 3,675 |
| Caixas de O no subconjunto | 7.182 | 5.960 | 6.187 |
| Caixas de N no subconjunto | 14.702 | 18.385 | 18.621 |
| Caixas de O, sem imagens com mais de 100 | — | 5.960 | 6.187 |
| Caixas de N, sem imagens com mais de 100 | — | 12.359 | 12.830 |
| Imagens com mais de 100 caixas em N no subconjunto | — | 23 | 24 |

Concordância entre as variantes: correlação de postos 0,899; 994 das 1.260 imagens aparecem nos dois subconjuntos.

## Critérios alternativos (A-14)

Para tentar reconstruir a seleção dos autores, as contagens de caixas das 1.260 imagens escolhidas por outros critérios. Nenhum reproduz as duas contagens do artigo (7.182 em O e 14.702 em N) ao mesmo tempo.

| Medida | Critério | Caixas de O | Caixas de N | Caixas de N sem imagens com mais de 100 |
|---|---|---|---|---|
| Artigo | 30% menores UIQM | 7.182 | 14.702 | — |
| UIQM (256) | 30% menores | 5.960 | 18.385 | 12.359 |
| UIQM (256) | 30% maiores | 7.276 | 17.841 | 14.112 |
| UICM (256) | 30% menores | 8.501 | 14.803 | 13.624 |
| UICM (256) | 30% maiores | 7.126 | 27.070 | 15.934 |
| UISM (256) | 30% menores | 6.175 | 13.772 | 11.861 |
| UISM (256) | 30% maiores | 6.913 | 18.830 | 14.453 |
| UIConM (256) | 30% menores | 6.671 | 25.199 | 15.134 |
| UIConM (256) | 30% maiores | 7.060 | 12.880 | 11.600 |
| UIQM (nativo) | 30% menores | 6.187 | 18.621 | 12.830 |
| UIQM (nativo) | 30% maiores | 7.197 | 17.076 | 15.033 |
| UICM (nativo) | 30% menores | 8.516 | 14.819 | 13.640 |
| UICM (nativo) | 30% maiores | 7.137 | 27.319 | 15.875 |
| UISM (nativo) | 30% menores | 6.288 | 14.964 | 12.032 |
| UISM (nativo) | 30% maiores | 7.086 | 20.194 | 15.528 |
| UIConM (nativo) | 30% menores | 6.855 | 25.652 | 15.329 |
| UIConM (nativo) | 30% maiores | 7.295 | 13.486 | 11.978 |
| Sorteio aleatório (200 vezes) | média ± desvio | 6.894 ± 200 | 18.118 ± 974 | — |

