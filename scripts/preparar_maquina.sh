#!/usr/bin/env bash
# Prepara uma máquina nova (GPU alugada) para os treinos do YOLO11x: confere GPU, driver e disco, monta o ambiente com
# as versões exatas do projeto, baixa e confere anotações, imagens e pesos, prepara as árvores do Ultralytics e mede a
# GPU (benchmark). Roteiro completo: docs/ROTEIRO_GPU_ALUGADA.md.
#
# Uso, na raiz do repositório:  bash scripts/preparar_maquina.sh
#                               NOME=yolo26x bash scripts/preparar_maquina.sh      (outro modelo do Ultralytics, D-34)
# Cada etapa é pulada se já estiver feita; depois de uma falha, basta rodar de novo. Registro em runs/preparar_maquina.log.
# Variáveis opcionais: NOME (padrão yolo11x; define os pesos baixados e o modelo do benchmark) e, nos testes locais,
# LOTES_BENCHMARK (padrão "16"), PULAR_PESOS=1, PULAR_BENCHMARK=1.

set -Eeuo pipefail
trap 'echo; echo "ERRO: um comando falhou na linha $LINENO de scripts/preparar_maquina.sh (veja a saída acima)" >&2' ERR
cd "$(dirname "$0")/.."
mkdir -p runs
exec > >(tee -a runs/preparar_maquina.log) 2>&1

UV_VERSAO=0.12.2
CUDA_MIN=13.2                                     # o PyTorch do projeto é 2.15.0+cu132
RUODR_COMMIT=988939f93734b378f82d15a9a2f7371dae475363
RUOD_URL=https://github.com/xiaoDetection/RUOD/releases/download/untagged-4f7c7ab75187d68b6449
PARTES=("RUOD.tar.partaa 2097152000" "RUOD.tar.partab 1616302080")   # nome e tamanho em bytes
DIGEST_IMAGENS=e3a3d994bbe3ca2155b33db9b63e6660   # md5 da lista de md5 das 14.000 imagens, calculado na máquina local
NOME=${NOME:-yolo11x}

etapa() { echo; echo "=== [$(date +%H:%M:%S)] $* ==="; }
falha() { echo; echo "ERRO: $*" >&2; exit 1; }
tamanho() { stat -c %s "$1" 2>/dev/null || echo 0; }

# O GitHub não publica checksum dos pesos, só o tamanho
case "$NOME" in
  yolo11x) PESOS_URL=https://github.com/ultralytics/assets/releases/download/v8.3.0/yolo11x.pt; PESOS_TAMANHO=114636239 ;;
  yolo26x) PESOS_URL=https://github.com/ultralytics/assets/releases/download/v8.4.0/yolo26x.pt; PESOS_TAMANHO=118667365 ;;
  *) falha "NOME=$NOME desconhecido (use yolo11x ou yolo26x)" ;;
esac
PESOS=weights/$NOME.pt
T0=$(date +%s)
echo "Início: $(date '+%d/%m/%Y %H:%M:%S') em $(hostname)"

etapa "1/8 Código, GPU, driver e disco"
# Copiado com rsync, o repositório pertence ao usuário da máquina local; rodando como root, o git o recusa ("dubious
# ownership"), a etapa 5 falharia e o manifesto dos treinos ficaria sem o commit. Autoriza esta pasta.
git rev-parse HEAD >/dev/null 2>&1 || git config --global --add safe.directory "$(pwd)"
git rev-parse HEAD >/dev/null 2>&1 || falha "o git não reconhece o repositório em $(pwd)"
[ -z "$(git status --porcelain --untracked-files=no)" ] || falha "o código tem alterações não commitadas (git status)"
echo "Código no commit $(git log --oneline -1)"
command -v nvidia-smi >/dev/null || falha "nvidia-smi não encontrado: a máquina não tem GPU NVIDIA visível"
nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv,noheader
# A versão máxima de CUDA aparece no cabeçalho do nvidia-smi, mas o formato muda entre versões do driver (no driver
# 615 a leitura antiga falhou). Se não der para ler, a etapa 2 confere de qualquer forma, usando a GPU com o PyTorch.
CUDA_DRIVER=$( { nvidia-smi 2>/dev/null; nvidia-smi -q 2>/dev/null; } \
  | grep -i -o -E "CUDA[A-Za-z ]*Version *: *[0-9]+\.[0-9]+" | head -1 | grep -o -E "[0-9]+\.[0-9]+$" || true)
if [ -z "$CUDA_DRIVER" ]; then
  echo "Versão de CUDA do driver não encontrada no nvidia-smi; a etapa 2 confere usando a GPU com o PyTorch."
else
  echo "CUDA máximo do driver: $CUDA_DRIVER (mínimo exigido: $CUDA_MIN)"
  [ "$(printf '%s\n%s\n' "$CUDA_MIN" "$CUDA_DRIVER" | sort -V | head -1)" = "$CUDA_MIN" ] \
    || falha "o driver só suporta CUDA $CUDA_DRIVER; o PyTorch do projeto precisa de $CUDA_MIN ou mais"
fi
LIVRE_GB=$(df --output=avail -BG . | tail -1 | tr -dc 0-9)
echo "Disco livre: ${LIVRE_GB} GB | CPU: $(nproc) núcleos | RAM: $(free -g | awk '/^Mem/{print $2}') GB"
[ "$LIVRE_GB" -ge 25 ] || falha "pouco disco livre (${LIVRE_GB} GB); são necessários uns 25 GB"

etapa "2/8 Ambiente Python (versões exatas de requirements-completo.txt)"
export PATH="$HOME/.local/bin:$PATH"
command -v uv >/dev/null || curl -LsSf "https://astral.sh/uv/$UV_VERSAO/install.sh" | sh
uv --version
[ -x .venv/bin/python ] || uv venv --python 3.12 .venv
if ! .venv/bin/python -c "import torch, ultralytics; assert torch.__version__ == '2.15.0+cu132' and ultralytics.__version__ == '8.4.202'" 2>/dev/null; then
  uv pip install --python .venv -r requirements-completo.txt --index-url https://download.pytorch.org/whl/cu132 \
    --extra-index-url https://pypi.org/simple --index-strategy unsafe-best-match
fi
.venv/bin/python -c "
import platform, torch, ultralytics
print(f'Python {platform.python_version()} | torch {torch.__version__} | ultralytics {ultralytics.__version__}')
assert torch.cuda.is_available(), 'o PyTorch não enxerga a GPU'
assert torch.ones(4, device='cuda').sum().item() == 4
print('PyTorch usa a GPU:', torch.cuda.get_device_name(0))
" || falha "o ambiente não funciona com a GPU"

etapa "3/8 Anotações (repositório RUOD-R dos autores, commit ${RUODR_COMMIT:0:7})"
[ -d data/raw/RUOD-R/.git ] || git clone https://github.com/RSSL-MTU/RUOD-R.git data/raw/RUOD-R
git -C data/raw/RUOD-R checkout -q "$RUODR_COMMIT"
[ "$(git -C data/raw/RUOD-R rev-parse HEAD)" = "$RUODR_COMMIT" ] || falha "o repositório RUOD-R não está no commit esperado"
echo "RUOD-R no commit $(git -C data/raw/RUOD-R rev-parse --short HEAD)"

etapa "4/8 Imagens do RUOD (3,7 GB)"
if [ ! -d data/raw/RUOD/RUOD_pic ]; then
  mkdir -p data/raw/RUOD_tar
  for p in "${PARTES[@]}"; do
    set -- $p
    [ "$(tamanho "data/raw/RUOD_tar/$1")" = "$2" ] || curl -L --retry 5 -C - -o "data/raw/RUOD_tar/$1" "$RUOD_URL/$1"
    [ "$(tamanho "data/raw/RUOD_tar/$1")" = "$2" ] || falha "$1 com tamanho errado (esperado: $2 bytes)"
  done
  echo "Extraindo..."
  cat data/raw/RUOD_tar/RUOD.tar.partaa data/raw/RUOD_tar/RUOD.tar.partab | tar -x -C data/raw
  rm -r data/raw/RUOD_tar
fi
echo "Conferindo as 14.000 imagens..."
DIGEST=$(cd data/raw/RUOD && find RUOD_pic -type f -print0 | LC_ALL=C sort -z | xargs -0 md5sum | md5sum | cut -d' ' -f1)
[ "$DIGEST" = "$DIGEST_IMAGENS" ] || falha "as imagens diferem das usadas na máquina local (impressão digital $DIGEST)"
echo "Imagens idênticas às da máquina local ($DIGEST)"

etapa "5/8 Verificação e preparação dos dados (scripts do projeto)"
.venv/bin/python scripts/verificar_dados.py > /dev/null
.venv/bin/python scripts/prepare_data.py > /dev/null
# Os relatórios versionados só podem mudar na data de geração e na contagem de links criados (todos, numa máquina
# nova); qualquer outra diferença indica dados diferentes dos usados na máquina local.
DIF=$(git diff -U0 -- results/verificacao results/preparacao | grep -E '^[-+][^-+]' \
      | grep -v -i -E 'gerado|links_criados_ou_corrigidos' || true)
[ -z "$DIF" ] || { echo "$DIF"; falha "os relatórios de verificação ou preparação mudaram além da data"; }
git checkout -q -- results/verificacao results/preparacao
echo "Relatórios idênticos aos versionados (fora a data e os links criados); árvores data/ruod e data/ruodr prontas"

etapa "6/8 Pesos pré-treinados no COCO ($NOME.pt, $(awk -v b="$PESOS_TAMANHO" 'BEGIN { printf "%.1f", b / 1e6 }' | tr . ,) MB)"
if [ "${PULAR_PESOS:-0}" = 1 ]; then
  echo "(pulado: PULAR_PESOS=1)"
else
  mkdir -p weights
  [ "$(tamanho "$PESOS")" = "$PESOS_TAMANHO" ] || curl -L --retry 5 -o "$PESOS" "$PESOS_URL"
  [ "$(tamanho "$PESOS")" = "$PESOS_TAMANHO" ] || falha "$NOME.pt com tamanho errado"
  YOLO_OFFLINE=1 .venv/bin/python -c "from ultralytics import YOLO; YOLO('$PESOS'); print('Pesos carregados')"
  echo "sha256 do $NOME.pt (registrar no diário): $(sha256sum "$PESOS" | cut -d' ' -f1)"
fi

etapa "7/8 Benchmark da GPU ($NOME, batch ${LOTES_BENCHMARK:-16}, ~3 min)"
if [ "${PULAR_BENCHMARK:-0}" = 1 ]; then
  echo "(pulado: PULAR_BENCHMARK=1)"
else
  # shellcheck disable=SC2086
  .venv/bin/python scripts/benchmark_gpu.py --modelo "$NOME.yaml" --batches ${LOTES_BENCHMARK:-16} | tail -n 6
fi

etapa "8/8 Resumo"
echo "Máquina pronta em $(( ($(date +%s) - T0) / 60 )) min."
echo "Confira na tabela do benchmark acima se o batch coube (\"sim\") e a estimativa de horas por treino."
PREFIXO=$([ "$NOME" = yolo11x ] || echo "NOME=$NOME ")
echo "Para iniciar os dois treinos:  ${PREFIXO}bash scripts/rodar_treinos.sh          (se o batch 16 não coube: --batch 8)"
