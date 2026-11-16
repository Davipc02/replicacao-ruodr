# Benchmark de treino do YOLO26x: NVIDIA GeForce RTX 4060 Ti (8,2 GB)

Gerado em 2026-11-16T17:54:02 por `scripts/benchmark_gpu.py` (yolo26x.yaml, imgsz 640, AMP, mesma configuração do treino real). Estimativa = 50 épocas × 9.800 imagens, sem a validação final.

| Batch | Cabe? | s por iteração | Imagens por s | Pico de memória (GB) | Estimativa de um treino completo (h) |
|---|---|---|---|---|---|
| 4 | sim | 0,15 | 26,22 | 4,88 | 5,19 |
| 6 | sim | 0,23 | 26,20 | 7,21 | 5,20 |
| 8 | não (falta de memória; o Ultralytics reduziu o batch para 4) | — | — | — | — |
