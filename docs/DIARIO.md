# Diário da replicação (RUOD-R, parte do YOLOv11)

Registro cronológico de tudo o que foi feito: comandos, resultados e justificativas. Faz parte do TCC da Residência em IA (UFG).

Documentos relacionados:
- [DECISOES.md](DECISOES.md): escolhas que o artigo não especifica (D-xx);
- [ACHADOS.md](ACHADOS.md): divergências e problemas encontrados (A-xx);
- [VALORES_DO_ARTIGO.md](VALORES_DO_ARTIGO.md): valores de referência das Tabelas 1 a 9;
- [../PLANO.md](../PLANO.md): plano inicial.

Convenções:
- Caminhos relativos a `replicacao-ruodr/`, salvo indicação.
- `[residente]` = comando rodado pelo residente; `[assistente]` = comando rodado pelo assistente (Claude Code).
- Comandos de inspeção que só leem arquivos aparecem resumidos. Os que produzem resultados citados aqui viram scripts versionados em `scripts/`, para poderem ser reexecutados.

---

## 2026-11-04

### 1. Levantamento das fontes de dados
**Por quê:** saber o que baixar, de onde e quanto ocupa, antes de qualquer download.

```bash
# [assistente], só leitura de metadados
gh api "repos/RSSL-MTU/RUOD-R/git/trees/HEAD?recursive=1"   # arquivos e tamanhos das anotações
gh api repos/xiaoDetection/RUOD/releases                     # 2 partes: 2.097.152.000 + 1.616.302.080 bytes
gh api "repos/Ali-Awad/Annotations-Toolkit/git/trees/HEAD?recursive=1"
gh api repos/Ali-Awad/Annotations-Toolkit/contents/src/anno_utils/coco/{resize,filter,stats}.py
curl -sIL <URLs das partes e dos pesos>                     # confirmar HTTP 200 e tamanho
curl -s https://pypi.org/pypi/<pacote>/json                  # versões atuais
```
**Resultado:**
- O repositório do RUOD-R tem só as anotações: O, N e "Filtered RUOD-R", em COCO e YOLO. As imagens vêm do repositório do RUOD.
- O kit de utilitários dos autores (Ali-Awad/Annotations-Toolkit) mostra dois critérios usados por eles:
  - redimensionar para 800×600 escala x e y de forma independente, recorta na borda e recalcula a área como w·h (base de D-15);
  - o filtro mantém imagens com 100 caixas ou menos (base de D-06).

### 2. Downloads e ambiente (feitos pelo residente)
**Por quê:** o residente prefere executar os downloads e instalações ele mesmo, para ter controle do que entra na máquina (D-04).

```bash
# [residente]
git clone --depth 1 https://github.com/RSSL-MTU/RUOD-R.git .../replicacao-ruodr/data/raw/RUOD-R
mkdir -p .../replicacao-ruodr/data/raw/RUOD_tar
curl -L -C - -o .../data/raw/RUOD_tar/RUOD.tar.partaa https://github.com/xiaoDetection/RUOD/releases/download/untagged-4f7c7ab75187d68b6449/RUOD.tar.partaa
curl -L -C - -o .../data/raw/RUOD_tar/RUOD.tar.partab https://github.com/xiaoDetection/RUOD/releases/download/untagged-4f7c7ab75187d68b6449/RUOD.tar.partab
stat -c '%s %n' .../data/raw/RUOD_tar/RUOD.tar.part*
cat .../RUOD.tar.partaa .../RUOD.tar.partab | tar -x -C .../replicacao-ruodr/data/raw
uv venv --python 3.12 .../replicacao-ruodr/.venv
uv pip install --python .../.venv torch torchvision --index-url https://download.pytorch.org/whl/cpu
uv pip install --python .../.venv ultralytics==8.4.202 pycocotools==2.0.11 pandas matplotlib scipy
mkdir -p .../replicacao-ruodr/weights
curl -L -o .../weights/yolo11n.pt https://github.com/ultralytics/assets/releases/download/v8.3.0/yolo11n.pt
```
**Verificação (assistente):**
- as partes têm exatamente 2.097.152.000 e 1.616.302.080 bytes;
- a extração gerou `data/raw/RUOD/RUOD_pic/{train,test}` com 9.800 e 4.200 imagens, nenhuma vazia; as anotações originais ficam em `RUOD_ANN/`;
- também vieram as pastas `Environment_pic/` e `Environmet_ANN/` (300 imagens de condições ambientais), que não são usadas;
- o commit das anotações é `988939f93734b378f82d15a9a2f7371dae475363`, de 19/04/2026 (D-01).

```bash
# [residente], depois da verificação: apagar as partes (libera 3,5 GB)
rm -r .../replicacao-ruodr/data/raw/RUOD_tar
```

### 3. Avaliação dos recursos computacionais
**Por quê:** decidir onde treinar sem faltar disco nem tempo.

```bash
# [assistente], só leitura
nvidia-smi --query-gpu=name,memory.total,driver_version,compute_cap --format=csv
df -h /home; du -sh data/raw/* .venv ~/.cache/uv
grep -n "^nbs:" .venv/.../ultralytics/cfg/default.yaml
grep -n "accumulate =" .venv/.../ultralytics/engine/trainer.py
```
**Resultado:**
- **Máquina:** RTX 4060 Ti com **8 GB**, 32 GB de RAM e cerca de 78 GB livres no disco.
- **Batch:** o Ultralytics acumula gradiente até 64 imagens (`nbs=64`), então um batch menor que 16 muda só o BatchNorm (D-22).
- **Estimativas (não medidas):**
  - YOLO11x: cerca de 10 a 15 h por treino na 4060 Ti (com batch de 4 a 6), ou cerca de 2 a 3 h numa GPU de 24 GB ou mais;
  - Faster R-CNN e RetinaNet com o cronograma do artigo: cerca de 125 h de V100 por treino; 270 mil × 16 equivale a cerca de 441 épocas do RUOD.
- **Disco:** a parte do YOLOv11 inteira cabe em cerca de 10 GB além dos dados.
- **Opções avaliadas:** GPU do CEIA, Colab Pro (cerca de US$ 10 por mês), Kaggle (grátis, sessões curtas), aluguel e a GPU local.
- **Decisão do residente:** verificar o acesso às GPUs do CEIA; se não houver, alugar (D-18).

### 4. Instalação do PyTorch com CUDA e o problema de DNS
**Por quê:** com uma GPU local, o teste rápido e a inferência rodam muito mais rápido do que na CPU.

```bash
# [residente]
uv pip install --python .../.venv "torch==2.15.0+cu132" "torchvision==0.29.1+cu132" --index-url https://download.pytorch.org/whl/cu132
# → "Failed to download cuda-bindings==13.4.4 ... tls handshake eof"
UV_HTTP_TIMEOUT=300 UV_HTTP_RETRIES=10 uv pip install ...   # mesmo erro, após 10 tentativas
curl -sI https://files.pythonhosted.org | head -1            # nenhuma resposta
```
**Diagnóstico (assistente, só leitura):**
```bash
getent ahosts files.pythonhosted.org      # IPv4: 100.127.127.77 (faixa CGNAT, não é do Fastly)
curl -4 https://files.pythonhosted.org/   # "Conexão fechada pela outra ponta"
resolvectl query files.pythonhosted.org   # resposta vinda do DNS do roteador (192.168.1.1)
curl --resolve files.pythonhosted.org:443:151.101.0.223 https://files.pythonhosted.org/   # HTTP 404 = servidor real responde
```
**Causa:** o DNS do roteador responde `files.pythonhosted.org`, o servidor de arquivos do PyPI, com um endereço falso. `pypi.org` e `download.pytorch.org` resolvem normalmente. Não é um problema do projeto, mas afeta qualquer `pip`/`uv` nesta rede.

**Solução aplicada (temporária: vale até reiniciar o PC ou reconectar a rede):**
```bash
# [residente]
sudo resolvectl dns enp4s0 1.1.1.1 8.8.8.8
sudo resolvectl flush-caches
UV_HTTP_TIMEOUT=300 uv pip install --python .../.venv "torch==2.15.0+cu132" "torchvision==0.29.1+cu132" --index-url https://download.pytorch.org/whl/cu132
```
**Verificação:** `torch 2.15.0+cu132`, `torchvision 0.29.1+cu132`, `cuda.is_available() = True` na RTX 4060 Ti, e uma multiplicação de matrizes na GPU funcionou. O ambiente passou a ocupar 5,9 GB, e o disco ficou com 76 GB livres.

**Solução definitiva (documentada, não aplicada):** `sudo nmcli connection modify netplan-enp4s0 ipv4.dns "1.1.1.1 8.8.8.8" ipv4.ignore-auto-dns yes ipv6.ignore-auto-dns yes` seguido de `sudo nmcli device reapply enp4s0`. Para desfazer: o mesmo `modify` com `ipv4.dns ""` e `ignore-auto-dns no`.

### 5. Verificações iniciais dos dados
**Por quê:** conferir se os arquivos publicados batem com o artigo e se há algo que quebre o treino ou a avaliação, antes de converter.

**O que foi verificado (assistente, só leitura). Será transformado em `scripts/verificar_dados.py`:**
- O md5 dos JSONs originais do pacote do RUOD é igual ao da pasta "RUOD annotations" do repositório do RUOD-R (D-02).
- **Contagens:**
  - O tem 51.935 caixas no treino e 22.969 no teste;
  - N tem 203.079 no treino e 60.482 no teste;
  - o "Filtered RUOD-R" tem 9.564 imagens de treino com 141.940 caixas, e 4.134 de teste com 45.616 → achados A-02, A-03, A-04.
- **Categorias:** idênticas nos dois JSONs (IDs de 1 a 10, mesma ordem).
- **Imagens:** mesmos nomes, IDs e resoluções em O e N nas 14.000 imagens.
- **Tamanho real e EXIF:** comparados com o JSON nas 14.000 imagens. Só a `train/008431.jpg` diverge (EXIF com orientação 6) → A-05.
- **Sanidade das caixas:** caixas fora da borda (A-06), caixas degeneradas e duplicadas (A-07), campo `area` (A-08).
- **Comportamento do Ultralytics 8.4.202**, lido no código instalado:
  - `verify_image_label` descarta a imagem inteira se uma coordenada normalizada passar de 1,01 (`data/utils.py:473`);
  - `check_det_dataset` resolve os caminhos com `Path.resolve()` (`data/utils.py:791`), o que motiva D-03;
  - `check_amp` monta o modelo pelo yaml, sem baixar pesos;
  - o `val` com `save_json` grava `file_name` em cada predição (D-13);
  - a telemetria está ligada por padrão (`sync: true`), o que motiva D-16.

### 6. Estrutura do projeto
```bash
# [assistente]
mkdir -p scripts configs results
# .gitignore: data/, .venv/, weights/, runs/, results/**/predictions/, caches
uv pip freeze --python .venv | grep -E "^(torch|...)==" > requirements-lock.txt
git init
```
**Por quê:** versionar scripts, configs, documentos e resultados pequenos; deixar dados e pesos fora do git (D-25). Os commits são feitos em nome do residente. Por pedido do residente, as mensagens não levam a linha de coautoria do assistente. (O repositório remoto foi criado depois; ver entrada 7.)

**Pedido do residente:** registrar tudo, com comandos e justificativas, porque o trabalho integra o TCC. Por isso foram criados este diário e os documentos `DECISOES.md`, `ACHADOS.md` e `VALORES_DO_ARTIGO.md`.

### 7. Repositório privado no GitHub
**Por quê:** ter backup e poder mostrar o trabalho ao orientador. Só sobe o que está no git: código, configs e documentos. Dados, imagens, ambiente e pesos ficam fora (`.gitignore`).

```bash
# [residente]
gh repo create Davipc02/replicacao-ruodr --private --source=/home/davipc/workspace/ArtigosResid/replicacao-ruodr --remote=origin --push --description "..."
```
**Resultado:** repositório privado `Davipc02/replicacao-ruodr` (branch `master`), com o commit `09542d9`. A partir daqui, o residente faz cada `push` (`git -C .../replicacao-ruodr push`). O assistente faz os commits locais, em nome do residente e sem linha de coautoria.

## 2026-11-05

### 1. Ajustes do residente nos documentos
O residente editou os documentos à mão: tirou a entrada sobre a leitura do PDF e o achado sobre o recall do plano, e ajustou as referências. Essas edições foram commitadas separadamente (`199eb7b`, "Ajustes do residente nos documentos"), para o histórico distinguir as edições dele das do assistente.

### 2. Revisão das decisões D-07, D-08 e D-17
**Por quê:** o residente pediu uma explicação detalhada antes de aprovar. Ao preparar a explicação, o assistente conferiu os fatos e encontrou dois erros no próprio registro.

```bash
# [assistente], só leitura
.venv/bin/python -I -c "from ultralytics.data.converter import coco91_to_coco80_class as f; m=f(); print([m[i-1] for i in range(1,11)])"
#   → [0, 1, ..., 9]: para as classes 1 a 10, o remapeamento do Ultralytics é igual a category_id − 1
sed -n 245,345p .venv/.../ultralytics/data/converter.py      # convert_coco: descarta w/h <= 0, não recorta na borda
gh api repos/Ali-Awad/Annotations-Toolkit/contents/src/anno_utils/convert.py   # kit dos autores: recorta (clamp=True), mantém degeneradas
# inspeção do YOLO.zip (zipfile, em memória) e contagem das imagens que a checagem do Ultralytics rejeitaria
```
**Correções no registro:**
- **D-07:** a justificativa inicial dizia que o remapeamento de classes do `convert_coco` seria errado aqui. Não é.
- **A-06:** dava a entender que as cerca de 2.200 caixas fora da borda fariam o Ultralytics descartar muitas imagens. Na verdade, sem recorte, seriam só 4 de treino e 1 de teste.

As duas correções estão anotadas nos próprios documentos.

**Decisão do residente:** aprovou D-03, D-05, D-06, D-07 (com a justificativa revisada: a mesma regra para O e N), D-08 e D-17. Status alterado para "adotada (05/11/2026)" em [DECISOES.md](DECISOES.md).

### 3. Módulo comum e verificação dos dados
**Por quê:** transformar as verificações manuais de 04/11 (entrada 5) num script que qualquer pessoa possa rodar e obter os mesmos números.

Arquivos criados:
- `scripts/common.py`: funções compartilhadas (caminhos, IoU, pareamento, filtro de mais de 100 caixas, reescala para 800×600, tabelas);
- `scripts/verificar_dados.py`: as verificações.

```bash
# [assistente]
.venv/bin/python scripts/verificar_dados.py     # cerca de 5 s
```
**Saída:** `results/verificacao/verificacao_dados.md` e `.json`.

**Principais resultados:**
- Confirma os números dos achados A-02 a A-08.
- **Novo:** as 291 caixas a mais do RUOD-R em relação à Figura 3 estão espalhadas por 9 das 10 classes (corals +138, fish +42, ...); o RUOD original bate com a figura em todas as classes (A-02).
- **Filtro:** o nosso filtro de mais de 100 caixas reproduz exatamente as imagens do "Filtered RUOD-R" dos autores (236 de treino e 66 de teste). No RUOD, remove 1 imagem de teste com 195 caixas, como no artigo. Essa imagem está entre as 66 de N (A-03, D-06).

### 4. Preparação dos dados para o Ultralytics
**Por quê:** o Ultralytics só treina no formato YOLO e acha os rótulos pela troca de `/images/` por `/labels/` no caminho (D-03, D-07).

Arquivo criado: `scripts/prepare_data.py`.
```bash
# [assistente]
.venv/bin/python scripts/prepare_data.py        # cerca de 10 s; pode ser rodado de novo
```
**Saída:**
- `data/ruod/` e `data/ruodr/` (links das imagens e rótulos YOLO);
- `data/{ruod,ruodr}.yaml` e `data/{ruod,ruodr}_teste_filtrado.yaml`;
- as listas `test_all.txt` e `test_filtered.txt` em cada árvore;
- o relatório `results/preparacao/preparacao_dados.md` e `.json`.

**Resultados:**
- **Rótulos escritos:**
  - O: 51.934 no treino (1 caixa descartada: a da imagem com EXIF, D-17) e 22.969 no teste;
  - N: 203.062 no treino (1.441 recortadas na borda, 17 descartadas) e 60.478 no teste (761 recortadas, 4 descartadas).
- **Listas de teste:** O com 4.199 imagens filtradas; N com 4.134.
- **Validação contra o YOLO.zip dos autores:** sem o descarte, a nossa conversão é idêntica ao zip. As únicas diferenças são as 21 caixas que descartamos, que no zip são linhas inválidas (A-12).
- **Conferência com o carregador do próprio Ultralytics:** 0 imagens corrompidas nas quatro partições. O Ultralytics remove sozinho 1 rótulo duplicado no treino de N (A-07).
- **Espaço:** as duas árvores somam 114 MB, só de rótulos. O disco ficou com 77 GB livres.

## 2026-11-06

### 1. Ajustes do residente nos documentos
O residente ampliou os achados A-09, A-10 e A-11 e a D-20: acrescentou contexto, verificações e ressalvas. Essas edições foram commitadas separadamente (`f36ca43`). O push de 05/11 foi conferido: o GitHub estava em `6ce1ffb`.

### 2. Decisões aprovadas
O residente aprovou a D-15 (tamanhos em 800×600, reescalando as caixas) e as novas D-26 (pareamento guloso por IoU decrescente, com o húngaro como teste de sensibilidade) e D-27 (pareamento só entre caixas da mesma classe na Tabela 2 e no subconjunto pareado; entre caixas de qualquer classe na Figura 7). A D-15 foi revista em seguida (entrada 4).

### 3. Replicação da Seção IV
**Por quê:** reproduzir, só com os JSONs e sem treinar modelo, a análise estatística do artigo: Tabelas 1 a 3 e Figuras 3 a 9.

Arquivo criado: `scripts/secao4.py`. Os gráficos seguem a paleta validada da skill de visualização: azul para O, laranja para N.
```bash
# [assistente]
.venv/bin/python scripts/secao4.py      # cerca de 6 s
```
**Saída** (`results/secao4/`):
- `secao4.md`: tabela "reportado × replicado";
- `secao4.json`;
- `confusao_fig7.csv`;
- `subconjunto_pareado.json`: IDs das 2.976 imagens, usados depois na Tabela 5;
- `figuras/`: Figuras 4 a 9.

**Observação de método:** os IDs de imagem se repetem entre treino e teste (os dois começam em 1). O script trata cada partição separadamente.

### 4. A escala da Tabela 1 (achado A-13)
**O que aconteceu:** na primeira execução, com as caixas em 800×600 (D-15, como diz a legenda do artigo), a Tabela 1 não bateu. Saíram 6.844 objetos pequenos no RUOD, contra 522 no artigo. Todo o resto bateu com diferenças de até cerca de 1%.

**Investigação (assistente):** testar a contagem por tamanho em várias escalas.
```bash
# trecho executado a partir de scripts/, com o ambiente do projeto
# escalas testadas: 800×600 sem e com a proporção mantida, resolução original (w·h e campo area),
# 1920×1080 sem manter a proporção; e, em 1920×1080, com e sem descarte de área zero
```
**Resultado:**
- Só a escala de **1920×1080**, a resolução da reanotação (Seção III-A), reproduz o artigo.
- Com as caixas recortadas na borda e **sem as de área zero**, o RUOD dá exatamente 522, 15.757, 58.624 e total de 74.903, os quatro números do artigo.
- A única caixa de área zero no RUOD é a da imagem com EXIF (A-05), o que explica também o total de 74.903 do texto (A-02).
- A Figura 6 replicada nessa escala acompanha a do artigo.

**Mudanças:**
- `scripts/common.py` ganhou `SIZE_ANNOT = (1920, 1080)`.
- `secao4.py` calcula a Tabela 1 nas variantes (1920×1080 sem e com área zero, e 800×600), usa 1920×1080 nas figuras e confere as afirmações aproximadas do texto pelo critério de cada frase ("confere?"), não por diferença percentual.

**Registro:**
- novo achado **A-13**;
- A-02 e A-09 atualizados;
- **D-15 revista:**
  - Seção IV em 1920×1080: adotada, porque é a regra que reproduz o artigo;
  - Tabelas 8 e 9 calculadas em três escalas, com 1920×1080 como principal: **proposta, aguardando aprovação do residente**.

### 5. Resultado da Seção IV (resumo)
**Bate exatamente:**
- Tabela 1 do RUOD (522, 15.757, 58.624, 74.903);
- caixas por classe do RUOD (Figura 3).

**Bate com diferença de até 0,3%:**
- totais e classes do RUOD-R;
- Tabela 1 do RUOD-R;
- Tabela 2: 66.942 pares contra 66.877, FP 7.962 contra 8.026, FN 196.619 contra 196.386; IoU médio e mediano de 0,828 e 0,847, contra 0,83 e 0,85.

**Matriz de confusão (Figura 7):** praticamente idêntica, classe por classe. Fora da diagonal saem 430, contra 441.

**Subconjunto pareado (Tabela 3):** 2.976 imagens, contra 2.998 (−0,7%), sendo 1.164 de teste, contra 1.187. As instâncias e os IoUs médios por classe batem com a Tabela 3, em geral até a segunda casa decimal.

**Afirmações aproximadas do texto:** todas conferem: aumentos de 141×, 5,5×, 1,8× e 3,5×; peixes de 17,5% para 41,4%; corais de 11,9% para 18,5%; mais da metade das imagens de O com até 4 caixas; 13% das imagens de N com 31 ou mais; TP até 28%; FP de cerca de 11%; a curva da Figura 6. A exceção é a mediana da Figura 6 acima de 10⁵, que dá 0,949 contra "acima de 0,95": aproximadamente.

**Sensibilidade (D-26):** o pareamento húngaro dá praticamente o mesmo resultado (66.944 pares; 2.977 imagens pareadas).

**Diferenças que restam:** atribuídas à versão das anotações publicadas (A-02): o RUOD-R tem cerca de 277 caixas a mais que o texto do artigo, mesmo com a regra da Tabela 1.

### Próximos passos
1. Aprovação do residente para a D-15 nas Tabelas 8 e 9.
2. Scripts de avaliação (4 cenários, subconjunto pareado, O\*, tamanhos, UIQM) e teste rápido na GPU local.
3. Configuração e README dos 2 treinos do YOLO11x.
