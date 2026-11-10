# Replicação do RUOD-R: parte do YOLOv11

Replicação de Awad et al., "RUOD-R: A High-Fidelity Re-Annotated Benchmark for Underwater Object Detection",
*IEEE Access*, v. 14, 2026 (DOI 10.1109/ACCESS.2026.3685121), na parte do YOLOv11 (Tabelas 1 a 9).
Trabalho da Residência em IA (UFG), parte do TCC.

- **Registro do trabalho:** [docs/DIARIO.md](docs/DIARIO.md) (cronológico, com comandos), [docs/DECISOES.md](docs/DECISOES.md)
  (D-xx), [docs/ACHADOS.md](docs/ACHADOS.md) (A-xx) e [docs/VALORES_DO_ARTIGO.md](docs/VALORES_DO_ARTIGO.md).
- **Notação:** O = anotações originais do RUOD; N = anotações do RUOD-R; X→Y = treinado em X, testado em Y.

## Estado

| Etapa | Situação | Resultado |
|---|---|---|
| Dados verificados e convertidos para o Ultralytics | feito | [results/verificacao/](results/verificacao/), [results/preparacao/](results/preparacao/) |
| Seção IV (análise das anotações, sem modelo) | feito | [results/secao4/secao4.md](results/secao4/secao4.md) |
| UIQM das imagens de teste (Tabela 9) | feito | [results/uiqm/uiqm.md](results/uiqm/uiqm.md) |
| Avaliador testado com predições sintéticas | feito | [results/avaliacao/teste_avaliador.md](results/avaliacao/teste_avaliador.md) |
| Pipeline completo validado (teste rápido) | feito | [results/avaliacao/teste_rapido/](results/avaliacao/teste_rapido/) |
| **2 treinos do YOLO11x (O e N)** | **falta: precisa de GPU** | seção "Treinos na GPU" abaixo |
| Tabelas 4 a 9 (avaliação dos modelos) | depois dos treinos | `results/avaliacao/yolo11x/` |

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
scripts/testar_avaliador.py   testes do avaliador com predições sintéticas
scripts/benchmark_gpu.py      velocidade e memória do treino numa GPU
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

- **Para usar o batch 16 do artigo:** a memória cresce cerca de 1,07 GB por imagem do batch, então o batch 16 precisa
  de uns 17 a 18 GB. Use uma GPU de **24 GB ou mais**: RTX 3090 ou 4090, RTX A5000, A6000 ou L40S (48 GB), A100.
  A L4 (24 GB) cabe, mas é mais lenta.
- **Tempo em outras GPUs:** rode o benchmark nelas (passo 4 abaixo). Estimativa não medida: uma RTX 4090 ou uma A100
  deve fazer cada treino em 1,5 a 2,5 h.
- **Plano B, sem GPU externa:** na 4060 Ti local, com `--batch 6`, cerca de 5 h por treino (10 h para os dois). O
  único desvio é o BatchNorm calculado com 6 imagens em vez de 16 (D-22); registre no diário.
- **Atenção (A-16):** se o batch não couber na GPU, o Ultralytics 8.4 reduz o batch pela metade sozinho e continua. O
  `train.py` avisa no fim e registra o `batch_efetivo` no `manifesto.json`. Confira sempre.

### Passo a passo numa máquina remota (servidor do CEIA, GPU alugada ou Colab)

1. Clonar este repositório (privado: autentique com `gh auth login` ou use um token de acesso) e entrar na pasta.
2. Montar o ambiente (seção 1) e os dados (seção 2). Baixar as imagens direto na máquina remota costuma ser mais
   rápido do que enviá-las do computador local.
3. Baixar os pesos pré-treinados no COCO (114,6 MB):
   ```bash
   mkdir -p weights && curl -L -o weights/yolo11x.pt https://github.com/ultralytics/assets/releases/download/v8.3.0/yolo11x.pt
   ```
4. (Opcional, 3 minutos) Medir a GPU e confirmar que o batch 16 cabe:
   ```bash
   .venv/bin/python scripts/benchmark_gpu.py --batches 16
   ```
5. Rodar os dois treinos em sequência, numa sessão que não morra se a conexão cair (`tmux` ou `nohup`):
   ```bash
   nohup sh -c ".venv/bin/python scripts/train.py --dominio O --modelo weights/yolo11x.pt && .venv/bin/python scripts/train.py --dominio N --modelo weights/yolo11x.pt" > treinos.log 2>&1 &
   ```
   Se o batch 16 não couber, acrescente `--batch 8` aos dois comandos. Com `nbs=64`, o Ultralytics acumula
   gradientes e o passo do otimizador continua vendo 64 imagens; só muda a estatística do BatchNorm (D-22). Registre
   a mudança no diário.
6. Se o treino parar no meio, retome do último checkpoint (o `last.pt` é salvo a cada época):
   ```bash
   YOLO_OFFLINE=1 .venv/bin/yolo train resume model=runs/yolo11x_O/weights/last.pt
   ```
7. Trazer de volta, para cada treino, `runs/yolo11x_<O|N>/` inteira (cerca de 1,4 GB cada: `weights/last.pt`, as
   cópias intermediárias `weights/epoch0/10/20/30/40.pt` (D-29, cerca de 228 MB cada), `results.csv`, `args.yaml`
   e `manifesto.json`). Com `scp` ou `rsync`:
   ```bash
   rsync -av usuario@maquina:caminho/replicacao-ruodr/runs/yolo11x_O runs/
   ```
   O `manifesto.json` registra GPU, versões, commit do código, argumentos e duração; copie os dados relevantes para
   o diário.

**No Colab:** monte o Google Drive e passe `project=/content/drive/MyDrive/ruodr_runs` como argumento extra do
`train.py` (por exemplo, `... --dominio O --modelo weights/yolo11x.pt project=/content/drive/MyDrive/ruodr_runs`).
Assim o `last.pt` sobrevive a uma desconexão. Mantenha as imagens no disco local da máquina (`/content`), nunca no
Drive, que é lento para leitura.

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

**Curva de aprendizado (D-29), depois dos treinos:** as cópias `weights/epoch<k>.pt` (fim das épocas 1, 11, 21, 31
e 41) podem ser avaliadas do mesmo jeito, trocando o `--pesos` (por exemplo, `runs/yolo11x_O/weights/epoch20.pt`).
É uma análise descritiva: o modelo das tabelas continua sendo o `last.pt` (D-19).

## 6. Principais pontos de atenção (detalhes em docs/)

- **Versão das anotações:** os arquivos publicados têm 298 caixas de N a mais que o texto do artigo (A-02).
- **Escala dos tamanhos:** a Tabela 1 e a Figura 6 do artigo estão em 1920×1080, e a Figura 5 em 800×600 (A-13). As
  Tabelas 8 e 9 são calculadas nas duas escalas e na resolução original (D-15).
- **Precisão e recall:** são as do protocolo do artigo (todas as detecções com confiança ≥ 0,05, IoU 0,5), não as
  impressas pelo Ultralytics (A-10, D-14).
- **UIQM:** a seleção das 30% piores imagens do artigo não foi reproduzida (A-11, A-14).
- **`max_det`:** o Ultralytics 8.4 aumenta o `max_det` sozinho em conjuntos com imagens muito densas (A-15). As
  predições usam 300 (D-12).
