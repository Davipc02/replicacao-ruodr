# Achados: divergências e problemas encontrados

Registro de tudo o que foi encontrado de inesperado no artigo, nos dados publicados ou nas ferramentas. Cada achado tem um ID (A-xx), a evidência, como foi verificado e como é tratado. As decisões correspondentes estão em [DECISOES.md](DECISOES.md); a ordem cronológica, em [DIARIO.md](DIARIO.md).

Notação: **O** = anotações originais do RUOD; **N** = anotações novas do RUOD-R.

---

## A-01. Erro no plano: o recall de 0,898 é do O→O, não do N→N

- **Evidência:** na Tabela 4 do artigo, o YOLOv11 tem recall de 0,898 em O→O e de 0,854 em N→N. O texto da Seção VI-B confirma: "Recall collapsed (e.g., from 0.898 in Table 4 to 0.504 in Table 6 for YOLOv11)". A queda é de O→O para O→N.
- **Verificação:** leitura da Tabela 4, renderizada da página 11 do PDF.
- **Tratamento:** o PLANO.md tinha "Recall em N→N de 0,898"; a lista correta de valores está em [VALORES_DO_ARTIGO.md](VALORES_DO_ARTIGO.md).

## A-02. O total de instâncias do RUOD-R difere entre o texto, a figura e os arquivos publicados

| Fonte | RUOD (O) | RUOD-R (N) |
|---|---:|---:|
| Texto do artigo (Seção IV-C e Tabela 1) | 74.903 | 263.263 |
| Figura 3 do artigo (gráficos de pizza) | 74.904 | 263.279 |
| Arquivos publicados (treino + teste) | 51.935 + 22.969 = **74.904** | 203.079 + 60.482 = **263.561** |

- **O que isso significa:** os arquivos de anotação do RUOD-R que os autores publicaram no GitHub têm 298 caixas a mais do que o número do texto e 282 a mais do que o da figura. O próprio artigo já diverge internamente (texto × figura). No RUOD original a diferença é de 1 caixa, e a Figura 3 bate exatamente com os arquivos.
- **Tamanho da diferença:** 298 em 263 mil, ou 0,11%. É pequena demais para mudar qualquer conclusão, mas impede que a Seção IV seja reproduzida "ao número exato".
- **Hipóteses (não verificáveis por nós):** (1) os autores corrigiram anotações depois de calcular as estatísticas do artigo, e o repositório tem a versão final; (2) as estatísticas foram calculadas depois de alguma limpeza não descrita. A hipótese (2) é pouco provável: só há 16 caixas degeneradas e 1 duplicata (A-07), muito menos que 298.
- **Verificação:** contagem de `annotations` nos JSONs (versão do repositório no commit `988939f`, de 19/04/2026).
- **Tratamento:** usar os arquivos publicados, a única versão disponível (D-01). A tabela "reportado × replicado" da Seção IV mostra as duas referências do artigo e explica a diferença. A comparação por classe (Figura 3 × arquivos) vai mostrar em quais classes estão as caixas a mais. Opcional: perguntar aos autores (autor de correspondência no artigo) qual versão foi usada.

## A-03. Instâncias removidas pelo filtro de mais de 100 caixas no teste do RUOD-R

- **Artigo (Seção V-B):** o filtro remove 66 imagens com 15.237 instâncias do teste do RUOD-R, e 1 imagem com 195 instâncias do teste do RUOD.
- **Arquivos publicados:** o "Filtered RUOD-R" de teste tem 4.134 imagens e 45.616 instâncias. Ou seja, removeu 66 imagens (bate) e 60.482 − 45.616 = **14.866** instâncias (371 a menos que o artigo).
- **Tratamento:** mesma origem provável de A-02. Nosso próprio filtro será comparado com o arquivo dos autores. O número de imagens (66), que define o conjunto de avaliação, bate.

## A-04. O "Filtered RUOD-R" dos autores filtra também o treino

- **Evidência:** o "Filtered RUOD-R" tem 9.564 imagens de treino (236 a menos) e 4.134 de teste (66 a menos), 302 no total, como diz o README do repositório. O artigo (Seção V-B) descreve o filtro só para o **teste**.
- **Tratamento:** treinar no RUOD-R completo e filtrar só o teste, como o artigo descreve (D-05).

## A-05. Uma imagem de treino com rotação EXIF tem caixas em referenciais diferentes em O e N

- **Imagem:** `train/008431.jpg`. O arquivo está gravado em 683×1024, com a tag EXIF de orientação 6 (girar 90°), e é exibido em 1024×683. Os dois JSONs dizem 1024×683.
- **Evidência:** as caixas de N cabem em 1024×683, ou seja, estão no referencial exibido. As de O chegam a y = 1023, ou seja, estão no referencial gravado, sem rotação.
- **Consequência:** o Ultralytics (OpenCV) carrega a imagem já girada (1024×683). As 5 caixas de N ficam corretas; as 4 de O ficam erradas.
- **Tratamento:** manter as caixas de O como publicadas (D-17); impacto de 4 caixas em 51.935. É a única imagem com orientação diferente de 1; nenhuma imagem de teste é afetada.

## A-06. Caixas do RUOD-R que passam da borda da imagem

- **Evidência:** 1.445 caixas no treino e 762 no teste de N passam da borda. O excesso mediano é de 1 px (percentil 99: 4 a 5 px; máximo: 203 px). Em O há 1 caixa assim (a da imagem de A-05).
- **Por que importa:** o Ultralytics descarta do treino a imagem **inteira** se alguma coordenada normalizada passar de 1,01 (`ultralytics/data/utils.py`, `verify_image_label`, linha 473).
- **Tratamento:** recortar as caixas na borda ao converter para o formato YOLO (D-07). A avaliação usa os JSONs COCO sem alteração (D-08).

## A-07. Caixas degeneradas e duplicadas no RUOD-R

- **Evidência:** 13 caixas no treino e 3 no teste de N têm largura ou altura igual a 0, por exemplo `[572, 47, 0, 0]`. Há também 1 duplicata exata no treino (mesma imagem, classe e caixa). Em O não há nenhum desses casos.
- **Tratamento:** descartar caixas com largura ou altura ≤ 0 nos rótulos de treino (D-07). Na avaliação, mantê-las como publicadas (D-08): contam como objetos não detectados, com efeito desprezível (16 em 60 mil no teste).

## A-08. O campo `area` do RUOD-R não é largura × altura

- **Evidência:** em N, `area` ≠ w·h em 190.865 das 203.079 caixas de treino e em 57.513 das 60.482 de teste. Exemplo: bbox de 119×98 (= 11.662) com `area` = 11.634,8. Em O, `area` = w·h sempre.
- **Por que importa:** o COCOeval usa `area` para separar pequenos, médios e grandes. Não afeta o mAP geral, só as faixas de tamanho.
- **Tratamento:** a análise por tamanho é feita em 800×600 com área = w·h, recalculada como faz o kit de utilitários dos autores (`anno_utils/coco/resize.py`). Ver D-15.

## A-09. A Tabela 2 e a Figura 7 usam pareamentos diferentes (inferência)

- **Evidência:** a Tabela 2 dá TP = 66.877, FP = 8.026 e FN = 196.386, com TP + FP = 74.903 (total de O) e TP + FN = 263.263 (total de N). A Figura 7 (matriz de confusão) tem diagonal de 66.872, cerca de 430 casos fora da diagonal, linha de FP com soma 7.591 e coluna de FN com soma 195.957.
- **Interpretação:** a Tabela 2 casa caixas **da mesma classe**, e a Figura 7 casa caixas **de qualquer classe** (por isso há confusões fora da diagonal). As diferenças de FP (435) e de FN (429) correspondem justamente às confusões de classe.
- **Tratamento:** o script da Seção IV calcula as duas versões.

## A-10. A precisão das Tabelas 4 e 7 é a fração de detecções corretas com confiança ≥ 0,05 (inferência)

- **Evidência:** no YOLOv11, a precisão sobe de 0,559 (O→O) para 0,725 (O→O\*), com taxa de virada de 38,1%. Se P = TP / detecções, as detecções erradas são 1 − 0,559 = 0,441; viram TP 38,1% delas, o que dá P\* = 0,559 + 0,441 × 0,381 = 0,727 ≈ 0,725.
- **Consequência:** P e R não são os valores do Ultralytics, que ficam no ponto de F1 máximo. São contagens a IoU 0,5 sobre todas as detecções com confiança ≥ 0,05.
- **Tratamento:** D-14.

## A-11. O limiar de UIQM do artigo (≤ 0,095) parece estar em outra escala

- **Evidência:** a Seção VI-D diz que os 30% piores têm UIQM ≤ 0,095 e somam 1.260 imagens (= 30% de 4.200). Na formulação original (Panetta et al., 2016), os valores costumam ficar na casa das unidades, o que sugere outra normalização ou implementação.
- **Status:** a verificar quando o UIQM for implementado.
- **Tratamento:** selecionar pelo percentil 30 (D-20), que não depende da escala.
