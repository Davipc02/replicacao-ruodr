# Testes do avaliador

Gerado por `scripts/testar_avaliador.py` (predições sintéticas, sem modelo).

| Teste | Resultado | Detalhe |
|---|---|---|
| 1. Gabarito de O como predição | passou | mAP50-95 = 1,0000, P = 1,0000, R = 1,0000, FP = 0 |
| 2. Caixas de N como predição contra O (taxa de virada) | passou | FP = 32.528, viradas = 32.528, taxa = 100,00%, P micro em O* = 1,0000 (antes: 0,3797); estrita = 99,95% |
| 3. Invariância de escala do mAP50-95 | passou | mAP50-95 = 800×600: 0,4763 / 1920×1080: 0,4763 / original: 0,4763; mAP pequenos = 0,497 / 0,437 / 0,528 |
