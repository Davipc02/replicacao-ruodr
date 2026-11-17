# Replicação do RUOD-R: parte do YOLOv11

Replicação de Awad et al., "RUOD-R: A High-Fidelity Re-Annotated Benchmark for Underwater Object Detection",
*IEEE Access*, v. 14, 2026 (DOI 10.1109/ACCESS.2026.3685121), na parte do YOLOv11 (Tabelas 1 a 9).
Trabalho da Residência em IA (UFG), parte do TCC.

- **Registro do trabalho:** [docs/DIARIO.md](docs/DIARIO.md) (cronológico, com comandos), [docs/DECISOES.md](docs/DECISOES.md)
  (D-xx), [docs/ACHADOS.md](docs/ACHADOS.md) (A-xx) e [docs/VALORES_DO_ARTIGO.md](docs/VALORES_DO_ARTIGO.md).
- **Extensão:** o YOLO26x (2026), que o artigo não testou, treinado e avaliado com o mesmo protocolo do YOLO11x
  (D-32, D-33). A escolha está em [docs/ANALISE_SEGUNDO_DETECTOR.md](docs/ANALISE_SEGUNDO_DETECTOR.md).
- **Notação:** O = anotações originais do RUOD; N = anotações do RUOD-R; X→Y = treinado em X, testado em Y.

## Estado

| Etapa | Situação | Resultado |
|---|---|---|
| Dados verificados e convertidos para o Ultralytics | feito | [results/verificacao/](results/verificacao/), [results/preparacao/](results/preparacao/) |
| Seção IV (análise das anotações, sem modelo) | feito | [results/secao4/secao4.md](results/secao4/secao4.md) |
| UIQM das imagens de teste (Tabela 9) | feito | [results/uiqm/uiqm.md](results/uiqm/uiqm.md) |
| Avaliador testado com predições sintéticas | feito | [results/avaliacao/teste_avaliador.md](results/avaliacao/teste_avaliador.md) |
| Pipeline completo validado (testes rápido e curto) | feito | [results/avaliacao/teste_rapido/](results/avaliacao/teste_rapido/), [results/avaliacao/teste_curto/](results/avaliacao/teste_curto/) |
| 2 treinos do YOLO11x (O e N) | feito (14/11/2026, RTX 4090 alugada, batch 16) | `runs/yolo11x_O/`, `runs/yolo11x_N/` (fora do git); diário, 14/11 |
| Tabelas 4 a 9 (avaliação dos modelos) | feito (15/11/2026) | [results/avaliacao/yolo11x/avaliacao.md](results/avaliacao/yolo11x/avaliacao.md) |
| Curva de aprendizado (D-29) | opcional, não feito | seção 5 |
| Análise de novos detectores (do artigo e de fora dele) | feito (16/11/2026); escolhido só o YOLO26x (D-32) | [docs/ANALISE_SEGUNDO_DETECTOR.md](docs/ANALISE_SEGUNDO_DETECTOR.md) |
| 2 treinos do YOLO26x (O e N), extensão | feito (17/11/2026, RTX 5090 alugada, batch 16) | `runs/yolo26x_O/`, `runs/yolo26x_N/` (fora do git); diário, 17/11 |
| Avaliação do YOLO26x e comparação com o YOLO11x | feito (17/11/2026) | [results/avaliacao/yolo26x/avaliacao.md](results/avaliacao/yolo26x/avaliacao.md), [results/avaliacao/comparacao_yolo11x_yolo26x.md](results/avaliacao/comparacao_yolo11x_yolo26x.md) |
| Figuras: artigo × YOLO11x × YOLO26x | feito (17/11/2026) | [results/figuras/figuras.md](results/figuras/figuras.md) |

## Resultado principal

Com o protocolo documentado, a replicação reproduz o mAP e todas as conclusões qualitativas do artigo para o YOLOv11
([avaliacao.md](results/avaliacao/yolo11x/avaliacao.md)):

| Cenário | mAP50 artigo | mAP50 replicado | mAP50-95 artigo | mAP50-95 replicado |
|---|---:|---:|---:|---:|
| O→O | 0,861 | 0,859 | 0,630 | 0,648 |
| N→N | 0,786 | 0,790 | 0,584 | 0,593 |
| N→O | 0,759 | 0,756 | 0,530 | 0,535 |
| O→N | 0,632 | 0,595 | 0,442 | 0,431 |

- **Seção IV (análise das anotações, sem modelo):** a Tabela 1 do RUOD é reproduzida exatamente; o resto, com
  diferenças de até ~1%, atribuídas à versão das anotações publicadas (A-02).
- **Tabelas 5, 7 e 8:** reproduzem as conclusões do artigo: o subconjunto pareado, o efeito do O\* e as tendências
  por tamanho, que só se reproduzem em 800×600 (A-13).
- **Diferenças de valor:** concentram-se na precisão, mais alta na replicação (A-17), e na Tabela 9, cujo subconjunto
  pelo UIQM não se reproduz (A-14).

## Extensão: YOLO26x

O YOLO26x foi treinado com a mesma receita do YOLO11x e avaliado com o mesmo protocolo (D-33), para que a única
diferença fosse o modelo ([comparação](results/avaliacao/comparacao_yolo11x_yolo26x.md); [figuras](results/figuras/figuras.md)).
Não há valores do artigo para ele; a comparação é com o YOLO11x replicado.

| Cenário | mAP50-95 artigo (YOLOv11) | YOLO11x replicado | YOLO26x |
|---|---:|---:|---:|
| O→O | 0,630 | 0,648 | 0,655 |
| N→N | 0,584 | 0,593 | 0,605 |
| N→O | 0,530 | 0,535 | 0,541 |
| O→N | 0,442 | 0,431 | 0,435 |

- **mAP:** um pouco acima do YOLO11x nos 4 cenários (de 0,003 a 0,013), bem menos que a vantagem que o YOLO26x tem no
  COCO.
- **Precisão:** mais alta (O→O de 0,685 para 0,731, média por classe), com o recall praticamente igual.
- **Conclusões do artigo:** valem também para o YOLO26x: a queda de O→O para N→N (0,049), o subconjunto pareado
  praticamente sem mudança e o efeito do O\*.
- **Objetos pequenos:** o ganho do YOLO26x com os rótulos N aparece em 800×600, mas não nas outras escalas. O mesmo vale
  para a queda do YOLO11x que o artigo relata. As conclusões sobre objetos pequenos dependem da escala (A-19).
- **Limitação:** um treino por modelo e por domínio; diferenças da ordem de 0,01 podem vir da variação entre treinos.

## Estrutura

```
configs/treino_yolo11x.yaml   hiperparâmetros do treino (artigo + decisões)
scripts/common.py             funções compartilhadas (IoU, pareamento, filtro >100, reescalas)
scripts/verificar_dados.py    verificações dos dados baixados (A-02 a A-08)
scripts/prepare_data.py       árvores data/ruod e data/ruodr para o Ultralytics (rótulos YOLO, listas de teste)
scripts/secao4.py             Seção IV replicada (Tabelas 1-3, Figuras 3-9)
scripts/verificar_a13.py      evidências da escala dos tamanhos no artigo (A-13)
scripts/uiqm.py               UIQM das imagens de teste e subconjunto das 30% piores (Tabela 9)
scripts/train.py              treino de um domínio (O ou N)
scripts/predict.py            predições de um modelo no teste (JSON no formato do COCO)
scripts/evaluate.py           Tabelas 4 a 9 a partir das predições dos dois modelos
scripts/comparar_modelos.py   compara dois modelos avaliados no mesmo protocolo (YOLO26x × YOLO11x, D-34)
scripts/figuras_comparacao.py figuras artigo × YOLO11x × YOLO26x (results/figuras/)
scripts/testar_avaliador.py   testes do avaliador com predições sintéticas
scripts/benchmark_gpu.py      velocidade e memória do treino numa GPU
scripts/preparar_maquina.sh   prepara uma máquina nova (GPU alugada): ambiente, dados conferidos, pesos e benchmark
scripts/rodar_treinos.sh      roda os treinos O e N em sequência, em segundo plano
requirements-completo.txt     ambiente exato (61 pacotes); requirements-lock.txt lista só os principais
docs/ROTEIRO_GPU_ALUGADA.md   passo a passo dos treinos numa GPU alugada (Vast.ai), com uma seção para o YOLO26x
docs/ANALISE_SEGUNDO_DETECTOR.md  viabilidade dos outros detectores do artigo e de modelos fora dele
data/ weights/ runs/ .venv/   fora do git (dados, pesos, treinos, ambiente)
```

## 1. Ambiente (qualquer máquina)

Python 3.12 com [uv](https://docs.astral.sh/uv/). Versões usadas: `requirements-lock.txt`. O Ultralytics deve ser
**exatamente 8.4.202** em todas as máquinas (D-24).

```bash
uv venv --python 3.12 .venv
```
Instale o PyTorch com CUDA adequado ao driver da máquina (veja a versão de CUDA em `nvidia-smi`). Aqui foi usado o
`cu132`; numa máquina com driver mais antigo, troque pelo índice correspondente (por exemplo, `cu128` ou `cu126`)
e pela versão do torch que existir nele:
```bash
uv pip install --python .venv torch torchvision --index-url https://download.pytorch.org/whl/cu132
```
```bash
uv pip install --python .venv ultralytics==8.4.202 pycocotools==2.0.11 pandas matplotlib scipy
```
Se o `uv` falhar com "tls handshake eof" ao baixar de `files.pythonhosted.org`, o problema é o DNS da rede
(ver o diário, 04/11/2026, entrada 4).

Para reproduzir o ambiente **exato**, com todas as dependências fixadas (foi o usado na GPU alugada), no lugar dos dois
comandos acima:
```bash
uv pip install --python .venv -r requirements-completo.txt --index-url https://download.pytorch.org/whl/cu132 --extra-index-url https://pypi.org/simple --index-strategy unsafe-best-match
```

## 2. Dados

Anotações (commit `988939f` do repositório dos autores) e imagens do RUOD (3,71 GB):
```bash
git clone https://github.com/RSSL-MTU/RUOD-R.git data/raw/RUOD-R
```
```bash
git -C data/raw/RUOD-R checkout 988939f93734b378f82d15a9a2f7371dae475363
```
```bash
mkdir -p data/raw/RUOD_tar && curl -L -C - -o data/raw/RUOD_tar/RUOD.tar.partaa https://github.com/xiaoDetection/RUOD/releases/download/untagged-4f7c7ab75187d68b6449/RUOD.tar.partaa
```
```bash
curl -L -C - -o data/raw/RUOD_tar/RUOD.tar.partab https://github.com/xiaoDetection/RUOD/releases/download/untagged-4f7c7ab75187d68b6449/RUOD.tar.partab
```
As partes devem ter 2.097.152.000 e 1.616.302.080 bytes (`stat -c '%s %n' data/raw/RUOD_tar/*`). Depois:
```bash
cat data/raw/RUOD_tar/RUOD.tar.partaa data/raw/RUOD_tar/RUOD.tar.partab | tar -x -C data/raw && rm -r data/raw/RUOD_tar
```
```bash
.venv/bin/python scripts/verificar_dados.py && .venv/bin/python scripts/prepare_data.py
```
O `prepare_data.py` grava os `.yaml` dos datasets com o caminho absoluto da máquina; rode-o em cada máquina.

## 3. Análises sem GPU

```bash
.venv/bin/python scripts/secao4.py && .venv/bin/python scripts/verificar_a13.py
```
```bash
.venv/bin/python scripts/uiqm.py --workers 10 && .venv/bin/python scripts/testar_avaliador.py
```

## 4. Treinos na GPU

São 2 treinos do YOLO11x, um com os rótulos originais (O) e um com os do RUOD-R (N), com a configuração da
Seção V-A do artigo (`configs/treino_yolo11x.yaml`): 50 épocas, batch 16, SGD, lr0 0,01, cosseno, 640 px.

### Qual GPU

Medido com `scripts/benchmark_gpu.py` (YOLO11x, 640 px, AMP, mesma configuração do treino;
[results/benchmark/](results/benchmark/)):

| GPU | Batch | Cabe? | Imagens/s | Pico de memória | 1 treino completo (estimativa) |
|---|---:|---|---:|---:|---:|
| RTX 4060 Ti 8 GB (local) | 4 | sim | 28,5 | 4,5 GB | ≈ 4,8 h |
| RTX 4060 Ti 8 GB (local) | 6 | sim | 28,3 | 6,6 GB | ≈ 4,8 h |
| RTX 4060 Ti 8 GB (local) | 8 | não | — | — | — |
| RTX 4090 24 GB (alugada) | 16 | sim | 89,4 | 15,9 GB | ≈ 1,5 h (real: 1,61 h em O e 1,63 h em N) |

- **Como os treinos foram feitos:** numa RTX 4090 alugada no Vast.ai, com o batch 16 do artigo, em 3,2 h, por
  US$ 1,81 no total (diário, 14/11). Passo a passo em [docs/ROTEIRO_GPU_ALUGADA.md](docs/ROTEIRO_GPU_ALUGADA.md).
- **Para usar o batch 16 do artigo:** use uma GPU de **24 GB ou mais**: RTX 3090 ou 4090, RTX A5000, A6000 ou L40S
  (48 GB), A100. O benchmark (com os rótulos O) mediu 15,9 GB, mas o treino N chegou a **23,9 GB** de pico, por causa
  das imagens densas do RUOD-R: 24 GB é o mínimo.
- **Tempo em outras GPUs:** rode o `scripts/benchmark_gpu.py` nelas.
- **Plano B, sem GPU externa:** na 4060 Ti local, com `--batch 6`, cerca de 5 h por treino (10 h para os dois). O
  único desvio é o BatchNorm calculado com 6 imagens em vez de 16 (D-22); registre no diário.
- **Atenção (A-16):** se o batch não couber na GPU, o Ultralytics 8.4 reduz o batch pela metade sozinho e continua. O
  `train.py` avisa no fim e registra o `batch_efetivo` no `manifesto.json`. Confira sempre.

### YOLO26x (extensão)

Mesma receita e mesmos scripts, com `NOME=yolo26x` nos scripts de shell (D-34); passo a passo na seção do YOLO26x de
[docs/ROTEIRO_GPU_ALUGADA.md](docs/ROTEIRO_GPU_ALUGADA.md).
- **Benchmark:** 26,2 imagens/s com batch 6 na 4060 Ti (7,2 GB, cerca de 9% a mais de memória que o YOLO11x). Na RTX
  5090 com batch 16: 119,2 imagens/s e estimativa de 1,14 h por treino (real: 1,24 h em O e 1,26 h em N).
- **Memória:** o treino N chegou a **25,4 GB**. Use uma GPU com **32 GB ou mais** (D-35); numa de 24 GB, o treino N
  estoura a memória.
- **Como foi feito:** numa RTX 5090 alugada no Vast.ai, por US$ 4,04 (diário, 17/11).

## 5. Avaliação (Tabelas 4 a 9)

Pode rodar na GPU local (a inferência do YOLO11x cabe em 8 GB) ou na máquina do treino:
```bash
.venv/bin/python scripts/predict.py --pesos runs/yolo11x_O/weights/last.pt --saida results/avaliacao/yolo11x/predicoes/O.json
```
```bash
.venv/bin/python scripts/predict.py --pesos runs/yolo11x_N/weights/last.pt --saida results/avaliacao/yolo11x/predicoes/N.json
```
```bash
.venv/bin/python scripts/evaluate.py --pred-O results/avaliacao/yolo11x/predicoes/O.json --pred-N results/avaliacao/yolo11x/predicoes/N.json --saida results/avaliacao/yolo11x
```
O resultado sai em `results/avaliacao/yolo11x/avaliacao.md` (artigo × replicado). As predições ficam fora do git.
Na RTX 4060 Ti local, cada `predict.py` leva ~4 min, e o `evaluate.py`, ~2 min.

**YOLO26x:** as mesmas predições, com `yolo26x` no lugar de `yolo11x` nos caminhos, e o `evaluate.py` com
`--modelo YOLO26x`. A comparação com o YOLO11x:
```bash
cd scripts && ../.venv/bin/python comparar_modelos.py --base ../results/avaliacao/yolo11x/avaliacao.json --novo ../results/avaliacao/yolo26x/avaliacao.json --nome-novo YOLO26x --saida ../results/avaliacao/comparacao_yolo11x_yolo26x
```
As figuras (sem GPU, a partir dos `avaliacao.json`):
```bash
cd scripts && ../.venv/bin/python figuras_comparacao.py
```

**Curva de aprendizado (D-29), depois dos treinos:** as cópias `weights/epoch<k>.pt` (fim das épocas 1, 11, 21, 31
e 41) podem ser avaliadas do mesmo jeito, trocando o `--pesos` (por exemplo, `runs/yolo11x_O/weights/epoch20.pt`).
É uma análise descritiva: o modelo das tabelas continua sendo o `last.pt` (D-19).

## 6. Principais pontos de atenção (detalhes em docs/)

- **Versão das anotações:** os arquivos publicados têm 298 caixas de N a mais que o texto do artigo (A-02).
- **Escala dos tamanhos:** a Tabela 1 e a Figura 6 do artigo estão em 1920×1080; a Figura 5 e a Tabela 8, em 800×600
  (A-13), apesar de a Tabela 1 e a Tabela 8 terem a mesma legenda. As Tabelas 8 e 9 são calculadas nas duas escalas e
  na resolução original (D-15). As conclusões sobre objetos pequenos mudam com a escala, tanto no YOLO11x quanto no
  YOLO26x (A-19).
- **Precisão e recall:** são as do protocolo do artigo (todas as detecções com confiança ≥ 0,05, IoU 0,5), não as
  impressas pelo Ultralytics (A-10, D-14). A precisão replicada é mais alta que a do artigo, e o recall do artigo fica
  mais próximo do valor global que da média por classe (A-17); compare as tendências, não os valores.
- **UIQM:** a seleção das 30% piores imagens do artigo não foi reproduzida (A-11, A-14).
- **`max_det`:** o Ultralytics 8.4 aumenta o `max_det` sozinho em conjuntos com imagens muito densas (A-15). As
  predições usam 300 (D-12).
