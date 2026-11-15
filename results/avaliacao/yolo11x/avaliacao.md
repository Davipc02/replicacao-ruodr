# Avaliação dos modelos: artigo × replicado (YOLOv11)

Gerado em 2026-11-15T20:39:09 por `scripts/evaluate.py`. Imagens de teste avaliadas: 4.200 (sem as imagens com mais de 100 caixas: 1 em O e 66 em N). Modelos: O = `runs/yolo11x_O/weights/last.pt`, N = `runs/yolo11x_N/weights/last.pt`.

Precisão (P) e recall (R): IoU 0,5, todas as detecções com confiança ≥ 0,05, média por classe (D-14); entre parênteses, o valor global. mAP: COCOeval (D-13).

## Tabelas 4 e 6: mesmo domínio e domínio cruzado

| Cenário | P artigo | P replicado | R artigo | R replicado | mAP50 artigo | mAP50 replicado | mAP50-95 artigo | mAP50-95 replicado | Dif. mAP50-95 |
|---|---|---|---|---|---|---|---|---|---|
| O→O | 0,559 | 0,685 (0,649) | 0,898 | 0,909 (0,906) | 0,861 | 0,859 | 0,630 | 0,648 | 0,018 |
| N→N | 0,269 | 0,522 (0,322) | 0,854 | 0,886 (0,864) | 0,786 | 0,790 | 0,584 | 0,593 | 0,009 |
| N→O | 0,131 | 0,390 (0,163) | 0,925 | 0,932 (0,927) | 0,759 | 0,756 | 0,530 | 0,535 | 0,005 |
| O→N | 0,656 | 0,769 (0,748) | 0,504 | 0,625 (0,495) | 0,632 | 0,595 | 0,442 | 0,431 | -0,011 |

## Tabela 5: subconjunto pareado (mAP50-95)

| Cenário | Imagens | Artigo | Replicado | Diferença |
|---|---|---|---|---|
| O→O' | 1.164 | 0,684 | 0,693 | 0,009 |
| N→N' | 1.164 | 0,693 | 0,699 | 0,006 |

## Tabela 7: teste aumentado O*

Falsos positivos do O→O a IoU 0,5: 11.134; viradas: 5.425 (caixas de N acrescentadas ao gabarito: 5.425).

|  | Taxa de virada | P | R | mAP50 | mAP50-95 |
|---|---|---|---|---|---|
| Artigo | 38,1% | 0,725 | 0,918 | 0,900 | 0,621 |
| Replicado | 48,7% | 0,836 (0,819) | 0,927 (0,923) | 0,897 | 0,642 |

Variantes da taxa de virada: sem exclusividade 50,4%; estrita (sem objetos que o RUOD já tinha) 43,8%.
Conferência (A-10): P + taxa × (1 − P) com os valores micro do O→O = 0,820; P micro medido em O* = 0,819.

## Tabela 8: mAP50-95 por tamanho (D-15; 800×600 é a escala principal)

| Escala | Cenário | Pequenos artigo | Pequenos | Médios artigo | Médios | Grandes artigo | Grandes | mAP50-95 (deve ser igual nas três escalas) |
|---|---|---|---|---|---|---|---|---|
| 800×600 | O→O | 0,257 | 0,292 | 0,512 | 0,531 | 0,732 | 0,743 | 0,648 |
| 800×600 | N→N | 0,242 | 0,275 | 0,533 | 0,556 | 0,738 | 0,742 | 0,593 |
| 1920×1080 | O→O | 0,257 | 0,077 | 0,512 | 0,368 | 0,732 | 0,684 | 0,648 |
| 1920×1080 | N→N | 0,242 | 0,134 | 0,533 | 0,385 | 0,738 | 0,681 | 0,593 |
| original | O→O | 0,257 | 0,228 | 0,512 | 0,494 | 0,732 | 0,702 | 0,648 |
| original | N→N | 0,242 | 0,262 | 0,533 | 0,516 | 0,738 | 0,690 | 0,593 |

## Tabela 9: mAP de pequenos nas 30% imagens com menor UIQM (D-20, A-14)

Variante principal: 256. Artigo: 1.260 imagens com 7.182 caixas em O e 14.702 em N.

| UIQM | Escala | Imagens O / N | Caixas O / N | O→O↓ artigo | O→O↓ | N→N↓ artigo | N→N↓ |
|---|---|---|---|---|---|---|---|
| 256 | 800×600 | 1.260 / 1.237 | 5.960 / 12.359 | 0,277 | 0,263 | 0,280 | 0,326 |
| 256 | 1920×1080 | 1.260 / 1.237 | 5.960 / 12.359 | 0,277 | 0,164 | 0,280 | 0,213 |
| 256 | original | 1.260 / 1.237 | 5.960 / 12.359 | 0,277 | 0,189 | 0,280 | 0,362 |
| nativo | 800×600 | 1.260 / 1.236 | 6.187 / 12.830 | 0,277 | 0,275 | 0,280 | 0,330 |
| nativo | 1920×1080 | 1.260 / 1.236 | 6.187 / 12.830 | 0,277 | 0,145 | 0,280 | 0,190 |
| nativo | original | 1.260 / 1.236 | 6.187 / 12.830 | 0,277 | 0,229 | 0,280 | 0,311 |
