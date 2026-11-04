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

### 1. Leitura do plano e extração das tabelas do artigo
**Por quê:** as Tabelas 1 a 9 do PDF são imagens, então o `pdftotext` não traz os valores. É preciso renderizar as páginas.

```bash
# [assistente], a partir de ArtigosResid/
pdftotext -layout Busca3/RUOD-R_A_High-Fidelity_Re-Annotated_Benchmark_for_Underwater_Object_Detection.pdf <scratch>/ruodr.txt
pdftoppm -r 130 -png -f 6 -l 13 Busca3/RUOD-R_...pdf <scratch>/p        # páginas 6–13
pdftoppm -r 400 -png -f 8 -l 8 -x 1650 -y 3480 -W 1350 -H 200 ... <scratch>/t2   # recorte da Tabela 2
pdftoppm -r 300 -png -f 14 -l 14 -x 120 -y 280 -W 1400 -H 1300 ... <scratch>/t89 # Tabelas 8 e 9
```
**Resultado:** valores transcritos em [VALORES_DO_ARTIGO.md](VALORES_DO_ARTIGO.md). Achados A-01 (erro do plano no recall), A-02 (totais divergentes no próprio artigo), A-09 e A-10 (inferências sobre o método).

### 2. Levantamento das fontes de dados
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

### 3. Downloads e ambiente (feitos pelo residente)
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

### 4. Avaliação dos recursos computacionais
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

### 5. Instalação do PyTorch com CUDA e o problema de DNS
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

### 6. Verificações iniciais dos dados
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

### 7. Estrutura do projeto
```bash
# [assistente]
mkdir -p scripts configs results
# .gitignore: data/, .venv/, weights/, runs/, results/**/predictions/, caches
uv pip freeze --python .venv | grep -E "^(torch|...)==" > requirements-lock.txt
git init
```
**Por quê:** versionar scripts, configs, documentos e resultados pequenos; deixar dados e pesos fora do git (D-25). Os commits são feitos em nome do residente e ficam só na máquina local, sem repositório remoto. Por pedido do residente, as mensagens não levam a linha de coautoria do assistente.

**Pedido do residente:** registrar tudo, com comandos e justificativas, porque o trabalho integra o TCC. Por isso foram criados este diário e os documentos `DECISOES.md`, `ACHADOS.md` e `VALORES_DO_ARTIGO.md`.

### Próximos passos
1. `scripts/verificar_dados.py`: reproduzir as verificações da entrada 6.
2. `scripts/prepare_data.py`: árvores `data/ruod/` e `data/ruodr/` com links e rótulos YOLO (D-03, D-07), validados contra o YOLO.zip dos autores.
3. `scripts/secao4.py`: replicar a Seção IV e gerar a tabela "reportado × replicado".
4. Scripts de avaliação, UIQM e teste rápido na GPU local.
5. README com as instruções dos 2 treinos.
