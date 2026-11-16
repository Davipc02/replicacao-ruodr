#!/usr/bin/env bash
# Roda os dois treinos do YOLO11x em sequência (O e depois N), em segundo plano: continuam mesmo se a conexão SSH cair.
# Registro em runs/treinos.log. Argumentos extras vão para os dois treinos (ex.: --batch 8).
#
# Uso:  bash scripts/rodar_treinos.sh [--batch 8]
#       NOME=yolo26x bash scripts/rodar_treinos.sh      (outro modelo do Ultralytics, D-34)
# Variáveis opcionais: NOME (padrão yolo11x; pastas runs/<NOME>_O e runs/<NOME>_N) e MODELO (padrão
# weights/<NOME>.pt; usada nos testes locais).

set -euo pipefail
cd "$(dirname "$0")/.."
NOME=${NOME:-yolo11x}
MODELO=${MODELO:-weights/$NOME.pt}
EXTRAS="$*"

[ -f "$MODELO" ] || { echo "ERRO: $MODELO não existe (rode antes scripts/preparar_maquina.sh)" >&2; exit 1; }
if { [ -f runs/treinos.pid ] && kill -0 "$(cat runs/treinos.pid)" 2>/dev/null; } \
   || pgrep -f "bin/python scripts/train.py" > /dev/null; then  # o Python executando o train.py, não editores etc.
  echo "ERRO: já há um treino rodando (veja runs/treinos.log)" >&2; exit 1
fi
for d in O N; do
  if [ -e "runs/${NOME}_$d" ]; then
    echo "ERRO: runs/${NOME}_$d já existe. Para retomar um treino interrompido, use o 'resume' (docs/ROTEIRO_GPU_ALUGADA.md)." >&2
    exit 1
  fi
done

mkdir -p runs
nohup bash -c "
  echo \"[\$(date '+%d/%m %H:%M:%S')] início do treino O\"
  .venv/bin/python scripts/train.py --dominio O --modelo '$MODELO' --nome '${NOME}_O' $EXTRAS &&
  echo \"[\$(date '+%d/%m %H:%M:%S')] início do treino N\" &&
  .venv/bin/python scripts/train.py --dominio N --modelo '$MODELO' --nome '${NOME}_N' $EXTRAS &&
  echo \"[\$(date '+%d/%m %H:%M:%S')] fim dos dois treinos\"
" > runs/treinos.log 2>&1 &
echo $! > runs/treinos.pid

echo "Treinos iniciados em segundo plano (processo $!). Pode desconectar: eles continuam."
echo "Acompanhar:  tail -f runs/treinos.log      (Ctrl+C só para de acompanhar; o treino continua)"
