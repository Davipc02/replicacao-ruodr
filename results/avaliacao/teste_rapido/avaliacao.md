# Avaliação dos modelos: artigo × replicado (YOLOv11)

Gerado em 2026-11-09T14:14:33 por `scripts/evaluate.py`. Imagens de teste avaliadas: 4.200 (sem as imagens com mais de 100 caixas: 1 em O e 66 em N). Modelos: O = `runs/teste_rapido_O/weights/last.pt`, N = `runs/teste_rapido_N/weights/last.pt`.

Precisão (P) e recall (R): IoU 0,5, todas as detecções com confiança ≥ 0,05, média por classe (D-14); entre parênteses, o valor global. mAP: COCOeval (D-13).

## Tabelas 4 e 6: mesmo domínio e domínio cruzado

| Cenário | P artigo | P replicado | R artigo | R replicado | mAP50 artigo | mAP50 replicado | mAP50-95 artigo | mAP50-95 replicado | Dif. mAP50-95 |
|---|---|---|---|---|---|---|---|---|---|
| O→O | 0,559 | 0,011 (0,003) | 0,898 | 0,050 (0,058) | 0,861 | 0,002 | 0,630 | 0,001 | -0,629 |
| N→N | 0,269 | 0,077 (0,003) | 0,854 | 0,026 (0,026) | 0,786 | 0,001 | 0,584 | 0,001 | -0,583 |
| N→O | 0,131 | 0,072 (0,002) | 0,925 | 0,030 (0,032) | 0,759 | 0,001 | 0,530 | 0,000 | -0,530 |
| O→N | 0,656 | 0,011 (0,004) | 0,504 | 0,035 (0,037) | 0,632 | 0,001 | 0,442 | 0,000 | -0,442 |

## Tabela 5: subconjunto pareado (mAP50-95)

| Cenário | Imagens | Artigo | Replicado | Diferença |
|---|---|---|---|---|
| O→O' | 1.164 | 0,684 | 0,001 | -0,683 |
| N→N' | 1.164 | 0,693 | 0,001 | -0,692 |

## Tabela 7: teste aumentado O*

Falsos positivos do O→O a IoU 0,5: 425.416; viradas: 1.096 (caixas de N acrescentadas ao gabarito: 1.096).

|  | Taxa de virada | P | R | mAP50 | mAP50-95 |
|---|---|---|---|---|---|
| Artigo | 38,1% | 0,725 | 0,918 | 0,900 | 0,621 |
| Replicado | 0,3% | 0,013 (0,006) | 0,070 (0,100) | 0,002 | 0,001 |

Variantes da taxa de virada: sem exclusividade 0,4%; estrita (sem objetos que o RUOD já tinha) 0,1%.
Conferência (A-10): P + taxa × (1 − P) com os valores micro do O→O = 0,006; P micro medido em O* = 0,006.

## Tabela 8: mAP50-95 por tamanho (D-15; 800×600 é a escala principal)

| Escala | Cenário | Pequenos artigo | Pequenos | Médios artigo | Médios | Grandes artigo | Grandes | mAP50-95 (deve ser igual nas três escalas) |
|---|---|---|---|---|---|---|---|---|
| 800×600 | O→O | 0,257 | 0,000 | 0,512 | 0,001 | 0,732 | 0,001 | 0,001 |
| 800×600 | N→N | 0,242 | 0,000 | 0,533 | 0,001 | 0,738 | 0,000 | 0,001 |
| 1920×1080 | O→O | 0,257 | 0,000 | 0,512 | 0,001 | 0,732 | 0,001 | 0,001 |
| 1920×1080 | N→N | 0,242 | 0,000 | 0,533 | 0,000 | 0,738 | 0,001 | 0,001 |
| original | O→O | 0,257 | 0,001 | 0,512 | 0,001 | 0,732 | 0,001 | 0,001 |
| original | N→N | 0,242 | 0,000 | 0,533 | 0,001 | 0,738 | 0,000 | 0,001 |

## Tabela 9: mAP de pequenos nas 30% imagens com menor UIQM (D-20, A-14)

Variante principal: 256. Artigo: 1.260 imagens com 7.182 caixas em O e 14.702 em N.

| UIQM | Escala | Imagens O / N | Caixas O / N | O→O↓ artigo | O→O↓ | N→N↓ artigo | N→N↓ |
|---|---|---|---|---|---|---|---|
| 256 | 800×600 | 1.260 / 1.237 | 5.960 / 12.359 | 0,277 | 0,001 | 0,280 | 0,000 |
| 256 | 1920×1080 | 1.260 / 1.237 | 5.960 / 12.359 | 0,277 | 0,000 | 0,280 | 0,002 |
| 256 | original | 1.260 / 1.237 | 5.960 / 12.359 | 0,277 | 0,001 | 0,280 | 0,000 |
| nativo | 800×600 | 1.260 / 1.236 | 6.187 / 12.830 | 0,277 | 0,000 | 0,280 | 0,000 |
| nativo | 1920×1080 | 1.260 / 1.236 | 6.187 / 12.830 | 0,277 | 0,000 | 0,280 | 0,001 |
| nativo | original | 1.260 / 1.236 | 6.187 / 12.830 | 0,277 | 0,002 | 0,280 | 0,000 |
