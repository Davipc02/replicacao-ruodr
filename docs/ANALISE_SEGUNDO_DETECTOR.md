# Viabilidade de novos detectores: os outros três do artigo e modelos que o artigo não incluiu

Análise de 15 e 16/11/2026, feita depois da replicação completa do YOLOv11. Decisões em [DECISOES.md](DECISOES.md) (D-30 a D-35); ambiguidades do artigo no A-18 ([ACHADOS.md](ACHADOS.md)).

> **Decisão do residente (16/11/2026):** até o fim da residência, há tempo para no máximo mais um modelo. Entra **só o YOLO26x** (D-32 adotada). O Faster R-CNN (D-30, D-31), o RF-DETR-L e os demais ficam **adiados**; esta análise fica como registro e como ponto de partida para trabalhos futuros. A receita, as adaptações dos scripts e a GPU do YOLO26x estão nas propostas D-33 a D-35.

Nada foi instalado nem baixado. A análise usou:
- o PDF do artigo;
- a API do GitHub, só leitura;
- os cabeçalhos HTTP dos arquivos de pesos, sem baixar os arquivos;
- os arquivos do PyTorch e do Ultralytics já instalados no `.venv`;
- artigos e páginas públicas (seção 9).

O documento tem duas partes:
- **Parte A (replicação):** Faster R-CNN, RetinaNet e DynYOLO, os outros três detectores do artigo. Há valores do artigo para comparar.
- **Parte B (extensão):** modelos mais novos ou feitos para imagens subaquáticas e objetos pequenos, que o artigo não testou. Não há valores do artigo para eles; a comparação é com o YOLO11x replicado, no mesmo protocolo. É a parte que pode trazer algo novo ao TCC.

Termos usados:
- **iteração:** um passo do otimizador com um lote (batch) de imagens;
- **época:** uma passada por todas as 9.800 imagens de treino. Com batch 16, uma época tem 612,5 iterações;
- **cronograma (schedule):** quantas iterações o treino dura e quando a taxa de aprendizado (LR) muda;
- **atribuição de rótulos:** a regra que decide, durante o treino, qual predição do modelo é responsável por qual caixa do gabarito. O artigo usa essa regra para explicar as diferenças entre os detectores (Seção VII).

Os preços são os do Vast.ai usados no YOLO: US$ 0,44 a 0,57/h por RTX 4090. Os tempos não medidos são estimativas e estão marcados assim. Para comparar: os dois YOLO11x custaram US$ 1,81, e o saldo na conta é de US$ 13,17.

## 1. Resumo e recomendação

| Modelo | Parte | Integração com o projeto | GPU para O e N (estimada) | Risco |
|---|---|---|---|---|
| **YOLO26x** | B | nenhuma instalação: o Ultralytics do projeto já treina; mesmos scripts | ~3,5 h; **US$ 2 a 4** | baixo |
| **Faster R-CNN** | A | venv separado com Detectron2 compilado (só C++) | 7 a 11 h, cronograma reduzido: **US$ 4 a 7**; 83 a 126 h, cronograma do artigo: **US$ 37 a 72** | médio |
| **RF-DETR-L** | B | venv separado (`pip install rfdetr`); dados reorganizados com links | 4 a 16 h: **US$ 3 a 10** (sem referência confiável) | médio |
| RetinaNet | A | o mesmo do Faster R-CNN | US$ 4 a 7 (reduzido) ou 40 a 80 (artigo), em 2× 4090 | médio |
| D-FINE / DEIMv2 | B | repositório próprio, PyTorch puro | US$ 4 a 9 (sem referência) | médio |
| RT-DETR (Ultralytics) | B | nenhuma instalação | US$ 3 a 6 | médio: o treino no Ultralytics é menos maduro que o oficial |
| DynYOLO | A | pilha antiga (torch 2.0/2.1, CUDA 11.8) em Docker; DCNv3 não compila no torch 2.15 | 11 a 33 h; US$ 5 a 19 | alto |
| U-DECN, BSR5-DETR, AMSP-UOD | B | pilhas antigas; dois sem licença | não estimado | alto |

**Recomendação, em ordem:**
1. **YOLO26x (extensão).** Custa quase nada a mais e é o modelo mais novo da mesma família. Traz duas mudanças voltadas para objetos pequenos: atribuição de rótulos que não deixa caixas minúsculas sem predição responsável (STAL) e uma perda progressiva (ProgLoss). Com o mesmo protocolo e a mesma receita do YOLO11x, mostra se essas mudanças tiram mais proveito das anotações densas do RUOD-R.
2. **Faster R-CNN com cronograma reduzido (replicação).** Representa o grupo "tradicional" do artigo, que tem o comportamento oposto ao do YOLOv11 nas conclusões 2 e 4 da Discussão. Testa se essas conclusões se reproduzem.
3. **RF-DETR-L (extensão, se houver tempo e verba).** É de outro paradigma: um transformer sem NMS, com backbone pré-treinado sem rótulos (DINOv2). Mostra se esse tipo de modelo, hoje o mais forte na transferência para conjuntos variados, se comporta como o YOLO ou como os "tradicionais".

Custo total dos três: cerca de US$ 9 a 21 de GPU e 4 a 5 dias de trabalho. O DynYOLO e os modelos subaquáticos com código antigo ficam como segunda linha: custam mais trabalho e têm mais risco. Além disso, os resultados publicados no RUOD (seção 7.1) não indicam vantagem deles sobre o YOLO11x replicado.

---

# Parte A: os outros detectores do artigo

## 2. O que o artigo diz (Seções V-A e V-B)

| | Faster R-CNN | RetinaNet | YOLOv11 (replicado) | DynYOLO |
|---|---|---|---|---|
| Framework | Detectron2 | Detectron2 | Ultralytics | MMDetection |
| Modelo | ResNet-50-FPN, configuração 3x | ResNet-50-FPN, configuração 3x | YOLO11x | Dynamic YOLO-S |
| Inicialização | pesos do COCO | pesos do COCO | pesos do COCO | **sem pré-treino** |
| Duração | 270.000 iterações | 270.000 iterações | 50 épocas | 300 épocas |
| Batch | 16 | 16 | 16 | 8 |
| Otimizador | SGD, momentum 0,9, weight decay 10⁻⁴ | igual | SGD, momentum 0,937, weight decay 5×10⁻⁴ | AdamW, weight decay 5×10⁻² |
| LR | warmup de 1.000 iterações, depois "constant base learning rate" de 0,02 | o mesmo, com 0,01 | 10⁻², warmup de 3 épocas, cosseno | 10⁻³, cosseno a partir da época 150 |
| Aumentos | padrão do Detectron2 (inclui espelhamento horizontal com probabilidade 0,5) | igual | padrão do YOLO (Mosaic 1,0, HSV, escala, translação) | CachedMosaic e CachedMixUp nas 285 primeiras épocas; aumentos simples nas 15 últimas |
| Resolução | não informada (padrão do Detectron2: lado menor de 640 a 800 no treino e 800 no teste, lado maior até 1.333) | igual | não informada (usamos 640, D-09) | 640×640 |
| NMS (V-B) | 0,5 | 0,5 | 0,7 | 0,65 |
| Confiança mínima (V-B) | 0,05 | 0,05 | 0,05 | 0,05 |

GPUs: "NVIDIA V100 and A6000", sem dizer qual modelo usou qual.

Pontos que o artigo deixa em aberto (A-18):
1. **270.000 iterações equivalem a 441 épocas no RUOD.** O cronograma 3x do Detectron2 foi calibrado para o COCO (117 mil imagens), onde dá 37 épocas. Ao reaproveitar o número de iterações num conjunto 12 vezes menor, o treino fica 12 vezes mais longo em épocas.
2. **"Constant base learning rate" contradiz o arquivo 3x**, que reduz o LR por 10 nas iterações 210.000 e 250.000. Não dá para saber se os autores tiraram essas reduções ou só descreveram o LR base.
3. **O "COCO pre-trained"** deve ser o modelo treinado no COCO do próprio model zoo do Detectron2: o arquivo 3x, sozinho, parte só do ResNet-50 do ImageNet. As camadas finais, de 80 classes, são descartadas e recriadas para 10.
4. **DynYOLO:** a configuração para o RUOD não foi publicada. O texto (aumentos simples nas 15 últimas épocas) difere do repositório (20 últimas).

## 3. Faster R-CNN (Detectron2)

**Código.** O Detectron2 (`facebookresearch/detectron2`) é o framework citado pelo artigo e continua recebendo commits: o último é de 27/10/2026 (`247691a`). Não tem versão publicada desde a v0.6 (2021) e precisa ser compilado a partir do código-fonte. Os arquivos `faster_rcnn_R_50_FPN_3x.yaml` e `retinanet_R_50_FPN_3x.yaml` estão no repositório. Os pesos do COCO continuam no ar: o servidor respondeu "200" com 167.266.879 bytes (Faster R-CNN, `model_final_280758.pkl`) e 152.130.221 bytes (RetinaNet, `model_final_5bd44e.pkl`).

**Ambiente.**
- O Detectron2 exige PyTorch 1.8 ou mais novo e Python 3.7 ou mais novo. Deve funcionar com o torch 2.15 e o Python 3.12 do projeto, mas ninguém publica esse teste; ele precisa ser feito.
- **Não precisa compilar código CUDA.** No código atual, o ROIAlign e o NMS vêm do `torchvision` (`detectron2/layers/roi_align.py` e `nms.py`). A parte compilada do Detectron2 serve a operações que o Faster R-CNN e o RetinaNet R50-FPN não usam (convolução deformável, caixas giradas) e ao avaliador rápido do COCO. Sem o `nvcc`, o `setup.py` compila só a parte em C++, o que basta.
- Para isso, precisa do `gcc`/`g++`, que **não está instalado** na máquina local (`gcc: comando não encontrado`).
- `detectron2/model_zoo/model_zoo.py` ainda importa o `pkg_resources`, que sai do `setuptools` a partir da versão 81. Basta fixar `setuptools<81` no ambiente.
- Proposta de ambiente: um venv separado (`.venv-d2`), com o mesmo torch 2.15 e o Detectron2 num commit fixo. O ambiente do YOLO (`.venv`) não é tocado. O `uv` reaproveita o torch do cache local, sem baixar de novo.

**Memória.** O model zoo mede 3,0 GB por GPU com 2 imagens por GPU. O batch 16 numa GPU só deve ficar em torno de 20 a 22 GB (estimado): cabe na 4090 de 24 GB, mas no limite (o treino N do YOLO chegou a 23,9 GB). O valor real deve ser medido no começo do aluguel, como foi feito com o YOLO.

Plano B sem perda de fidelidade: 2 GPUs com 8 imagens cada. O ResNet do Detectron2 usa normalização congelada (`FrozenBN`) e o FPN não tem normalização, então dividir o batch entre GPUs não muda o treino.

**Tempo e custo.** O model zoo dá 0,209 s por iteração em 8 V100, ou seja, 9,6 imagens/s por V100. Para a 4090 foi assumido 2 a 3 vezes a V100, sem medição: 19 a 29 imagens/s.

| Cronograma | Imagens vistas | Por treino (4090) | O e N | Custo |
|---|---:|---:|---:|---:|
| Artigo: 270.000 iterações (441 épocas) | 4,32 milhões | 41 a 63 h | 83 a 126 h (3,5 a 5,3 dias) | US$ 37 a 72 |
| Reduzido: ≈ 22.500 iterações (37 épocas, D-30) | 360 mil | 3,5 a 5,3 h | 7 a 11 h | US$ 4 a 7 |

**Fidelidade.**
- Com o cronograma do artigo, o treino é fiel em tudo o que o texto informa. Ficam como escolhas documentadas as reduções do LR (D-31), a seed e o número de GPUs, que não importa por causa do `FrozenBN`.
- Com o cronograma reduzido, muda o número de iterações, que o artigo informa explicitamente. Os valores podem ficar abaixo dos do artigo, e a comparação passa a ser principalmente de tendências.

**Indício de que a redução pesa pouco no Faster R-CNN.** Não é prova, porque o framework e a inicialização são outros:
- Wang et al. (arXiv 2311.18814, Apêndice A) treinaram o Faster R-CNN R50 no RUOD com o cronograma 1x do MMDetection (12 épocas) e obtiveram 52,4 de AP. O artigo dá 0,523 de mAP50-95 no O→O, com 441 épocas.
- No RetinaNet, o mesmo trabalho dá 50,2, contra 0,559 no artigo: uma diferença de 5,7 pontos.
- Um artigo anterior do mesmo grupo do RUOD-R (Awad et al., J. Imaging 2026; arXiv 2411.14626) dá 0,81/0,52 (Faster R-CNN) e 0,82/0,56 (RetinaNet) de mAP50 e mAP50-95 no RUOD original, quase os números da Tabela 4. O texto não descreve o treino desses dois modelos, então não ajuda a fixar o cronograma.

**O que se reaproveita.**
- **Dados:** o Detectron2 lê os JSONs COCO de `data/raw` diretamente. As árvores `data/ruod` e `data/ruodr` (formato YOLO) não servem.
- **Tratamento das caixas:** o Detectron2 já recorta as caixas na borda e descarta as de área zero (`transform_instance_annotations` e `filter_empty_instances`). É a mesma regra da D-07, aplicada nos dois domínios. A imagem com EXIF (A-05) também é girada ao carregar; os dois JSONs informam 1024×683, então a checagem de tamanho do Detectron2 não falha.
- **Avaliação:** o `scripts/evaluate.py` faz todas as Tabelas 4 a 9 a partir das predições no formato COCO. As predições do Detectron2 já saem com os IDs de imagem e de classe do JSON. Faltariam duas peças:
  1. um `predict_detectron2.py` que grave o mesmo formato do `predict.py` (`{"meta": ..., "deteccoes": ...}`), com os padrões do Detectron2: NMS 0,5, confiança 0,05 e até 100 detecções por imagem;
  2. uma opção `--detector` no `evaluate.py` para escolher os valores do artigo, que hoje são os do YOLOv11, fixos no código. Com o padrão `yolov11`, a saída do YOLO não muda. Isso seria conferido rodando de novo a avaliação do YOLO e comparando com a atual.
- **Subconjuntos já calculados:** pareado (`results/secao4/`) e UIQM (`results/uiqm/`), sem mudança.
- **Máquina alugada:** o roteiro, os checksums e a cópia de volta seguem como estão. `preparar_maquina.sh` e `rodar_treinos.sh` ganhariam versões para o Detectron2.

**Riscos.**
1. A compilação com torch 2.15 e Python 3.12 não foi testada publicamente. É o primeiro ponto do teste local.
2. Batch 16 no limite da memória da 4090. Alternativa: 2 GPUs.
3. O cronograma completo exige 4 a 5 dias de máquina ligada. O Detectron2 grava um checkpoint a cada 5.000 iterações e permite retomar.
4. Com o cronograma reduzido, uma diferença em relação ao artigo fica ambígua: pode ser o cronograma ou outra coisa.

## 4. RetinaNet (Detectron2)

Mesmo código, ambiente, pesos e caminho de avaliação do Faster R-CNN. Depois do Faster R-CNN pronto, o RetinaNet sai quase só pelo custo de GPU. As diferenças:
- **Memória:** o model zoo mede 4,1 GB por GPU com 2 imagens. O batch 16 deve passar de 24 GB (cerca de 30 GB, estimado). Precisa de 2× 4090, de uma GPU de 48 GB (A6000, L40S) ou de precisão mista (AMP). A AMP muda a numérica, e o artigo não a menciona.
- **Tempo:** semelhante ao do Faster R-CNN (0,205 s por iteração no model zoo). Em 2× 4090 (cerca de US$ 0,9 a 1,1/h), dá 23 a 35 h por treino com o cronograma do artigo e US$ 40 a 80 para O e N. Com o cronograma reduzido, US$ 4 a 7.
- **Valor:** testa as mesmas afirmações do Faster R-CNN, porque o artigo o põe no mesmo grupo (atribuição estática por IoU). Tem a menor taxa de virada da Tabela 7 (7,5%) e a menor precisão da Tabela 4 (0,087).

## 5. DynYOLO (MMDetection + DCNv3)

**Código.** O repositório é `chenjie04/Dynamic-YOLO`:
- 22 estrelas e **sem licença declarada**, o que legalmente significa "todos os direitos reservados". Pode ser usado para estudo, mas não deve ser copiado para o repositório do TCC.
- Último commit em 01/06/2025 (`f5aabad`). Uma issue de maio de 2026 continua sem resposta.
- Há configurações para DUO, VOC e COCO, mas não para o RUOD.

A configuração do DUO confere com o artigo em quase tudo: 640×640, batch 8, AdamW com LR 10⁻³ e weight decay 0,05, cosseno a partir da época 150, NMS 0,65, sem pré-treino. Ela também usa duas coisas que o artigo não menciona: média móvel dos pesos (EMA) e precisão mista (AMP). Diferença em relação ao texto do artigo: no repositório, a troca para os aumentos simples acontece nas 20 últimas épocas; segundo o artigo, nas 15 últimas (A-18).

**Ambiente (verificado).**
- O DCNv3 é uma operação CUDA própria, que precisa ser compilada com o `nvcc`. O código dele usa `AT_DISPATCH_FLOATING_TYPES_AND_HALF(input.type(), ...)`. Nos cabeçalhos do torch 2.15 instalado no projeto, essa macro só aceita o tipo escalar (`ScalarType`), e o que `.type()` devolve (`DeprecatedTypeProperties`) não se converte nele. **O DCNv3 não compila no ambiente do projeto sem modificar o código.**
- O MMDetection está parado: última versão 3.3.0 (01/2024), último commit em 08/2024. Ele exige `mmcv<2.2.0`, e o `mmcv` só tem pacotes prontos para versões antigas do torch (até a 2.1). No torch 2.15, o `mmcv` teria que ser compilado inteiro.
- Caminho realista: a pilha do README do autor (Python 3.8 a 3.10, torch 2.0 ou 2.1 com CUDA 11.8, `gcc` ≤ 11) **dentro de um contêiner Docker**. No Vast.ai, basta escolher a imagem do contêiner ao alugar; o driver novo roda o CUDA 11.8.
- Na máquina local, o Docker existe, mas **sem o runtime da NVIDIA** (`docker info`: só `runc`). Seria preciso instalar o `nvidia-container-toolkit`, que mexe no sistema, e baixar uma imagem de cerca de 10 GB, num disco com 62 GB livres.
- O registro no Weights & Biases (`WandbVisBackend`) da configuração precisa sair, pela mesma razão da D-16.

**Tempo e custo.** Não há medição publicada. São 300 épocas × 9.800 = 2,94 milhões de imagens a 640×640. O modelo é pequeno, mas as operações deformáveis e os aumentos feitos na CPU (mosaico, mixup, redimensionamento até 1.280) limitam a velocidade. Supondo 50 a 150 imagens/s numa 4090: 5 a 16 h por treino, 11 a 33 h para O e N, **US$ 5 a 19**. A montagem do ambiente deve levar de 1 a 2 dias de trabalho, parte dela com a máquina alugada.

**Fidelidade.** A arquitetura e o otimizador são os do artigo. Ficam incertos:
- a configuração exata dos autores no RUOD (épocas finais, EMA);
- qual checkpoint foi avaliado (o repositório avalia no teste a cada 10 épocas);
- a variância de um treino sem pré-treino, com uma execução só por domínio.

**O que se reaproveita.** O mesmo do Faster R-CNN: JSONs COCO, `evaluate.py` com a opção `--detector`, subconjuntos. O MMDetection grava as predições no formato COCO (`format_only`); faltaria um conversor para o formato do `predict.py`, com confiança mínima de 0,05 (a configuração usa 0,001). O ambiente, os scripts de preparação e o roteiro teriam que ser refeitos para o Docker.

**Riscos.** O maior dos três detectores do artigo: pilha antiga, compilação do DCNv3, MMDetection sem manutenção, configuração dos autores desconhecida e código sem licença.

---

# Parte B: modelos que o artigo não incluiu

## 6. Por que estender, e com qual critério

O RUOD-R foi publicado em abril de 2026, com só quatro detectores. Treinar modelos mais novos nos rótulos O e N, com o mesmo protocolo, produz **linhas de base novas no RUOD-R**. Também testa se as conclusões do artigo valem para arquiteturas que ele não viu. Essa seria a contribuição própria do TCC, separada da replicação.

Critérios usados para escolher os candidatos:
1. **Chance de ir bem em imagens subaquáticas e objetos pequenos:** mecanismo voltado para objetos pequenos, resultado publicado em dados subaquáticos ou boa transferência para conjuntos variados.
2. **Pergunta científica:** o modelo deve testar alguma das conclusões do artigo, e não só somar mais uma linha à tabela.
3. **Código:** licença aberta, manutenção ativa e compatibilidade com o ambiente do projeto (Python 3.12, torch 2.15).
4. **Custo e reaproveitamento do pipeline:** dados, avaliação, roteiro da GPU alugada.

**Protocolo (proposta D-33):** o mesmo da Seção V-B usado no YOLOv11:
- filtro de mais de 100 caixas;
- confiança mínima de 0,05;
- NMS e limite de detecções padrão de cada modelo;
- `last.pt` (ou equivalente);
- as mesmas Tabelas 4 a 9.

**Receita de treino:** nos modelos do Ultralytics, a mesma do YOLO11x (50 épocas, batch 16, SGD, LR 0,01, cosseno, 640), para que a única diferença seja a arquitetura. Nos de outros frameworks, a receita de ajuste fino recomendada pelos autores do modelo, documentada.

## 7. O que se sabe sobre o RUOD

### 7.1 Resultados publicados no RUOD original

Os protocolos variam (resolução, cronograma, avaliação), então os números servem só como ordem de grandeza:

| Modelo | Tipo | AP (mAP50-95) no RUOD | Fonte |
|---|---|---:|---|
| **YOLO11x (esta replicação, O→O)** | geral, 2024 | **64,8** | `results/avaliacao/yolo11x/` |
| YOLOv11x (artigo, O→O) | geral | 63,0 | Tabela 4 |
| DynYOLO (artigo, O→O) | subaquático | 62,0 | Tabela 4 |
| U-DECN, ResNet-50 (TGRS 2025) | subaquático, DETR convolucional | 58,1 | arXiv 2408.05780 v2 |
| RetinaNet (artigo, O→O) | geral, 2017 | 55,9 | Tabela 4 |
| GridRCNN, ATSS, DetectoRS, RepPoints (ResNet-101) | gerais, 2019–2020 | 53,2 a 54,2 | UODReview |
| Faster R-CNN (artigo, O→O) | geral, 2015 | 52,3 | Tabela 4 |

Leitura: os detectores subaquáticos com resultado publicado no RUOD não superam o YOLO11x atual. O ganho mais provável vem de modelos gerais recentes, que têm melhor atribuição de rótulos, melhor pré-treino e mais resolução útil para objetos pequenos.

### 7.2 Uma limitação do pipeline atual que afeta objetos pequenos

O YOLO11x foi treinado em 640 (D-09). As imagens do RUOD-R chegam a 1920×1080 e são reduzidas cerca de 3 vezes. Um objeto de 30 pixels na imagem original fica com uns 10 pixels na entrada do modelo, e o RUOD-R tem cerca de 141 vezes mais objetos pequenos que o RUOD (Tabela 1).

Isso sugere duas alavancas baratas, que não exigem um modelo novo: uma camada de detecção de alta resolução (variante P2, seção 8.1) ou uma resolução de entrada maior. Ficam registradas como variações possíveis; não fazem parte da recomendação principal.

## 8. Candidatos

### 8.1 YOLO26x (Ultralytics, janeiro de 2026)

**Por que é promissor:**
- É o sucessor direto do YOLO11, no mesmo framework. No COCO, dá 57,5 de mAP50-95, contra 54,7 do YOLO11x.
- Duas mudanças voltadas para objetos pequenos:
  - **STAL:** atribuição de rótulos que amplia as caixas minúsculas do gabarito até o tamanho mínimo da grade antes de escolher as predições responsáveis, para que elas não fiquem sem nenhuma. Confirmado no código instalado: `utils/tal.py`, parâmetro `stride_val`.
  - **ProgLoss:** uma perda que muda de peso ao longo do treino.
- Tem também um modo sem NMS ("ponta a ponta"). No Ultralytics 8.4.202, o padrão continua sendo o NMS externo (`nms: None` em `cfg/default.yaml`), então o YOLO26x pode ser avaliado exatamente como o YOLO11x, com NMS 0,7.

**Pergunta que responde:** a conclusão 2 do artigo diz que a atribuição de rótulos do YOLOv11 (TAL) explica sua precisão alta. A 4ª diz que modelos modernos aproveitam os rótulos densos do RUOD-R em objetos pequenos. O YOLO26x muda exatamente a atribuição para objetos pequenos. Se a hipótese do artigo estiver certa, ele deve ganhar mais do que o YOLO11x de O para N em objetos pequenos (Tabelas 8 e 9).

**Integração:**
- Nenhuma instalação. O `ultralytics==8.4.202` do projeto já tem `yolo26.yaml` e `yolo26-p2.yaml`, e os scripts `train.py`, `predict.py` e `evaluate.py` servem como estão.
- Download: só o `yolo26x.pt` (118.667.365 bytes, da mesma release do `yolo11x.pt`).
- A licença é a mesma do YOLO11 (AGPL-3.0).

**Custo:** 209,5 GFLOPs, contra 194,9 do YOLO11x. Deve levar cerca de 1,7 h por treino na 4090 e 3,5 h para O e N: **US$ 2 a 4**.

**Risco de memória:** o treino N do YOLO11x já chegou a 23,9 GB. Se o YOLO26x passar de 24 GB com o batch 16, o Ultralytics reduz o batch sozinho (A-16), e o `manifesto.json` mostra. Para manter o batch 16, seria preciso uma RTX 5090 de 32 GB (US$ 0,62 a 0,82/h no estudo de 10/11).

**Variante P2** (`yolo26x-p2`, uma camada de detecção a mais, em 1/4 da resolução, específica para objetos pequenos): 256,9 GFLOPs e mais memória (precisa de 32 GB ou mais). Não há pesos do COCO para a camada nova, só para o resto da rede. Fica como experimento opcional, depois do YOLO26x padrão.

**Ressalvas:**
- Usar a mesma receita do YOLO11x (SGD) isola o efeito da arquitetura, mas não é a receita padrão do YOLO26. O padrão `optimizer=auto` escolheria o MuSGD, um otimizador novo, neste tamanho de treino. Proposta: a mesma receita do YOLO11x como principal (D-33).
- Um treino por domínio; a diferença entre modelos precisa ser maior que a variação de um treino para outro para ser interpretada com segurança.

### 8.2 RF-DETR-L (Roboflow, 2025–2026)

**Por que é promissor:**
- É um transformer de detecção (família DETR) com backbone DINOv2, pré-treinado sem rótulos em um grande volume de imagens.
- No benchmark RF100-VL (100 conjuntos de domínios variados, usado para medir a transferência para dados novos), é o mais forte entre os modelos de tempo real: 62,2 de mAP50-95 no tamanho L. No COCO, dá 56,5.
- Trabalha em 704×704, mais que os 640 do YOLO.
- Sendo um DETR, não usa NMS: cada objeto é atribuído a uma única predição durante o treino (pareamento um-para-um).

**Pergunta que responde:** é um terceiro tipo de atribuição de rótulos, além da estática por IoU (Faster R-CNN, RetinaNet) e da dinâmica do YOLO (TAL). Permite ver se a precisão alta com confiança 0,05 é coisa do TAL, como diz o artigo, ou se aparece também num modelo sem NMS. O pré-treino forte também pode lidar melhor com rótulos incompletos (cenário O→N).

**Integração:**
- Licença Apache-2.0 nos tamanhos N, S, M e L. Os tamanhos XL e 2XL têm outra licença e ficam de fora.
- Mantido: versão 1.12.1 em 12/11/2026, commits diários.
- Exige Python ≥ 3.10 e torch ≥ 2.2, sem compilação. Num venv separado, porque traz `transformers`, `peft`, `pytorch_lightning` e `torchmetrics`.
- Lê COCO numa estrutura de pastas própria (`train/_annotations.coco.json` e as imagens na mesma pasta), que se monta com links simbólicos e cópias dos JSONs, como na D-03.
- Faltaria converter as predições para o formato do `predict.py`.

**Custo:** sem medição confiável. Supondo 40 a 80 imagens/s numa 4090 e 50 a 100 épocas, dá 2 a 7 h por treino, 4 a 14 h para O e N: **US$ 3 a 10**. Precisa de um teste curto antes.

**Ressalvas:**
- A receita de ajuste fino é a da Roboflow, diferente da do YOLO. A comparação mede "modelo + receita recomendada", não só a arquitetura.
- Num conjunto de domínio próximo (SeaDronesSee, imagens aéreas de alto-mar), um ajuste publicado por terceiros deu ao RF-DETR-M mais mAP50 que ao YOLO26m, mas menos mAP50-95. Não há resultado publicado em dados subaquáticos com métricas de objetos pequenos.

### 8.3 D-FINE e DEIMv2

São DETRs de tempo real, de 2025, fortes no COCO e em objetos pequenos.
- **D-FINE:** ICLR 2025, Apache-2.0, PyTorch puro, último commit em 10/2026. Lê COCO direto.
- **DEIMv2:** usa o backbone DINOv3; último commit em 10/2026. A licença não está declarada de forma padrão no GitHub ("NOASSERTION"), e isso precisa ser lido antes de usar.

Respondem à mesma pergunta do RF-DETR, com menos maturidade de empacotamento. Fazem sentido como alternativa ao RF-DETR, não junto com ele.

Num trabalho recente com dados subaquáticos (FSD-Net, no UTDAC2020), o DEIM-s ficou à frente do YOLOv12s (45,9 contra 44,3 de mAP50-95).

Custo estimado: US$ 4 a 9 para O e N, sem medição.

### 8.4 RT-DETR (Ultralytics)

É a forma mais barata de testar um DETR: já está no Ultralytics do projeto (`rtdetr-l`, `rtdetr-x`). Mas o treino de RT-DETR no Ultralytics é menos maduro que o do repositório oficial. Os próprios autores do BSR5-DETR (abaixo) avisam que treinar pela versão do Ultralytics "é instável". Por isso, o RF-DETR é preferível como representante dos DETRs.

### 8.5 Modelos feitos para imagens subaquáticas

| Modelo | Publicação | Código | Ambiente | No RUOD |
|---|---|---|---|---|
| U-DECN | IEEE TGRS 2025 | `LEFTeyex/U-DECN`, MIT, último commit em 10/2025 | MMDetection 3.2, torch 1.13 + CUDA 11.6, compila DCN | 58,1 AP |
| BSR5-DETR ("Spatial Residual") | IEEE TPAMI 2025 | `H1kari06/Underwater-object-detection`, **sem licença** | torch 2.0.1, base RT-DETR, configuração para o RUOD em 1024 | número não encontrado |
| AMSP-UOD | AAAI 2024 | mesmo repositório (e `zhoujingchun03/AMSP-UOD`), **sem licença** | base YOLOv5, com um NMS próprio | sem número confiável |
| DynYOLO | AI Review 2024 | ver seção 5 | MMDetection 3.0, DCNv3 | 62,0 (artigo) |

Todos exigem pilhas antigas, e dois não têm licença. O único com número publicado no RUOD fora do artigo (U-DECN, 58,1) fica abaixo do YOLO11x replicado. Se o residente quiser um modelo especializado na extensão, o DynYOLO é o mais útil: ele já tem valores no artigo (Tabelas 4 a 9) e vale ao mesmo tempo como replicação e como "modelo subaquático".

### 8.6 Alternativas que não são modelos novos

- **Inferência em blocos (SAHI):** divide a imagem grande em pedaços e detecta em cada um. Pode ser aplicada aos YOLO11x já treinados, sem treinar de novo. É barata, mas muda o protocolo de avaliação do artigo, então serviria só como análise à parte.
- **Resolução de entrada maior** (1024 ou 1280) no YOLO11x ou no YOLO26x. Aumenta o custo de 2,5 a 4 vezes e a memória na mesma proporção.

## 9. O que cada opção acrescenta às conclusões do TCC

A Discussão do artigo (Seção VII) tira cinco conclusões. A replicação atual testa a 1ª (queda de O→O para N→N e subconjunto pareado) só para o YOLOv11. As que dependem de comparar arquiteturas ficam sem teste:
- **2ª: precisão.** Faster R-CNN, RetinaNet e DynYOLO têm precisão muito menor que a do YOLOv11 com confiança 0,05, e o artigo atribui isso à atribuição de rótulos. É especialmente relevante aqui, porque a precisão replicada do YOLOv11 já ficou acima da do artigo (A-17): só outros modelos avaliados com o mesmo protocolo mostram se a diferença entre arquiteturas se mantém.
- **3ª: DynYOLO**, feito para o fundo do mar: maior recall e único cujo mAP de pequenos não cai com o RUOD-R (Tabela 8).
- **4ª: imagens de pior qualidade (Tabela 9).** YOLOv11 e DynYOLO melhoram com o RUOD-R; Faster R-CNN e RetinaNet pioram. O subconjunto replicado difere do do artigo (A-14), mas a comparação entre modelos no mesmo subconjunto continua válida.

| Opção | O que o TCC passa a poder afirmar |
|---|---|
| Nenhum modelo novo | Os resultados do YOLOv11 se reproduzem; as conclusões comparativas (2ª a 4ª) ficam fora do escopo. |
| + Faster R-CNN | Testa a 2ª e a 4ª pelo lado "tradicional", e também as Tabelas 5 (0,556 → 0,544), 7 (virada de 20,1%) e 8 (pequenos caem). |
| + YOLO26x | Testa se uma atribuição de rótulos feita para objetos pequenos aumenta o ganho com o RUOD-R; dá a primeira linha de base de um YOLO de 2026 no RUOD-R. |
| + RF-DETR-L | Testa a 2ª com um terceiro tipo de atribuição (um-para-um, sem NMS) e o efeito de um pré-treino forte com rótulos incompletos (O→N). |
| + DynYOLO | Testa a 3ª e a 4ª pelo lado do modelo especializado. Como o DynYOLO e o YOLOv11 ficam do mesmo lado na 4ª, o contraste com o YOLOv11 é menor. |

Com YOLO26x, Faster R-CNN e RF-DETR, o TCC compara três tipos de atribuição de rótulos (estática por IoU, dinâmica do YOLO e um-para-um dos DETRs) nos mesmos dados, com o mesmo protocolo. É o fator que o próprio artigo usa para explicar as diferenças entre os detectores.

## 10. Opções e custos

| Opção | O quê | GPU (O e N) | Trabalho | Fidelidade ao artigo | Riscos principais |
|---|---|---|---|---|---|
| **1** | YOLO26x, mesma receita do YOLO11x | ~3,5 h; US$ 2 a 4 | ~0,5 dia | não se aplica (extensão) | memória no limite dos 24 GB |
| **2a** | Faster R-CNN, cronograma reduzido (≈ 22.500 iterações) | 7 a 11 h; US$ 4 a 7 | ~1,5 dia | desvio declarado no número de iterações; comparação por tendências | diferença ambígua, se aparecer |
| **2b** | Faster R-CNN, cronograma do artigo (270.000 iterações) | 83 a 126 h; US$ 37 a 72 | ~1,5 dia + 4 a 5 dias de espera | máxima | crédito a repor; máquina ligada por dias |
| **3** | RF-DETR-L, receita de ajuste fino recomendada | 4 a 14 h; US$ 3 a 10 | ~1,5 dia | não se aplica (extensão) | velocidade desconhecida; receita diferente da do YOLO |
| **4** | + RetinaNet (depois do 2a ou 2b) | + US$ 4 a 7 ou + US$ 40 a 80, em 2× 4090 | + 0,5 dia | igual à do Faster R-CNN | memória: 2 GPUs ou 48 GB |
| **5** | DynYOLO, configuração do artigo | 11 a 33 h; US$ 5 a 19 | 2 a 3 dias | boa na arquitetura e no otimizador; configuração dos autores incerta | ambiente antigo; DCNv3; sem licença |
| **6** | Nenhum modelo novo | 0 | 0 | — | conclusões comparativas sem teste |

**Recomendação: 1 → 2a → 3**, nessa ordem, com uma decisão do residente entre cada etapa. Total de US$ 9 a 21 de GPU, o que exige repor uns US$ 10 de crédito, e 4 a 5 dias de trabalho.
- **1 primeiro:** é quase de graça, usa o pipeline pronto e já traz um resultado novo.
- **2a antes de 2b:** é 12 vezes mais barato. Se reproduzir as tendências do artigo, o 2b acrescenta pouco. Se não reproduzir, o 2a já mostrou onde está a diferença, e o 2b passa a ter uma justificativa concreta.
- **3 por último:** é o de maior incerteza de custo e o único que exige reorganizar os dados.

Por que não o DynYOLO como prioridade, apesar de estar no plano original (`PLANO.md`): tem o maior risco de ambiente e de licença. Também contrasta menos com o YOLOv11 nas conclusões do artigo. Continua sendo a melhor escolha se o residente quiser priorizar a conclusão 3 (modelo especializado).

## 11. Próximos passos, se a recomendação for aprovada

1. **YOLO26x:**
   - o residente baixa o `yolo26x.pt` (comando exato a fornecer);
   - teste curto na GPU local com o `train.py` atual (1 época numa fração dos dados);
   - medição de memória com o batch 16 no começo do aluguel;
   - os dois treinos, `predict.py` e `evaluate.py`.

   O `evaluate.py` precisa da opção `--detector` (ou de um rótulo "sem valores do artigo") para não comparar o YOLO26x com os números do YOLOv11. Antes do commit, conferir que a avaliação do YOLO11x sai idêntica.
2. **Faster R-CNN:**
   - instalar o `gcc`, criar o `.venv-d2` e compilar o Detectron2 num commit fixo;
   - rodar umas 200 iterações na 4060 Ti, com batch 2 a 4, para medir a velocidade e conferir a leitura dos JSONs;
   - scripts `train_detectron2.py` e `predict_detectron2.py`;
   - aluguel.

   Downloads: pesos do COCO (167 MB) e pacotes do Detectron2 (algumas dezenas de MB).
3. **RF-DETR-L:**
   - venv separado e estrutura de pastas com links;
   - teste curto para medir a velocidade;
   - conversor das predições;
   - aluguel.

Os comandos exatos de instalação e download serão passados ao residente em cada etapa.

## 12. Fontes e verificações

- **Artigo:** Seções V-A, V-B e VII (`pdftotext`).
- **Detectron2:** `gh api repos/facebookresearch/detectron2`:
  - commits, `setup.py`, `INSTALL.md` e `MODEL_ZOO.md`;
  - configurações 3x;
  - `layers/roi_align.py`, `layers/nms.py`, `layers/deform_conv.py` e `model_zoo/model_zoo.py`;
  - `curl -sI` nos dois arquivos de pesos.
- **Dynamic-YOLO:** `gh api repos/chenjie04/Dynamic-YOLO`:
  - README e `configs/dynamic_yolo/*.py`;
  - `ops_dcnv3/setup.py` e `ops_dcnv3/src/cuda/*`;
  - issues 1, 4, 6 e 7.
- **OpenMMLab:** datas da última versão e do último commit de `mmcv`, `mmdetection` e `mmengine`.
- **Torch 2.15 local:** `torch/include/ATen/Dispatch.h`, `torch/headeronly/core/Dispatch.h` e `ATen/core/DeprecatedTypeProperties.h`.
- **Ultralytics 8.4.202 local:**
  - `cfg/models/26/yolo26.yaml` e `yolo26-p2.yaml` (parâmetros e GFLOPs);
  - `utils/tal.py` (`stride_val`, STAL);
  - `engine/validator.py` e `cfg/default.yaml` (NMS padrão);
  - `utils/downloads.py` (release `v8.4.0`);
  - `curl -sIL` no `yolo26x.pt` (118.667.365 bytes) e no `yolo11x.pt` (114.636.239 bytes, igual ao registrado em 14/11).
- **Máquina local:** `gcc` e `nvcc` ausentes; Docker 29.7 sem runtime da NVIDIA; 62 GB livres em `/home`.
- **YOLO26:** [documentação do Ultralytics](https://docs.ultralytics.com/models/yolo26/) (lançamento em janeiro de 2026; mAP no COCO; STAL e ProgLoss).
- **RF-DETR:** README de `roboflow/rf-detr` (tabela de tamanhos, licenças, RF100-VL) e [arXiv 2511.09554](https://arxiv.org/abs/2511.09554).
- **D-FINE, DEIM, DEIMv2, RT-DETR:** `gh api` (licença, data do último commit, `requirements.txt`).
- **Resultados no RUOD de outros trabalhos:**
  - Wang et al., [arXiv 2311.18814](https://arxiv.org/abs/2311.18814), Apêndice A;
  - Awad et al., [arXiv 2411.14626](https://arxiv.org/abs/2411.14626), publicado como J. Imaging 12(1):18, 2026, do mesmo grupo do RUOD-R; o repositório `RSSL-MTU/Enhancement-Detection-Analysis` não tem as configurações do Detectron2;
  - UODReview, `LongChenCV/UODReview` (tabela do README);
  - U-DECN, [arXiv 2408.05780](https://arxiv.org/abs/2408.05780) v2.
- **Dados subaquáticos com DEIM e YOLOv12:** FSD-Net ([PMC13133022](https://pmc.ncbi.nlm.nih.gov/articles/PMC13133022/)).
- **RF-DETR no SeaDronesSee:** ajuste publicado por terceiros no Hugging Face (`dronefreak/seadronessee-rfdetr-medium`); não revisado por pares.
