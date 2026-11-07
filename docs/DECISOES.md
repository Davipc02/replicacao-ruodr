# Registro de decisões

Toda escolha que o artigo não especifica, ou em que a replicação se afasta dele, fica aqui com a justificativa. Os achados citados (A-xx) estão em [ACHADOS.md](ACHADOS.md).

Status:
- **adotada:** já está em uso;
- **proposta:** sugerida, aguardando aprovação do residente;
- **pendente:** ainda depende de informação ou teste.

Ao aprovar ou mudar uma decisão, atualize o status e registre a data no [DIARIO.md](DIARIO.md).

---

## Dados

| ID | Decisão | Status | Justificativa | Alternativa descartada |
|---|---|---|---|---|
| D-01 | Usar as anotações do repositório RSSL-MTU/RUOD-R no commit `988939f` (19/04/2026) | adotada | É a única versão publicada. Fixar o commit garante que outra pessoa obtenha os mesmos arquivos. | Não há outra versão disponível. A diferença de contagem para o artigo (A-02) é documentada, não corrigida. |
| D-02 | Usar as anotações originais (O) do pacote de imagens do RUOD | adotada | São idênticas (mesmo md5) às da pasta "RUOD annotations" do repositório do RUOD-R; ter uma fonte só evita confusão. | — |
| D-03 | Montar as árvores `data/ruod/` e `data/ruodr/` com links simbólicos **arquivo por arquivo** para as imagens. Os `.yaml` dos datasets são gerados com o caminho absoluto da máquina. | adotada (05/11/2026) | O Ultralytics acha o rótulo trocando `/images/` por `/labels/` no caminho. Ele resolve links de **diretório** (`Path.resolve()`, `data/utils.py:791`), o que levaria ao diretório original, onde não há rótulos. Links por arquivo não ocupam espaço (as duas árvores somam 114 MB, só de rótulos). Caminhos relativos no `.yaml` são resolvidos a partir da pasta global de datasets do Ultralytics, por isso o caminho é absoluto, gerado pelo `prepare_data.py` em cada máquina. | Copiar as imagens (+3,5 GB por árvore); links de diretório (quebram a busca de rótulos). |
| D-05 | Treinar no RUOD-R **completo** (9.800 imagens) e aplicar o filtro de mais de 100 caixas só no teste | adotada (05/11/2026) | É o que o artigo descreve (Seção V-B: "excluded from the test set"). | Usar o "Filtered RUOD-R" dos autores no treino, que tira 236 imagens de treino (A-04). |
| D-06 | Filtro de mais de 100 caixas aplicado por domínio: o teste avaliado com O perde 1 imagem (fica com 4.199), o avaliado com N perde 66 (fica com 4.134) | adotada (05/11/2026) | O artigo fala em "66 images from the RUOD-R test set and 1 image from the original RUOD test set". A regra (mantém ≤ 100) é a mesma do `anno_utils/coco/filter.py` dos autores, e o nosso filtro reproduz exatamente as imagens do "Filtered RUOD-R" deles. A imagem removida de O está entre as 66 de N. | Usar o mesmo conjunto de imagens nos dois domínios (as 4.134 da união dos filtros). Será calculado também, para mostrar a diferença. |
| D-07 | Conversão COCO→YOLO com script próprio (`scripts/prepare_data.py`), **com a mesma regra para O e N**: classe = `category_id − 1`; caixa recortada na borda da imagem (em pixels); caixa descartada se a largura ou a altura ficar ≤ 0; 6 casas decimais | adotada (05/11/2026); justificativa revisada em 05/11/2026 | (1) **Mesma regra nos dois domínios:** a única diferença entre os treinos O e N deve ser a anotação. (2) **Fidelidade:** sem o descarte, a conversão reproduz exatamente o YOLO.zip dos autores, que também recorta na borda (validação em `results/preparacao/`). (3) **Descarte:** as 21 caixas descartadas (16 de largura ou altura zero, mais as que ficam fora da imagem) não contêm objeto; no YOLO.zip, viram linhas inválidas que fazem o Ultralytics descartar 3 imagens de treino e 1 de teste (A-12). Com a nossa conversão, o Ultralytics não descarta nenhuma (0 "corrompidas"). | (a) Usar o YOLO.zip dos autores para N: perde 4 imagens, e O e N passariam por conversões diferentes. (b) `convert_coco` do Ultralytics: não recorta na borda e perde as mesmas imagens. (A versão inicial desta justificativa dizia que o remapeamento de classes do `convert_coco` seria errado aqui; não é: para as classes 1 a 10 ele dá 0 a 9.) |
| D-08 | Avaliar contra os JSONs COCO publicados, sem nenhuma alteração (só sem as imagens com mais de 100 caixas, D-06) | adotada (05/11/2026) | Fidelidade ao "COCO evaluator" do artigo; o benchmark é o JSON publicado. Recortes e descartes só valem para os rótulos de treino. Custo desprezível: as 3 caixas degeneradas do teste de N contam como objetos não detectados (menos de 0,01% do recall). O mAP interno do Ultralytics entra só como número secundário. | Avaliar contra os rótulos convertidos. |
| D-26 | Pareamento entre as caixas de O e de N (Seção IV): **guloso por IoU decrescente**, com IoU ≥ 0,5; cada caixa entra em no máximo um par. O pareamento húngaro (soma máxima de IoU) é calculado como teste de sensibilidade. | adotada (06/11/2026) | É o critério usual para "casar" anotações. O artigo não detalha o método. O húngaro dá praticamente o mesmo resultado (Tabela 2: 66.944 pares contra 66.942; subconjunto pareado: 2.977 imagens contra 2.976), então a escolha não afeta as conclusões. | Húngaro como principal. |
| D-27 | Duas versões do pareamento: só pares **da mesma classe** na Tabela 2, nas Figuras 6, 8 e 9 e no subconjunto pareado (Tabela 3); pares **de qualquer classe** na Figura 7 (matriz de confusão) | adotada (06/11/2026) | Segue a inferência do A-09. A replicação confirma: a diferença entre os pares da Tabela 2 e a diagonal da Figura 7 é de 5 tanto no artigo (66.877 × 66.872) quanto aqui (66.942 × 66.937), e vem da própria regra de pareamento. | Uma só versão para tudo (faria a Tabela 2 ou a Figura 7 parecerem erradas). |
| D-17 | Imagem `008431.jpg` (EXIF): manter as caixas originais (O) como publicadas e convertê-las pela regra da D-07 | adotada (05/11/2026) | Fidelidade ao dataset original, com seus defeitos. Pela D-07, a 4ª caixa (que fica fora da imagem exibida) é descartada e as outras 3 entram no treino do O em posições erradas: 3 caixas em 51.935 (0,006%), só no treino (A-05). | Girar as caixas de O para a orientação exibida (seria corrigir o dataset original); tirar a imagem do treino do O (o conjunto deixaria de ser o publicado). |

## Treino do YOLO11x (Seção V-A)

Valores do artigo: `yolo11x.pt` (COCO), 50 épocas, batch 16, SGD (momentum 0,937, weight decay 5e-4, lr0 0,01), warmup linear de 3 épocas e decaimento cosseno.

| ID | Decisão | Status | Justificativa | Alternativa |
|---|---|---|---|---|
| D-09 | `imgsz=640` | proposta | Padrão do Ultralytics e mesma resolução declarada para o DynYOLO no artigo; o artigo não diz a do YOLOv11. | 800 ou 1024 (mais lento; sem indicação no artigo). |
| D-10 | `close_mosaic=10` (padrão) | proposta | O artigo descreve "Standard YOLO augmentations"; o padrão desliga o Mosaic nas 10 últimas épocas. | `close_mosaic=0` (Mosaic até o fim). |
| D-11 | `seed=0`, `deterministic=True` (padrões) | proposta | Reprodutibilidade; o artigo não informa a seed. | — |
| D-21 | Sobrescrever `optimizer=SGD` e `cos_lr=True` | proposta | O artigo usa SGD e cosseno; os padrões do Ultralytics são `auto` (que escolhe o otimizador sozinho) e `cos_lr=False`. | — |
| D-22 | Batch 16 quando couber na GPU; se não couber, o maior possível, com `nbs=64` (padrão) | proposta | O Ultralytics acumula gradientes até 64 imagens (`accumulate = round(64/batch)`, `engine/trainer.py`, linha 324), com o weight decay escalado igual. Com batch 16 ou 8, o passo do otimizador vê 64 imagens; só muda a estatística do BatchNorm. | — |
| D-19 | Checkpoint avaliado: `last.pt` ou `best.pt` | pendente | O RUOD não tem conjunto de validação. O `best.pt` seria escolhido pelo desempenho no próprio teste, o que é otimista. O artigo não diz qual usou. | — |
| D-18 | Onde treinar: GPU do CEIA → GPU alugada (ou Colab Pro); a 4060 Ti local (8 GB) como plano B | pendente | O residente vai verificar o acesso às GPUs do CEIA. | — |

## Avaliação (Seção V-B)

| ID | Decisão | Status | Justificativa | Alternativa |
|---|---|---|---|---|
| D-12 | `max_det=300` na inferência; COCOeval com `maxDets` padrão (100 por classe por imagem) | proposta | O artigo diz que manteve os padrões de cada arquitetura; 300 é o padrão do Ultralytics (o do Detectron2 é 100). | `max_det=100`. Pode ser medido para mostrar o efeito. |
| D-13 | Avaliador: pycocotools (COCOeval) sobre as predições exportadas por `val(save_json=True)`, com os IDs remapeados pelo `file_name`; as métricas internas do Ultralytics são registradas para comparação | proposta | O artigo cita o "COCO evaluator". O JSON do Ultralytics usa o nome do arquivo como `image_id` (`007937.jpg` → 7937), que não é o ID do COCO (1, nesse caso). | Script próprio de predição. |
| D-23 | `conf=0.05`, NMS `iou=0.7` | proposta | Valores do artigo (Seção V-B). O padrão de `conf` do `val` é 0,001. | — |
| D-14 | P e R calculadas a IoU 0,5 sobre todas as detecções com confiança ≥ 0,05: média por classe, com o valor global (micro) para comparação | proposta | É o que torna os números do artigo consistentes entre si (A-10). | P e R do Ultralytics (no ponto de F1 máximo). |
| D-15 | **Versão aprovada em 06/11/2026:** faixas de tamanho calculadas em 800×600, reescalando as caixas (não as imagens), com área = w·h. **Revisão (aprovada em 07/11/2026), após o achado A-13:** (a) **Seção IV:** cada resultado na escala que o artigo de fato usou. Tabela 1 e Figura 6 em 1920×1080, com as caixas recortadas na borda e sem as de área zero; Figura 5 em 800×600, nas mesmas 29 faixas do artigo. A Tabela 1 também é mostrada em 800×600. (b) **Tabelas 8 e 9:** calcular em **800×600 (principal)**, em 1920×1080 e na resolução original, e relatar as três. | adotada (07/11/2026) | O texto e as legendas dizem 800×600, e a Figura 5 do artigo foi feita assim. Já a Tabela 1 e a Figura 6 só são reproduzidas em 1920×1080 (A-13; evidências em `results/secao4/verificacao_a13.md`). Para a Tabela 8, que tem a mesma legenda, não há como saber pelos dados. Por isso o principal segue o método declarado, e as outras escalas mostram quanto a escolha pesa. Reescalar as caixas segue o critério do `anno_utils/coco/resize.py` dos autores; o IoU não muda com a reescala, então o mAP geral fica igual. (A proposta de 06/11 punha 1920×1080 como principal nas Tabelas 8 e 9; foi invertida quando se viu que a Figura 5 está em 800×600.) | Usar uma escala só para tudo (não reproduz o artigo); redimensionar as imagens (gasta disco e tempo, e o resultado é o mesmo). |
| D-20 | UIQM de Panetta et al. (2016) implementado em NumPy; subconjunto = 30% das imagens de teste com menor UIQM (percentil 30) | pendente | É o critério do próprio artigo (Seção VI-D: o corte corresponde ao percentil 30). O valor de 0,095 depende da implementação (A-11); o percentil reduz essa dependência, mas não a elimina (ver a ressalva e o teste de contagem de caixas em A-11). | Usar o limiar fixo de 0,095. |

## Ambiente e procedimento

| ID | Decisão | Status | Justificativa |
|---|---|---|---|
| D-04 | Downloads e instalações feitos pelo próprio residente, com comandos fornecidos | adotada | Controle sobre o que entra na máquina (espaço em disco limitado). |
| D-16 | Scripts definem `YOLO_OFFLINE=1` | proposta | Desliga a telemetria do Ultralytics (`sync: true` na configuração) e downloads automáticos, sem alterar a configuração global do usuário. |
| D-24 | Ambiente fixado: Python 3.12 (uv), `ultralytics==8.4.202`, `torch==2.15.0+cu132`; versões em `requirements-lock.txt` | adotada | Reprodutibilidade; a mesma versão do Ultralytics deve ser usada na GPU do treino. |
| D-25 | Código, configurações, documentos e resultados pequenos versionados com git em `replicacao-ruodr/`; dados, ambiente, pesos e saídas grandes fora do git (`.gitignore`) | adotada | O histórico do git complementa este registro. |
