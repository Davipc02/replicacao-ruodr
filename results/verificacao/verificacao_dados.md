# Verificação dos dados

Gerado em 2026-11-05T14:08:01 por `scripts/verificar_dados.py`.

Anotações do RUOD-R no commit `988939f93734b378f82d15a9a2f7371dae475363 2026-04-19 21:24:40 -0400`.

## 1. Anotações originais: pacote do RUOD × repositório do RUOD-R (D-02)

| Partição | md5 (pacote do RUOD) | md5 (repositório RUOD-R) | Idênticos |
|---|---|---|---|
| train | fed074bdef7cec7596df7d20c2962075 | fed074bdef7cec7596df7d20c2962075 | sim |
| test | e4c91954c0943104a4a8078fb32ec32c | e4c91954c0943104a4a8078fb32ec32c | sim |

## 2. Contagens (A-02)

| Conjunto | Imagens | Caixas |
|---|---|---|
| O_train | 9.800 | 51.935 |
| O_test | 4.200 | 22.969 |
| N_train | 9.800 | 203.079 |
| N_test | 4.200 | 60.482 |
| Filtered_train | 9.564 | 141.940 |
| Filtered_test | 4.134 | 45.616 |

| Domínio | Arquivos publicados | Artigo (texto) | Diferença | Artigo (Figura 3) | Diferença |
|---|---|---|---|---|---|
| O | 74.904 | 74.903 | 1 | 74.904 | 0 |
| N | 263.561 | 263.263 | 298 | 263.279 | 282 |

## 3. Caixas por classe: arquivos × Figura 3 do artigo

A soma da Figura 3 é a soma dos rótulos lidos no gráfico, que pode diferir do total impresso no centro dele.

| Classe | O arquivos | O Fig. 3 | Dif. | N arquivos | N Fig. 3 | Dif. |
|---|---|---|---|---|---|---|
| holothurian | 7.626 | 7.626 | 0 | 13.101 | 13.069 | 32 |
| echinus | 11.292 | 11.292 | 0 | 19.812 | 19.799 | 13 |
| scallop | 7.411 | 7.411 | 0 | 29.207 | 29.194 | 13 |
| starfish | 8.118 | 8.118 | 0 | 12.782 | 12.763 | 19 |
| fish | 13.091 | 13.091 | 0 | 109.002 | 108.960 | 42 |
| corals | 8.883 | 8.883 | 0 | 48.774 | 48.636 | 138 |
| diver | 6.390 | 6.390 | 0 | 7.115 | 7.091 | 24 |
| cuttlefish | 5.328 | 5.328 | 0 | 5.673 | 5.664 | 9 |
| turtle | 4.120 | 4.120 | 0 | 4.198 | 4.198 | 0 |
| jellyfish | 2.645 | 2.645 | 0 | 13.897 | 13.896 | 1 |
| **soma** | 74.904 | 74.904 | 0 | 263.561 | 263.270 | 291 |

## 4. Filtro de mais de 100 caixas (D-06, A-03, A-04)

| Conjunto | Imagens removidas | Caixas removidas | Artigo (imagens / caixas) |
|---|---|---|---|
| O_train | 2 | 290 | — |
| O_test | 1 | 195 | 1 / 195 |
| N_train | 236 | 61.139 | — |
| N_test | 66 | 14.866 | 66 / 15.237 |

- Nosso filtro em N dá o mesmo conjunto de imagens do "Filtered RUOD-R" dos autores: treino = sim, teste = sim.
- A imagem removida do teste de O está entre as de N? sim (a união dos filtros tem 66 imagens).

## 5. Imagens: O × N, arquivos e EXIF (A-05)

| Partição | No JSON | No disco | Faltando | Mesmos nomes O/N | Mesmo ID | Mesma resolução | Tamanho real ≠ JSON | Orientação EXIF |
|---|---|---|---|---|---|---|---|---|
| train | 9.800 | 9.800 | 0 | sim | 9.800 | 9.800 | 008431.jpg | 0: 8, 1: 787, 6: 1, None: 9.004 |
| test | 4.200 | 4.200 | 0 | sim | 4.200 | 4.200 | 0 | 0: 2, 1: 348, None: 3.850 |

Imagem com rotação EXIF: `train/008431.jpg`, gravada em 683×1024, orientação 6.
- O: JSON diz 1024×683; 4 caixas; maior x2 = 587, maior y2 = 1023; caixas: [[285, 46, 301, 181], [17, 274, 331, 272], [337, 269, 229, 142], [0, 712, 587, 311]]
- N: JSON diz 1024×683; 5 caixas; maior x2 = 1024, maior y2 = 683; caixas: [[0.0, 226.0, 1024.0, 457.0], [0.0, 475.0, 881.0, 208.0], [28.0, 183.0, 496.0, 182.0], [504.0, 179.0, 346.0, 98.0], [430.0, 32.0, 448.0, 122.0]]

## 6. Sanidade das caixas (A-06, A-07, A-08)

"Rejeitadas pelo Ultralytics": caixas cujas coordenadas YOLO, sem recorte, passariam de 1,01 ou ficariam abaixo de −0,01. O Ultralytics descarta a imagem inteira nesse caso (`data/utils.py`, `verify_image_label`).

| Conjunto | Caixas | Degeneradas | Fora da borda | Excesso mediano (px) | Excesso p99 | Excesso máx. | Duplicatas | area ≠ w·h | Rejeitadas pelo Ultralytics (caixas / imagens) |
|---|---|---|---|---|---|---|---|---|---|
| O_train | 51.935 | 0 | 1 | 340,0 | 340,0 | 340,0 | 0 | 0 | 1 / 1 |
| O_test | 22.969 | 0 | 0 | 0,0 | 0,0 | 0,0 | 0 | 0 | 0 / 0 |
| N_train | 203.079 | 13 | 1.445 | 1,0 | 5,0 | 203,0 | 1 | 190.865 | 3 / 3 |
| N_test | 60.482 | 3 | 762 | 1,0 | 4,0 | 178,0 | 0 | 57.513 | 1 / 1 |
