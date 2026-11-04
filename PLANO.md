# Replicação do RUOD-R: parte do YOLOv11

Artigo: Awad et al., "RUOD-R: A High-Fidelity Re-Annotated Benchmark for Underwater Object Detection", IEEE Access, 2026. DOI 10.1109/ACCESS.2026.3685121.
PDF local: `../Busca3/RUOD-R_A_High-Fidelity_Re-Annotated_Benchmark_for_Underwater_Object_Detection.pdf`. As Tabelas 4 a 9 são imagens no PDF; renderize as páginas para ler os valores completos.

Objetivo: reproduzir a coluna do YOLOv11 em todas as análises do artigo (Tabelas 4 a 9) e a análise estatística do dataset (Seção IV). Depois, se houver tempo, fazer o mesmo com o DynYOLO.

Restrições: poucos dias de trabalho; GPU alugada, modelo ainda indefinido.

## Dados
- Imagens do RUOD (3,4 GB): https://github.com/xiaoDetection/RUOD (link do Google Drive ou release do GitHub em duas partes).
- Anotações: https://github.com/RSSL-MTU/RUOD-R
  - `Annotations/RUOD-R/COCO` e `Annotations/RUOD-R/YOLO` (YOLO.zip + data.yaml): anotações novas.
  - `Annotations/Filtered RUOD-R/...`: versão sem imagens com mais de 100 caixas.
  - `Annotations/RUOD annotations/*.json`: anotações originais, só em COCO. Converter para YOLO com o conversor do Ultralytics.
- Split: 9.800 imagens de treino e 4.200 de teste. Nomes, IDs e resoluções são os mesmos do RUOD original. São 10 classes.
- O Ultralytics acha os rótulos trocando `/images/` por `/labels/` no caminho. Monte duas árvores (`ruod/` e `ruodr/`) com as imagens como links simbólicos e uma pasta `labels/` em cada uma.

## Treino (Seção V-A do artigo)
- YOLOv11 **x**, pesos pré-treinados no COCO, 50 épocas, batch 16.
- SGD com momentum 0,937, weight decay 5e-4 e lr0 0,01; warmup linear de 3 épocas e decaimento cosseno.
- Aumentos padrão do YOLO: Mosaic com probabilidade 1,0, HSV, escala e translação.
- Padrões do Ultralytics que **precisam ser sobrescritos**: `optimizer=SGD` (o padrão é `auto`) e `cos_lr=True` (o padrão é False).
- O artigo não especifica (decidir e documentar):
  - `imgsz` (o padrão é 640);
  - `close_mosaic` (o padrão é 10);
  - a seed.
- São 2 treinos: um nos rótulos originais (O) e um nos rótulos do RUOD-R (N).

Exemplo:
`yolo detect train model=yolo11x.pt data=ruodr.yaml epochs=50 batch=16 imgsz=640 optimizer=SGD lr0=0.01 momentum=0.937 weight_decay=0.0005 warmup_epochs=3 cos_lr=True`

## Protocolo de avaliação (Seção V-B)
- Excluir do teste as imagens com **mais de 100 caixas**: 66 imagens do teste do RUOD-R e 1 do RUOD.
- Confiança mínima de **0,05**. O padrão do `val` no Ultralytics é 0,001, então sobrescreva.
- NMS de 0,7, que é o padrão do Ultralytics.
- Avaliar com o pycocotools (`save_json=True`) e documentar a diferença em relação ao mAP interno do Ultralytics.
- `max_det`: o padrão do Ultralytics é 300 e o do Detectron2 é 100. Documentar a escolha.

## Análises a reproduzir
1. **Seção IV, só com os JSONs, sem GPU.** Valores de referência:
   - 74.903 → 263.263 instâncias.
   - Objetos pequenos (com as imagens em 800×600): 522 → 73.601.
   - Peixes: 13.091 → 108.960. Corais: 8.883 → 48.636.
   - Cerca de 13% das imagens com 31 caixas ou mais.
   - IoU médio de 0,83 entre caixas pareadas (IoU ≥ 0,5).
   - Subconjunto pareado: 2.998 imagens e 7.447 instâncias, com 1.187 imagens no teste.
2. **Mesmo domínio** (O→O e N→N, Tabela 4):
   - mAP50 em O→O de 0,861.
   - Queda de cerca de 4,6 pontos em mAP50-95 de O→O para N→N.
   - Recall em O→O de 0,898 e em N→N de 0,854. (Corrigido em 04/11/2026: a versão inicial do plano atribuía 0,898 ao N→N; ver `docs/ACHADOS.md`, A-01. A lista completa de valores está em `docs/VALORES_DO_ARTIGO.md`.)
3. **Domínio cruzado** (N→O e O→N, Tabela 6): mAP50 em N→O de 0,759; em O→N, mAP50 de 0,632 e recall de 0,504.
4. **Subconjunto pareado** (Tabela 5): mAP50-95 de 0,684 em O→O para 0,693 em N→N.
5. **Taxa de virada / O\*** (Tabela 7): falsos positivos de O→O que casam com uma caixa do RUOD-R com IoU ≥ 0,5 viram verdadeiros positivos. O artigo relata "até 38%" entre os quatro detectores.
6. **Por tamanho de objeto** (Tabela 8, com as imagens em 800×600): pequenos 0,257 → 0,242; médios 0,512 → 0,533; grandes 0,732 → 0,738.
7. **Imagens de pior qualidade** (Tabela 9): os 30% de imagens de teste com menor UIQM (UIQM ≤ 0,095, 1.260 imagens). mAP de pequenos de 0,277 → 0,280. É preciso uma implementação do UIQM.

## Ordem sugerida
1. Baixar os dados, montar as duas árvores e converter as anotações originais para YOLO.
2. Reproduzir a Seção IV na CPU. Os mesmos scripts de pareamento servem para as análises 4 e 5.
3. Teste rápido: 1 época numa fração dos dados, para validar o pipeline antes de alugar GPU por horas.
4. Fazer os 2 treinos completos na GPU alugada (estimativa de ~2 a 6 h cada numa A100; com 24 GB pode ser preciso reduzir o batch).
5. Rodar as avaliações e análises, e comparar com o artigo numa tabela de "reportado × replicado".

## Depois do YOLOv11
- DynYOLO: https://github.com/chenjie04/Dynamic-YOLO. Usa MMDetection 3.0 e PyTorch 2.0 com CUDA 11.8, exige compilar o DCNv3 e traz config para o DUO, que precisa ser adaptado para o RUOD. Treina 300 épocas sem pré-treino.
- Faster R-CNN e RetinaNet (Detectron2, 3× com 270 mil iterações e batch 16): cerca de 125 h de V100 por treino. Ficam fora, ou podem ser feitos com um cronograma curto, declarado como desvio.
