# Avaliação dos modelos: artigo × replicado (YOLOv11)

Gerado em 2026-11-09T14:41:22 por `scripts/evaluate.py`. Imagens de teste avaliadas: 4.200 (sem as imagens com mais de 100 caixas: 1 em O e 66 em N). Modelos: O = `runs/teste_curto_O/weights/last.pt`, N = `runs/teste_curto_N/weights/last.pt`.

Precisão (P) e recall (R): IoU 0,5, todas as detecções com confiança ≥ 0,05, média por classe (D-14); entre parênteses, o valor global. mAP: COCOeval (D-13).

## Tabelas 4 e 6: mesmo domínio e domínio cruzado

| Cenário | P artigo | P replicado | R artigo | R replicado | mAP50 artigo | mAP50 replicado | mAP50-95 artigo | mAP50-95 replicado | Dif. mAP50-95 |
|---|---|---|---|---|---|---|---|---|---|
| O→O | 0,559 | 0,217 (0,202) | 0,898 | 0,324 (0,379) | 0,861 | 0,249 | 0,630 | 0,139 | -0,491 |
| N→N | 0,269 | 0,170 (0,152) | 0,854 | 0,308 (0,295) | 0,786 | 0,221 | 0,584 | 0,134 | -0,450 |
| N→O | 0,131 | 0,125 (0,104) | 0,925 | 0,354 (0,412) | 0,759 | 0,245 | 0,530 | 0,124 | -0,406 |
| O→N | 0,656 | 0,266 (0,252) | 0,504 | 0,241 (0,231) | 0,632 | 0,188 | 0,442 | 0,105 | -0,337 |

## Tabela 5: subconjunto pareado (mAP50-95)

| Cenário | Imagens | Artigo | Replicado | Diferença |
|---|---|---|---|---|
| O→O' | 1.164 | 0,684 | 0,117 | -0,567 |
| N→N' | 1.164 | 0,693 | 0,141 | -0,552 |

## Tabela 7: teste aumentado O*

Falsos positivos do O→O a IoU 0,5: 34.222; viradas: 4.517 (caixas de N acrescentadas ao gabarito: 4.517).

|  | Taxa de virada | P | R | mAP50 | mAP50-95 |
|---|---|---|---|---|---|
| Artigo | 38,1% | 0,725 | 0,918 | 0,900 | 0,621 |
| Replicado | 13,2% | 0,319 (0,304) | 0,341 (0,478) | 0,259 | 0,139 |

Variantes da taxa de virada: sem exclusividade 15,4%; estrita (sem objetos que o RUOD já tinha) 7,1%.
Conferência (A-10): P + taxa × (1 − P) com os valores micro do O→O = 0,307; P micro medido em O* = 0,304.

## Tabela 8: mAP50-95 por tamanho (D-15; 800×600 é a escala principal)

| Escala | Cenário | Pequenos artigo | Pequenos | Médios artigo | Médios | Grandes artigo | Grandes | mAP50-95 (deve ser igual nas três escalas) |
|---|---|---|---|---|---|---|---|---|
| 800×600 | O→O | 0,257 | 0,078 | 0,512 | 0,147 | 0,732 | 0,174 | 0,139 |
| 800×600 | N→N | 0,242 | 0,061 | 0,533 | 0,148 | 0,738 | 0,179 | 0,134 |
| 1920×1080 | O→O | 0,257 | 0,000 | 0,512 | 0,096 | 0,732 | 0,160 | 0,139 |
| 1920×1080 | N→N | 0,242 | 0,012 | 0,533 | 0,096 | 0,738 | 0,159 | 0,134 |
| original | O→O | 0,257 | 0,061 | 0,512 | 0,140 | 0,732 | 0,144 | 0,139 |
| original | N→N | 0,242 | 0,069 | 0,533 | 0,133 | 0,738 | 0,151 | 0,134 |

## Tabela 9: mAP de pequenos nas 30% imagens com menor UIQM (D-20, A-14)

Variante principal: 256. Artigo: 1.260 imagens com 7.182 caixas em O e 14.702 em N.

| UIQM | Escala | Imagens O / N | Caixas O / N | O→O↓ artigo | O→O↓ | N→N↓ artigo | N→N↓ |
|---|---|---|---|---|---|---|---|
| 256 | 800×600 | 1.260 / 1.237 | 5.960 / 12.359 | 0,277 | 0,057 | 0,280 | 0,082 |
| 256 | 1920×1080 | 1.260 / 1.237 | 5.960 / 12.359 | 0,277 | 0,000 | 0,280 | 0,056 |
| 256 | original | 1.260 / 1.237 | 5.960 / 12.359 | 0,277 | 0,090 | 0,280 | 0,078 |
| nativo | 800×600 | 1.260 / 1.236 | 6.187 / 12.830 | 0,277 | 0,079 | 0,280 | 0,083 |
| nativo | 1920×1080 | 1.260 / 1.236 | 6.187 / 12.830 | 0,277 | 0,000 | 0,280 | 0,029 |
| nativo | original | 1.260 / 1.236 | 6.187 / 12.830 | 0,277 | 0,122 | 0,280 | 0,091 |
