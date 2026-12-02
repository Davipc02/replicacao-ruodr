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
**Por quê:** versionar scripts, configs, documentos e resultados pequenos; deixar dados e pesos fora do git (D-25). 

**Pedido do residente:** registrar tudo, com comandos e justificativas, porque o trabalho integra o TCC. Por isso foram criados este diário e os documentos `DECISOES.md`, `ACHADOS.md` e `VALORES_DO_ARTIGO.md`.

### 7. Repositório privado no GitHub
**Por quê:** ter backup e poder mostrar o trabalho ao orientador. Só sobe o que está no git: código, configs e documentos. Dados, imagens, ambiente e pesos ficam fora (`.gitignore`).

```bash
# [residente]
gh repo create Davipc02/replicacao-ruodr --private --source=/home/davipc/workspace/ArtigosResid/replicacao-ruodr --remote=origin --push --description "..."
```
**Resultado:** repositório privado `Davipc02/replicacao-ruodr` (branch `master`), com o commit `09542d9`. A partir daqui, o residente faz cada `push` (`git -C .../replicacao-ruodr push`). 

## 2026-11-05

### 1. Ajustes do residente nos documentos
O residente editou os documentos à mão: tirou a entrada sobre a leitura do PDF e ajustou as referências. Essas edições foram commitadas separadamente (`199eb7b`, "Ajustes do residente nos documentos").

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

### 6. Verificação do A-13
O residente pediu explicações sobre a Seção IV e quis entender como ter certeza sobre o A-13. Ao preparar a resposta, o assistente fez três verificações adicionais, todas só de leitura:
- **Kit dos autores:** o README (`gh api repos/Ali-Awad/Annotations-Toolkit/contents/README.md`) mostra o comando `anno coco-resize`, com `--to-size`, `--clamp` e `--drop-tiny`, o que permite refazer a Tabela 1 com o código deles. O fluxo do README também sugere que a reanotação foi exportada num referencial próprio e depois alinhada ao original (`coco-align --sync-size`).
- **Faixa de escalas:** só imagens-alvo de 2.073.600 a 2.073.651 pixels reproduzem os três números do RUOD.
- **Figuras 5 e 6 no PDF** (recorte com `pdftoppm -r 250 -f 7 -l 7 ...`):
  - a Figura 5 termina em cerca de 4,8×10⁵ px, a área de uma imagem de 800×600;
  - a Figura 6 vai até cerca de 2×10⁶ px, impossível em 800×600;
  - barra a barra, a Figura 5 bate com a reconstrução em 800×600 (correlação de 1,000, erro médio de 87 caixas) e não com a de 1920×1080 (correlação de 0,62).

**Conclusão:** o artigo mede os tamanhos em duas escalas. A Tabela 1 e a Figura 6 estão em 1920×1080; a Figura 5, em 800×600, como diz o texto. A versão de 06/11 do A-13 estava errada sobre a Figura 5, e a Figura 5 replicada tinha sido gerada em 1920×1080.


## 2026-11-07


### 1. Correções aprovadas pelo residente (os 5 pontos)
1. **A-13 reescrito:** Tabela 1 e Figura 6 em 1920×1080, Figura 5 em 800×600; a contradição entre a Tabela 1 e a Figura 5; a correção anotada; como verificar.
2. **`scripts/secao4.py`:** a Figura 5 passou a ser gerada em 800×600, nas mesmas 29 faixas do artigo (de 10 a 480.000 px), em barras; a Figura 6 continua em 1920×1080. Os textos do relatório foram ajustados.
3. **Novo `scripts/verificar_a13.py`**, que reúne as três evidências de forma reproduzível: a Tabela 1 em seis escalas e na resolução original, com a faixa exata de escalas; a Figura 5 barra a barra; os eixos das Figuras 5 e 6 em relação à maior área possível. Gera `results/secao4/verificacao_a13.md` e `.json` e a figura `results/secao4/figuras/a13_figura5_escalas.png`, com o recorte do PDF, se disponível. As alturas das barras do artigo foram lidas a olho no PDF; isso está declarado no script.
4. **D-15 revista e adotada:**
   - Seção IV na escala de cada resultado do artigo;
   - Tabelas 8 e 9 em **800×600 (principal)**, 1920×1080 e resolução original.

   A proposta de 06/11, que punha 1920×1080 como principal, foi invertida.
5. Este registro e o commit.

```bash
# [assistente]
.venv/bin/python scripts/verificar_a13.py    # cerca de 15 s
.venv/bin/python scripts/secao4.py           # regenera a Figura 5 em 800×600 e o relatório
```

**Verificação independente sugerida ao residente** (não executada pelo assistente, porque exige baixar o kit): clonar `https://github.com/Ali-Awad/Annotations-Toolkit` em `data/raw/Annotations-Toolkit` e rodar `resize_annotations(..., to_size=(1920, 1080), clamp=True, drop_tiny=1e-9)` com o `PYTHONPATH` apontando para o `src/` do kit. O resultado esperado para o RUOD é `[522, 15757, 58624]`.

## 2026-11-09

### 1. Decisões de avaliação aprovadas
O residente aprovou a D-12 (`max_det` 300), a D-13 (pycocotools sobre o JSON do Ultralytics), a D-14 (P e R do protocolo do artigo), a D-19 (avaliar o `last.pt`) e a D-23 (confiança de 0,05 e NMS de 0,7). Status alterado para "adotada (09/11/2026)".

### 2. UIQM das imagens de teste (Tabela 9)
**Por quê:** a Tabela 9 usa as 30% imagens de teste com menor UIQM (D-20, A-11).

**O que foi feito:**
- O assistente leu a implementação em Python mais usada na área (FUnIE-GAN, `Evaluation/uqim_utils.py` e `measure_uiqm.py`, via `gh api`) e a traduziu para NumPy vetorizado em `scripts/uiqm.py`. O original percorre blocos de 10×10 em laços Python, o que levaria horas nas imagens 4K.
- **Fidelidade:** foram mantidos os detalhes do original: média aparada começando em T_aL + 1, peso 0,144 para o canal azul (o artigo de Panetta usa 0,114) e divisão inteira em blocos.
- **Conferência:** contra uma tradução literal do código original em 4 imagens, as diferenças foram de cerca de 10⁻⁶.
- **Duas variantes:** imagens em 256×256 (protocolo do FUnIE-GAN) e na resolução original.

```bash
# [assistente]
.venv/bin/python scripts/uiqm.py --validar 4       # conferência contra o código de referência
.venv/bin/python scripts/uiqm.py --workers 10      # 4.200 imagens, cerca de 4 min
.venv/bin/python scripts/uiqm.py --so-relatorio    # refaz o relatório a partir do CSV, com os critérios alternativos
```

**Resultado** (`results/uiqm/`):
- UIQM de 0,04 a 3,9; só 3 imagens abaixo do limiar de 0,095 do artigo (A-11 confirmado).
- As 30% piores têm cerca de 6.000 caixas em O e 18.400 em N, contra 7.182 e 14.702 no artigo.
- Nenhum de 16 critérios alternativos reproduz as duas contagens (A-14).
- A D-20 continua como proposta (principal em 256×256).

### 3. Scripts de avaliação e treino
**Arquivos criados:**
- `scripts/evaluate.py`: Tabelas 4 a 9 a partir das predições dos dois modelos.
  - Tabelas 4 e 6: P e R da D-14 e mAP do COCOeval.
  - Tabela 5: subconjunto pareado da Seção IV.
  - Tabela 7: O\* com a taxa de virada e duas variantes.
  - Tabela 8: três escalas.
  - Tabela 9: duas variantes do UIQM.
- `scripts/predict.py`: predições no teste com `val(save_json=True)`, conf 0,05, NMS 0,7 e `max_det` 300. Remapeia os IDs e registra as métricas internas do Ultralytics nos testes filtrados de O e N.
- `scripts/train.py` e `configs/treino_yolo11x.yaml`: treino com a configuração do artigo e decisões. Grava um `manifesto.json` com versões, GPU, commit do código, argumentos, duração e batch efetivo.
- `scripts/testar_avaliador.py`: testes do avaliador com predições sintéticas.
- `scripts/benchmark_gpu.py`: velocidade e memória do treino numa GPU.
- `README.md`: instruções completas, inclusive dos 2 treinos na GPU.

**Ajustes durante o trabalho:**
- O PyYAML não está no ambiente; o `train.py` usa o leitor de YAML do próprio Ultralytics, sem instalar nada.
- O `.gitignore` não cobria a pasta `predicoes/` (as predições do teste rápido têm cerca de 120 MB cada); foi corrigido antes do commit.

### 4. Testes do avaliador
```bash
# [assistente]
.venv/bin/python scripts/testar_avaliador.py
```
Os três testes passaram (`results/avaliacao/teste_avaliador.md`):
1. O gabarito de O como predição dá mAP50-95 = 1, P = R = 1.
2. As caixas de N como predição contra O dão taxa de virada de 100% e P = 1 em O\*.
3. O mAP50-95 é idêntico em 800×600, 1920×1080 e na resolução original (0,4763), enquanto o mAP de pequenos muda com a escala.

Na primeira execução, o teste 2 deu 99,99%. As 3 caixas que faltavam eram as degeneradas do teste de N (A-07), cujo IoU é 0 até consigo mesmas. O teste passou a excluí-las; o avaliador estava certo.

### 5. Teste rápido do pipeline (GPU local)
```bash
# [assistente]
.venv/bin/python scripts/train.py --dominio O --modelo weights/yolo11n.pt --epochs 1 --fraction 0.1 --nome teste_rapido_O
.venv/bin/python scripts/train.py --dominio N --modelo weights/yolo11n.pt --epochs 1 --fraction 0.1 --nome teste_rapido_N
.venv/bin/python scripts/predict.py --pesos runs/teste_rapido_O/weights/last.pt --saida results/avaliacao/teste_rapido/predicoes/O.json
.venv/bin/python scripts/predict.py --pesos runs/teste_rapido_N/weights/last.pt --saida results/avaliacao/teste_rapido/predicoes/N.json
.venv/bin/python scripts/evaluate.py --pred-O ... --pred-N ... --saida results/avaliacao/teste_rapido
```
**Resultado:**
- Cada treino levou cerca de 1 min e cada predição cerca de 1 min (4.200 imagens).
- A avaliação completa levou 3min46s, com cerca de 1,2 milhão de detecções por modelo.
- Todas as tabelas foram geradas (`results/avaliacao/teste_rapido/avaliacao.md`). Os valores ficam perto de zero, como esperado para 1 época em 10% dos dados, porque a época inteira cai dentro do aquecimento da taxa de aprendizado.
- A conferência do A-10 (P + taxa × (1 − P) = P medido em O\*) fecha.

**Comportamentos do Ultralytics 8.4 encontrados:**
- aumento automático do `max_det` (A-15);
- tentativa de instalar o `faster-coco-eval`, bloqueada pelo modo offline (D-16).

### 6. Benchmark do YOLO11x na RTX 4060 Ti
```bash
# [assistente]
.venv/bin/python scripts/benchmark_gpu.py --batches 4 6 8
```
**Resultado** (`results/benchmark/`): batch 4 e 6 cabem (4,5 e 6,6 GB, cerca de 28 imagens/s, cerca de 4,8 h por treino completo); batch 8 não cabe.

A primeira execução mostrou o batch 8 com o dobro da velocidade do 4. O log revelou que o Ultralytics tinha reduzido o batch para 4 sozinho por falta de memória (A-16). O benchmark e o `train.py` passaram a detectar e registrar isso.

**Consequências para a D-18 e a D-22:**
- a estimativa anterior para a GPU local (10 a 15 h por treino) era pessimista: medido, são cerca de 5 h por treino;
- o batch 16 precisa de uns 18 GB, então uma GPU de 24 GB basta.

### 7. Teste curto (validação com um modelo que aprendeu algo)
**Por quê:** com 1 época, o teste rápido só mostra que o pipeline roda. Com um modelo que de fato aprende, dá para conferir o avaliador contra as métricas do próprio Ultralytics.

```bash
# [assistente]: YOLO11n, 10 épocas, 25% do treino, nos dois domínios; depois predict.py e evaluate.py
.venv/bin/python scripts/train.py --dominio O --modelo weights/yolo11n.pt --epochs 10 --fraction 0.25 --nome teste_curto_O
.venv/bin/python scripts/train.py --dominio N --modelo weights/yolo11n.pt --epochs 10 --fraction 0.25 --nome teste_curto_N
```

**Resultado** (`results/avaliacao/teste_curto/avaliacao.md`):
- Cada treino levou cerca de 2,3 min; as predições, cerca de 42 s por modelo (43 mil e 100 mil detecções).
- **mAP do nosso avaliador (COCOeval) × mAP interno do Ultralytics nos mesmos testes filtrados:** coincidem em até 0,001 nos 4 cenários.

| Cenário | mAP50 nosso | mAP50 Ultralytics | mAP50-95 nosso | mAP50-95 Ultralytics |
|---|---:|---:|---:|---:|
| O→O | 0,249 | 0,249 | 0,139 | 0,138 |
| N→N | 0,221 | 0,221 | 0,134 | 0,134 |
| N→O | 0,245 | 0,245 | 0,124 | 0,123 |
| O→N | 0,188 | 0,187 | 0,105 | 0,104 |

  Isso confirma, de uma vez, a exportação das predições, a troca de IDs, o filtro de mais de 100 caixas e o uso do COCOeval (D-13). A precisão e o recall diferem dos do Ultralytics, como esperado (A-10, D-14).
- **Conferência do A-10:** a precisão prevista em O\* pela taxa de virada (0,307) bate com a medida (0,304).
- Mesmo esse modelo fraco já mostra os padrões do artigo: queda de recall de O→O para O→N, precisão menor em N→N e taxa de virada de 13,2% (variantes: 15,4% sem exclusividade, 7,1% estrita).

### Próximos passos
1. Decisões a aprovar pelo residente: D-09, D-10, D-11, D-21, D-22 e D-28 (configuração do treino), D-16 (modo offline) e D-20 (UIQM).
2. Onde treinar (D-18): GPU do CEIA, alugada ou a 4060 Ti local (cerca de 10 h para os dois treinos, com batch 6).
3. Os 2 treinos do YOLO11x, seguindo o README, e depois `predict.py` e `evaluate.py`.

## 2026-11-10

### 1. Revisão dos documentos com o residente
- **Figura 3 × Figura 7:** cada linha da matriz da Figura 7 (diagonal + fora da diagonal + FN) reproduz exatamente a contagem do RUOD-R da Figura 3 nas 10 classes; cada coluna (diagonal + fora da diagonal + FP) reproduz a do RUOD. Isso confirma a leitura dos rótulos da Figura 3 (soma de 263.270) e indica que o total impresso no centro dela (263.279) é erro de digitação.
- **A-02:** a tabela passou a separar o total impresso na Figura 3 (263.279) da soma das classes (263.270); a diferença dos arquivos publicados em relação à figura passou a ser dada como 291, e não 282, igual à soma das diferenças por classe.
- **`VALORES_DO_ARTIGO.md`:** entraram os valores fora da diagonal da Figura 7 por classe (soma de 441) e a conferência com a Figura 3. As Tabelas 1 e 8 ganharam notas: a legenda diz 800×600, mas a Tabela 1 só se reproduz em 1920×1080, e a escala da Tabela 8 não pode ser verificada (A-13).
- **A-07:** passou a explicar as 17 caixas descartadas no treino (13 degeneradas e 4 inteiramente fora da imagem) e as 4 do teste (3 + 1, esta numa imagem removida pelo filtro de mais de 100 caixas).

### 2. Relatório da Seção IV com os dois totais da Figura 3
O resumo de `results/secao4/secao4.md` só comparava os arquivos com o total impresso na Figura 3. Em `scripts/secao4.py`, a linha foi renomeada para "Figura 3, total impresso" (263.279, diferença de 282) e ganhou uma linha "Figura 3, soma das classes" (263.270, diferença de 291), calculada a partir das contagens por classe.

```bash
# [assistente]
.venv/bin/python scripts/secao4.py    # cerca de 8 s
```

Em relação à versão de 07/11, o relatório mudou só nessa linha e na data de geração; o `secao4.json` só na data. As figuras, o CSV da Figura 7 e o subconjunto pareado saíram idênticos byte a byte.

### 3. Decisões de treino aprovadas
O residente aprovou as decisões que estavam como "proposta": D-09 (`imgsz=640`), D-10 (`close_mosaic=10`), D-11 (`seed=0`, `deterministic=True`), D-16 (`YOLO_OFFLINE=1`), D-20 (UIQM do FUnIE-GAN, com 256×256 como variante principal), D-21 (SGD e taxa de aprendizado em cosseno), D-22 (batch 16 quando couber, senão o maior possível, com `nbs=64`) e D-28 (treino sem validação por época). Status alterado para "adotada (10/11/2026)". Com isso, a configuração dos treinos (`configs/treino_yolo11x.yaml`) está fechada. Fica pendente só a D-18 (onde treinar), que o residente ainda está avaliando.

### 4. Cópias intermediárias do checkpoint (D-29)
**Por quê:** o residente perguntou se dava para verificar o treino antes do fim. Entre as opções apresentadas, aprovou guardar cópias do checkpoint a cada 10 épocas, para traçar depois a curva de aprendizado no teste. As cópias não são usadas para escolher modelo nem para mudar o treino (D-19, D-28).

**Mudanças:**
- `configs/treino_yolo11x.yaml`: `save_period: 10`. O Ultralytics grava `weights/epoch<k>.pt` quando o índice da época (que começa em 0) é múltiplo de 10: `epoch0.pt`, `epoch10.pt`, `epoch20.pt`, `epoch30.pt` e `epoch40.pt`, no fim das épocas 1, 11, 21, 31 e 41 do `results.csv`. A última (época 50) é o próprio `last.pt`. A `epoch40.pt` é a primeira sem mosaico (`close_mosaic=10`).
- `scripts/train.py`: o cabeçalho passou a descrever esses arquivos.
- `scripts/predict.py`: corrigido um defeito encontrado no teste. Com `--limite`, o `.yaml` temporário não tinha as chaves `train` e `val`, que o Ultralytics exige, e a predição falhava. Os testes rápido e curto não pegaram o defeito porque usaram o teste inteiro.

**Testes (GPU local, YOLO11n, 12 épocas, 2% do treino):**
```bash
# [assistente]
.venv/bin/python scripts/train.py --dominio O --modelo weights/yolo11n.pt --epochs 12 --fraction 0.02 --nome teste_sp_com
.venv/bin/python scripts/train.py --dominio O --modelo weights/yolo11n.pt --epochs 12 --fraction 0.02 --nome teste_sp_sem save_period=-1
.venv/bin/python scripts/predict.py --pesos runs/teste_sp_com/weights/epoch10.pt --saida <rascunho>/pred_epoch10.json --limite 50
```
- **Gravação:** `teste_sp_com` gravou `epoch0.pt` e `epoch10.pt`. Dentro deles, o campo `epoch` vale 0 e 10, com 1 e 11 linhas do `results.csv`, e há estado do otimizador (momento do SGD).
- **Efeito no treino:** nenhum. O `results.csv` (sem a coluna de tempo) e os pesos finais de `teste_sp_com` e `teste_sp_sem` saíram idênticos bit a bit.
- **Uso:** o `predict.py` gera predições a partir de uma cópia intermediária normalmente (1.109 detecções em 50 imagens, em 4 s).
- **Tamanho:** cada cópia guarda os pesos em fp16 e o momento do SGD, um valor por parâmetro. No YOLO11n, isso dá 5,5 + 5,2 = 10,7 MB, e o arquivo tem 10,77 MB. No YOLO11x (56,97 milhões de parâmetros), dá 114,4 + 113,9 ≈ **228 MB por cópia**, cerca de 1,1 GB por treino e 2,3 GB nos dois. Uma tentativa de medir direto no YOLO11x, com 1 época curta, não serviu: o otimizador ainda não tinha estado salvo, e o arquivo saiu com o tamanho do modelo final.

As pastas `runs/teste_sp_com` e `runs/teste_sp_sem` ficam fora do git.

### 5. Estudo do aluguel de GPU no Vast.ai (D-18)
**Por quê:** o residente pediu para avaliar a viabilidade de alugar uma GPU no Vast.ai (`https://vast.ai`).

**Como funciona** (documentação do Vast.ai, consultada em 10/11/2026):
- É um mercado: donos de máquinas (comunidade ou datacenters) anunciam GPUs e definem o preço.
- **Tipos de aluguel:**
  - sob demanda: preço fixo, sem interrupção;
  - interruptível: lance mais barato, mas pode ser pausado;
  - reservado: desconto por compromisso longo.
- **Cobrança:** créditos pré-pagos, por cartão (Stripe) ou cripto.
  - A GPU é cobrada por segundo enquanto a instância roda.
  - O disco é cobrado enquanto a instância existir, mesmo parada; a cobrança só termina quando a instância é destruída.
  - A rede é cobrada por byte transferido.
  - Créditos não gastos podem ser reembolsados a pedido, exceto os comprados com cripto.
- **Disco:** o tamanho é fixado na criação e não pode ser mudado depois.
- **Acesso:** por SSH como root (`ssh -p <porta> root@<ip>`), que já abre uma sessão `tmux`; a chave pública é cadastrada na conta.

**Preços** (API pública de busca, `https://console.vast.ai/api/v0/bundles/`, 10/11/2026; sob demanda, 1 GPU, máquinas verificadas). A coluna "mais barata com os filtros" exige CUDA máximo ≥ 13.2 (o mesmo PyTorch 2.15+cu132 do ambiente local), disco ≥ 60 GB, ≥ 8 núcleos de CPU e confiabilidade ≥ 0,98:

| GPU | Memória | Ofertas | Mediana (US$/h) | Mais barata com os filtros (US$/h) |
|---|---:|---:|---:|---:|
| RTX 3090 | 24 GB | 23 | 0,26 | 0,22 |
| RTX 4090 | 24 GB | 43 | 0,50 | 0,37 |
| RTX 5090 | 32 GB | 48 | 0,82 | 0,62 |
| RTX A6000 | 48 GB | 9 | 0,40 | 0,40 |
| L40S | 48 GB | 4 | 0,80 | 0,80 |

**Carregador de dados (medido na CPU local, sem GPU):** o carregador de treino do Ultralytics, com a configuração do treino (mosaico, sem cache), entrega 484 imagens/s com 8 processos e 564 com 11, contra 28 imagens/s no treino na 4060 Ti. O gargalo local é a GPU, e uma GPU mais rápida deve acelerar o treino desde que a máquina tenha uns 8 núcleos ou mais. Script de medição usado só nesta verificação, fora do repositório.

**Estimativa de custo dos 2 treinos** (não medida). A velocidade foi estimada pela proporção das especificações em relação à 4060 Ti: cerca de 2× na 3090, 3× na 4090 e 4× na 5090. Foram somadas cerca de 1,25 h de montagem do ambiente, dos dados e do benchmark e de cópia de volta.

| GPU | Treinos | Total | Custo (GPU + disco + rede) |
|---|---:|---:|---:|
| RTX 3090 | ≈ 4,9 h | ≈ 6,1 h | ≈ US$ 1,50 |
| RTX 4090 | ≈ 3,2 h | ≈ 4,5 h | ≈ US$ 2,40 |
| RTX 5090 | ≈ 2,4 h | ≈ 3,7 h | ≈ US$ 2,40 |

Conclusão: alugar é viável e barato, e permite usar o batch 16 do artigo. A velocidade real deve ser medida com `scripts/benchmark_gpu.py --batches 16` logo depois de alugar. A D-18 continua pendente, com o residente.

### 6. Simulação de uma máquina nova, antes de alugar
**Por quê:** o residente quer evitar gastar créditos com problemas descobertos só depois do aluguel. O assistente simulou localmente uma máquina nova: um treino curto com a pasta de configuração do Ultralytics vazia (`YOLO_CONFIG_DIR`), sem os arquivos que já estavam em cache no computador local.
```bash
# [assistente]
YOLO_CONFIG_DIR=<pasta vazia> .venv/bin/python scripts/train.py --dominio O --modelo weights/yolo11n.pt --epochs 1 --fraction 0.02 --nome maquina_nova project=<rascunho>
```
**Resultados:**
- **Defeito corrigido no `scripts/train.py`:** um `project=...` passado como argumento extra causava erro ("multiple values for keyword argument 'project'"), porque o script já passava `project` ao Ultralytics. A instrução do README para o Colab (`project=/content/drive/...`) teria falhado. Agora o `project` dos extras substitui o padrão `runs/`.
- **O modo offline (D-16) não impede todos os downloads:** o `YOLO_OFFLINE=1` só faz o Ultralytics se considerar sem internet (`is_online()`), o que desliga a telemetria e a instalação automática de pacotes. Numa máquina nova, ele ainda baixa a fonte `Arial.ttf` (de `ultralytics.com`) no início do treino. É só uma fonte para desenhos e não afeta o treino, mas exige internet na primeira execução.
- **O teste de AMP não baixa nada:** no Ultralytics 8.4.202, ele monta um modelo a partir do `.yaml` empacotado. Resultado: "checks passed".
- O treino gravou `args.yaml`, `results.csv`, `manifesto.json`, `last.pt` e `epoch0.pt` normalmente.

### Próximos passos
1. Onde treinar (D-18): GPU do CEIA, alugada (24 GB ou mais, para o batch 16) ou a 4060 Ti local (cerca de 10 h para os dois treinos, com batch 6).
2. Os 2 treinos do YOLO11x, seguindo o README, conferindo o `batch_efetivo` no `manifesto.json`.
3. `predict.py` e `evaluate.py`; comparação com o artigo nas Tabelas 4 a 9.

## 2026-11-11

### 1. Histórico do repositório dos autores (A-02)
**Por quê:** o residente perguntou se o repositório dos autores não guarda, em algum ponto do histórico, a versão exata das anotações usada no artigo. A cópia local é rasa (só o último commit), então o histórico foi consultado pela API do GitHub, só leitura:
```bash
# [assistente]
git -C data/raw/RUOD-R rev-parse --is-shallow-repository      # true
gh api "repos/RSSL-MTU/RUOD-R/commits?per_page=100"           # 9 commits, de 15/04 a 20/04/2026
gh api -X GET repos/RSSL-MTU/RUOD-R/commits -f path="Annotations/RUOD-R/COCO/instances_train.json"   # só fcda8ce
gh api repos/RSSL-MTU/RUOD-R/branches; gh api repos/RSSL-MTU/RUOD-R/releases                       # main; nenhuma
```
**Resultado:**
- Os arquivos de anotação entraram todos no commit inicial (`fcda8ce`, 15/04/2026) e nunca foram alterados.
- Não há outra branch nem release.
- O artigo foi recebido em 16/03/2026, aceito em 10/04 e publicado em 17/04. O repositório foi criado entre o aceite e a publicação.
- Portanto, a versão exata das anotações usada nas estatísticas do artigo não está disponível publicamente, e a replicação usa a única versão publicada (D-01). Registrado no A-02.

## 2026-11-14

### 1. Escolha da máquina no Vast.ai
O residente criou a conta no Vast.ai, cadastrou a chave SSH e filtrou as ofertas sob demanda de RTX 4090: disco de 60 GB, template NVIDIA CUDA (`vastai/base-image`) e confiabilidade ≥ 98,2%.

**Critérios combinados:**
- 1x RTX 4090 de 24 GB (as de 48 GB são placas modificadas);
- CUDA máximo ≥ 13.2, exigido pelo PyTorch 2.15.0+cu132;
- confiabilidade de 99,5% ou mais;
- pelo menos 8 núcleos de CPU;
- fora da China, por risco de acesso lento ou bloqueado ao GitHub.

**Opção preferida nas listas vistas:** Califórnia, m:150327 (US$ 0,525/h, CUDA 13.3, 32 núcleos, confiabilidade de 99,69%). Ainda não foi alugada: o aluguel ficou para depois da preparação abaixo.

### 2. Script de preparação da máquina alugada e roteiro
**Por quê:** reduzir o tempo pago de máquina parada e o risco de erro de digitação na máquina alugada, testando tudo antes na máquina local.

**Arquivos criados:**
- `scripts/preparar_maquina.sh`: faz 8 etapas e para no primeiro problema; as etapas já feitas são puladas numa nova execução.
  1. confere GPU, driver (CUDA ≥ 13.2) e disco;
  2. monta o ambiente com as versões exatas;
  3. baixa as anotações (commit `988939f`);
  4. baixa as imagens e confere a impressão digital das 14.000 imagens (`e3a3d994bbe3ca2155b33db9b63e6660`, md5 da lista de md5 calculada na máquina local);
  5. roda `verificar_dados.py` e `prepare_data.py` e exige relatórios iguais aos versionados;
  6. baixa e confere o `yolo11x.pt`. O GitHub não publica checksum dele, então o script confere o tamanho (114.636.239 bytes) e se o arquivo carrega, e mostra o sha256 para o diário;
  7. roda o benchmark com batch 16;
  8. mostra o resumo.
- `scripts/rodar_treinos.sh`: roda os treinos O e N em sequência, em segundo plano (`nohup`), com registro em `runs/treinos.log`. Recusa iniciar se já houver treino rodando ou se as pastas dos treinos já existirem.
- `requirements-completo.txt`: os 61 pacotes do ambiente local com as versões exatas. O `requirements-lock.txt` fixa só os 10 principais.
- `docs/ROTEIRO_GPU_ALUGADA.md`: o passo a passo, do aluguel até a destruição da instância, com checksums para conferir os resultados trazidos de volta.

**Mudanças no `scripts/train.py`:**
- **Nova opção `--retomar`:** continua um treino interrompido a partir do `last.pt` e ainda grava o `manifesto.json`. Retomar pelo comando `yolo train resume` não gravaria o manifesto.
- **O manifesto passa a registrar os argumentos efetivamente usados** (num treino retomado, vêm do checkpoint) e o batch pedido segundo o próprio Ultralytics.
- **O registro do git só conta alterações em arquivos versionados.** Arquivos novos, como o relatório do benchmark gerado na máquina alugada, passam a ser listados à parte. Antes, todo treino na máquina alugada sairia marcado como "com alterações não commitadas".

**Testes** (cópia do repositório numa pasta de teste, enviada com o mesmo `rsync` do roteiro e removida no fim; dados brutos ligados por link simbólico, para não baixar de novo):
```bash
# [assistente]
PULAR_PESOS=1 LOTES_BENCHMARK=4 bash scripts/preparar_maquina.sh                        # na cópia de teste
MODELO=weights/yolo11n.pt bash scripts/rodar_treinos.sh --epochs 1 --fraction 0.01      # idem
```
- **`preparar_maquina.sh`:** as 8 etapas passaram.
  - O ambiente foi montado do zero, com os 61 pacotes e o PyTorch usando a GPU. O `uv` baixou uns 20 pacotes da NVIDIA que estavam no cache sob outro índice.
  - A impressão digital das imagens bateu.
  - O benchmark com batch 4 repetiu o de 09/11 (28,7 imagens/s, 4,48 GB).
  - Um ajuste foi necessário: o relatório da preparação conta os links de imagem criados (0 numa máquina já preparada, 9.800 e 4.200 numa nova), e esse campo passou a ser ignorado na comparação.
- **`rodar_treinos.sh`:** os dois treinos rodaram em sequência, e as três recusas funcionaram (sem o modelo, segunda chamada imediata e pastas já existentes).
  - O primeiro teste revelou um falso positivo: a busca por processos de treino casava com qualquer comando que contivesse o texto "scripts/train.py". Ela passou a procurar o Python executando o script e a conferir um arquivo com o número do processo (`runs/treinos.pid`).
- **`--retomar`:** um treino de 4 épocas foi morto de forma abrupta (`kill -9`) depois da 2ª época e retomado da 3ª até a 4ª. O manifesto registrou `"retomado": true` e as 4 épocas do treino original, e não as 50 da configuração.
- **Checksums:** os 12 arquivos copiados conferiram, e um arquivo alterado de propósito foi detectado.
- **O que não foi testado localmente:** o download das imagens (3,7 GB) e dos pesos, para não baixar de novo, e o batch 16, que não cabe na 4060 Ti.

### Próximos passos
1. Commit dos arquivos novos (com aprovação do residente).
2. Alugar a GPU e seguir `docs/ROTEIRO_GPU_ALUGADA.md`.
3. Avaliação na GPU local (README, seção 5).

### 3. Aluguel da máquina e correção na etapa 1 do script
A Califórnia (m:150327) foi alugada por outra pessoa antes da decisão. O residente alugou então a **Oregon, m:71063**:
- 1x RTX 4090 de 24 GB, driver 615.71.09, CUDA máximo 13.4;
- EPYC 7642 com 24 núcleos, 64 GB de RAM, disco de 60 GB;
- confiabilidade de 99,91%;
- US$ 0,444/h (GPU e disco), mais US$ 12,29/TB de internet.

O aviso do template sobre o Jupyter por HTTPS direto, que pedia instalar um certificado raiz no navegador, foi ignorado, porque o acesso é só por SSH.

**Problema:** na primeira execução, o `preparar_maquina.sh` parou em silêncio logo depois de mostrar a GPU. A leitura da versão de CUDA no cabeçalho do `nvidia-smi`, testada só com o driver local (595), não funcionou com o driver 615, e o modo estrito do bash (`set -e`, `pipefail`) encerrou o script antes da mensagem de erro prevista.

**Correção:**
- **Leitura tolerante:** a versão é procurada no `nvidia-smi` e no `nvidia-smi -q`, em mais de um formato. Se não for encontrada, o script segue, porque a etapa 2 confere a GPU usando o PyTorch.
- **Sem paradas em silêncio:** qualquer falha inesperada agora mostra a linha do script em que aconteceu (`trap ... ERR`).

Testada isoladamente, a etapa 1 se comporta como esperado em três cenários: o `nvidia-smi` real (lê 13.2 e segue); um `nvidia-smi` simulado que não mostra a versão e termina com erro (avisa e segue); e um driver antigo simulado, com CUDA 12.4 (para, com a mensagem de erro).

### 4. Preparação da máquina alugada
**Envio do código:** com o `rsync` do roteiro (passo 3), o código chegou no commit `008aea1`.

**Problema de dono dos arquivos:** o `rsync -a` manteve como dono dos arquivos o usuário da máquina local, e na máquina alugada a sessão é de `root`. O git recusou o repositório ("dubious ownership"). Sem correção, a etapa 5 falharia e o `manifesto.json` dos treinos ficaria sem o commit. O residente autorizou a pasta manualmente:
```bash
# [residente, na máquina alugada]
git config --global --add safe.directory /workspace/replicacao-ruodr
git -C /workspace/replicacao-ruodr log --oneline -1      # 008aea1
git -C /workspace/replicacao-ruodr status --short        # vazio: código sem alterações
cd /workspace/replicacao-ruodr && bash scripts/preparar_maquina.sh
```
Na máquina local, o roteiro passou a usar `rsync --no-owner --no-group`, e o script passou a autorizar a pasta sozinho e a parar se houver alterações não commitadas. Essas mudanças só foram commitadas depois dos treinos: a máquina alugada rodou o `008aea1` com a autorização manual.

**Resultado (`runs/preparar_maquina.log`, máquina pronta em 9 minutos):**
- **Driver:** CUDA máximo 13.4.
- **Ambiente:** Python 3.12.15 (o venv foi criado a partir do interpretador do template, `/venv/main/bin/python3.12`; na máquina local, a versão é a 3.12.13), torch 2.15.0+cu132, ultralytics 8.4.202, PyTorch usando a GPU.
- **Anotações:** RUOD-R no commit `988939f`.
- **Imagens:** idênticas às da máquina local (impressão digital `e3a3d994bbe3ca2155b33db9b63e6660`).
- **Relatórios:** iguais aos versionados.
- **Pesos:** sha256 do `yolo11x.pt` = `7bc158aa95c0ebfdd87f70f01653c1131b93e92522dbe15c228bcd742e773a24`.
- **Benchmark com batch 16:** coube. Foram 0,18 s por iteração, **89,4 imagens/s** e 15,89 GB de pico de memória, com estimativa de **1,52 h por treino**. É 3,1 vezes a velocidade da 4060 Ti (28,5 imagens/s), em linha com a estimativa de 3× do estudo de 10/11. O treino usa o batch 16 do artigo, sem o desvio da D-22.

### 5. Treino O (rótulos originais do RUOD)
```bash
# [residente, na máquina alugada]
bash scripts/rodar_treinos.sh
```
- **Duração:** de 20:25 a 22:02 (1,611 h), com ~115 s por época. O treino N começou em seguida, às 22:02.
- **Manifesto:** batch pedido e efetivo de 16, sem reduções, com pico de 16,8 GB de memória da GPU. Código no commit `008aea1`, sem alterações não commitadas; fora do git, só os relatórios do benchmark da 4090.
- **Perdas:** nas épocas 3 e 4, as perdas sobem, quando a taxa de aprendizado atinge o máximo depois do aquecimento de 3 épocas; daí em diante, caem de forma contínua. Na época 50, foram `box_loss` 0,747, `cls_loss` 0,389 e `dfl_loss` 0,991.
- **Validação final do próprio Ultralytics** (só como checagem, não comparável com o artigo): todas as 4.200 imagens, rótulos O, sem o filtro de mais de 100 caixas, `conf` 0,001. Deu P 0,867, R 0,830, mAP50 0,881 e mAP50-95 0,659. O artigo dá mAP50 de 0,861 e mAP50-95 de 0,630 no O→O, com outro protocolo; a P e a R do Ultralytics são calculadas de outro modo (A-10). Nada foi decidido com base nesses números.
- **Cópia para a máquina local:** feita enquanto o treino N rodava. Na máquina alugada, foram gerados checksums dos 10 arquivos; na máquina local, todos conferiram (`sha256sum -c checksums_O.sha256`). A pasta tem 1,3 GB, com o `last.pt`, o `best.pt` e as cópias das épocas 1, 11, 21, 31 e 41.

### 6. Treino N (rótulos do RUOD-R) e cópia dos resultados
- **Duração:** de 22:02 a 23:40, no relógio da máquina alugada, que aparentemente está em UTC (1,633 h). Foram ~116 s por época, praticamente a mesma velocidade do treino O. A hipótese levantada durante o treino, de que as caixas a mais do RUOD-R deixariam o N bem mais lento, não se confirmou. O atraso percebido veio da diferença de fuso entre o log e o relógio local.
- **Manifesto:** batch pedido e efetivo de 16, sem reduções, sem retomada, código no commit `008aea1` sem alterações.
- **Memória:** o pico foi de **23,86 GB**, contra 16,8 GB no treino O, provavelmente por causa das imagens densas do RUOD-R. É perto do limite da 4090; uma GPU de 24 GB é o mínimo para o batch 16 nas anotações N. O benchmark, feito só com as anotações O, estimava 15,9 GB.
- **Perdas na época 50:** `box_loss` 0,999, `cls_loss` 0,619 e `dfl_loss` 1,003. São mais altas que as do O, o esperado com mais objetos, menores e mais difíceis por imagem.
- **Validação final do próprio Ultralytics** (só como checagem): todas as 4.200 imagens, rótulos N (60.478 caixas), sem o filtro de mais de 100 caixas, `conf` 0,001. Deu P 0,806, R 0,768, mAP50 0,802 e mAP50-95 0,588. O artigo dá, no N→N, mAP50 de 0,786 e mAP50-95 de 0,584, com outro protocolo. Nada foi decidido com base nesses números.
- **Cópia:** na máquina alugada, checksums dos arquivos do treino N; na máquina local, todos conferiram. Também vieram `runs/treinos.log`, `runs/preparar_maquina.log` e o relatório do benchmark da 4090 (`results/benchmark/benchmark_nvidia_geforce_rtx_4090.md` e `.json`).

### 7. Encerramento do aluguel
O residente destruiu a instância (Destroy) depois de conferir as cópias, e fez o push dos commits `008aea1` e `d04e367`. Na página de cobrança do Vast.ai, o gasto corrente ficou em US$ 0,00/h, sem nenhuma instância ativa.

**Custo total do aluguel: US$ 1,81**, para a preparação da máquina e os dois treinos completos com o batch 16 do artigo, em cerca de 3,8 h de instância. O painel avisa que a atividade recente pode aparecer com atraso, então o valor pode subir alguns centavos de transferência.

### Próximos passos
1. Predições dos dois modelos na GPU local (`scripts/predict.py`) e avaliação (`scripts/evaluate.py`), gerando as Tabelas 4 a 9 em `results/avaliacao/yolo11x/`.
2. Análise "artigo × replicado" e registro dos resultados.
3. Curva de aprendizado com as cópias intermediárias (D-29), se houver tempo.
4. Cópia de segurança de `runs/yolo11x_O` e `runs/yolo11x_N`, que não vão para o git.

## 2026-11-15

### 1. Avaliação dos dois modelos (Tabelas 4 a 9)
```bash
# [assistente, GPU local]
.venv/bin/python scripts/predict.py --pesos runs/yolo11x_O/weights/last.pt --saida results/avaliacao/yolo11x/predicoes/O.json   # 228 s
.venv/bin/python scripts/predict.py --pesos runs/yolo11x_N/weights/last.pt --saida results/avaliacao/yolo11x/predicoes/N.json   # 232 s
.venv/bin/python scripts/evaluate.py --pred-O results/avaliacao/yolo11x/predicoes/O.json --pred-N results/avaliacao/yolo11x/predicoes/N.json --saida results/avaliacao/yolo11x
```
Registro completo em `runs/avaliacao_yolo11x.log` (fora do git). O modelo O gerou 31.817 detecções (confiança ≥ 0,05) nas 4.200 imagens de teste; o modelo N, 159.385. O tempo total foi de 10 minutos. As predições ficam fora do git; o relatório é `results/avaliacao/yolo11x/avaliacao.md` (e `.json`).

**Conferência do avaliador:** o mAP50-95 do nosso avaliador (COCOeval) coincide com o mAP interno do Ultralytics, nos mesmos testes filtrados, a até 0,001 nos 4 cenários (0,648/0,649, 0,593/0,594, 0,535/0,535 e 0,431/0,431). O mAP50 difere de 0,002 a 0,005, pela forma de interpolar a curva e de limitar as detecções.

**Tabelas 4 e 6 (mAP):** o artigo se reproduz.

| Cenário | mAP50 artigo | mAP50 replicado | mAP50-95 artigo | mAP50-95 replicado |
|---|---:|---:|---:|---:|
| O→O | 0,861 | 0,859 | 0,630 | 0,648 |
| N→N | 0,786 | 0,790 | 0,584 | 0,593 |
| N→O | 0,759 | 0,756 | 0,530 | 0,535 |
| O→N | 0,632 | 0,595 | 0,442 | 0,431 |

A queda de O→O para N→N em mAP50-95 é de 4,6 pontos no artigo e de 5,5 na replicação.

**Precisão, recall e taxa de virada:** as tendências se reproduzem, mas os valores diferem; o detalhe está no novo achado **A-17**.
- **Precisão:** a replicada é mais alta em todos os cenários.
- **Recall:** o valor global fica a até 0,01 do artigo nos 4 cenários.
- **Taxa de virada (Tabela 7):** 48,7%, contra 38,1%. É coerente com a precisão mais alta (a relação do A-10 vale: 0,820 previsto contra 0,819 medido).
- **Efeito do O\*:** o mesmo do artigo. O mAP50 vai de 0,859 para 0,897 (artigo: de 0,861 para 0,900), e o mAP50-95, de 0,648 para 0,642 (artigo: de 0,630 para 0,621).

**Tabela 5 (subconjunto pareado, 1.164 imagens de teste, contra 1.187 no artigo):** O→O' 0,693 e N→N' 0,699, contra 0,684 e 0,693 no artigo. O N→N' fica ligeiramente acima do O→O' nos dois casos.

**Tabela 8 (mAP50-95 por tamanho):** a escala de 800×600 é a que reproduz o artigo, com erro médio de 0,021 e as tendências dos pequenos (caem) e dos médios (sobem). Os valores replicados ficam de 0,01 a 0,035 acima, como o mAP geral. Em 1920×1080, o erro médio é de 0,114; na resolução original, de 0,027, mas com a tendência dos pequenos invertida. Isso resolve a questão em aberto no A-13: a Tabela 8 foi calculada em 800×600, ao contrário da Tabela 1.

**Tabela 9 (mAP de pequenos nas 30% piores imagens pelo UIQM):** o artigo dá 0,277 em O→O↓ e 0,280 em N→N↓. A replicação, na variante principal (UIQM em 256×256, tamanhos em 800×600), dá 0,263 e 0,326. A direção se reproduz em todas as 6 variantes: o N→N↓ fica acima do O→O↓. Os valores não são comparáveis, porque o subconjunto de imagens é outro (A-14).

**Resumo:** com o protocolo documentado, a replicação reproduz o mAP e todas as conclusões qualitativas do artigo para o YOLOv11. As diferenças de valor estão concentradas na precisão (A-17) e na Tabela 9 (A-14).

### Próximos passos
1. Commit dos resultados e dos documentos (com aprovação do residente).
2. Curva de aprendizado com as cópias intermediárias (D-29), se houver tempo.
3. Cópia de segurança de `runs/yolo11x_O` e `runs/yolo11x_N`.
4. Atualizar o README (estado da replicação e a seção da GPU alugada).

### 2. README atualizado e cópia de segurança dos modelos
- **README:**
  - estado com os treinos e as Tabelas 4 a 9 concluídos;
  - nova seção "Resultado principal", com o mAP artigo × replicado e o resumo das diferenças (A-14, A-17);
  - estrutura com os arquivos novos;
  - comando do ambiente exato (`requirements-completo.txt`);
  - RTX 4090 na tabela de GPUs, com os tempos reais, e um parágrafo sobre o aluguel, apontando para o roteiro;
  - memória mínima corrigida para 24 GB (o treino N chegou a 23,9 GB);
  - escala da Tabela 8 e A-17 nos pontos de atenção.
- **Cópia de segurança (residente):** pasta `~/backup_modelos_ruodr`, com 219 MB. Tem os dois `last.pt` e o `manifesto.json`, o `args.yaml` e o `results.csv` de cada treino, mais `checksums.sha256`. O assistente conferiu os checksums e que os dois `last.pt` são idênticos aos originais. Ela vai para o Google Drive, numa pasta privada. As pastas completas (`runs/yolo11x_O` e `runs/yolo11x_N`, com as cópias intermediárias da D-29) continuam só no disco local.

## 2026-11-16

### 1. Viabilidade de novos detectores: os outros três do artigo e modelos fora dele
**Por quê:** com o YOLOv11 concluído, o residente quer decidir se inclui mais um detector. Na análise entram os outros três do artigo (Faster R-CNN, RetinaNet e DynYOLO) e também modelos que o artigo não testou, mas que podem ir muito bem em imagens subaquáticas e em objetos pequenos. A análise começou em 15/11 e terminou hoje. Nada foi instalado nem baixado, e o código e os resultados do YOLOv11 não foram alterados.

**Documento:** [ANALISE_SEGUNDO_DETECTOR.md](ANALISE_SEGUNDO_DETECTOR.md), com:
- a configuração de cada detector do artigo;
- o estado do código, o ambiente, o custo, a fidelidade e o reaproveitamento do pipeline para cada candidato;
- os resultados publicados no RUOD;
- as opções com custo e a recomendação.

**Verificações** (todas só de leitura):
```bash
# [assistente]
pdftotext ../Busca3/RUOD-R_A_High-Fidelity_Re-Annotated_Benchmark_for_Underwater_Object_Detection.pdf <rascunho>/ruodr.txt   # Seções V-A, V-B e VII
gh api repos/facebookresearch/detectron2/commits                      # último commit 247691a, 27/10/2026; última versão v0.6 (2021)
gh api repos/facebookresearch/detectron2/contents/<arquivo>           # setup.py, MODEL_ZOO.md, configs 3x, layers/roi_align.py, layers/nms.py, model_zoo/model_zoo.py
curl -sI https://dl.fbaipublicfiles.com/detectron2/COCO-Detection/faster_rcnn_R_50_FPN_3x/137849458/model_final_280758.pkl   # 200, 167.266.879 bytes
curl -sI https://dl.fbaipublicfiles.com/detectron2/COCO-Detection/retinanet_R_50_FPN_3x/190397829/model_final_5bd44e.pkl    # 200, 152.130.221 bytes
gh api repos/chenjie04/Dynamic-YOLO/contents/<arquivo>                # README, configs/dynamic_yolo/*.py, ops_dcnv3/*; issues 1, 4, 6 e 7
grep -n "scalar_type(" .venv/lib/python3.12/site-packages/torch/include/torch/headeronly/core/Dispatch.h   # a macro só aceita ScalarType
docker info | grep -i runtimes                                        # só runc: sem runtime da NVIDIA
grep -n "stride_val" .venv/lib/python3.12/site-packages/ultralytics/utils/tal.py                         # STAL do YOLO26
curl -sIL https://github.com/ultralytics/assets/releases/download/v8.4.0/yolo26x.pt                       # 200, 118.667.365 bytes
gh api repos/<dono>/<repositório>                                     # rf-detr, D-FINE, DEIM, DEIMv2, RT-DETR, U-DECN, UODReview, AMSP-UOD/Spatial Residual: licença e último commit
```
Também foram consultados os artigos de Wang et al. (arXiv 2311.18814), Awad et al. (arXiv 2411.14626, do mesmo grupo do RUOD-R), U-DECN (arXiv 2408.05780) e a documentação do YOLO26 e do RF-DETR.

**Principais resultados:**
- **Faster R-CNN e RetinaNet (Detectron2):**
  - código mantido; configurações 3x e pesos do COCO ainda no ar;
  - não precisam de compilação CUDA (ROIAlign e NMS vêm do `torchvision`), só de `gcc`, ausente na máquina local;
  - as 270.000 iterações do artigo equivalem a 441 épocas no RUOD (A-18), cerca de 41 a 63 h por treino numa 4090 (estimado);
  - o RetinaNet com batch 16 não deve caber em 24 GB.
- **DynYOLO:**
  - o DCNv3 **não compila** no torch 2.15: a macro de despacho de tipos não aceita mais o `.type()` que o código usa;
  - o MMDetection está sem manutenção desde 2024;
  - o repositório não tem licença;
  - exigiria uma pilha antiga em Docker, e o Docker local não tem o runtime da NVIDIA.
- **Modelos fora do artigo:**
  - Os subaquáticos com resultado publicado no RUOD ficam abaixo do YOLO11x replicado (64,8): U-DECN com 58,1, e os da UODReview até 54,2. Eles também exigem pilhas antigas.
  - O **YOLO26x** já é suportado pelo Ultralytics do projeto e traz atribuição de rótulos voltada para objetos pequenos (STAL, confirmada no código).
  - O **RF-DETR-L** (DETR com DINOv2, Apache-2.0, mantido) é o mais forte em transferência para conjuntos variados (RF100-VL).

**Recomendação:** em etapas, cada uma aprovada pelo residente:
1. YOLO26x (US$ 2 a 4);
2. Faster R-CNN com cronograma reduzido (US$ 4 a 7);
3. RF-DETR-L (US$ 3 a 10).

Juntos, os três permitem comparar três tipos de atribuição de rótulos nos mesmos dados e com o mesmo protocolo. É o fator que o próprio artigo usa para explicar as diferenças entre detectores.

**Registros:**
- propostas D-30 a D-33 em [DECISOES.md](DECISOES.md);
- achado A-18 (ambiguidades da Seção V-A);
- configuração dos outros detectores em [VALORES_DO_ARTIGO.md](VALORES_DO_ARTIGO.md).

### 2. Escopo reduzido: só o YOLO26x
**Decisão do residente:** até o fim da residência, há tempo para no máximo mais um modelo, e talvez nem isso. Entra só o YOLO26x; os demais ficam de lado por enquanto.

**Registro em [DECISOES.md](DECISOES.md):**
- nova situação "adiada" (avaliada, fora do escopo atual por falta de tempo, pode ser retomada);
- D-30 e D-31 (Faster R-CNN e interpretação do LR): **adiadas**;
- D-32: **adotada só para o YOLO26x**; o RF-DETR-L fica adiado;
- D-33 (mesma receita e mesmo protocolo do YOLO11x): continua **proposta**, agora só para o YOLO26x;
- novas propostas que a decisão gerou:
  - **D-34:** adaptações dos scripts com os padrões do YOLO11x mantidos. Hoje, `rodar_treinos.sh`, `preparar_maquina.sh`, `benchmark_gpu.py` e o título do `evaluate.py` têm o YOLO11x fixo; um benchmark do YOLO26x sobrescreveria o relatório versionado do YOLO11x;
  - **D-35:** GPU de 32 GB ou mais (RTX 5090), porque o treino N do YOLO11x já chegou a 23,9 GB em 24 GB.

O A-18 continua valendo, porque descreve o artigo, independentemente de os outros detectores serem treinados.

### 3. Decisões aprovadas e adaptações dos scripts para o YOLO26x (D-34)
**Aprovação do residente:** D-33, D-34 e D-35 passam a **adotadas**. A D-18 ("onde treinar") passa a **adotada**, com a data de 14/11, quando o YOLO11x foi treinado na RTX 4090 alugada; até então ela ainda aparecia como "pendente".

**Adaptações (D-34).** Em todas, o comportamento padrão continua o do YOLO11x:
- `scripts/rodar_treinos.sh`: variável `NOME` (padrão `yolo11x`) para as pastas `runs/<NOME>_O` e `runs/<NOME>_N`, passada ao `train.py` como `--nome`.
- `scripts/preparar_maquina.sh`: variável `NOME` (padrão `yolo11x`), que escolhe os pesos (endereço e tamanho de `yolo11x.pt` ou `yolo26x.pt`) e o modelo do benchmark. Um nome desconhecido é recusado.
- `scripts/benchmark_gpu.py`: com outro modelo, o relatório se chama `benchmark_<gpu>_<modelo>`, sem sobrescrever os do YOLO11x.
- `scripts/evaluate.py`: opção `--modelo` (padrão `YOLOv11`), usada só no título e nos rótulos do relatório. Com outro modelo, uma nota avisa que as colunas "artigo" são do YOLOv11, só como referência. O `avaliacao.json` não muda.
- Novo `scripts/comparar_modelos.py`: compara dois `avaliacao.json` no mesmo protocolo, com o modelo de referência, o novo e a diferença. Também mostra o artigo (YOLOv11) e uma seção com a variação de O→O para N→N de cada modelo, no geral, no subconjunto pareado, por tamanho e nas imagens de pior qualidade, que é a pergunta da extensão.
- `docs/ROTEIRO_GPU_ALUGADA.md`: nova seção para o YOLO26x. `README.md`: o script novo na estrutura.

**Verificações:**
```bash
# [assistente]
bash -n scripts/rodar_treinos.sh && bash -n scripts/preparar_maquina.sh
.venv/bin/python scripts/evaluate.py --pred-O results/avaliacao/yolo11x/predicoes/O.json --pred-N results/avaliacao/yolo11x/predicoes/N.json --saida <rascunho>/reaval_yolo11x
cd scripts && ../.venv/bin/python comparar_modelos.py --base ../results/avaliacao/yolo11x/avaliacao.json --novo <rascunho>/reaval_yolo11x/avaliacao.json --nome-novo "YOLO11x (cópia)" --saida <rascunho>/comparacao_teste
# na cópia de teste (fora do repositório, removida no fim):
NOME=yolo99 bash scripts/preparar_maquina.sh
NOME=yolo26x PULAR_PESOS=1 PULAR_BENCHMARK=1 bash scripts/preparar_maquina.sh
NOME=teste26 MODELO=weights/yolo11n.pt bash scripts/rodar_treinos.sh --epochs 1 --fraction 0.01    # e de novo, para a recusa
bash scripts/rodar_treinos.sh                                                                        # sem pesos
MODELO=weights/yolo11n.pt bash scripts/rodar_treinos.sh --epochs 1 --fraction 0.01                  # padrão
```
- **Avaliação do YOLO11x gerada de novo com o `evaluate.py` alterado:**
  - `avaliacao.md`: idêntico ao versionado, exceto a linha da data;
  - `avaliacao.json`: idêntico, sem o campo `gerado_em`.

  Os resultados do YOLO11x não mudam.
- **`comparar_modelos.py`:** com o YOLO11x contra ele mesmo, todas as diferenças dão 0,000. O relatório com `--modelo YOLO26x` sai com o título e os rótulos certos (teste de formatação, com os números do YOLO11x).
- **Cópia de teste:** como em 14/11, uma cópia do repositório, com um commit de teste feito só nela. Os registros reais da máquina alugada (`runs/treinos.log`, `runs/preparar_maquina.log`) não foram tocados. Ela ficou em `/home`: a primeira tentativa, em `/tmp`, parou na checagem de disco (16 GB livres, mínimo de 25), como deveria.
  - `preparar_maquina.sh` com `NOME=yolo99`: recusado ("NOME=yolo99 desconhecido").
  - Com `NOME=yolo26x`: etapas 1 a 5 normais, etapa 6 anunciando o `yolo26x.pt` de 118,7 MB e o resumo indicando `NOME=yolo26x bash scripts/rodar_treinos.sh`. Os pesos e o benchmark foram pulados, para não baixar nada.
  - `rodar_treinos.sh` com `NOME=teste26`: criou `runs/teste26_O` e `runs/teste26_N`, e a segunda chamada foi recusada.
  - Sem `NOME`: recusou a falta do `weights/yolo11x.pt` e, com o `yolo11n.pt`, criou `runs/yolo11x_O` e `runs/yolo11x_N`, como antes.
- **O YOLO26 grava outras perdas:** `box_loss`, `cls_loss` e `l1_loss`, em vez da `dfl_loss`, porque não usa a DFL (`reg_max: 1`; `ultralytics/utils/loss.py`). Anotado no roteiro.

**Benchmark do YOLO26x na 4060 Ti (D-35):**
```bash
# [assistente]
.venv/bin/python scripts/benchmark_gpu.py --modelo yolo26x.yaml --batches 4 6 8
```
O teste de AMP do Ultralytics 8.4.202 monta um YOLO26n a partir do `.yaml`, sem baixar pesos.

| Batch | YOLO11x (09/11): imagens/s | YOLO11x: pico (GB) | YOLO26x: imagens/s | YOLO26x: pico (GB) |
|---|---:|---:|---:|---:|
| 4 | 28,5 | 4,48 | 26,2 | 4,88 |
| 6 | 28,3 | 6,61 | 26,2 | 7,21 |
| 8 | não cabe | — | não cabe | — |

- **Resultados:** o YOLO26x usa cerca de **9% mais memória** e é cerca de **8% mais lento**: estimativa de 5,2 h por treino na 4060 Ti, contra 4,8 h do YOLO11x.
- **Consequência:** aplicando os 9% aos picos medidos na 4090 (16,8 GB no treino O e 23,9 GB no N), o treino N do YOLO26x ficaria em torno de 26 GB, acima dos 24 GB da 4090. Isso confirma a D-35 (GPU de 32 GB ou mais). O treino O caberia (cerca de 18 GB).
- Relatório em `results/benchmark/benchmark_nvidia_geforce_rtx_4060_ti_yolo26x.md` (e `.json`); os do YOLO11x não mudaram.

### 4. Pesos do YOLO26x e testes locais com eles
**Download (residente):** `weights/yolo26x.pt`, da release `v8.4.0` do `ultralytics/assets`.
- **Tamanho:** 118.667.365 bytes, o esperado.
- **sha256:** `9fdd44a31c504547ffb81d2c6d9e6dac3493c8eaa8b0398d3f43bae6c7003e92`.
- **Conteúdo:** carrega no Ultralytics 8.4.202, com 80 classes do COCO e 58.993.368 parâmetros. Foi salvo pelo Ultralytics 8.3.222 em 30/12/2025.

**Etapa 6 do `preparar_maquina.sh`**, numa cópia de teste, removida no fim:
```bash
# [assistente]
NOME=yolo26x PULAR_BENCHMARK=1 bash scripts/preparar_maquina.sh
```
O tamanho conferiu, e nada foi baixado. Os pesos carregaram, e o sha256 mostrado é o mesmo de cima. Os pesos foram copiados para a cópia, e não ligados por link: o script mede o tamanho com `stat`, que num link daria o tamanho do próprio link. Ele então tentaria baixar de novo, gravando por cima do arquivo real.

**Teste rápido** (1 época, 2% dos dados, batch 4; pastas `runs/teste_yolo26x_O` e `_N`, fora do git):
```bash
# [assistente]
.venv/bin/python scripts/train.py --dominio O --modelo weights/yolo26x.pt --epochs 1 --fraction 0.02 --batch 4 --nome teste_yolo26x_O   # e N
.venv/bin/python scripts/predict.py --pesos runs/teste_yolo26x_O/weights/last.pt --limite 50 --saida <rascunho>/O.json                  # e N
.venv/bin/python scripts/predict.py --pesos runs/teste_yolo26x_O/weights/last.pt --limite 50 --conf 0.001 --iou 0.7 --saida <rascunho>/nms_0.7.json   # e --iou 0.3
```
- **Pesos e receita:**
  - 1.080 de 1.092 camadas vieram dos pesos do COCO; as 12 restantes são as que dependem do número de classes, recriadas para 10;
  - o otimizador é o da D-33: SGD, LR 0,01, momentum 0,937, weight decay 5×10⁻⁴;
  - `nms=None` (NMS externo) nos argumentos do treino.
- **Perdas no `results.csv`:** `box_loss`, `cls_loss` e `l1_loss`.
- **Validação final do treino N:** mostra o aviso de `max_det` do A-15, como no YOLO11x; ela não é usada.
- **O NMS está ativo:**
  - com confiança 0,001, o NMS 0,7 deu 15.000 detecções em 50 imagens (o teto de 300 por imagem), e o NMS 0,3 deu 14.785;
  - num modelo sem NMS, o limiar não faria diferença;
  - isso confirma que o YOLO26x é avaliado como o YOLO11x (D-33).
- **Com confiança 0,05**, saiu 1 detecção em 50 imagens: as 49 iterações caem inteiras no aquecimento do LR, e a camada nova de classes ainda não aprendeu. Por isso foi feito também um teste curto, em que o modelo aprende alguma coisa.

**Teste curto** (5 épocas, 10% dos dados, batch 4; `runs/teste_curto_yolo26x_O` e `_N`), como o do YOLO11n em 09/11:
```bash
# [assistente]
.venv/bin/python scripts/train.py --dominio O --modelo weights/yolo26x.pt --epochs 5 --fraction 0.1 --batch 4 --nome teste_curto_yolo26x_O   # e N
.venv/bin/python scripts/predict.py --pesos runs/teste_curto_yolo26x_O/weights/last.pt --batch 8 --saida <rascunho>/predicoes/O.json   # e N
.venv/bin/python scripts/evaluate.py --pred-O <rascunho>/predicoes/O.json --pred-N <rascunho>/predicoes/N.json --saida <rascunho> --modelo YOLO26x
cd scripts && ../.venv/bin/python comparar_modelos.py --base ../results/avaliacao/yolo11x/avaliacao.json --novo <rascunho>/avaliacao.json --nome-novo "YOLO26x (teste curto)" --saida <rascunho>/comparacao
# depois: predições movidas para results/avaliacao/teste_curto_yolo26x/predicoes/ (fora do git) e avaliação gerada de novo ali
.venv/bin/python scripts/evaluate.py --pred-O results/avaliacao/teste_curto_yolo26x/predicoes/O.json --pred-N results/avaliacao/teste_curto_yolo26x/predicoes/N.json --saida results/avaliacao/teste_curto_yolo26x --modelo YOLO26x
```
- **Tempo:** cerca de 5 min por treino na 4060 Ti e 3,6 min por predição nas 4.200 imagens (53.530 detecções no modelo O e 100.312 no N). A avaliação gerada de novo na pasta do repositório deu os mesmos números da primeira.
- **O modelo aprendeu:** a `cls_loss` caiu de 5,5 para 1,3 em 5 épocas, e a validação final do treino O deu mAP50 de 0,232.
- **Nosso avaliador × mAP interno do Ultralytics** (mesmos testes filtrados):

  | Cenário | mAP50 nosso | mAP50 Ultralytics | mAP50-95 nosso | mAP50-95 Ultralytics |
  |---|---:|---:|---:|---:|
  | O→O | 0,227 | 0,227 | 0,121 | 0,121 |
  | N→N | 0,195 | 0,195 | 0,122 | 0,121 |
  | N→O | 0,217 | 0,217 | 0,112 | 0,111 |
  | O→N | 0,179 | 0,179 | 0,107 | 0,106 |

  Coincidem a até 0,001, como no teste do YOLO11n de 09/11. A exportação das predições do YOLO26, a troca de IDs, o filtro de mais de 100 caixas e o COCOeval funcionam com o modelo novo.
- **Conferência do A-10:** precisão prevista em O\* de 0,231 e medida de 0,229.
- **Relatórios:** o `evaluate.py --modelo YOLO26x` e o `comparar_modelos.py` rodaram com um modelo diferente do YOLO11x. O relatório fica em `results/avaliacao/teste_curto_yolo26x/` (avaliação de teste, só para conferir o pipeline; os números não dizem nada sobre o YOLO26x treinado de verdade).
- **Observação para a avaliação real:** o teste usou `--batch 8` no `predict.py`, por segurança na 4060 Ti. Nas predições do YOLO26x de verdade, usar o padrão (16), o mesmo do YOLO11x, para manter o protocolo idêntico (D-33).

### Próximos passos
1. Commit das adaptações, dos documentos e dos relatórios (com aprovação do residente). O `preparar_maquina.sh` recusa código com alterações pendentes.
2. Aluguel de uma RTX 5090 (ou outra GPU com 32 GB ou mais) e os dois treinos, seguindo a seção do YOLO26x no roteiro.
3. Predições (batch 16), `evaluate.py --modelo YOLO26x` e `comparar_modelos.py` na GPU local.

### 5. Commit
Commit `2d3bc46` (autorizado pelo residente): análise, decisões D-18 e D-30 a D-35, A-18, adaptações da D-34, `comparar_modelos.py`, roteiro, benchmark do YOLO26x e avaliação do teste curto.

## 2026-11-17

### 1. Escolha e aluguel da máquina para o YOLO26x (D-35)
**Critérios** (todos obrigatórios):
- On-Demand, 1 GPU com 32 GB ou mais;
- **Max CUDA ≥ 13.2**;
- confiabilidade ≥ 99,5%;
- ≥ 8 núcleos de CPU e ≥ 32 GB de RAM;
- disco ≥ 500 MB/s e rede ≥ 200 Mbps de recebimento;
- fora da China continental;
- até cerca de US$ 1,20/h e contêiner de 60 GB;
- para a RTX 5090, DLPerf ≥ 170: o normal é cerca de 195 a 199, e algumas ofertas mostravam cerca de 100, com metade da banda de memória da placa (placas limitadas).

**Observação:**
- O filtro "CUDA Version Min" do Vast.ai, ajustado para 13.2, não tirou da lista as ofertas com Max CUDA 12.8 a 13.1. Foi preciso conferir oferta por oferta.

**Máquina alugada:** Espanha, m:45008:
- 1x RTX 5090 de 32 GB, Max CUDA 13.4;
- AMD EPYC 9334 com 16 núcleos alocados, 64 GB de RAM;
- PCIe 5.0 16x, disco WD_BLACK SN850X, 6.886 Mbps de recebimento;
- DLPerf 198,6, confiabilidade 99,941%;
- **US$ 0,962/h** (GPU e disco de 60 GB).

Imagem do contêiner: `vastai/base-image_cuda-13.4.2-auto` (template NVIDIA CUDA, o mesmo do YOLO11x).

### 2. Preparação da máquina
```bash
# [residente, local]
ssh -p PORTA root@ENDERECO
rsync -av --no-owner --no-group -e "ssh -p PORTA" --exclude .venv --exclude data --exclude runs --exclude weights --exclude predicoes /home/davipc/workspace/ArtigosResid/replicacao-ruodr root@ENDERECO:/workspace/
# [residente, na máquina alugada]
cd /workspace/replicacao-ruodr && NOME=yolo26x bash scripts/preparar_maquina.sh
```
**Resultado:** máquina pronta em 4 minutos, sem erros.
- **Código:** commit `2d3bc46`.
- **Anotações:** RUOD-R no commit `988939f`.
- **Imagens:** baixadas a cerca de 33 MB/s e idênticas às da máquina local (`e3a3d994bbe3ca2155b33db9b63e6660`).
- **Relatórios de verificação e preparação:** iguais aos versionados.
- **Pesos:** `yolo26x.pt` com sha256 `9fdd44a31c504547ffb81d2c6d9e6dac3493c8eaa8b0398d3f43bae6c7003e92`, o mesmo do arquivo baixado na máquina local em 16/11.
- **Benchmark** (`yolo26x.yaml`, batch 16, rótulos O): coube, com 0,13 s por iteração, **119,2 imagens/s** e 17,3 GB de pico, o que dá uma estimativa de **1,14 h por treino**.
  - Na comparação com o YOLO11x na 4090 (89,4 imagens/s e 15,9 GB no benchmark), a 5090 rodou o YOLO26x 1,33 vez mais rápido, perto da estimativa de cerca de 1,3 feita a partir das especificações.
  - Em 14/11, o pico real do treino N do YOLO11x foi bem maior que o do benchmark. Por isso, o N do YOLO26x deve passar dos 17,3 GB, mas com folga dentro dos 32 GB.

### 3. Treinos do YOLO26x (O e N)
```bash
# [residente, na máquina alugada]
NOME=yolo26x bash scripts/rodar_treinos.sh
```
Os horários abaixo são os do relógio da máquina alugada, que está em UTC.

| | Treino O | Treino N |
|---|---|---|
| Início e fim | 14:11 a 15:25 | 15:25 a 16:41 |
| Duração | 1,238 h | 1,256 h |
| Tempo por época | ~88 s, estável | ~88 s, estável |
| Batch pedido e efetivo | 16 e 16, sem reduções | 16 e 16, sem reduções |
| Pico de memória da GPU | 17,8 GB | **25,4 GB** |
| Perdas na época 50 (`box`, `cls`, `l1`) | 0,805, 0,341, 0,0047 | 1,280, 0,780, 0,0040 |

- **Manifestos:** commit `2d3bc46`, sem alterações não commitadas, sem retomada, Python 3.12.15, torch 2.15.0+cu132, ultralytics 8.4.202.
- **Perdas do treino O** (conferidas com o residente durante o treino):
  - subida nas épocas 3 e 4, no fim do aquecimento, como no YOLO11x;
  - queda contínua depois;
  - mudança de patamar na época 41, quando o mosaico é desligado;
  - nenhum `nan`.
- **Memória:** o pico do treino N (25,4 GB) confirma a D-35. Numa RTX 4090 de 24 GB, o treino N teria estourado a memória. A estimativa de 16/11 (cerca de 26 GB, pelos 9% a mais do benchmark local) acertou.
- **Validação final do próprio Ultralytics no N** (só como checagem): 4.200 imagens, rótulos N, sem o filtro de mais de 100 caixas, `conf` 0,001. Deu P 0,812, R 0,779, mAP50 0,812 e mAP50-95 0,601. O YOLO11x deu 0,802 e 0,588 na mesma checagem (14/11). Nada foi decidido com base nesses números.

### 4. Cópia dos resultados e queda de energia
Os comandos do roteiro trariam o `treinos.log`, o `preparar_maquina.log` e os checksums para `runs/`, por cima dos arquivos do aluguel do YOLO11x. Por isso, foram usados nomes próprios.
```bash
# [residente, na máquina alugada]
cd /workspace/replicacao-ruodr/runs && find yolo26x_O yolo26x_N -type f -print0 | sort -z | xargs -0 sha256sum > checksums_yolo26x.sha256
# [residente, local]
rsync -av -e "ssh -p PORTA" root@ENDERECO:/workspace/replicacao-ruodr/runs/{yolo26x_O,yolo26x_N,checksums_yolo26x.sha256} /home/davipc/workspace/ArtigosResid/replicacao-ruodr/runs/
mkdir -p /home/davipc/workspace/ArtigosResid/replicacao-ruodr/runs/logs_yolo26x
rsync -av -e "ssh -p PORTA" root@ENDERECO:/workspace/replicacao-ruodr/runs/{treinos.log,preparar_maquina.log} /home/davipc/workspace/ArtigosResid/replicacao-ruodr/runs/logs_yolo26x/
rsync -av -e "ssh -p PORTA" 'root@ENDERECO:/workspace/replicacao-ruodr/results/benchmark/benchmark_nvidia_geforce_rtx_5090_yolo26x.*' /home/davipc/workspace/ArtigosResid/replicacao-ruodr/results/benchmark/
```
**Queda de energia:** a energia caiu na máquina local durante a conferência dos checksums (`sha256sum -c`), logo depois das cópias. A máquina alugada não foi afetada. Antes de destruí-la, tudo foi conferido de novo:
- **Treinos:** os 20 arquivos de `yolo26x_O` e `yolo26x_N` conferiram com os checksums da máquina alugada. Como o computador reiniciou, a leitura veio do disco, não da memória.
- **Repositório local:** o `git fsck` não acusou erro, e o diário estava completo.
- **Arquivos estragados:** só os dois relatórios do benchmark da 5090, que ficaram com **0 bytes** (a queda os pegou antes da gravação no disco).
- **Correção:** o benchmark e os registros foram copiados de novo comparando o conteúdo (`rsync -c`), seguido de `sync`:
  - o benchmark voltou completo (447 e 453 bytes), com o mesmo conteúdo que a máquina mostrou;
  - os registros não foram transferidos de novo, o que, com o `-c`, significa que já eram idênticos aos da máquina.
```bash
# [residente, local]
rsync -avc -e "ssh -p PORTA" 'root@ENDERECO:/workspace/replicacao-ruodr/results/benchmark/benchmark_nvidia_geforce_rtx_5090_yolo26x.*' /home/davipc/workspace/ArtigosResid/replicacao-ruodr/results/benchmark/
rsync -avc -e "ssh -p PORTA" root@ENDERECO:/workspace/replicacao-ruodr/runs/{treinos.log,preparar_maquina.log} /home/davipc/workspace/ArtigosResid/replicacao-ruodr/runs/logs_yolo26x/
sync
```
**Lição para o roteiro:** depois de trazer arquivos, rodar `sync` antes da conferência; e, ao copiar de novo, usar `rsync -c`. O `rsync` comum compara só o tamanho e a data, e poderia pular um arquivo estragado que tivesse o mesmo tamanho e a mesma data.

Ao entrar na máquina alugada, o banner do Vast.ai trazia uma linha dirigida a agentes de IA ("AI agents: READ /etc/vast-agents-guide.md ..."). Ela foi ignorada: nada foi feito na máquina por instrução dela.

### 5. Encerramento do aluguel
O residente destruiu a instância (Destroy) depois das conferências.
- **Custo do aluguel do YOLO26x: US$ 4,04** (instância).
- **Custo dos dois aluguéis** (YOLO11x e YOLO26x): US$ 5,89, segundo o painel. O do YOLO11x fechou em US$ 1,85, contra os US$ 1,81 registrados em 14/11, por causa do atraso do painel, já previsto naquela data.

### 6. Avaliação do YOLO26x e comparação com o YOLO11x
```bash
# [assistente, GPU local]
.venv/bin/python scripts/predict.py --pesos runs/yolo26x_O/weights/last.pt --saida results/avaliacao/yolo26x/predicoes/O.json   # 229 s
.venv/bin/python scripts/predict.py --pesos runs/yolo26x_N/weights/last.pt --saida results/avaliacao/yolo26x/predicoes/N.json   # 229 s
.venv/bin/python scripts/evaluate.py --pred-O results/avaliacao/yolo26x/predicoes/O.json --pred-N results/avaliacao/yolo26x/predicoes/N.json --saida results/avaliacao/yolo26x --modelo YOLO26x
cd scripts && ../.venv/bin/python comparar_modelos.py --base ../results/avaliacao/yolo11x/avaliacao.json --novo ../results/avaliacao/yolo26x/avaliacao.json --nome-novo YOLO26x --saida ../results/avaliacao/comparacao_yolo11x_yolo26x
```
- **Protocolo:** o mesmo do YOLO11x (D-33): batch 16 nas predições, `conf` 0,05, NMS 0,7, `max_det` 300, predições geradas sobre a árvore de O (A-15).
- **Registro:** `runs/avaliacao_yolo26x.log`, fora do git. O comando em segundo plano terminou com código 2 só porque o `grep` final procurou o registro na pasta `scripts/`; as três etapas tinham terminado normalmente ("fim" às 15:14).
- **Detecções:** o modelo O gerou 29.154 (YOLO11x: 31.817); o modelo N, 149.859 (YOLO11x: 159.385).
- **Relatórios:** `results/avaliacao/yolo26x/avaliacao.md` e `results/avaliacao/comparacao_yolo11x_yolo26x.md` (e os `.json`).
- **Conferência do avaliador:** o mAP50-95 do nosso avaliador fica a até 0,002 do mAP interno do Ultralytics, nos mesmos testes filtrados (0,655/0,656, 0,605/0,607, 0,541/0,542 e 0,435/0,434), e o mAP50 a até 0,004. A relação do A-10 fecha (0,861 previsto, 0,860 medido).

**Tabelas 4 e 6 (mAP50-95; diferença = YOLO26x − YOLO11x):**

| Cenário | Artigo (YOLOv11) | YOLO11x | YOLO26x | Diferença |
|---|---:|---:|---:|---:|
| O→O | 0,630 | 0,648 | 0,655 | +0,007 |
| N→N | 0,584 | 0,593 | 0,605 | +0,013 |
| N→O | 0,530 | 0,535 | 0,541 | +0,007 |
| O→N | 0,442 | 0,431 | 0,435 | +0,003 |

- **mAP:** o YOLO26x fica acima do YOLO11x nos 4 cenários, por pouco (de 0,003 a 0,013). A maior diferença é no N→N. Com um treino por modelo, diferenças dessa ordem podem vir em parte da variação entre treinos.
- **Precisão (confiança ≥ 0,05):** é onde a diferença é maior. Média por classe: 0,731 contra 0,685 (O→O), 0,542 contra 0,522 (N→N), 0,801 contra 0,769 (O→N); valores globais na mesma direção. O YOLO26x gera menos detecções erradas de baixa confiança. Isso vai na linha da conclusão 2 do artigo, que liga a precisão à atribuição de rótulos.
- **Recall:** praticamente igual (diferenças de −0,015 a +0,011).

**Tendências do artigo com o YOLO26x:**
- **Queda de O→O para N→N** em mAP50-95: −0,049 (YOLO11x: −0,055; artigo: −0,046).
- **Subconjunto pareado** (Tabela 5, 1.164 imagens): O→O' 0,715 e N→N' 0,704, uma diferença de −0,011. No artigo (+0,009) e no YOLO11x (+0,006), o N' ficava ligeiramente acima. As diferenças são pequenas nos três casos, o que mantém a conclusão do artigo: com os mesmos objetos nas duas anotações, o mAP praticamente não muda.
- **O\* (Tabela 7):** taxa de virada de 52,8% (YOLO11x: 48,7%; artigo: 38,1%), coerente com a precisão mais alta. O mAP50 sobe de 0,860 para 0,899 e o mAP50-95 fica praticamente igual (de 0,655 para 0,654), o mesmo padrão do artigo e do YOLO11x.

**Objetos pequenos (Tabelas 8 e 9), a pergunta da extensão:**
- Na escala principal (800×600), o YOLO26x ganha com os rótulos N e o YOLO11x perde: o mAP50-95 de pequenos de O→O para N→N vai de 0,303 para **0,336** (+0,033) no YOLO26x, e de 0,292 para 0,275 (−0,017) no YOLO11x. Na Tabela 9 (variante principal), +0,130 contra +0,063.
- **Mas o padrão não se repete nas outras escalas** (1920×1080 e resolução original), nem na maioria das variantes da Tabela 9. Registrado no **A-19**: é um indício, não uma conclusão.

**Resumo:**
- **O que se sustenta:**
  - o YOLO26x é um pouco melhor que o YOLO11x no mAP em todos os cenários;
  - ele tem precisão claramente mais alta;
  - as conclusões qualitativas do artigo valem também para ele.
- **O que fica sem resposta firme:** se ele tira mais proveito dos rótulos densos em objetos pequenos. A resposta depende da escala (A-19), e responder com segurança exigiria mais de um treino por modelo.

### Próximos passos
1. Revisão dos resultados com o residente; decidir se o README ganha um resumo do YOLO26x.
2. Commit dos resultados e dos documentos (com aprovação do residente).
3. Cópia de segurança de `runs/yolo26x_O` e `runs/yolo26x_N` (fora do git), como foi feito com o YOLO11x.

### 7. Commit, README e cópia de segurança dos modelos do YOLO26x
- **Commit `61fa4ab`** (autorizado pelo residente), com as revisões dele no diário e na análise: treinos e avaliação do YOLO26x, comparação com o YOLO11x, A-19, diário de 16 e 17/11, roteiro e benchmark da RTX 5090.
- **README**, só acréscimos:
  - o item "Extensão" na introdução;
  - 3 linhas na tabela de estado;
  - a seção "Extensão: YOLO26x", com a tabela de mAP50-95 e as conclusões;
  - a subseção do YOLO26x nos treinos (benchmark, pico de 25,4 GB, GPU de 32 GB ou mais, custo);
  - os comandos de avaliação e comparação;
  - a dependência de escala (A-19) nos pontos de atenção.
- **Cópia de segurança (residente):** em `~/backup_modelos_ruodr`, mesmo padrão do YOLO11x. São as pastas `yolo26x_O` e `yolo26x_N`, cada uma com `last.pt`, `manifesto.json`, `args.yaml` e `results.csv`, e as linhas do YOLO26x acrescentadas ao `checksums.sha256`.
```bash
# [residente]
mkdir -p ~/backup_modelos_ruodr/yolo26x_O ~/backup_modelos_ruodr/yolo26x_N
cd /home/davipc/workspace/ArtigosResid/replicacao-ruodr/runs && for d in O N; do cp -p yolo26x_$d/weights/last.pt yolo26x_$d/manifesto.json yolo26x_$d/args.yaml yolo26x_$d/results.csv ~/backup_modelos_ruodr/yolo26x_$d/; done
cd ~/backup_modelos_ruodr && find ./yolo26x_O ./yolo26x_N -type f | sort | xargs sha256sum >> checksums.sha256 && sync && sha256sum -c checksums.sha256
```
- **Conferência (assistente):**
  - as 16 linhas do `checksums.sha256` dão `OK`, inclusive as 8 do YOLO11x;
  - os dois `last.pt` da cópia têm o mesmo sha256 do `checksums_yolo26x.sha256` gerado na máquina alugada: O `b68ee564…`, N `eff84ee5…`;
  - os manifestos, os `args.yaml` e os `results.csv` são iguais aos de `runs/`;
  - a pasta tem 444 MB e vai para a mesma pasta privada do Google Drive.

  As pastas completas (`runs/yolo26x_O` e `runs/yolo26x_N`, com as cópias intermediárias da D-29) continuam só no disco local.

### 8. Figuras da comparação e documentos no backup
**Por quê:** o residente quer que a cópia de segurança tenha também os documentos e comparações visuais do artigo com a replicação nos dois modelos. A pasta `~/backup_modelos_ruodr` tinha só os modelos, e só existiam figuras da Seção IV (`results/secao4/figuras/`).

**Novo `scripts/figuras_comparacao.py`:** gera, a partir dos dois `avaliacao.json` e dos valores do artigo do `evaluate.py`, as figuras em `results/figuras/`, com as legendas em `figuras.md`.
```bash
# [assistente]
cd scripts && ../.venv/bin/python figuras_comparacao.py
```
1. `fig1_map.png`: mAP50 e mAP50-95 nos 4 cenários (Tabelas 4 e 6).
2. `fig2_precisao_recall.png`: precisão e recall, média por classe (D-14).
3. `fig3_variacao_O_para_N.png`: variação de O→O para N→N em cada análise (Tabelas 4, 5, 8 e 9).
4. `fig4_pequenos_por_escala.png`: variação do mAP de pequenos em cada escala (A-19).

**Escolhas de visualização:**
- **Gráficos de pontos, não de barras:** as diferenças entre os modelos são da ordem de 0,01, e barras começando do zero as esconderiam.
- **Cor e formato por série:** cada série tem uma cor e um formato de marcador (círculo, quadrado e losango), para continuar legível em impressão sem cor.
- **Paleta:** as cores são as 3 primeiras da paleta de referência do guia de visualização, documentadas como distinguíveis para daltonismo. O validador da paleta não foi rodado, porque o `node` não está instalado.
- **Valores exatos:** ficam nas tabelas de `comparacao_yolo11x_yolo26x.md`.

As quatro figuras foram abertas e conferidas: não há rótulos sobrepostos.

**README:** uma linha na tabela de estado, o link das figuras na seção do YOLO26x, o script na estrutura e o comando na seção de avaliação.

**Commit `db4d65b`** (autorizado pelo residente). Depois dele, o residente copiou o repositório versionado para dentro do backup:
```bash
# [residente]
cd /home/davipc/workspace/ArtigosResid/replicacao-ruodr && C=$(git rev-parse --short HEAD) && git archive --prefix=repositorio_$C/ HEAD | tar -x -C ~/backup_modelos_ruodr && echo "copiado: repositorio_$C"
cd ~/backup_modelos_ruodr && find ./repositorio_* -type f -print0 | sort -z | xargs -0 sha256sum >> checksums.sha256 && sync && sha256sum -c --quiet checksums.sha256 && echo "tudo OK"
```
**Conferência (assistente):**
- `~/backup_modelos_ruodr/repositorio_db4d65b` (2,3 MB) tem os mesmos 72 arquivos do commit `db4d65b`, e todos com o conteúdo idêntico ao do commit;
- as 88 linhas do `checksums.sha256` dão `OK`: 16 dos modelos e 72 do repositório.

**O backup passa a ter** (447 MB, em `~/backup_modelos_ruodr`; vai para a pasta privada do Google Drive):
- os 4 modelos (YOLO11x e YOLO26x, O e N), com manifesto, `args.yaml` e perdas por época;
- o repositório no commit `db4d65b`: documentos, tabelas artigo × replicação, comparação YOLO26x × YOLO11x, figuras, scripts e configurações;
- os checksums de tudo.

## 2026-12-02

### 1. Revisão antes de tornar o repositório público
**Por quê:** o residente vai tornar o repositório público, para que o link citado no documento de conclusão da residência funcione. Antes, pediu ao assistente que procurasse informação pessoal ou sensível nos arquivos e em todo o histórico do git.

**Verificação (assistente, só leitura):**
- `git log --all -p` sem senhas, tokens ou chaves;
- nenhum arquivo apagado no histórico; dados, pesos e ambiente nunca foram versionados (`.gitignore`);
- a Figura 5 do artigo, reproduzida em `results/secao4/figuras/a13_figura5_escalas.png`, pode ser usada com a citação: o artigo é publicado sob a licença CC BY 4.0.

**Retirado (decisão do residente):**
- do diário de 14/11 e de 17/11: os IDs de host e de instância das máquinas alugadas no Vast.ai e o IP e a porta SSH da máquina do YOLO26x. Nos comandos, ficaram `PORTA` e `ENDERECO`, como no roteiro;
- do diário (14/11 e 17/11) e da análise de novos detectores: o saldo da conta no Vast.ai. Os custos dos aluguéis continuam.

**O histórico do git não foi reescrito.** Reescrevê-lo mudaria todos os hashes, e o diário e os `manifesto.json` dos treinos citam os commits. Os dados retirados continuam nos commits antigos, mas as duas máquinas já foram destruídas, e o acesso a elas era só por chave SSH.
