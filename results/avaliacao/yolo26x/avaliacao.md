# Avaliação do YOLO26x: referência do artigo (YOLOv11) × YOLO26x

Gerado em 2026-11-17T15:12:25 por `scripts/evaluate.py`. Imagens de teste avaliadas: 4.200 (sem as imagens com mais de 100 caixas: 1 em O e 66 em N). Modelos: O = `runs/yolo26x_O/weights/last.pt`, N = `runs/yolo26x_N/weights/last.pt`.

Precisão (P) e recall (R): IoU 0,5, todas as detecções com confiança ≥ 0,05, média por classe (D-14); entre parênteses, o valor global. mAP: COCOeval (D-13).

O artigo não avalia o YOLO26x: as colunas "artigo" trazem os valores do YOLOv11, só como referência (D-33). A comparação com o YOLO11x replicado está em `scripts/comparar_modelos.py`.

## Tabelas 4 e 6: mesmo domínio e domínio cruzado

| Cenário | P artigo | P YOLO26x | R artigo | R YOLO26x | mAP50 artigo | mAP50 YOLO26x | mAP50-95 artigo | mAP50-95 YOLO26x | Dif. mAP50-95 |
|---|---|---|---|---|---|---|---|---|---|
| O→O | 0,559 | 0,731 (0,705) | 0,898 | 0,906 (0,902) | 0,861 | 0,860 | 0,630 | 0,655 | 0,025 |
| N→N | 0,269 | 0,542 (0,341) | 0,854 | 0,892 (0,875) | 0,786 | 0,801 | 0,584 | 0,605 | 0,021 |
| N→O | 0,131 | 0,399 (0,170) | 0,925 | 0,935 (0,929) | 0,759 | 0,759 | 0,530 | 0,541 | 0,011 |
| O→N | 0,656 | 0,801 (0,783) | 0,504 | 0,616 (0,480) | 0,632 | 0,589 | 0,442 | 0,435 | -0,007 |

## Tabela 5: subconjunto pareado (mAP50-95)

| Cenário | Imagens | Artigo | YOLO26x | Diferença |
|---|---|---|---|---|
| O→O' | 1.164 | 0,684 | 0,715 | 0,031 |
| N→N' | 1.164 | 0,693 | 0,704 | 0,011 |

## Tabela 7: teste aumentado O*

Falsos positivos do O→O a IoU 0,5: 8.577; viradas: 4.532 (caixas de N acrescentadas ao gabarito: 4.532).

|  | Taxa de virada | P | R | mAP50 | mAP50-95 |
|---|---|---|---|---|---|
| Artigo | 38,1% | 0,725 | 0,918 | 0,900 | 0,621 |
| YOLO26x | 52,8% | 0,872 (0,860) | 0,922 (0,917) | 0,899 | 0,654 |

Variantes da taxa de virada: sem exclusividade 54,3%; estrita (sem objetos que o RUOD já tinha) 46,5%.
Conferência (A-10): P + taxa × (1 − P) com os valores micro do O→O = 0,861; P micro medido em O* = 0,860.

## Tabela 8: mAP50-95 por tamanho (D-15; 800×600 é a escala principal)

| Escala | Cenário | Pequenos artigo | Pequenos | Médios artigo | Médios | Grandes artigo | Grandes | mAP50-95 (deve ser igual nas três escalas) |
|---|---|---|---|---|---|---|---|---|
| 800×600 | O→O | 0,257 | 0,303 | 0,512 | 0,537 | 0,732 | 0,756 | 0,655 |
| 800×600 | N→N | 0,242 | 0,336 | 0,533 | 0,572 | 0,738 | 0,756 | 0,606 |
| 1920×1080 | O→O | 0,257 | 0,145 | 0,512 | 0,382 | 0,732 | 0,694 | 0,655 |
| 1920×1080 | N→N | 0,242 | 0,144 | 0,533 | 0,388 | 0,738 | 0,694 | 0,606 |
| original | O→O | 0,257 | 0,254 | 0,512 | 0,509 | 0,732 | 0,713 | 0,655 |
| original | N→N | 0,242 | 0,268 | 0,533 | 0,534 | 0,738 | 0,703 | 0,605 |

## Tabela 9: mAP de pequenos nas 30% imagens com menor UIQM (D-20, A-14)

Variante principal: 256. Artigo: 1.260 imagens com 7.182 caixas em O e 14.702 em N.

| UIQM | Escala | Imagens O / N | Caixas O / N | O→O↓ artigo | O→O↓ | N→N↓ artigo | N→N↓ |
|---|---|---|---|---|---|---|---|
| 256 | 800×600 | 1.260 / 1.237 | 5.960 / 12.359 | 0,277 | 0,252 | 0,280 | 0,381 |
| 256 | 1920×1080 | 1.260 / 1.237 | 5.960 / 12.359 | 0,277 | 0,198 | 0,280 | 0,232 |
| 256 | original | 1.260 / 1.237 | 5.960 / 12.359 | 0,277 | 0,289 | 0,280 | 0,357 |
| nativo | 800×600 | 1.260 / 1.236 | 6.187 / 12.830 | 0,277 | 0,276 | 0,280 | 0,388 |
| nativo | 1920×1080 | 1.260 / 1.236 | 6.187 / 12.830 | 0,277 | 0,214 | 0,280 | 0,214 |
| nativo | original | 1.260 / 1.236 | 6.187 / 12.830 | 0,277 | 0,232 | 0,280 | 0,307 |
