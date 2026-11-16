# Valores de referência do artigo

Awad et al., "RUOD-R: A High-Fidelity Re-Annotated Benchmark for Underwater Object Detection", IEEE Access, v. 14, p. 60030–60046, 2026. DOI 10.1109/ACCESS.2026.3685121.

As Tabelas 1 a 9 são imagens no PDF. Os valores foram lidos das páginas renderizadas com `pdftoppm`. Esta é a referência para as tabelas "reportado × replicado". A coluna do YOLOv11 é o alvo; os outros detectores ficam como contexto. As notas apontam para [ACHADOS.md](ACHADOS.md).

Notação: O = rótulos originais (RUOD); N = rótulos novos (RUOD-R); X→Y = treinado em X, testado em Y.

## Seção IV: análise estatística (sem modelo)

### Totais e Tabela 1 (tamanhos de caixa)

| Anotações | Pequenos (< 32²) | Médios | Grandes (≥ 96²) | Total |
|---|---:|---:|---:|---:|
| RUOD | 522 | 15.757 | 58.624 | 74.903 |
| RUOD-R | 73.601 | 86.632 | 103.030 | 263.263 |
| Aumento | ≈ 141× | ≈ 5,5× | ≈ 1,8× | ≈ 3,5× |

A legenda diz que as imagens foram redimensionadas para 800×600, mas estes números só se reproduzem com as caixas em 1920×1080 (A-13).

A Figura 3 imprime totais de 74.904 e 263.279, mas as classes do RUOD-R somam 263.270 (ver abaixo e A-02).

### Figura 3: instâncias por classe

| Classe | RUOD | % | RUOD-R | % |
|---|---:|---:|---:|---:|
| holothurian | 7.626 | 10,2 | 13.069 | 5,0 |
| echinus | 11.292 | 15,1 | 19.799 | 7,5 |
| scallop | 7.411 | 9,9 | 29.194 | 11,1 |
| starfish | 8.118 | 10,8 | 12.763 | 4,8 |
| fish | 13.091 | 17,5 | 108.960 | 41,4 |
| corals | 8.883 | 11,9 | 48.636 | 18,5 |
| diver | 6.390 | 8,5 | 7.091 | 2,7 |
| cuttlefish | 5.328 | 7,1 | 5.664 | 2,2 |
| turtle | 4.120 | 5,5 | 4.198 | 1,6 |
| jellyfish | 2.645 | 3,5 | 13.896 | 5,3 |
| **Soma das classes** | **74.904** | | **263.270** | |
| **Total impresso no centro da figura** | **74.904** | | **263.279** | |

Os rótulos da coluna RUOD-R somam 263.270, não os 263.279 do centro do gráfico. A Figura 7 confirma os rótulos: classe por classe, ela dá os mesmos valores (ver abaixo). O 263.279 é provavelmente erro de digitação (A-02, A-09).

### Texto da Seção IV-B
- Mais da metade das imagens do RUOD tem 4 caixas ou menos.
- Cerca de 13% das imagens do RUOD-R têm 31 caixas ou mais (Figura 4).

### Tabela 2: pareamento global a IoU ≥ 0,5 (O avaliado contra N)

| Pares (TP) | Só no RUOD (FP) | Só no RUOD-R (FN) | IoU dos pares: média / mediana |
|---:|---:|---:|---:|
| 66.877 (89,28%) | 8.026 (10,71%) | 196.386 | 0,83 / 0,85 |

### Figura 7: matriz de confusão (pareamento sem considerar a classe; ver A-09)
- Diagonal: holothurian 6.605, echinus 10.230, scallop 6.002, starfish 7.520, fish 12.527, corals 6.102, diver 6.219, cuttlefish 5.157, turtle 4.048, jellyfish 2.462 (soma 66.872).
- FN por classe (só em N): 6.424, 9.447, 23.156, 5.177, 96.366, 42.499, 848, 475, 134, 11.431 (soma 195.957).
- FP por classe (só em O): 947, 1.022, 1.366, 499, 521, 2.725, 156, 136, 54, 165 (soma 7.591).
- Fora da diagonal (pares com classes diferentes), somado por classe em N: holothurian 40, echinus 122, scallop 36, starfish 66, fish 67, corals 35, diver 24, cuttlefish 32, turtle 16, jellyfish 3 (soma 441).
- Totais: O = 66.872 + 441 + 7.591 = 74.904; N = 66.872 + 441 + 195.957 = 263.270. Classe por classe, as linhas da matriz (diagonal + fora da diagonal + FN) reproduzem exatamente a coluna RUOD-R da Figura 3, e as colunas (diagonal + fora da diagonal + FP), a coluna RUOD. Exemplo: holothurian em N = 6.605 + 40 + 6.424 = 13.069.

### Figuras 8 e 9 (curvas em função do limiar de IoU, de 0,5 a 1,0)
- A taxa de TP em relação ao RUOD-R nunca passa de 28% (cerca de 28% em IoU 0,5).
- Os FP do RUOD são cerca de 11% em IoU 0,5, ficam estáveis até 0,60, sobem a partir de 0,75 e chegam perto de 100% nos limiares mais rígidos.

### Seção IV-E e Tabela 3: subconjunto pareado
Imagens em que O e N têm o mesmo número de caixas, com correspondência um-para-um (IoU ≥ 0,5 e mesma classe): **2.998 imagens** (21,4% de 14.000), **7.447 instâncias** por conjunto, **1.187 imagens de teste** (28,3%, segundo a Tabela 5).

| Classe | Imagens | Instâncias | IoU médio |
|---|---:|---:|---:|
| turtle | 964 | 1.699 | 0,94 |
| diver | 938 | 1.695 | 0,91 |
| cuttlefish | 794 | 1.503 | 0,94 |
| fish | 398 | 735 | 0,88 |
| jellyfish | 551 | 666 | 0,92 |
| holothurian | 184 | 344 | 0,80 |
| starfish | 154 | 299 | 0,82 |
| echinus | 127 | 248 | 0,77 |
| corals | 116 | 175 | 0,89 |
| scallop | 33 | 83 | 0,82 |

## Seção V-B: protocolo de avaliação
- Filtro: saem do teste as imagens com mais de 100 caixas. No RUOD-R são 66 imagens (15.237 instâncias; A-03); no RUOD, 1 imagem (195 instâncias).
- Confiança mínima de 0,05. NMS do YOLOv11 de 0,7 (padrão).
- NMS dos outros detectores, também o padrão de cada um: 0,5 no Faster R-CNN e no RetinaNet; 0,65 no DynYOLO.

## Seção VI: resultados dos detectores

### Tabela 4: mesmo domínio

| Detector | Treino→Teste | Precisão | Recall | mAP50 | mAP50–95 |
|---|---|---:|---:|---:|---:|
| Faster R-CNN | O→O | 0,306 | 0,909 | 0,818 | 0,523 |
| RetinaNet | O→O | 0,087 | 0,942 | 0,834 | 0,559 |
| **YOLOv11** | **O→O** | **0,559** | **0,898** | **0,861** | **0,630** |
| DynYOLO | O→O | 0,114 | 0,949 | 0,861 | 0,620 |
| Faster R-CNN | N→N | 0,159 | 0,820 | 0,715 | 0,460 |
| RetinaNet | N→N | 0,098 | 0,836 | 0,731 | 0,497 |
| **YOLOv11** | **N→N** | **0,269** | **0,854** | **0,786** | **0,584** |
| DynYOLO | N→N | 0,056 | 0,902 | 0,778 | 0,565 |

### Tabela 5: subconjunto pareado (1.187 imagens de teste), mAP50–95

| Detector | O→O′ | N→N′ |
|---|---:|---:|
| Faster R-CNN | 0,556 | 0,544 |
| RetinaNet | 0,601 | 0,587 |
| **YOLOv11** | **0,684** | **0,693** |
| DynYOLO | 0,695 | 0,688 |

### Tabela 6: domínio cruzado

| Detector | Treino→Teste | Precisão | Recall | mAP50 | mAP50–95 |
|---|---|---:|---:|---:|---:|
| Faster R-CNN | N→O | 0,085 | 0,902 | 0,695 | 0,422 |
| RetinaNet | N→O | 0,054 | 0,929 | 0,713 | 0,455 |
| **YOLOv11** | **N→O** | **0,131** | **0,925** | **0,759** | **0,530** |
| DynYOLO | N→O | 0,029 | 0,962 | 0,759 | 0,524 |
| Faster R-CNN | O→N | 0,398 | 0,568 | 0,603 | 0,381 |
| RetinaNet | O→N | 0,122 | 0,647 | 0,619 | 0,405 |
| **YOLOv11** | **O→N** | **0,656** | **0,504** | **0,632** | **0,442** |
| DynYOLO | O→N | 0,149 | 0,603 | 0,632 | 0,440 |

### Tabela 7: teste aumentado O\* (falsos positivos do O→O que casam com uma caixa do RUOD-R com IoU ≥ 0,5 viram verdadeiros positivos)

| Detector | Taxa de virada | Precisão | Recall | mAP50 | mAP50–95 |
|---|---:|---:|---:|---:|---:|
| Faster R-CNN | 20,1% | 0,444 | 0,934 | 0,834 | 0,500 |
| RetinaNet | 7,5% | 0,153 | 0,954 | 0,746 | 0,456 |
| **YOLOv11** | **38,1%** | **0,725** | **0,918** | **0,900** | **0,621** |
| DynYOLO | 11,0% | 0,191 | 0,959 | 0,812 | 0,526 |

### Tabela 8: mAP50–95 por tamanho

| Detector | Treino→Teste | Pequenos | Médios | Grandes |
|---|---|---:|---:|---:|
| Faster R-CNN | O→O | 0,188 | 0,426 | 0,612 |
| RetinaNet | O→O | 0,207 | 0,463 | 0,649 |
| **YOLOv11** | **O→O** | **0,257** | **0,512** | **0,732** |
| DynYOLO | O→O | 0,210 | 0,489 | 0,729 |
| Faster R-CNN | N→N | 0,167 | 0,403 | 0,597 |
| RetinaNet | N→N | 0,160 | 0,450 | 0,643 |
| **YOLOv11** | **N→N** | **0,242** | **0,533** | **0,738** |
| DynYOLO | N→N | 0,212 | 0,517 | 0,730 |

A legenda diz 800×600, como a da Tabela 1. A escala realmente usada não pode ser verificada (A-13); a replicação calcula em 800×600, 1920×1080 e na resolução original (D-15).

### Tabela 9: mAP de pequenos nos 30% de imagens de teste com menor UIQM (1.260 imagens)

O texto diz que esse subconjunto tem UIQM ≤ 0,095 e 7.182 anotações em O e 14.702 em N.

| Detector | O→O↓ | N→N↓ |
|---|---:|---:|
| Faster R-CNN | 0,223 | 0,187 |
| RetinaNet | 0,245 | 0,192 |
| **YOLOv11** | **0,277** | **0,280** |
| DynYOLO | 0,248 | 0,254 |

## Seção V-A: configuração de treino do YOLOv11
YOLOv11x com pesos do COCO; 50 épocas; batch 16; SGD com momentum 0,937, weight decay 5×10⁻⁴ e lr inicial 10⁻²; warmup linear de 3 épocas, depois decaimento cosseno; aumentos padrão do YOLO (Mosaic com probabilidade 1,0, HSV, escala e translação). GPUs usadas pelos autores: NVIDIA V100 e A6000.

## Seção V-A: configuração de treino dos outros detectores
Levantada em 15/11/2026; os pontos ambíguos estão no A-18.
- **Faster R-CNN:** Detectron2, ResNet-50-FPN, configuração 3x, pesos do COCO; 270.000 iterações; batch 16; SGD com momentum 0,9 e weight decay 10⁻⁴; warmup de 1.000 iterações, depois "constant base learning rate" de 0,02; aumentos padrão do Detectron2 (inclui espelhamento horizontal com probabilidade 0,5). Resolução não informada.
- **RetinaNet:** igual ao Faster R-CNN, com LR base de 0,01.
- **DynYOLO (Dynamic YOLO-S):** MMDetection, sem pré-treino, 640×640; 300 épocas; batch 8; AdamW com LR 10⁻³ e weight decay 5×10⁻²; cosseno a partir da época 150; CachedMosaic e CachedMixUp nas 285 primeiras épocas, aumentos simples nas 15 últimas.
