# Figuras: artigo (YOLOv11) × YOLO11x replicado × YOLO26x

Geradas por `scripts/figuras_comparacao.py` a partir de `results/avaliacao/yolo11x/avaliacao.json` e `results/avaliacao/yolo26x/avaliacao.json`. Valores exatos: [comparacao_yolo11x_yolo26x.md](../avaliacao/comparacao_yolo11x_yolo26x.md). O = anotações originais (RUOD); N = anotações do RUOD-R; X→Y = treinado em X, testado em Y.

## Figura 1: mAP nos quatro cenários (Tabelas 4 e 6)

![](fig1_map.png)

O YOLO11x replicado fica perto do artigo em O→O, N→N e N→O; o YOLO26x fica ligeiramente acima do YOLO11x nos quatro cenários.

## Figura 2: precisão e recall (D-14)

![](fig2_precisao_recall.png)

A precisão replicada fica acima da do artigo em todos os cenários (A-17), e a do YOLO26x, acima da do YOLO11x. O recall é parecido nos três.

## Figura 3: variação de O→O para N→N

![](fig3_variacao_O_para_N.png)

mAP50-95, exceto a primeira linha (mAP50) e a última (mAP de pequenos nas 30% piores imagens pelo UIQM, variante 256). Tamanhos em 800×600 (D-15). Os três concordam na queda geral e no subconjunto pareado praticamente igual; nos objetos pequenos, o YOLO26x sobe enquanto o YOLO11x e o artigo caem, mas só nesta escala (Figura 4, A-19).

## Figura 4: objetos pequenos por escala (A-19)

![](fig4_pequenos_por_escala.png)

A faixa de "pequenos" (área < 32²) depende da escala em que as caixas são medidas (D-15). O artigo só permite comparar em 800×600. O sinal da variação muda com a escala, nos dois modelos: as conclusões sobre objetos pequenos não são robustas à definição de tamanho.
