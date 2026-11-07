# Verificação do achado A-13: a escala dos tamanhos no artigo

Gerado em 2026-11-07T13:48:51 por `scripts/verificar_a13.py`.

A área de uma caixa em pixels depende do tamanho da imagem. O texto e as legendas das Tabelas 1 e 8 dizem que as imagens foram redimensionadas para 800×600. Três verificações mostram em que escala cada resultado do artigo foi de fato calculado.

## 1. Tabela 1 em várias escalas

Caixas recortadas na borda e sem as de área zero (a regra de `anno_utils.coco.resize` dos autores com `clamp` e `drop_tiny`). A reescala não mantém a proporção, então só importa o número de pixels da imagem-alvo.

| Escala | O pequenos | O médios | O grandes | N pequenos | N médios | N grandes |
|---|---|---|---|---|---|---|
| Artigo | 522 | 15.757 | 58.624 | 73.601 | 86.632 | 103.030 |
| 640×480 | 12.075 | 36.234 | 26.594 | 149.031 | 76.372 | 38.137 |
| 800×600 | 6.843 | 34.631 | 33.429 | 131.172 | 82.154 | 50.214 |
| 1280×720 | 2.444 | 27.392 | 45.067 | 105.583 | 85.618 | 72.339 |
| 1920×1080 | 522 | 15.757 | 58.624 | 73.546 | 86.763 | 103.231 |
| 2560×1440 | 171 | 8.362 | 66.370 | 51.162 | 86.188 | 126.190 |
| 3840×2160 | 30 | 2.414 | 72.459 | 24.704 | 80.879 | 157.957 |
| original | 4.212 | 25.128 | 45.563 | 96.405 | 83.298 | 83.837 |

Os três números do RUOD (O) só saem exatamente para imagens-alvo com **2.073.600 a 2.073.651 pixels** (uma janela de 0,0025% de largura). 1920×1080 = 2.073.600 pixels está dentro: sim. A janela começa exatamente em 1920 × 1080 porque há caixas que, nessa escala, têm área de exatamente 32² ou 96².

## 2. Figura 5 barra a barra (RUOD-R)

Alturas das 29 barras da Figura 5 do artigo lidas a olho no PDF (erro de leitura esperado: algumas centenas de caixas) × histograma replicado nas mesmas faixas (10 px a 480.000 px).

| Escala | Correlação com o artigo | Erro médio absoluto (caixas) | Caixas fora do eixo do artigo |
|---|---|---|---|
| 800×600 | 1,000 | 87 | 798 |
| 1920×1080 | 0,620 | 3.719 | 9.216 |

| Barra | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 | 16 | 17 | 18 | 19 | 20 | 21 | 22 | 23 | 24 | 25 | 26 | 27 | 28 | 29 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Artigo | 1.500 | 2.900 | 4.900 | 7.200 | 9.600 | 11.800 | 13.200 | 14.400 | 14.900 | 14.600 | 14.600 | 14.600 | 14.700 | 15.000 | 14.400 | 14.400 | 13.600 | 12.400 | 10.900 | 8.700 | 7.300 | 5.500 | 4.700 | 3.800 | 3.400 | 3.000 | 2.700 | 2.100 | 1.200 |
| 800×600 | 1.413 | 3.071 | 4.884 | 7.087 | 9.590 | 11.641 | 13.130 | 14.337 | 14.889 | 14.514 | 14.639 | 14.568 | 14.602 | 15.040 | 14.325 | 14.341 | 13.683 | 12.490 | 11.122 | 8.865 | 7.379 | 5.630 | 4.821 | 3.894 | 3.407 | 3.043 | 2.846 | 2.179 | 1.333 |
| 1920×1080 | 12 | 34 | 175 | 588 | 1.640 | 2.984 | 4.979 | 7.307 | 9.735 | 11.872 | 13.172 | 14.397 | 14.818 | 14.553 | 14.619 | 14.531 | 14.696 | 14.999 | 14.332 | 14.305 | 13.573 | 12.455 | 10.946 | 8.749 | 7.327 | 5.503 | 4.785 | 3.870 | 3.389 |

## 3. Eixos das Figuras 5 e 6

A maior caixa possível é a imagem inteira. No artigo, a última barra da Figura 5 termina em cerca de 480.000 px, e a Figura 6 tem pontos até cerca de 2.000.000 px.

| Escala | Maior área possível (px) | Compatível com o eixo da Figura 5? | Compatível com o eixo da Figura 6? |
|---|---|---|---|
| 640×480 | 307.200 | não | não |
| 800×600 | 480.000 | sim | não |
| 1280×720 | 921.600 | não | não |
| 1920×1080 | 2.073.600 | não | sim |
| 2560×1440 | 3.686.400 | não | sim |
| 3840×2160 | 8.294.400 | não | sim |

## Figura comparativa

![Figura 5 em duas escalas](figuras/a13_figura5_escalas.png)

O painel (a) é o recorte da Figura 5 do PDF.

## Conclusão

- **Tabela 1:** calculada em 1920×1080 (a resolução da reanotação, Seção III-A), não em 800×600.
- **Figura 5:** calculada em 800×600, como dizem o texto e a legenda.
- **Figura 6:** calculada em 1920×1080 (pontos com área impossível em 800×600).
- A Tabela 1 e a Figura 5 são a mesma análise e se contradizem no artigo: em 800×600, a Figura 5 mostra milhares de caixas do RUOD abaixo de 32² = 1.024 px, e a Tabela 1 diz 522.
- A escala da Tabela 8 (mesma legenda da Tabela 1) não pode ser determinada pelos dados; ver D-15.

## Verificação independente com a ferramenta dos autores

Com o kit `Ali-Awad/Annotations-Toolkit` clonado em `data/raw/Annotations-Toolkit`, a mesma conta pode ser refeita sem o código desta replicação (`resize_annotations(..., to_size=(1920, 1080), clamp=True, drop_tiny=1e-9)` e contagem das áreas). Ver `docs/ACHADOS.md`, A-13.
