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
| D-03 | Montar as árvores `data/ruod/` e `data/ruodr/` com links simbólicos **arquivo por arquivo** para as imagens | proposta | O Ultralytics acha o rótulo trocando `/images/` por `/labels/` no caminho, e resolve links de **diretório** (`Path.resolve()`), o que levaria ao diretório original, onde não há rótulos. Links por arquivo não ocupam espaço. | Copiar as imagens (+3,5 GB por árvore); links de diretório (quebram a busca de rótulos). |
| D-05 | Treinar no RUOD-R **completo** (9.800 imagens) e aplicar o filtro de mais de 100 caixas só no teste | proposta | É o que o artigo descreve (Seção V-B: "excluded from the test set"). | Usar o "Filtered RUOD-R" dos autores no treino, que tira 236 imagens de treino (A-04). |
| D-06 | Filtro de mais de 100 caixas aplicado por domínio: o teste avaliado com O perde 1 imagem, o avaliado com N perde 66 | proposta | O artigo fala em "66 images from the RUOD-R test set and 1 image from the original RUOD test set". A regra (mantém ≤ 100) é a mesma do `anno_utils/coco/filter.py` dos autores. | Usar o mesmo conjunto de imagens nos dois domínios (união dos filtros). Será calculado também, para mostrar a diferença. |
| D-07 | Conversão COCO→YOLO com script próprio: classe = `category_id − 1`, caixas recortadas na borda, caixas com largura ou altura ≤ 0 descartadas; validada contra o YOLO.zip dos autores | proposta | O `convert_coco` do Ultralytics, por padrão, remapeia as 91 classes do COCO para 80 (`cls91to80=True`), o que é errado aqui. O recorte evita que o Ultralytics descarte imagens inteiras (A-06). As caixas degeneradas não têm objeto (A-07). | `convert_coco` do Ultralytics; não recortar. |
| D-08 | Avaliar contra os JSONs COCO publicados, sem nenhuma alteração | proposta | Fidelidade ao "COCO evaluator" do artigo. Recortes e descartes só valem para os rótulos de treino. | Avaliar contra os rótulos convertidos. |
| D-17 | Imagem `008431.jpg` (EXIF): manter as caixas originais (O) como publicadas, só recortadas | proposta | Fidelidade ao dataset original; afeta 4 caixas de 51.935 e só o treino (A-05). | Girar as caixas de O para o referencial exibido (seria corrigir o dataset original). |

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
| D-15 | Faixas de tamanho calculadas em 800×600, reescalando as caixas (não as imagens), com área = w·h | proposta | Tabelas 1 e 8 do artigo; critério do `anno_utils/coco/resize.py` dos autores. O IoU não muda com a reescala, então o mAP geral fica igual. | Redimensionar as imagens (gasta disco e tempo, e o resultado é o mesmo). |
| D-20 | UIQM de Panetta et al. (2016) implementado em NumPy; subconjunto = 30% das imagens de teste com menor UIQM (percentil 30) | pendente | O limiar de 0,095 do artigo depende da implementação (A-11); o percentil não depende. | Usar o limiar fixo de 0,095. |

## Ambiente e procedimento

| ID | Decisão | Status | Justificativa |
|---|---|---|---|
| D-04 | Downloads e instalações feitos pelo próprio residente, com comandos fornecidos | adotada | Controle sobre o que entra na máquina (espaço em disco limitado). |
| D-16 | Scripts definem `YOLO_OFFLINE=1` | proposta | Desliga a telemetria do Ultralytics (`sync: true` na configuração) e downloads automáticos, sem alterar a configuração global do usuário. |
| D-24 | Ambiente fixado: Python 3.12 (uv), `ultralytics==8.4.202`, `torch==2.15.0+cu132`; versões em `requirements-lock.txt` | adotada | Reprodutibilidade; a mesma versão do Ultralytics deve ser usada na GPU do treino. |
| D-25 | Código, configurações, documentos e resultados pequenos versionados com git em `replicacao-ruodr/`; dados, ambiente, pesos e saídas grandes fora do git (`.gitignore`) | adotada | O histórico do git complementa este registro. |
