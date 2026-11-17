# Roteiro: treinos do YOLO11x numa GPU alugada (Vast.ai)

Passo a passo para alugar a máquina, prepará-la, rodar os dois treinos, trazer os resultados e encerrar o aluguel sem
desperdiçar créditos. Os scripts usados foram testados na máquina local em 14/11/2026 (diário, 14/11).

Nos comandos, troque `PORTA` e `ENDERECO` pelos valores da sua instância (passo 2). Comandos marcados **[local]** rodam
no seu computador; **[máquina]**, no terminal da máquina alugada.

## Tempo e custo esperados (RTX 4090, ~US$ 0,50/h)

| Etapa | Tempo |
|---|---:|
| Preparação da máquina (`preparar_maquina.sh`, inclui o benchmark) | ~15 a 20 min |
| Treino O + treino N | ~3 h (confirmar pela estimativa do benchmark) |
| Trazer os resultados e conferir | ~10 min |

Total esperado: ~4 h, uns US$ 2 a 2,50, mais alguns centavos de disco e de transferência.

## 0. Antes de alugar

- Chave SSH cadastrada no Vast.ai (cloud.vast.ai/manage-keys). Ela só vale para máquinas criadas depois do cadastro.
- Repositório local sem alterações pendentes, para que o `manifesto.json` registre um commit exato:
  ```bash
  git -C /home/davipc/workspace/ArtigosResid/replicacao-ruodr status --short
  ```
  A saída deve vir vazia.
- Crédito suficiente na conta (US$ 10 dão boa folga). Se o crédito acabar, a máquina para no meio do treino.

## 1. Escolher e alugar

1. Template: **NVIDIA CUDA** (`vastai/base-image`), que já traz `git`, `curl`, `rsync` e `uv`.
2. **Container Size: 60 GB.** Confira de novo depois de escolher o template; o disco não pode ser aumentado depois.
3. Escolha uma oferta **On-Demand** que cumpra todos estes critérios:
   - **1x RTX 4090** com **24 GB VRAM** (as de 48 GB são placas modificadas);
   - **Max CUDA de 13.2 ou mais** (o script confere e para se não for);
   - **confiabilidade de 99,5% ou mais**;
   - **pelo menos 8 núcleos de CPU** (o primeiro número de "12.0/48 CPU");
   - **fora da China** (risco de acesso lento ou bloqueado ao GitHub).
4. Anote o ID da máquina (`m:...`), o país e o preço, para o diário. Clique em **Rent**. **A cobrança começa aqui.**

## 2. Conectar

Na página **Instances**, espere a máquina ficar pronta e clique em **Connect** (ou no ícone de terminal). O Vast mostra um
comando como `ssh -p 41234 root@ssh5.vast.ai`: o número depois de `-p` é a `PORTA`, e o que vem depois de `root@` é o
`ENDERECO`.

**[local]** Teste a conexão. Na primeira vez, responda `yes` à pergunta sobre a "authenticity of host":
```bash
ssh -p PORTA root@ENDERECO
```
A conexão abre uma sessão `tmux`: o que rodar ali continua mesmo se a conexão cair. Para voltar a ela depois de uma
queda, conecte de novo e rode `tmux attach`. Para sair sem encerrar nada, feche o terminal ou digite `exit`.

## 3. Enviar o código

**[local]** Envia o repositório (código, documentos e histórico do git), sem dados, ambiente, pesos e predições:
```bash
rsync -av --no-owner --no-group -e "ssh -p PORTA" --exclude .venv --exclude data --exclude runs --exclude weights --exclude predicoes /home/davipc/workspace/ArtigosResid/replicacao-ruodr root@ENDERECO:/workspace/
```
O `--no-owner --no-group` faz os arquivos pertencerem ao `root` da máquina. Sem ele, o git recusa o repositório
("dubious ownership"); o script de preparação também autoriza a pasta, por segurança.

## 4. Preparar a máquina

**[máquina]**
```bash
cd /workspace/replicacao-ruodr && bash scripts/preparar_maquina.sh
```
O script faz 8 etapas e para no primeiro problema, com uma mensagem de erro:
1. confere GPU, driver (CUDA ≥ 13.2) e disco;
2. monta o ambiente com as versões exatas de `requirements-completo.txt` e confere que o PyTorch usa a GPU;
3. baixa as anotações do RUOD-R (commit `988939f`);
4. baixa as imagens do RUOD (3,7 GB) e confere que as 14.000 imagens são idênticas às da máquina local;
5. roda `verificar_dados.py` e `prepare_data.py` e confere que os relatórios saíram iguais aos versionados;
6. baixa o `yolo11x.pt`, confere o tamanho e se ele carrega, e mostra o sha256 (anote para o diário);
7. roda o benchmark com batch 16 (~3 min);
8. mostra o resumo.

Se uma etapa falhar, corrija a causa (tabela no fim) e rode o mesmo comando de novo: as etapas já feitas são puladas.

**Antes de seguir, confira na tabela do benchmark:**
- **"Cabe?" = sim:** siga para o passo 5;
- **"não cabe":** use `--batch 8` no passo 5 e registre no diário (D-22);
- **a estimativa de um treino completo, em horas:** se for muito maior que ~2 h numa 4090, a máquina está lenta. Vale
  destruí-la e alugar outra; até aqui, o custo é de centavos.

## 5. Iniciar os treinos

**[máquina]**
```bash
bash scripts/rodar_treinos.sh
```
Se o batch 16 não coube, use `bash scripts/rodar_treinos.sh --batch 8`.

Os dois treinos rodam em sequência (O e depois N), em segundo plano: pode desconectar. O script recusa iniciar se já
houver um treino rodando, ou se as pastas `runs/yolo11x_O` ou `runs/yolo11x_N` já existirem.

## 6. Acompanhar

Conecte quando quiser (passo 2) e entre na pasta: `cd /workspace/replicacao-ruodr`.

**[máquina]** O registro dos treinos (Ctrl+C só para de acompanhar; o treino continua):
```bash
tail -f runs/treinos.log
```
**[máquina]** As perdas por época (troque `O` por `N` no segundo treino):
```bash
cut -d, -f1-5 runs/yolo11x_O/results.csv | column -s, -t
```
**[máquina]** O uso da GPU:
```bash
nvidia-smi
```

O normal:
- as três perdas (`box_loss`, `cls_loss`, `dfl_loss`) caem ao longo das épocas, sem `nan`;
- cada época leva mais ou menos o mesmo tempo;
- na época 41 as perdas mudam de patamar, porque o mosaico é desligado (`close_mosaic=10`).

**Recomendado:** assim que o treino O terminar (o `treinos.log` mostra "início do treino N"), já traga a pasta dele
(passo 8, só com `yolo11x_O`). Se a máquina tiver algum problema depois, o primeiro treino está salvo.

## 7. Se o treino for interrompido

Veja o fim do registro: `tail -20 runs/treinos.log`. O `last.pt` é salvo a cada época, então o treino pode continuar de
onde parou (testado: o manifesto registra `"retomado": true` e os argumentos originais).

**[máquina]** Se o treino **O** parou (retoma o O e depois faz o N):
```bash
nohup bash -c ".venv/bin/python scripts/train.py --dominio O --retomar && .venv/bin/python scripts/train.py --dominio N --modelo weights/yolo11x.pt" > runs/treinos_retomada.log 2>&1 &
```
**[máquina]** Se o treino **N** parou:
```bash
nohup .venv/bin/python scripts/train.py --dominio N --retomar > runs/treinos_retomada.log 2>&1 &
```
Acompanhe com `tail -f runs/treinos_retomada.log` e registre a interrupção no diário. O resultado retomado não é idêntico
bit a bit ao de um treino sem interrupção (o estado aleatório do carregador de dados não é salvo), mas é equivalente.

## 8. Trazer os resultados e conferir

**[máquina]** Depois de "fim dos dois treinos" no `treinos.log`, gere os checksums:
```bash
cd /workspace/replicacao-ruodr/runs && find yolo11x_O yolo11x_N -type f -print0 | sort -z | xargs -0 sha256sum > checksums_treinos.sha256
```
**[local]** Traga as pastas dos treinos, os checksums e os registros (~2,8 GB):
```bash
rsync -av -e "ssh -p PORTA" root@ENDERECO:/workspace/replicacao-ruodr/runs/{yolo11x_O,yolo11x_N,checksums_treinos.sha256,treinos.log,preparar_maquina.log} /home/davipc/workspace/ArtigosResid/replicacao-ruodr/runs/
```
**[local]** Traga o relatório do benchmark da GPU alugada:
```bash
rsync -av -e "ssh -p PORTA" root@ENDERECO:/workspace/replicacao-ruodr/results/benchmark/ /home/davipc/workspace/ArtigosResid/replicacao-ruodr/results/benchmark/
```
**[local]** Confira a integridade:
```bash
cd /home/davipc/workspace/ArtigosResid/replicacao-ruodr/runs && sha256sum -c checksums_treinos.sha256
```
Todas as linhas devem terminar em `OK`. Se alguma der `FAILED`, rode o `rsync` de novo **com a opção `-c`** (`rsync -avc ...`) e confira outra vez. O `rsync` comum compara só o tamanho e a data, e pode pular um arquivo estragado.

Antes da conferência, rode `sync`, que força a gravação no disco. Em 17/11, uma queda de energia logo depois da cópia deixou dois arquivos com 0 bytes (diário, 17/11).

## 9. Encerrar o aluguel

Só depois de todas as linhas `OK`: na página **Instances**, clique no ícone de lixeira (**Destroy**) da instância.
**"Stop" não basta:** o disco continua sendo cobrado enquanto a instância existir. Depois, confira na página de cobrança
(Billing) que não há instância ativa.

## 10. Registrar

No diário, anote:
- a máquina: ID, país, GPU, preço por hora, driver e CUDA (estão no `runs/preparar_maquina.log`);
- o sha256 do `yolo11x.pt` (no mesmo registro);
- o benchmark (`results/benchmark/`): velocidade, memória e estimativa;
- os horários de início e fim e a duração de cada treino (`runs/yolo11x_<O|N>/manifesto.json`), o batch efetivo e se
  houve retomada;
- o custo total (página de cobrança do Vast.ai).

Depois disso, a avaliação roda na GPU local (README, seção 5).

## Se algo der errado

| Sintoma | O que fazer |
|---|---|
| Etapa 1: "o driver só suporta CUDA ..." | Destrua a instância e alugue outra com Max CUDA ≥ 13.2. |
| Etapa 2 ou 3: falha de download | Rode o script de novo (as etapas prontas são puladas). |
| Etapa 4: "as imagens diferem" | Apague as imagens (`rm -rf data/raw/RUOD`) e rode o script de novo. |
| Etapa 5: "os relatórios mudaram além da data" | Não treine. Copie a saída mostrada e investigue: os dados não são os da máquina local. |
| Etapa 7: batch 16 "não cabe" | Treine com `--batch 8` (passo 5) e registre no diário. |
| `ssh` pede senha | A chave não foi instalada na máquina (cadastrada depois do aluguel?). Destrua e alugue de novo. |
| A conexão caiu durante a preparação | Conecte de novo e rode `tmux attach`. |

## Outro modelo do Ultralytics: YOLO26x (D-32 a D-35)

O mesmo roteiro serve para o YOLO26x, com as diferenças abaixo. A receita de treino é a mesma do YOLO11x (D-33), e os
scripts escolhem o modelo pela variável `NOME` (D-34); sem ela, tudo continua como no YOLO11x.

- **Passo 0:** as adaptações da D-34 precisam estar commitadas (o script recusa código com alterações pendentes).
- **Passo 1 (D-35):** em vez da RTX 4090, uma **RTX 5090 de 32 GB** (ou outra GPU com 32 GB ou mais). O treino N do
  YOLO11x chegou a 23,9 GB, e o YOLO26x é um pouco maior. Os outros critérios continuam (Max CUDA ≥ 13.2, confiabilidade,
  CPU, país). O PyTorch do projeto suporta a 5090.
- **Passo 4:**
  ```bash
  cd /workspace/replicacao-ruodr && NOME=yolo26x bash scripts/preparar_maquina.sh
  ```
  A etapa 6 baixa o `yolo26x.pt` (118,7 MB) e a 7 mede o `yolo26x.yaml`; o relatório sai em
  `results/benchmark/benchmark_<gpu>_yolo26x.md`.
- **Passo 5:**
  ```bash
  NOME=yolo26x bash scripts/rodar_treinos.sh
  ```
  As pastas são `runs/yolo26x_O` e `runs/yolo26x_N`.
- **Passo 6:** troque `yolo11x_O` por `yolo26x_O` nos comandos. O YOLO26 não usa a DFL: as perdas no `results.csv` são
  `box_loss`, `cls_loss` e `l1_loss`.
- **Passo 7:** na retomada, informe o nome:
  ```bash
  nohup bash -c ".venv/bin/python scripts/train.py --dominio O --nome yolo26x_O --retomar && .venv/bin/python scripts/train.py --dominio N --modelo weights/yolo26x.pt --nome yolo26x_N" > runs/treinos_retomada.log 2>&1 &
  ```
  ou, se o N parou:
  ```bash
  nohup .venv/bin/python scripts/train.py --dominio N --nome yolo26x_N --retomar > runs/treinos_retomada.log 2>&1 &
  ```
- **Passo 8:** a pasta local `runs/` já tem o `treinos.log`, o `preparar_maquina.log` e os checksums do aluguel do
  YOLO11x. Use nomes próprios para não sobrescrevê-los (comandos usados em 17/11):
  ```bash
  cd /workspace/replicacao-ruodr/runs && find yolo26x_O yolo26x_N -type f -print0 | sort -z | xargs -0 sha256sum > checksums_yolo26x.sha256
  ```
  ```bash
  rsync -av -e "ssh -p PORTA" root@ENDERECO:/workspace/replicacao-ruodr/runs/{yolo26x_O,yolo26x_N,checksums_yolo26x.sha256} /home/davipc/workspace/ArtigosResid/replicacao-ruodr/runs/
  ```
  ```bash
  mkdir -p /home/davipc/workspace/ArtigosResid/replicacao-ruodr/runs/logs_yolo26x && rsync -av -e "ssh -p PORTA" root@ENDERECO:/workspace/replicacao-ruodr/runs/{treinos.log,preparar_maquina.log} /home/davipc/workspace/ArtigosResid/replicacao-ruodr/runs/logs_yolo26x/
  ```
  ```bash
  rsync -av -e "ssh -p PORTA" 'root@ENDERECO:/workspace/replicacao-ruodr/results/benchmark/benchmark_*_yolo26x.*' /home/davipc/workspace/ArtigosResid/replicacao-ruodr/results/benchmark/
  ```
  ```bash
  sync && cd /home/davipc/workspace/ArtigosResid/replicacao-ruodr/runs && sha256sum -c checksums_yolo26x.sha256
  ```
- **Passo 10:** registre o sha256 do `yolo26x.pt`.

Depois, na GPU local:
```bash
.venv/bin/python scripts/predict.py --pesos runs/yolo26x_O/weights/last.pt --saida results/avaliacao/yolo26x/predicoes/O.json
```
```bash
.venv/bin/python scripts/predict.py --pesos runs/yolo26x_N/weights/last.pt --saida results/avaliacao/yolo26x/predicoes/N.json
```
```bash
.venv/bin/python scripts/evaluate.py --pred-O results/avaliacao/yolo26x/predicoes/O.json --pred-N results/avaliacao/yolo26x/predicoes/N.json --saida results/avaliacao/yolo26x --modelo YOLO26x
```
```bash
cd scripts && ../.venv/bin/python comparar_modelos.py --base ../results/avaliacao/yolo11x/avaliacao.json --novo ../results/avaliacao/yolo26x/avaliacao.json --nome-novo YOLO26x --saida ../results/avaliacao/comparacao_yolo11x_yolo26x
```
