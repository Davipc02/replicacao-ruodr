# Comparação no mesmo protocolo: YOLO26x × YOLO11x

Gerado em 2026-11-17T15:14:05 por `scripts/comparar_modelos.py`, a partir de `../results/avaliacao/yolo11x/avaliacao.json` (gerado em 2026-11-15T20:39:09) e `../results/avaliacao/yolo26x/avaliacao.json` (gerado em 2026-11-17T15:12:25).

Protocolo idêntico para os dois (D-33): filtro de mais de 100 caixas, confiança ≥ 0,05, NMS e limite de detecções padrão do Ultralytics. A coluna "artigo" traz os valores do YOLOv11 no artigo, só como referência. Diferença = YOLO26x − YOLO11x.

## Tabelas 4 e 6: mesmo domínio e domínio cruzado

| Cenário | Métrica | Artigo (YOLOv11) | YOLO11x | YOLO26x | Diferença |
|---|---|---|---|---|---|
| O→O | mAP50 | 0,861 | 0,859 | 0,860 | 0,001 |
| O→O | mAP50-95 | 0,630 | 0,648 | 0,655 | 0,007 |
| O→O | P (média por classe) | 0,559 | 0,685 | 0,731 | 0,046 |
| O→O | P (global) | — | 0,649 | 0,705 | 0,056 |
| O→O | R (média por classe) | 0,898 | 0,909 | 0,906 | -0,003 |
| O→O | R (global) | — | 0,906 | 0,902 | -0,004 |
| N→N | mAP50 | 0,786 | 0,790 | 0,801 | 0,010 |
| N→N | mAP50-95 | 0,584 | 0,593 | 0,605 | 0,013 |
| N→N | P (média por classe) | 0,269 | 0,522 | 0,542 | 0,020 |
| N→N | P (global) | — | 0,322 | 0,341 | 0,019 |
| N→N | R (média por classe) | 0,854 | 0,886 | 0,892 | 0,006 |
| N→N | R (global) | — | 0,864 | 0,875 | 0,011 |
| N→O | mAP50 | 0,759 | 0,756 | 0,759 | 0,003 |
| N→O | mAP50-95 | 0,530 | 0,535 | 0,541 | 0,007 |
| N→O | P (média por classe) | 0,131 | 0,390 | 0,399 | 0,009 |
| N→O | P (global) | — | 0,163 | 0,170 | 0,007 |
| N→O | R (média por classe) | 0,925 | 0,932 | 0,935 | 0,003 |
| N→O | R (global) | — | 0,927 | 0,929 | 0,002 |
| O→N | mAP50 | 0,632 | 0,595 | 0,589 | -0,006 |
| O→N | mAP50-95 | 0,442 | 0,431 | 0,435 | 0,003 |
| O→N | P (média por classe) | 0,656 | 0,769 | 0,801 | 0,032 |
| O→N | P (global) | — | 0,748 | 0,783 | 0,035 |
| O→N | R (média por classe) | 0,504 | 0,625 | 0,616 | -0,009 |
| O→N | R (global) | — | 0,495 | 0,480 | -0,015 |

## Variação de O→O para N→N

Negativa = o modelo treinado e testado nos rótulos N fica abaixo do treinado e testado nos rótulos O.

| Análise | Artigo (YOLOv11) | YOLO11x | YOLO26x |
|---|---|---|---|
| mAP50 (Tabela 4) | -0,075 | -0,069 | -0,060 |
| mAP50-95 (Tabela 4) | -0,046 | -0,055 | -0,049 |
| mAP50-95, subconjunto pareado (Tabela 5) | 0,009 | 0,006 | -0,011 |
| mAP50-95 de pequenos, 800×600 (Tabela 8) | -0,015 | -0,017 | 0,033 |
| mAP50-95 de médios, 800×600 (Tabela 8) | 0,021 | 0,025 | 0,035 |
| mAP50-95 de grandes, 800×600 (Tabela 8) | 0,006 | -0,001 | -0,000 |
| mAP de pequenos nas 30% piores pelo UIQM (Tabela 9; variante 256) | 0,003 | 0,063 | 0,130 |

## Tabela 5: subconjunto pareado (mAP50-95)

| Cenário | Artigo (YOLOv11) | YOLO11x | YOLO26x | Diferença |
|---|---|---|---|---|
| O→O' | 0,684 | 0,693 | 0,715 | 0,022 |
| N→N' | 0,693 | 0,699 | 0,704 | 0,004 |

## Tabela 7: teste aumentado O*

| Métrica em O* | Artigo (YOLOv11) | YOLO11x | YOLO26x |
|---|---|---|---|
| Taxa de virada | 38,1% | 48,7% | 52,8% |
| P (média por classe) | 0,725 | 0,836 | 0,872 |
| P (global) | — | 0,819 | 0,860 |
| mAP50 | 0,900 | 0,897 | 0,899 |
| mAP50-95 | 0,621 | 0,642 | 0,654 |

## Tabela 8: mAP50-95 por tamanho (800×600, D-15)

| Cenário | Tamanho | Artigo (YOLOv11) | YOLO11x | YOLO26x | Diferença |
|---|---|---|---|---|---|
| O→O | Pequenos | 0,257 | 0,292 | 0,303 | 0,011 |
| O→O | Médios | 0,512 | 0,531 | 0,537 | 0,006 |
| O→O | Grandes | 0,732 | 0,743 | 0,756 | 0,013 |
| N→N | Pequenos | 0,242 | 0,275 | 0,336 | 0,061 |
| N→N | Médios | 0,533 | 0,556 | 0,572 | 0,016 |
| N→N | Grandes | 0,738 | 0,742 | 0,756 | 0,014 |

## Tabela 9: mAP de pequenos nas 30% piores pelo UIQM (variante 256, 800×600; A-14)

| Cenário | Artigo (YOLOv11) | YOLO11x | YOLO26x | Diferença |
|---|---|---|---|---|
| O→O↓ | 0,277 | 0,263 | 0,252 | -0,012 |
| N→N↓ | 0,280 | 0,326 | 0,381 | 0,055 |

Um treino por modelo e por domínio: diferenças pequenas entre os modelos (da ordem de 0,01) podem vir da variação natural entre treinos e não devem ser interpretadas sozinhas.
