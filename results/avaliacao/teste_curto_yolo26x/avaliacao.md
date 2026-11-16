# Avaliação do YOLO26x: referência do artigo (YOLOv11) × YOLO26x

Gerado em 2026-11-16T18:38:37 por `scripts/evaluate.py`. Imagens de teste avaliadas: 4.200 (sem as imagens com mais de 100 caixas: 1 em O e 66 em N). Modelos: O = `runs/teste_curto_yolo26x_O/weights/last.pt`, N = `runs/teste_curto_yolo26x_N/weights/last.pt`.

Precisão (P) e recall (R): IoU 0,5, todas as detecções com confiança ≥ 0,05, média por classe (D-14); entre parênteses, o valor global. mAP: COCOeval (D-13).

O artigo não avalia o YOLO26x: as colunas "artigo" trazem os valores do YOLOv11, só como referência (D-33). A comparação com o YOLO11x replicado está em `scripts/comparar_modelos.py`.

## Tabelas 4 e 6: mesmo domínio e domínio cruzado

| Cenário | P artigo | P YOLO26x | R artigo | R YOLO26x | mAP50 artigo | mAP50 YOLO26x | mAP50-95 artigo | mAP50-95 YOLO26x | Dif. mAP50-95 |
|---|---|---|---|---|---|---|---|---|---|
| O→O | 0,559 | 0,163 (0,158) | 0,898 | 0,316 (0,370) | 0,861 | 0,227 | 0,630 | 0,121 | -0,509 |
| N→N | 0,269 | 0,178 (0,135) | 0,854 | 0,278 (0,269) | 0,786 | 0,195 | 0,584 | 0,122 | -0,462 |
| N→O | 0,131 | 0,130 (0,090) | 0,925 | 0,319 (0,373) | 0,759 | 0,217 | 0,530 | 0,112 | -0,418 |
| O→N | 0,656 | 0,214 (0,209) | 0,504 | 0,246 (0,238) | 0,632 | 0,179 | 0,442 | 0,107 | -0,335 |

## Tabela 5: subconjunto pareado (mAP50-95)

| Cenário | Imagens | Artigo | YOLO26x | Diferença |
|---|---|---|---|---|
| O→O' | 1.164 | 0,684 | 0,102 | -0,582 |
| N→N' | 1.164 | 0,693 | 0,129 | -0,564 |

## Tabela 7: teste aumentado O*

Falsos positivos do O→O a IoU 0,5: 45.025; viradas: 3.918 (caixas de N acrescentadas ao gabarito: 3.918).

|  | Taxa de virada | P | R | mAP50 | mAP50-95 |
|---|---|---|---|---|---|
| Artigo | 38,1% | 0,725 | 0,918 | 0,900 | 0,621 |
| YOLO26x | 8,7% | 0,235 (0,229) | 0,336 (0,459) | 0,234 | 0,122 |

Variantes da taxa de virada: sem exclusividade 9,7%; estrita (sem objetos que o RUOD já tinha) 6,2%.
Conferência (A-10): P + taxa × (1 − P) com os valores micro do O→O = 0,231; P micro medido em O* = 0,229.

## Tabela 8: mAP50-95 por tamanho (D-15; 800×600 é a escala principal)

| Escala | Cenário | Pequenos artigo | Pequenos | Médios artigo | Médios | Grandes artigo | Grandes | mAP50-95 (deve ser igual nas três escalas) |
|---|---|---|---|---|---|---|---|---|
| 800×600 | O→O | 0,257 | 0,047 | 0,512 | 0,120 | 0,732 | 0,167 | 0,121 |
| 800×600 | N→N | 0,242 | 0,053 | 0,533 | 0,125 | 0,738 | 0,177 | 0,122 |
| 1920×1080 | O→O | 0,257 | 0,008 | 0,512 | 0,074 | 0,732 | 0,142 | 0,121 |
| 1920×1080 | N→N | 0,242 | 0,012 | 0,533 | 0,081 | 0,738 | 0,148 | 0,122 |
| original | O→O | 0,257 | 0,044 | 0,512 | 0,105 | 0,732 | 0,142 | 0,121 |
| original | N→N | 0,242 | 0,051 | 0,533 | 0,109 | 0,738 | 0,145 | 0,122 |

## Tabela 9: mAP de pequenos nas 30% imagens com menor UIQM (D-20, A-14)

Variante principal: 256. Artigo: 1.260 imagens com 7.182 caixas em O e 14.702 em N.

| UIQM | Escala | Imagens O / N | Caixas O / N | O→O↓ artigo | O→O↓ | N→N↓ artigo | N→N↓ |
|---|---|---|---|---|---|---|---|
| 256 | 800×600 | 1.260 / 1.237 | 5.960 / 12.359 | 0,277 | 0,048 | 0,280 | 0,072 |
| 256 | 1920×1080 | 1.260 / 1.237 | 5.960 / 12.359 | 0,277 | 0,027 | 0,280 | 0,061 |
| 256 | original | 1.260 / 1.237 | 5.960 / 12.359 | 0,277 | 0,056 | 0,280 | 0,061 |
| nativo | 800×600 | 1.260 / 1.236 | 6.187 / 12.830 | 0,277 | 0,058 | 0,280 | 0,079 |
| nativo | 1920×1080 | 1.260 / 1.236 | 6.187 / 12.830 | 0,277 | 0,033 | 0,280 | 0,035 |
| nativo | original | 1.260 / 1.236 | 6.187 / 12.830 | 0,277 | 0,067 | 0,280 | 0,071 |
