# Preparação dos dados

Gerado em 2026-11-05T14:13:48 por `scripts/prepare_data.py`.

## Rótulos convertidos (D-07)

| Conjunto | Imagens | Caixas no JSON | Caixas escritas | Recortadas na borda | Descartadas | Imagens sem caixa |
|---|---|---|---|---|---|---|
| O (ruod) train | 9.800 | 51.935 | 51.934 | 0 | 1 | 0 |
| O (ruod) test | 4.200 | 22.969 | 22.969 | 0 | 0 | 0 |
| N (ruodr) train | 9.800 | 203.079 | 203.062 | 1.441 | 17 | 6 |
| N (ruodr) test | 4.200 | 60.482 | 60.478 | 761 | 4 | 5 |

## Listas de teste (D-06)

| Domínio | test_all.txt | test_filtered.txt (até 100 caixas) |
|---|---|---|
| O (ruod) | 4.200 | 4.199 |
| N (ruodr) | 4.200 | 4.134 |

## Validação: conversão de N × YOLO.zip dos autores

Sem recorte, a fórmula de conversão deve reproduzir o arquivo dos autores. Com o recorte, as diferenças devem se limitar às caixas recortadas ou descartadas.

| Partição | Imagens | Imagens idênticas (sem recorte) | Caixas no zip | Caixas idênticas (sem recorte) | Maior diferença | Caixas diferentes após recorte/descarte | Imagens com nº de linhas diferente |
|---|---|---|---|---|---|---|---|
| train | 9.800 | 8.675 | 203.079 | 201.634 | 2.18e-01 | 17 | 0 |
| test | 4.200 | 3.570 | 60.482 | 59.720 | 2.78e-01 | 4 | 0 |

## Conferência com o carregador do Ultralytics

"Corrompidas" seriam descartadas do treino; "vazias" são imagens sem nenhuma caixa (contam como fundo).

| Conjunto | Imagens | Com rótulo | Sem arquivo de rótulo | Vazias | Corrompidas | Caixas |
|---|---|---|---|---|---|---|
| O_train | 9.800 | 9.800 | 0 | 0 | 0 | 51.934 |
| O_test | 4.200 | 4.200 | 0 | 0 | 0 | 22.969 |
| N_train | 9.800 | 9.800 | 0 | 6 | 0 | 203.061 |
| N_test | 4.200 | 4.200 | 0 | 5 | 0 | 60.478 |

Arquivos gerados: `data/ruod/`, `data/ruodr/`, `data/ruod.yaml`, `data/ruodr.yaml`, `data/ruod_teste_filtrado.yaml`, `data/ruodr_teste_filtrado.yaml` (fora do git).
