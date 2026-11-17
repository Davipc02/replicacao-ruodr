# Achados: divergências e problemas encontrados

Registro de tudo o que foi encontrado de inesperado no artigo, nos dados publicados ou nas ferramentas. Cada achado tem um ID (A-xx), a evidência, como foi verificado e como é tratado. As decisões correspondentes estão em [DECISOES.md](DECISOES.md); a ordem cronológica, em [DIARIO.md](DIARIO.md).

Notação: **O** = anotações originais do RUOD; **N** = anotações novas do RUOD-R.

---

## A-02. O total de instâncias do RUOD-R difere entre o texto, a figura e os arquivos publicados

| Fonte | RUOD (O) | RUOD-R (N) |
|---|---:|---:|
| Texto do artigo (Seção IV-C e Tabela 1) | 74.903 | 263.263 |
| Figura 3 do artigo, total impresso no centro dos gráficos | 74.904 | 263.279 |
| Figura 3 do artigo, soma das classes (igual à Figura 7) | 74.904 | 263.270 |
| Arquivos publicados (treino + teste) | 51.935 + 22.969 = **74.904** | 203.079 + 60.482 = **263.561** |

- **O que isso significa:** os arquivos de anotação do RUOD-R que os autores publicaram no GitHub têm 298 caixas a mais do que o número do texto e 291 a mais do que a soma das classes da Figura 3. O total impresso no centro da Figura 3 (263.279) é provavelmente erro de digitação: a soma das classes da própria figura dá 263.270, e a Figura 7 reproduz essas contagens classe por classe (A-09, [VALORES_DO_ARTIGO.md](VALORES_DO_ARTIGO.md)). O próprio artigo já diverge internamente (texto × figuras). No RUOD original a diferença é de 1 caixa, e a Figura 3 bate exatamente com os arquivos.
- **Tamanho da diferença:** 298 em 263 mil, ou 0,11%. É pequena demais para mudar qualquer conclusão, mas impede que a Seção IV seja reproduzida "ao número exato".
- **Hipóteses (não verificáveis por nós):** (1) os autores corrigiram anotações depois de calcular as estatísticas do artigo, e o repositório tem a versão final; (2) as estatísticas foram calculadas depois de alguma limpeza não descrita. A hipótese (2) é pouco provável: só há 16 caixas degeneradas e 1 duplicata (A-07), muito menos que 298.
- **Verificação:** contagem de `annotations` nos JSONs (versão do repositório no commit `988939f`, de 19/04/2026).
- **A diferença de 1 caixa no RUOD está explicada (06/11/2026):** o texto (74.903) não conta a caixa da imagem com EXIF (A-05), que fica fora da imagem e é descartada quando os autores recortam as caixas e tiram as de área zero. Essa mesma regra reproduz exatamente a Tabela 1 do RUOD (A-13). No RUOD-R, a mesma regra tira 21 caixas (263.540), e ainda sobram 277 a mais que o texto.
- **Por classe (05/11/2026):** no RUOD original, os arquivos batem com a Figura 3 em todas as classes. No RUOD-R, as caixas a mais estão espalhadas por 9 das 10 classes: corals +138, fish +42, holothurian +32, diver +24, starfish +19, echinus +13, scallop +13, cuttlefish +9, jellyfish +1, turtle 0 (soma: 291). Isso reforça a hipótese (1), uma revisão geral posterior. Fonte: `results/verificacao/verificacao_dados.md`, seção 3.
- **Histórico do repositório (11/11/2026):** não há versão anterior publicada.
  - O repositório no GitHub tem 9 commits, 1 branch (`main`) e nenhuma release.
  - Os arquivos de anotação (RUOD-R, Filtered RUOD-R e RUOD) entraram todos no commit inicial (`fcda8ce`, 15/04/2026) e nunca foram alterados; os commits seguintes só mexem no README e em figuras.
  - Segundo o próprio artigo, ele foi recebido em 16/03/2026, aceito em 10/04/2026 e publicado em 17/04/2026. As estatísticas foram calculadas antes da submissão, e o repositório só foi criado depois do aceite. Isso é compatível com a hipótese (1).
  - Conclusão: a versão exata das anotações usada nas estatísticas do artigo não está disponível. Também não dá para saber quais caixas mudaram (só o saldo por classe), nem se os modelos do artigo foram treinados com essa versão ou com a publicada.
  - Verificação: `gh api repos/RSSL-MTU/RUOD-R/commits`, com e sem o filtro `path=` em cada arquivo de anotação. A cópia local (`data/raw/RUOD-R`) é rasa, com só o último commit, e por isso não mostra o histórico.
- **Tratamento:** usar os arquivos publicados, a única versão disponível (D-01). A tabela "reportado × replicado" da Seção IV (`results/secao4/secao4.md`, criada em 06/11/2026) compara os arquivos com o total do texto e com os dois da Figura 3 (o impresso e a soma das classes, incluída em 10/11/2026).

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

## A-07. Caixas degeneradas, fora da imagem e duplicadas no RUOD-R

- **Evidência:** 13 caixas no treino e 3 no teste de N têm largura ou altura igual a 0, por exemplo `[572, 47, 0, 0]`. Há também 1 duplicata exata no treino (`009092.jpg`: uma caixa de corals do tamanho da imagem inteira, repetida). Em O não há nenhum desses casos.
- **Tratamento:** ao converter os rótulos para o formato YOLO (treino e teste), recortar cada caixa na borda da imagem e descartar a que ficar com largura ou altura ≤ 0 (D-07). A regra pega as 13 degeneradas e também 4 caixas inteiramente fora da imagem, que somem com o recorte (A-12). Exemplo: em `004657.jpg` (800×533), uma caixa começa em y = 648. Por isso o treino de N tem 203.079 − 13 − 4 = 203.062 caixas escritas, e o teste, 60.482 − 3 − 1 = 60.478 (`results/preparacao/`). Esses rótulos de teste só servem para a métrica interna do Ultralytics; não escolhem o modelo, porque o avaliado é o `last.pt` (D-19). No RUOD-R inteiro, a regra tira 21 caixas: 16 degeneradas e 5 fora da imagem (A-02). Em O, ela tira 1 caixa, a da imagem com EXIF (A-05).
- **Na avaliação:** as caixas ficam como publicadas (D-08). As 3 degeneradas do teste contam como objetos não detectados, com efeito desprezível (3 em 45.616 caixas do teste filtrado). A caixa de teste fora da imagem está numa imagem removida pelo filtro de mais de 100 caixas (`006606.jpg`, D-06).
- **Duplicata:** o próprio Ultralytics a remove ao ler os rótulos, e o treino de N fica com 203.061 caixas.

## A-08. O campo `area` do RUOD-R não é largura × altura

- **Evidência:** em N, `area` ≠ w·h em 190.865 das 203.079 caixas de treino e em 57.513 das 60.482 de teste. Exemplo: bbox de 119×98 (= 11.662) com `area` = 11.634,8. Em O, `area` = w·h sempre.
- **Por que importa:** o COCOeval usa `area` para separar pequenos, médios e grandes. Não afeta o mAP geral, só as faixas de tamanho.
- **Tratamento:** a análise por tamanho é feita em 800×600 com área = w·h, recalculada como faz o kit de utilitários dos autores (`anno_utils/coco/resize.py`). Ver D-15.

## A-09. A Tabela 2 e a Figura 7 dão números diferentes porque usam pareamentos diferentes

- **Contexto:** na Seção IV, sem treinar nenhum modelo, os autores comparam as duas anotações das mesmas imagens. Tomam N como gabarito e, em cada imagem, pareiam cada caixa de O com uma caixa de N que a sobreponha com IoU ≥ 0,5. Caixa pareada = TP (o RUOD anotou o objeto); caixa só em O = FP; caixa só em N = FN (objeto que o RUOD não anotou). O resultado aparece duas vezes:
  - na Tabela 2, só os totais;
  - na Figura 7, uma matriz de confusão por classe. As linhas são a classe em N, e as colunas, a classe em O. A diagonal tem os pares com a mesma classe; fora da diagonal ficam os pares com classes diferentes (por exemplo, "fish" em O e "corals" em N); a última linha é o FP e a última coluna, o FN.
- **Evidência:** os números das duas não batem. O total fora da diagonal (441) foi obtido em 05/11/2026 somando as células da Figura 7 (página 8 do PDF).

| | Tabela 2 | Figura 7 |
|---|---:|---:|
| Pares com a mesma classe (TP; na figura, a diagonal) | 66.877 | 66.872 |
| Pares com classes diferentes (fora da diagonal) | não há | 441 |
| Só em O (FP) | 8.026 | 7.591 |
| Só em N (FN) | 196.386 | 195.957 |
| Total de O (pares + FP) | 74.903 | 74.904 |
| Total de N (pares + FN) | 263.263 | 263.270 |

- **Interpretação:** a Tabela 2 só pareia caixas **da mesma classe** (a Seção IV-D fala em critério de pareamento por classe), e a Figura 7 pareia caixas **de qualquer classe** (a legenda diz que as células fora da diagonal são erros de classificação). Um objeto marcado como "fish" em O e "corals" em N forma um par na Figura 7. Na Tabela 2, as duas caixas não podem ser pareadas: a de O vira FP e a de N vira FN. Por isso a tabela tem mais FP e mais FN que a figura.
- **A conta fecha:** se a tabela e a figura viessem dos mesmos dados, a diferença de FP e a de FN seriam ambas 441 − 5 = 436 (os 5 são os pares a mais da tabela: 66.877 − 66.872). As diferenças observadas são 8.026 − 7.591 = 435 e 196.386 − 195.957 = 429, ou seja, 1 e 7 a menos. É exatamente quanto os totais da tabela ficam abaixo dos da figura (74.903 × 74.904 em O; 263.263 × 263.270 em N). Conclusão: além da regra de pareamento, a tabela e a figura foram calculadas sobre versões dos dados ligeiramente diferentes.
- **Relação com A-02:** o total de N da Figura 7 (263.270) é igual à soma dos rótulos da Figura 3 ([VALORES_DO_ARTIGO.md](VALORES_DO_ARTIGO.md)), e não aos 263.279 impressos no centro dela. Como duas figuras dão o mesmo valor, o 263.279 é provavelmente erro de digitação do artigo.
- **Tratamento:** o script da Seção IV calcula as duas versões (`match_annotations` em `scripts/common.py`, com `class_aware=True` para a Tabela 2 e `class_aware=False` para a Figura 7) e compara cada uma com a sua referência. Comparar com a referência errada faria parecer que a replicação falhou. Mesmo com a regra certa, devem sobrar pequenas diferenças, porque os arquivos publicados não são a versão usada no artigo (A-02).
- **Confirmação pela replicação (06/11/2026, `scripts/secao4.py`):**
  - A interpretação se confirma. Com os arquivos publicados, a Tabela 2 replicada tem 66.942 pares, e a diagonal da Figura 7 replicada, 66.937: a mesma diferença de 5 do artigo, que portanto vem da própria regra de pareamento.
  - Fora da diagonal saem 430 (artigo: 441). Nos nossos dados, a diferença de FP entre tabela e figura é 7.962 − 7.537 = 425 = 430 − 5, como a conta prevê quando os dados são os mesmos.
  - A diferença de 1 caixa em O do artigo é a da imagem com EXIF: a Tabela 2 do artigo soma 74.903, sem essa caixa (A-02, A-13), e a Figura 7 soma 74.904, com ela.
  - O script aplica a regra diretamente (`iou_xywh` + `match`, com a matriz de IoU zerada entre classes diferentes), o que equivale a `match_annotations` (D-26, D-27).

## A-10. A precisão das Tabelas 4 e 7 conta todas as detecções com confiança ≥ 0,05; não é a precisão do Ultralytics

- **Contexto:** na Seção VI, os autores treinam detectores e relatam precisão (de tudo o que o modelo detectou, a fração que estava certa) e recall (dos objetos do gabarito, a fração que o modelo encontrou). O detector produz muitas caixas, cada uma com uma confiança de 0 a 1, e a precisão depende de quais caixas entram na conta:
  - com um corte baixo, como confiança ≥ 0,05, entra quase tudo: a precisão fica baixa e o recall alto;
  - o Ultralytics relata P e R no corte que maximiza o F1 (`ultralytics/utils/metrics.py`, linha 886), onde a precisão é bem mais alta.

  O artigo dá, para o YOLOv11 em O→O, P = 0,559 e R = 0,898. Comparar esses valores com a precisão impressa pelo Ultralytics não faria sentido.
- **O que o artigo diz:** a precisão é a fração de detecções corretas entre todas as predições (Seção VI-B), e a precisão da Tabela 4 foi avaliada com confiança 0,05 (Seção VII). Na Tabela 7 (Seção VI-C), os falsos positivos do modelo contra O que casam com uma caixa de N (IoU ≥ 0,5) "viram" verdadeiros positivos, num teste chamado O\*. A taxa de virada é a fração dos falsos positivos que viraram, e cada detecção virada acrescenta uma caixa ao gabarito de O\*.
- **Verificação (05/11/2026):** se P = corretas ÷ detecções, a taxa de virada permite prever a precisão em O\*: P\* = P + taxa × (1 − P). Exemplo no YOLOv11, com 1.000 detecções: 559 corretas e 441 erradas; 38,1% das erradas viram corretas (≈ 168); P\* = (559 + 168) / 1.000 = 0,727, e o artigo dá 0,725. Nos 4 detectores:

| Detector | P (O→O) | Taxa de virada | P\* previsto | P\* do artigo |
|---|---:|---:|---:|---:|
| Faster R-CNN | 0,306 | 20,1% | 0,445 | 0,444 |
| RetinaNet | 0,087 | 7,5% | 0,155 | 0,153 |
| YOLOv11 | 0,559 | 38,1% | 0,727 | 0,725 |
| DynYOLO | 0,114 | 11,0% | 0,211 | 0,191 |

- **Recall do YOLOv11:** a conta também fecha. Como cada virada acrescenta uma caixa ao gabarito, R\* = (R + f) / (1 + f), com f = taxa × (1 − P) × R / P = 0,270. Isso dá R\* = 0,920, e o artigo dá 0,918.
- **Ressalva:** as tabelas trazem precisão e recall "médios" (média por classe), e a fórmula só é exata para contagens globais. Desvios pequenos são esperados; o do DynYOLO (0,02) é maior e não foi explicado. O YOLOv11, alvo da replicação, bate em precisão e em recall.
- **Consequência:** não usar P e R impressos pelo Ultralytics. Calcular com contagens a IoU 0,5 sobre todas as detecções com confiança ≥ 0,05.
- **Tratamento:** D-14.

## A-11. O limiar de UIQM do artigo (≤ 0,095) parece estar em outra escala

- **Contexto:** a Tabela 9 avalia os detectores nas imagens de teste de pior qualidade (turvas, escuras, com pouco contraste). Os autores medem a qualidade de cada imagem com o UIQM (Panetta, Gao e Agaian, IEEE J. Ocean. Eng., v. 41, n. 3, 2016; referência [38] do artigo), uma nota para imagens subaquáticas que combina cor, nitidez e contraste; quanto maior, melhor. Separam as 30% piores (1.260 das 4.200 imagens de teste) e calculam o mAP de objetos pequenos só nelas. Para replicar, é preciso selecionar as mesmas imagens.
- **Evidência:** a Seção VI-D diz que o corte corresponde ao percentil 30 da distribuição de UIQM e vale 0,095. Na formulação original, UIQM = 0,0282·UICM + 0,2953·UISM + 3,5753·UIConM, e os valores costumam ficar entre 1 e 5 em imagens subaquáticas com pixels de 0 a 255. Um corte de 0,095 sugere outra escala ou outra implementação (por exemplo, pixels de 0 a 1). Os coeficientes e a faixa típica vêm do conhecimento geral da literatura e ainda precisam ser conferidos no artigo de Panetta et al.
- **Por que importa:** com o UIQM padrão e o corte fixo de 0,095, o subconjunto poderia ficar quase vazio.
- **Tratamento:** selecionar as 30% piores pelo percentil (D-20), que é o critério do próprio artigo, sem usar o valor 0,095.
- **Ressalva:** o percentil só é imune à escala se a nota inteira mudar por um fator constante. O UIQM soma três componentes, e uma mudança na escala dos pixels afeta cada um de forma diferente. Nesse caso, a ordem das imagens muda, e as 30% piores podem não ser as mesmas dos autores.
- **Como verificar:** segundo o artigo, as 1.260 imagens têm 7.182 caixas em O e 14.702 em N. Se a nossa seleção der números próximos, ela é praticamente a mesma.
- **Status:** a verificar quando o UIQM for implementado.
- **Atualização (09/11/2026, `scripts/uiqm.py`):** confirmado. Com a implementação mais usada na área (FUnIE-GAN), as 4.200 imagens de teste têm UIQM de 0,04 a 3,9 (mediana de 2,6 em 256×256 e de 2,1 na resolução original). O percentil 30 fica em 2,25 (256×256) ou 1,74 (resolução original), e só 3 imagens ficam abaixo de 0,095. A seleção pelo percentil não reproduz a dos autores (A-14).

## A-12. O YOLO.zip dos autores foi gerado com recorte e contém 21 linhas inválidas

- **Evidência (05/11/2026, `scripts/prepare_data.py`):**
  - Sem recorte, a fórmula COCO→YOLO reproduz o YOLO.zip em 201.634 das 203.079 caixas de treino e em 59.720 das 60.482 de teste. As que diferem são justamente as que passam da borda (A-06).
  - Com o recorte da D-07, só restam as diferenças das caixas que nós descartamos: 17 no treino e 4 no teste. Ou seja, **o zip foi gerado com recorte na borda**, como faz o `coco_to_yolo` (`clamp=True`) do kit dos autores.
  - Essas 21 caixas aparecem no zip como linhas com largura ou altura ≤ 0. Com o zip, o Ultralytics descartaria 3 imagens de treino (`007911`, `004657`, `010156`) e 1 de teste (`006606`).
- **Por que importa:** se os autores treinaram com o zip, essas 3 imagens ficaram fora do treino N deles. É um efeito pequeno (3 de 9.800), mas é outra diferença possível entre o nosso treino e o deles.
- **Tratamento:** D-07 (descartar as caixas inválidas, sem perder imagens).

## A-13. O artigo mede o tamanho das caixas em duas escalas: Tabela 1 e Figura 6 em 1920×1080, Figura 5 em 800×600

- **Contexto:** a área de uma caixa em pixels depende do tamanho da imagem, e o RUOD tem imagens de mais de 3 mil resoluções (de 720×405 a 3840×2160). Para classificar as caixas em pequenas (< 32² = 1.024 px), médias e grandes (≥ 96² = 9.216 px) de forma comparável, o texto (Seção IV-C) e as legendas das Tabelas 1 e 8 dizem que as imagens foram redimensionadas para 800×600: cada caixa é reescalada como se a sua imagem tivesse 800×600. A Tabela 1 conta as caixas por tamanho, e a Figura 5 mostra a mesma distribuição em faixas mais finas.
- **Evidência 1: Tabela 1 (06/11/2026).** Só a escala de 1920×1080 reproduz os números:

| Escala das caixas (RUOD) | Pequenos | Médios | Grandes | Total |
|---|---:|---:|---:|---:|
| Artigo | 522 | 15.757 | 58.624 | 74.903 |
| 1920×1080, recortadas, sem as de área zero | **522** | **15.757** | **58.624** | **74.903** |
| 1920×1080, recortadas, com as de área zero | 523 | 15.757 | 58.624 | 74.904 |
| 800×600, recortadas (o que o texto diz) | 6.844 | 34.631 | 33.429 | 74.904 |
| Resolução original | 4.212 | 25.128 | 45.564 | 74.904 |

  - A reescala não mantém a proporção, então só o número de pixels da imagem-alvo importa. Os três números do RUOD só saem exatamente para alvos de 2.073.600 a 2.073.651 pixels, uma janela de 0,0025% que começa em 1920 × 1080. Uma coincidência é praticamente impossível.
  - No RUOD-R, a mesma regra dá 73.546, 86.763 e 103.231 (artigo: 73.601, 86.632 e 103.030), com diferenças de até 0,2%, compatíveis com A-02. Em 800×600, os pequenos do RUOD-R seriam 131.172, quase o dobro do artigo.
- **Evidência 2: Figura 5 (07/11/2026).** Ela está em 800×600, como diz o texto:
  - a última barra termina em cerca de 4,8×10⁵ px, que é a área de uma imagem inteira de 800×600;
  - nas mesmas 29 faixas do artigo, o histograma do RUOD-R replicado em 800×600 tem correlação de 1,000 com as barras do artigo (lidas a olho no PDF) e erro médio de 87 caixas. Em 1920×1080, a correlação cai para 0,62, e cerca de 9 mil caixas ficariam além do fim do eixo do artigo.
- **Evidência 3: Figura 6.** Ela está em 1920×1080: há pontos com área de cerca de 2×10⁶ px, o que é impossível numa imagem de 800×600 (no máximo 480.000 px).
- **Contradição no artigo:** a Tabela 1 e a Figura 5 são a mesma análise, mas em 800×600 a Figura 5 mostra milhares de caixas do RUOD abaixo de 1.024 px (cerca de 6.800), e a Tabela 1 diz 522. A Figura 5 seguiu o método declarado; a Tabela 1 (e a Figura 6) foi calculada em 1920×1080, a resolução para a qual as imagens foram redimensionadas antes da reanotação (Seção III-A).
- **Detalhe da regra:** "recortar na borda e tirar as caixas de área zero" corresponde a `anno_utils.coco.resize` dos autores com `clamp=True` e `drop_tiny` > 0. A única caixa de área zero no RUOD é a da imagem com EXIF (A-05), o que explica o total de 74.903 do texto (A-02).
- **Correção (07/11/2026):** a versão de 06/11 deste achado dizia que a Figura 5 também era compatível com 1920×1080, e a Figura 5 replicada tinha sido gerada nessa escala. Estava errado: o eixo da Figura 5 termina em 4,8×10⁵. A Figura 5 replicada passou para 800×600.
- **Como verificar:**
  - `scripts/verificar_a13.py` gera `results/secao4/verificacao_a13.md`, com as três evidências, e a figura comparativa `results/secao4/figuras/a13_figura5_escalas.png` (recorte da Figura 5 do PDF ao lado da reconstrução nas duas escalas).
  - Também dá para refazer a Tabela 1 com o código dos próprios autores (`anno_utils.coco.resize.resize_annotations` com `to_size=(1920, 1080)`, `clamp=True` e `drop_tiny=1e-9`), sem usar o código desta replicação.
  - No PDF, basta ver onde terminam os eixos das Figuras 5 e 6.
- **Tabela 8 (15/11/2026, com os modelos treinados):** foi calculada em **800×600**, como diz a legenda. Comparando o mAP50-95 por tamanho replicado nas três escalas com os 6 valores do artigo (O→O e N→N; pequenos, médios e grandes):
  - em 800×600, o erro médio é de 0,021, e se reproduzem as duas tendências claras: pequenos caem e médios sobem de O→O para N→N. Nos grandes, o artigo varia +0,006 e a replicação −0,001: praticamente estáveis nos dois;
  - na resolução original, o erro médio é de 0,027, mas a tendência dos pequenos se inverte (sobem), e ela é a principal conclusão da tabela;
  - em 1920×1080, o erro médio é de 0,114, longe do artigo.

  Fonte: `results/avaliacao/yolo11x/avaliacao.md`. Ou seja, a Tabela 1 e a Tabela 8 usam escalas diferentes, apesar da mesma legenda.
- **O que continua incerto:** por que a Tabela 1 foi calculada em outra escala. Só os autores podem responder.
- **Consequências:**
  - A Seção IV replicada usa, em cada resultado, a escala do artigo: Tabela 1 e Figura 6 em 1920×1080, Figura 5 em 800×600. A Tabela 1 também é mostrada em 800×600.
  - As Tabelas 8 e 9 serão calculadas em 800×600 (principal: o método declarado e o usado na Figura 5), em 1920×1080 e na resolução original (D-15).
- **Tratamento:** D-15.

## A-14. A seleção das 30% piores imagens pelo UIQM não reproduz a do artigo

- **Contexto:** a Tabela 9 usa as 1.260 imagens de teste (30%) com menor UIQM. Segundo o artigo, elas têm 7.182 caixas em O e 14.702 em N. Essas contagens servem para conferir se a seleção replicada é a mesma (A-11).
- **Evidência (09/11/2026, `results/uiqm/uiqm.md`):**
  - Com a implementação do FUnIE-GAN, conferida contra o código original, as 30% piores têm 5.960 caixas em O e 18.385 em N (imagens em 256×256), ou 6.187 e 18.621 (resolução original).
  - Sem as imagens com mais de 100 caixas, N fica com 12.359 ou 12.830.
  - Para comparação, um sorteio aleatório de 1.260 imagens dá 6.894 ± 200 caixas em O e 18.118 ± 974 em N. A seleção do artigo tem mais caixas de O e menos de N do que um sorteio; a nossa, menos de O.
- **Critérios alternativos testados:** os 30% menores e maiores de cada componente (UICM, UISM, UIConM) e do UIQM, nas duas resoluções. Nenhum reproduz as duas contagens ao mesmo tempo.
  - O mais próximo é, curiosamente, o dos **30% maiores** UIQM na resolução original: 7.197 caixas em O (artigo: 7.182) e 15.033 em N sem as imagens com mais de 100 (artigo: 14.702).
  - Isso contradiz o que o artigo descreve, e a proximidade em O pode ser acaso (o desvio do sorteio é de cerca de 200). Não há base para adotá-lo.
- **Consequência:** a Tabela 9 replicada usa um subconjunto diferente do dos autores. A comparação dos valores é a menos confiável da replicação, mas a tendência (O→O↓ × N→N↓) ainda pode ser comparada. As duas variantes (256×256 e resolução original) são relatadas.
- **O que resolveria:** a lista de imagens ou a implementação do UIQM dos autores.
- **Tratamento:** D-20.

## A-15. O Ultralytics 8.4 aumenta o `max_det` sozinho em conjuntos com imagens muito densas

- **Evidência (09/11/2026):** no treino do teste rápido em N, o Ultralytics avisou: "Dataset images contain up to 943 objects (train=182, val=943), but max_det=300 ... Setting max_det=943 to match the observed maximum".
  - O código (`ultralytics/models/yolo/detect/val.py`, função logo acima da linha 91) faz isso quando algum rótulo do conjunto avaliado tem mais objetos que o `max_det` **e** o `max_det` está no valor padrão (300).
  - Passar `max_det=300` explicitamente não impede, porque a comparação é pelo valor.
- **Por que importa:** o protocolo do artigo usa os padrões de cada arquitetura (D-12), e o RUOD-R tem imagens de teste com até 943 caixas. Avaliar no teste completo de N mudaria o `max_det` sem aviso no resultado. Não se sabe qual versão do Ultralytics os autores usaram, nem se ela tinha esse comportamento.
- **Tratamento:** o `predict.py` gera as predições sobre a árvore de O, que tem as mesmas imagens e no máximo 195 caixas por imagem, então o `max_det` fica em 300. As métricas internas usam os testes filtrados (até 100 caixas). O aviso só aparece na validação final do treino em N, que não é usada.

## A-16. O Ultralytics 8.4 reduz o batch sozinho quando falta memória na GPU

- **Evidência (09/11/2026, `scripts/benchmark_gpu.py`):** com batch 8 na 4060 Ti, o Ultralytics avisou "CUDA out of memory with batch=8. Reducing to batch=4 and retrying (1/3)" e continuou com batch 4.
  - O código (`ultralytics/engine/trainer.py`) faz isso na primeira época, até 3 vezes, sempre pela metade.
  - O `args.yaml` do treino, gravado antes, continua mostrando o batch pedido.
  - A primeira versão do benchmark mediu, sem perceber, o batch 4 como se fosse 8: a mesma velocidade por iteração com o dobro de imagens. Foi assim que a redução foi descoberta.
- **Por que importa:** numa GPU com pouca memória, um treino pedido com o batch 16 do artigo pode rodar com 8 sem que os arquivos de resultado mostrem isso.
- **Tratamento:**
  - O `train.py` registra no `manifesto.json` o `batch_pedido`, o `batch_efetivo` e o número de reduções, e avisa no fim se eles diferirem.
  - O `benchmark_gpu.py` marca esse caso como "não cabe".
  - O README orienta conferir o manifesto (D-22).

## A-17. O mAP reproduz o artigo; a precisão replicada é mais alta e o recall do artigo fica mais próximo do valor global

- **Contexto:** avaliação dos dois YOLO11x treinados (15/11/2026, `results/avaliacao/yolo11x/avaliacao.md`), com o protocolo da D-14: IoU 0,5, todas as detecções com confiança ≥ 0,05, média por classe e, entre parênteses, o valor global.
- **mAP:** reproduz o artigo. O mAP50 fica a até 0,004 do artigo em O→O, N→N e N→O, e a 0,037 abaixo em O→N. O mAP50-95 fica de 0,005 a 0,018 acima, e 0,011 abaixo em O→N. O nosso avaliador confere com o do Ultralytics (mAP50-95 a até 0,001).
- **Precisão:** a replicada é mais alta em todos os cenários.

  | Cenário | Artigo | Média por classe | Global |
  |---|---:|---:|---:|
  | O→O | 0,559 | 0,685 | 0,649 |
  | N→N | 0,269 | 0,522 | 0,322 |
  | N→O | 0,131 | 0,390 | 0,163 |
  | O→N | 0,656 | 0,769 | 0,748 |

  O valor global fica mais perto do artigo, mas ainda acima.
- **Recall:** nos 4 cenários, o **valor global** fica a até 0,01 do artigo (0,906, 0,864, 0,927 e 0,495, contra 0,898, 0,854, 0,925 e 0,504). A média por classe se afasta mais, chegando a 0,625 contra 0,504 em O→N. Isso sugere que o "mean recall" do artigo pode ter sido calculado de forma global, mas é só um indício.
- **Taxa de virada (Tabela 7):** 48,7%, contra 38,1% no artigo. É coerente com a precisão mais alta: com menos detecções erradas de baixa confiança, uma fração maior dos falsos positivos é de objetos reais. A relação do A-10 vale nos dois casos: no artigo, 0,727 previsto contra 0,725; na replicação, 0,820 previsto contra 0,819 medido. As conclusões da Tabela 7 se mantêm: o mAP50 sobe (de 0,861 para 0,900 no artigo; de 0,859 para 0,897 na replicação) e o mAP50-95 cai um pouco (de 0,630 para 0,621; de 0,648 para 0,642).
- **Hipóteses (não verificadas):**
  1. o modelo replicado gera menos detecções erradas de baixa confiança. As causas possíveis são a aleatoriedade do treino e diferenças de versão do Ultralytics; o artigo não informa a versão;
  2. o cálculo de P e R a partir do COCOeval considera até 100 detecções por classe por imagem, o que pode cortar detecções em imagens densas e elevar um pouco a precisão;
  3. a forma da média usada pelo artigo (por classe ou global).
- **Consequência:** as conclusões do artigo baseadas em precisão e recall são comparadas pela **tendência**, não pelo valor. Todas as tendências se reproduzem: a precisão cai muito com o modelo N; o recall em O→N é o mais baixo; o O\* aumenta a precisão e o mAP50.
- **Tratamento:** D-14 mantida. O valor global continua relatado ao lado da média por classe.

## A-18. A configuração de treino dos outros três detectores (Seção V-A) tem pontos ambíguos

- **Contexto:** levantamento de 15 e 16/11/2026 para decidir sobre novos detectores ([ANALISE_SEGUNDO_DETECTOR.md](ANALISE_SEGUNDO_DETECTOR.md)).
- **270.000 iterações equivalem a 441 épocas no RUOD:** 270.000 × 16 / 9.800 imagens. No COCO, a mesma configuração 3x dá 37 épocas (270.000 × 16 / 117.266 imagens com anotação). Ao que tudo indica, o número de iterações veio do arquivo de configuração do Detectron2, sem ajuste ao tamanho do RUOD.
- **LR "constante":** o artigo diz "followed by a constant base learning rate of 0.02". O arquivo 3x reduz o LR por 10 em 210.000 e em 250.000 iterações (`SOLVER.STEPS`). Não dá para saber se as quedas foram retiradas.
- **Inicialização:** o arquivo 3x parte só do ResNet-50 do ImageNet (`MODEL.WEIGHTS`). O "COCO pre-trained weights" do artigo indica que os autores trocaram pelo modelo do model zoo treinado no COCO (inferência).
- **Resolução:** o artigo não informa a do Faster R-CNN e a do RetinaNet; o padrão do Detectron2 é o lado menor de 640 a 800 no treino e 800 no teste, com o lado maior até 1.333.
- **DynYOLO:** o artigo diz que os aumentos simples entram nas 15 últimas épocas; nas configurações do repositório (DUO e COCO), entram nas 20 últimas (`stage2_num_epochs = 20`). A configuração para o RUOD não foi publicada. O repositório também usa média móvel dos pesos (EMA) e precisão mista (AMP), que o artigo não menciona.
- **Tratamento:** D-30 e D-31 (propostas). Se o DynYOLO for treinado, a diferença de épocas vira uma decisão própria.

## A-19. A vantagem do YOLO26x em objetos pequenos com os rótulos N depende da escala usada para definir "pequeno"

- **Contexto:** avaliação do YOLO26x (extensão, D-32), em 17/11/2026. Fontes: `results/avaliacao/yolo26x/` e `results/avaliacao/comparacao_yolo11x_yolo26x.md`. A pergunta da extensão é se o YOLO26x, que tem uma atribuição de rótulos voltada para objetos pequenos (STAL), ganha mais que o YOLO11x ao passar dos rótulos O para os N.
- **Na escala principal (800×600, D-15)**, a resposta parece ser sim:
  - mAP50-95 de pequenos de O→O para N→N: −0,017 no YOLO11x e **+0,033** no YOLO26x;
  - em N→N, 0,336 contra 0,275 do YOLO11x;
  - Tabela 9, variante principal: +0,063 no YOLO11x e **+0,130** no YOLO26x.
- **Nas outras escalas, o padrão não se repete:**

  | Escala | Variação de pequenos, O→O → N→N: YOLO11x | YOLO26x |
  |---|---:|---:|
  | 800×600 (principal) | −0,017 | +0,033 |
  | 1920×1080 | +0,057 | −0,001 |
  | resolução original | +0,034 | +0,014 |

  Na Tabela 9, o YOLO26x ganha mais que o YOLO11x em 2 das 6 combinações de variante do UIQM e escala (as duas em 800×600) e menos nas outras 4.
- **Por que acontece:** o limite de "pequeno" é fixo (32² pixels), mas a escala muda quais objetos entram nessa faixa.
  - Em 800×600, um objeto de uma imagem de 1920×1080 é "pequeno" se tiver menos de uns 77×77 pixels na imagem original.
  - Em 1920×1080, só os realmente minúsculos são "pequenos". No RUOD original, eles são poucos (522 caixas na Tabela 1), o que deixa o valor de O→O instável.
  - Os dois modelos diferem justamente nesses objetos de tamanho intermediário.
- **Consequência:** "o YOLO26x tira mais proveito dos rótulos densos em objetos pequenos" só vale na escala principal. Não é robusto à definição de tamanho, e há um treino só por modelo e por domínio. Fica como **indício, não como conclusão**.
- **O que é robusto entre as escalas:** o mAP geral, que não depende da escala; a precisão mais alta do YOLO26x; e as tendências do artigo (queda de O→O para N→N, subconjunto pareado praticamente igual, efeito do O\*).
- **O que resolveria:** mais de um treino por modelo (seeds diferentes), para medir a variação de um treino para outro; e uma análise por faixas de tamanho em pixels da imagem original, em vez de uma única escala.

## Nota: o modo offline impediu uma instalação automática

Ao gerar predições com `save_json=True`, o Ultralytics 8.4 tentou instalar sozinho o pacote `faster-coco-eval` (aviso "requirements: AutoUpdate skipped (offline)"). O `YOLO_OFFLINE=1` dos scripts (D-16) bloqueou a instalação. Não há efeito nas predições, que são gravadas antes dessa etapa.

