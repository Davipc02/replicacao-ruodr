# Benchmark de treino do YOLO11x: NVIDIA GeForce RTX 4060 Ti (8,2 GB)

Gerado em 2026-11-09T14:34:15 por `scripts/benchmark_gpu.py` (yolo11x.yaml, imgsz 640, AMP, mesma configuração do treino real). Estimativa = 50 épocas × 9.800 imagens, sem a validação final.

| Batch | Cabe? | s por iteração | Imagens por s | Pico de memória (GB) | Estimativa de um treino completo (h) |
|---|---|---|---|---|---|
| 4 | sim | 0,14 | 28,52 | 4,48 | 4,77 |
| 6 | sim | 0,21 | 28,33 | 6,61 | 4,80 |
| 8 | não (falta de memória; o Ultralytics reduziu o batch para 4) | — | — | — | — |
