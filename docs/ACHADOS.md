# Achados: divergências e problemas encontrados

Registro de tudo o que foi encontrado de inesperado no artigo, nos dados publicados ou nas ferramentas. Cada achado tem um ID (A-xx), a evidência, como foi verificado e como é tratado. As decisões correspondentes estão em [DECISOES.md](DECISOES.md); a ordem cronológica, em [DIARIO.md](DIARIO.md).

Notação: **O** = anotações originais do RUOD; **N** = anotações novas do RUOD-R.

---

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
- **Por classe (05/11/2026):** no RUOD original, os arquivos batem com a Figura 3 em todas as classes. No RUOD-R, as caixas a mais estão espalhadas por 9 das 10 classes: corals +138, fish +42, holothurian +32, diver +24, starfish +19, echinus +13, scallop +13, cuttlefish +9, jellyfish +1, turtle 0. Isso reforça a hipótese (1), uma revisão geral posterior. Fonte: `results/verificacao/verificacao_dados.md`, seção 3.
- **Tratamento:** usar os arquivos publicados, a única versão disponível (D-01). A tabela "reportado × replicado" da Seção IV mostra as duas referências do artigo e explica a diferença. Opcional: perguntar aos autores (autor de correspondência no artigo) qual versão foi usada.

## A-03. Instâncias removidas pelo filtro de mais de 100 caixas no teste do RUOD-R

- **Artigo (Seção V-B):** o filtro remove 66 imagens com 15.237 instâncias do teste do RUOD-R, e 1 imagem com 195 instâncias do teste do RUOD.
- **Arquivos publicados:** o "Filtered RUOD-R" de teste tem 4.134 imagens e 45.616 instâncias. Ou seja, removeu 66 imagens (bate) e 60.482 − 45.616 = **14.866** instâncias (371 a menos que o artigo).
- **Tratamento:** mesma origem provável de A-02. O nosso filtro (`scripts/verificar_dados.py`) remove as mesmas 66 imagens do "Filtered RUOD-R" dos autores, com 14.866 caixas, e no RUOD remove 1 imagem com 195 caixas, como o artigo diz. O conjunto de imagens de avaliação, que é o que importa, bate.

## A-04. O "Filtered RUOD-R" dos autores filtra também o treino

- **Evidência:** o "Filtered RUOD-R" tem 9.564 imagens de treino (236 a menos) e 4.134 de teste (66 a menos), 302 no total, como diz o README do repositório. O artigo (Seção V-B) descreve o filtro só para o **teste**.
- **Tratamento:** treinar no RUOD-R completo e filtrar só o teste, como o artigo descreve (D-05).

## A-05. Uma imagem de treino com rotação EXIF tem caixas em referenciais diferentes em O e N

- **Imagem:** `train/008431.jpg`. O arquivo está gravado em 683×1024, com a tag EXIF de orientação 6 (girar 90°), e é exibido em 1024×683. Os dois JSONs dizem 1024×683.
- **Evidência:** as caixas de N cabem em 1024×683, ou seja, estão no referencial exibido. As de O chegam a y = 1023, ou seja, estão no referencial gravado, sem rotação.
- **Consequência:** o Ultralytics (OpenCV) carrega a imagem já girada (1024×683). As 5 caixas de N ficam corretas; as 4 de O ficam erradas. A 4ª, `[0, 712, 587, 311]`, começa abaixo do fim da imagem exibida (y = 712 > 683). Na conversão, cada ferramenta trata essa caixa de um jeito:
  - sem recorte, o centro fica fora da imagem (y = 1,27) e o Ultralytics descarta a imagem inteira;
  - o kit dos autores gera altura negativa, e o Ultralytics também descarta a imagem;
  - a nossa regra (D-07) descarta só a caixa e mantém as outras 3, em posições erradas.
- **Tratamento:** manter as caixas de O como publicadas, convertidas pela D-07 (D-17). Impacto: 3 caixas deslocadas em 51.935, só no treino do O. É a única imagem com orientação diferente de 1; nenhuma imagem de teste é afetada. Na Seção IV, essa imagem também gera falsos FP e FN ao comparar O com N; o efeito deve ter existido também na análise dos autores.

## A-06. Caixas do RUOD-R que passam da borda da imagem

- **Evidência:** 1.445 caixas no treino e 762 no teste de N passam da borda. O excesso mediano é de 1 px (percentil 99: 4 a 5 px; máximo: 203 px). Em O há 1 caixa assim (a da imagem de A-05).
- **Por que importa (corrigido em 05/11/2026):** o Ultralytics descarta do treino a imagem **inteira** se alguma coordenada YOLO (centro ou tamanho, normalizados) passar de 1,01 ou ficar abaixo de −0,01 (`ultralytics/data/utils.py`, `verify_image_label`, linha 473). Uma caixa que passa poucos pixels da borda **não** dispara essa checagem, porque o centro continua dentro da imagem; além disso, o Ultralytics recorta as caixas na borda durante os aumentos. Sem recorte, seriam descartadas só 4 imagens de treino (3 de N e 1 de O, a de A-05), mais 1 imagem de teste de N. A versão inicial deste achado dava a entender que as cerca de 2.200 caixas fora da borda causariam muitos descartes; não causam.
- **Tratamento:** recortar as caixas na borda ao converter para o formato YOLO (D-07), como também fazem o kit e o YOLO.zip dos autores. A avaliação usa os JSONs COCO sem alteração (D-08).

## A-07. Caixas degeneradas e duplicadas no RUOD-R

- **Evidência:** 13 caixas no treino e 3 no teste de N têm largura ou altura igual a 0, por exemplo `[572, 47, 0, 0]`. Há também 1 duplicata exata no treino (mesma imagem, classe e caixa). Em O não há nenhum desses casos.
- **Tratamento:** descartar caixas com largura ou altura ≤ 0 nos rótulos de treino (D-07). Na avaliação, mantê-las como publicadas (D-08): as 3 do teste contam como objetos não detectados, com efeito desprezível (3 em cerca de 60 mil). A duplicata exata é removida pelo próprio Ultralytics ao ler os rótulos: o treino de N fica com 203.061 caixas, 1 a menos que as 203.062 escritas (`results/preparacao/`).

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

## A-12. O YOLO.zip dos autores foi gerado com recorte e contém 21 linhas inválidas

- **Evidência (05/11/2026, `scripts/prepare_data.py`):**
  - Sem recorte, a fórmula COCO→YOLO reproduz o YOLO.zip em 201.634 das 203.079 caixas de treino e em 59.720 das 60.482 de teste. As que diferem são justamente as que passam da borda (A-06).
  - Com o recorte da D-07, só restam as diferenças das caixas que nós descartamos: 17 no treino e 4 no teste. Ou seja, **o zip foi gerado com recorte na borda**, como faz o `coco_to_yolo` (`clamp=True`) do kit dos autores.
  - Essas 21 caixas aparecem no zip como linhas com largura ou altura ≤ 0. Com o zip, o Ultralytics descartaria 3 imagens de treino (`007911`, `004657`, `010156`) e 1 de teste (`006606`).
- **Por que importa:** se os autores treinaram com o zip, essas 3 imagens ficaram fora do treino N deles. É um efeito pequeno (3 de 9.800), mas é outra diferença possível entre o nosso treino e o deles.
- **Tratamento:** D-07 (descartar as caixas inválidas, sem perder imagens).
