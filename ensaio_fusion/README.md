# Ensaios Fusion

Dados e scripts dos ensaios de CAM usados no artigo e no suplemento.

### O furo B05 supervisionado corte a corte

`scripts/two_cut_route.py` reproduz dois programas exportados (passe nominal de 20 mm, e corte de 22 mm seguido do passe nominal) sobre dois estoques de entrada (o previsto e um com rebaixo imposto de 22 mm por 6 mm). O supervisor de `route_model.py` só vê um estoque quando o compara. Os resultados estão em `dados/two_cut_route.json`.

| Ensaio | Perda em S0, S1 e S2 (mm³) | Primeira perda | Comparações e cortes, comparando tudo | Comparações e cortes, último primeiro |
|---|---|---|---|---|
| A, nominal no estoque previsto | 0; 0 | nenhuma | 2 e 1 | 1 e 1 |
| B, 22 mm e nominal no estoque previsto | 0; 1188,81; 1188,81 | corte 1 | 3 e 2 | 4 e 3 |
| C, nominal no estoque danificado | 396,27; 396,27 | estoque de entrada | 3 e 1 | 3 e 2 |
| D, 22 mm e nominal no estoque danificado | 396,27; 1188,81; 1188,81 | estoque de entrada, depois corte 1 | 4 e 2 | 7 e 5 |

O dano de C e D foi imposto no cálculo. O Fusion não foi executado sobre o estoque danificado.

O script pertence à estrutura do .zip do Overleaf (`supplementary/fusion_trials/scripts`) e deve ser executado lá. A cópia aqui serve para consulta.

## Onde cada resultado aparece

| Arquivo | Artigo | Suplemento |
|---|---|---|
| T1_estoques.csv | Tabela 8 | Tabela S9 |
| stock_profiles_original.csv, T7_facetas.csv | Figura 7 | Tabela S14 |
| T2_furos.csv | Seção 6.1 (texto) | |
| T3_validade_224.csv | Seções 5.4 e 6.3 (texto) | Tabela S16 |
| T4_revisao_estoque.csv | Seção 6.3 (texto) | Tabela S17 |
| T5_rotas_corrigidas.csv | Tabela 8 | Tabela S13 |
| T6_prevalencia.csv | Figura 3 | |
| T8_colisoes_fusion.csv | Tabela 8 | Tabela S11 |
| T9_furos_S3.csv | Seção 6.1 (texto) | Tabela S15 |
| T10_perda_S3.csv, T10b_picos_S3.csv | Seção 6.1 (texto) | Tabela S10 |
| T11_colisoes_por_operacao.csv | | Tabela S12 |
| placa_nativa_*, placa_validade_nativa* | Seções 6.2 e 6.3 (texto) | Tabelas S21 e S23 |
| two_cut_route.json | Tabela 9 e Figura 8 | Tabela S20 |
| plate_origin.csv, plate_origin_plans.csv | Seção 6.2 (texto) | Tabela S24 |
| fig_percursos_S1_S4, route_toolpaths | Figura 5 | |
| fig_estoques_S1_S4, route_stocks | Figura 6 | |
| fig_excesso_S1_S4 | não usada | não usada |

**Avisos da placa.** Na primeira geração (arquivos `ressalto10`), as operações eram válidas, mas o Fusion emitiu aviso de passes descartados nas seis operações afetadas. A série principal não teve avisos.

**Antes de publicar.** Este pacote é de uso interno. Ele traz `dados/parametros_rotas.json`, coordenadas da peça em `T10b_picos_S3.csv` e a figura `fig_excesso_S1_S4`, que ficaram fora do .zip do Overleaf por exporem a peça industrial. As Figuras 5 e 6 foram liberadas pelo autor.

**Tabela T10.** A coluna de penetração normal contém a menor distância dos pontos cortados à malha refinada. Ela coincide com a normal da face, exceto perto de arestas.

"Estudo original" designa abaixo os projetos e relatórios de partida, que os ensaios conferiram.

Executados em 28/12/2026 no Autodesk Fusion 2707.1.38, por script, sobre cópias dos quatro documentos originais. Os relatórios do estudo original vieram da versão 2705.1.30. Nenhum código NC de máquina foi gerado e nenhum corte físico foi feito.

## O que foi executado

1. **Reprodução.** As distâncias de corte e avanço rápido das 14 operações, lidas nas cópias, coincidem com os relatórios do estudo original. Os quatro STL e o STEP têm os mesmos SHA-256 registrados no estudo original, e os volumes dos STL foram recalculados com o mesmo resultado (7627,13, 7720,76, 7522,42 e 7724,30 cm³).
2. **Simulação independente.** As posições da ferramenta foram exportadas com `cldump.cps` e reproduzidas em um mapa de alturas (`zmap.py`), sem facetas na ferramenta. Passo de 0,1 mm, conferido com 0,125 mm. O passo de 0,2 mm não serve para volumes absolutos, porque alinha a malha com paredes em múltiplos de 0,5 mm.
3. **Troca real de ferramentas.** 28 ensaios com diâmetro reduzido em 10% (todos os subconjuntos de ferramentas de cada rota) e 4 controles que alteram só a descrição. Em outros 7 ensaios a operação editada foi regenerada.
4. **Correção das rotas.** Desbastes e passe circular acrescentados até liberar os cinco furos nas quatro rotas.
5. **Placa.** Os 60 planos do estudo original refeitos com 72 operações nativas do Fusion.

## Resultados

### Estoque final (T1_estoques.csv, cm³)

| Rota | Excesso no estudo original (STL) | Excesso na simulação independente | STL acima da simulação | Material atravessado em avanço rápido |
|---|---|---|---|---|
| S1 | 207,34 | 153,92 | 34,7% | 0 |
| S2 | 300,97 | 257,97 | 16,7% | 5,2 |
| S3 | 102,63 | 72,78 | 41,0% | 347,0 |
| S4 | 304,51 | 296,22 | 2,8% | 267,6 |

Entre 95% e 99% da diferença está junto a paredes verticais. Longe delas a diferença mediana é zero. O furo de 10 mm no STL é um decágono de 73,47 mm², 6,5% menor que o círculo. A ordem das rotas por excesso não muda.

### Furos (T2_furos.csv)

- **Rota S3.** A operação circular tem só duas faces selecionadas, as dos furos 02 e 05. Os furos 01, 03 e 04 terminam com o sobremetal de 0,50 mm do adaptativo. São, portanto, **dois** furos com sobremetal zero em S3, e não cinco.
- **Nenhum dos 20 pares rota e furo termina aberto no diâmetro nominal até a base.** Mesmo nos furos 02 e 05 de S3 fica um disco central de cerca de 18 mm de diâmetro e 0,5 mm de espessura. O raio previsto pela análise radial ideal do estudo original era 9,25 mm.

### Validade nativa (T3_validade_224.csv e T4_revisao_estoque.csv)

- Logo após a edição, o Fusion invalidou somente as operações que usam a ferramenta alterada. Aplicado às 224 decisões do estudo original, isso dá 112 marcadas e **47 dependentes não marcadas**, os mesmos números que o estudo original obteve por modelo.
- Alterar só a descrição não invalidou nenhuma operação.
- **Ressalva.** Depois de regenerar a primeira operação, o Fusion passou a invalidar as operações seguintes que usam usinagem de resto (2 de 14 operações posteriores). As outras 12 continuaram válidas. O estoque de entrada mudou em 13 das 14, por volumes entre 0,03 e 73,6 cm³. Quatro dessas mudanças são inferiores a 0,05 cm³ e foram medidas com passo de 0,2 mm, portanto não devem ser tratadas como relevantes.
- Só o diâmetro da ferramenta foi alterado. O diâmetro do ressalto ficou fixo em parte das ferramentas.

### Rotas com os cinco furos prontos (T5_rotas_corrigidas.csv)

| Rota | Tempo original (s) | Tempo corrigido (s) | Excesso total (cm³) | Excesso nos furos (cm³) |
|---|---|---|---|---|
| S1 | 5145 | 8060 | 140,80 | 0,009 |
| S2 | 5684 | 11981 | 96,32 | 0,009 |
| S3 | 10395 | 16329 | 67,96 | 0,009 |
| S4 | 4368 | 12254 | 68,11 | 0,009 |

**S4 deixa de ser a mais rápida e S1 passa a ser.** O resultado comum vale para os cinco furos. O material restante fora deles ainda difere entre as rotas. As correções são uma solução possível, não a ótima, e S3 mantém o passe circular original. Na simulação independente, as rotas corrigidas não têm avanço rápido através do material.

Os tempos são avanço de corte mais avanço rápido a 5000 mm/min mais 15 s por ferramenta distinta. Essa regra reproduz os tempos dos relatórios, inclusive a parcela que o estudo original deixou sem explicação.

### Placa (placa_nativa_0.05.csv)

- 60 de 60 classificações iguais às dos sólidos ideais do estudo original, com 15 planos corretos. O maior erro entre os corretos é 0,022% do volume do furo e o menor entre os incorretos é 0,81%.
- **O Fusion marcou as 72 operações como válidas, sem erro nem aviso, embora 45 planos produzam geometria errada.**
- A triagem do estudo original repete os números publicados, incluindo os seis planos aceitos com corte anterior excessivo.
- **Incidente não planejado.** Na primeira geração, a fresa de 4 mm herdou um ressalto de 10 mm. O Fusion compensou pelo ressalto e deixou de 34% a 75% do furo por cortar nos seis planos com órbitas completas, com as operações válidas. A triagem do estudo original também os aceitaria, porque não lê o ressalto. Os dados estão nos arquivos `ressalto10`.

### Economia de verificações (T6_prevalencia.csv)

Reponderação aritmética dos resultados, sem novo ensaio, com a taxa de detecção de 39 em 45 mantida. Os 37,1% do estudo original correspondem a 75% de planos com falha. Com 5% a economia é 4,1%, e com 10% é 7,9%.

### Colisões na simulação do próprio Fusion (T8_colisoes_fusion.csv)

| Rota | Colisões no Fusion | Avanços rápidos através do material na simulação independente |
|---|---|---|
| S1 | 0 | 0 |
| S2 | 4 | 3 |
| S3 | 21 | 18 |
| S4 | 58 | 58, dos quais 23 acima de 1 mm³ |
| S1 corrigida | 0 | 0 |
| S2 corrigida | 1 | 0 |
| S3 corrigida | 0 | 0 |
| S4 corrigida | 0 | 0 |

- O Fusion acusa colisão em S2, S3 e S4 e nenhuma em S1. Sem a última operação, S2 e S3 dão 3 e 18, iguais à simulação independente. As colisões a mais (1 e 3) surgem no contorno final de S2 e no adaptativo final de S3 e são avanços rápidos rentes à parede do material (ver T11).
- O campo lido dá só o total. Ele soma avanço rápido através do material com contato de haste ou suporte, sem separar os tipos. A atribuição ao avanço rápido vem da coincidência das contagens. Nenhuma ferramenta tem suporte definido. Converter os avanços rápidos em avanço alto não mudou a contagem de S3, então esse teste não separou os tipos.
- S1 e S4 corrigidas foram simuladas depois e não têm colisão.

### Colisões por operação e rotas corrigidas (T11_colisoes_por_operacao.csv)

Lidas no painel Problemas do Fusion, com a verificação em 100%, em cópias. A S1 original não foi relida.

| Rota | Erros no Fusion | Onde |
|---|---|---|
| S2 | 4 | furação 3, contorno 1 |
| S3 | 21 | Plano1 15, furação 3, adaptativo final 3 |
| S4 | 58 | contorno 45, Plano1 10, furação 3 |
| S1 corrigida | 0 | |
| S2 corrigida | 1 | contorno, "Movimento rápido no bloco" |
| S3 corrigida | 0 | |
| S4 corrigida | 0 | |

- O total por operação foi lido no painel para a primeira operação da lista e, nas demais, pela posição das marcas na barra da simulação, que é proporcional à distância percorrida. Na S4 a divisão entre Plano1 e furação usa também a simulação sem a furação (55). O tipo foi lido só nas primeiras linhas visíveis de cada lista.
- Na S2 corrigida, a marca fica no começo do contorno e coincide com a primeira descida rápida, em X -193,50 e Y -107,01, de Z 15 a Z -1. Na reprodução a ferramenta de 10 mm passa rente a uma sobra de 0,15 mm de altura: a folga lateral vai de +0,010 mm (passo de 0,02 mm) a -0,005 mm (passo de 0,01 mm). O volume removido é zero ou 0,0006 mm³. É contato de raspão, no limite da resolução.
- As três marcas a mais da S3 coincidem com movimentos rápidos do adaptativo final que também passam rentes ao material: folga entre 0 e 0,1 mm na reprodução com passo de 0,1 mm.
- A identificação do movimento é inferida pela posição da marca. Ir até a colisão na tela exige clique real do mouse e não foi feito.

### Perda de material na S3 (T10_perda_S3.csv, T10b_picos_S3.csv)

Referência refinada: malha nominal com 189.832 triângulos e tolerância de 0,0005 mm, exportada de uma cópia.

| Passo (mm) | Perda, malha original (mm³) | Perda, malha refinada (mm³) | Maior diferença vertical (mm) | Maior penetração normal à superfície (mm) |
|---|---|---|---|---|
| 0,100 | 4,658 | 4,260 | 4,276 | 0,0099 |
| 0,125 | 5,040 | 4,670 | 14,630 | 0,0102 |
| 0,200 | 4,966 | 4,614 | 10,779 | 0,0096 |

- `max_gouge_mm` mede a diferença na vertical. Os picos são 7 colunas isoladas da grade, todas sobre paredes quase verticais. Nelas o corte está a no máximo 0,0019 mm da superfície refinada, medido na normal. No sólido exato a distância é de até 0,0021 mm. São efeito da discretização.
- Refinar em volta de cada pico (0,02 e 0,005 mm) muda a altura do pico de 0,05 até 31 mm e deixa faixas de no máximo 0,0012 mm de largura. A altura não converge, o volume sim.
- Resta uma perda rasa de 4,3 a 4,7 mm³, quase toda da operação 2 (espiral), com penetração de até 0,010 mm. A tolerância programada nessa operação é 0,01 mm. A perda é compatível com essa tolerância e não some ao refinar a referência ou os arcos.

### Furos da S3 antes e depois das operações 4 e 5 (T9_furos_S3.csv)

Reprodução local de cada furo com passos de 0,1, 0,05 e 0,025 mm, com arcos linearizados a 0,0005, 0,002 e 0,02 mm, em seis alturas acima da base (0,25, 1, 5, 17, 34 e 40 mm). Valores abaixo: passo de 0,025 mm e arcos a 0,002 mm. A folga é a diferença entre o raio nominal e o raio do círculo com a mesma área aberta.

| Furos | Altura | Antes da op. 4 (ocupado) | Depois da op. 4 | Depois da op. 5 | Folga final |
|---|---|---|---|---|---|
| 01, 03 e 04 | 1 a 40 mm | 67,34% | 67,34% | 12,02% | 0,542 mm |
| 01, 03 e 04 | 0,25 mm | 67,34% | 67,34% | 67,34% | 3,750 mm |
| 02 e 05 | 1 a 40 mm | 100% | 21,73% | 0,01% | 0,001 mm |
| 02 e 05 | 0,25 mm | 100% | 21,98% | 21,98% | não se aplica, resta o disco central |

- A operação 4 não toca nos furos 01, 03 e 04. Quem os alarga é a operação 5, que deixa o sobremetal programado de 0,50 mm.
- Em 02 e 05 a operação 4 leva a parede ao nominal e deixa um núcleo central de cerca de 18 mm em toda a altura. A operação 5 remove o núcleo, menos os últimos 0,5 mm.
- Entre 1 e 40 mm o resultado não muda com a altura. Mudar o passo altera a folga final em até 0,006 mm. Arcos a 0,02 mm elevam a folga de 02 e 05 a 0,013 mm.
- A malha exportada do Fusion dá 0,680 mm nos furos 01, 03 e 04 e 0,132 mm em 02 e 05, também iguais entre 1 e 40 mm. A diferença para a reprodução é das facetas.
- O estoque intermediário vem da reprodução. A malha do Fusion existe só para o estado final e em uma única resolução, a da exportação do estudo original.

### Figuras (pasta `figuras`)

- `fig_estoques_S1_S4`: estoque final das quatro rotas. A forma vem dos STL da simulação do Fusion. A cor mostra a operação que fez o último corte em cada ponto, segundo a reprodução. Os pontos vermelhos são os avanços rápidos que removem mais de 1 mm³ na reprodução (0, 3, 18 e 23), desenhados na superfície visível mais próxima. As colisões no título são as contadas pelo Fusion.
- `fig_percursos_S1_S4`: percursos capturados na janela do Fusion, sobre a peça nominal, com câmera idêntica nas quatro cópias.
- `fig_excesso_S1_S4`: altura do material restante acima da peça nominal, vista de cima.
- A figura dos estoques é uma renderização dos dados exportados, não uma captura da tela de simulação.

## Limites

- Continua havendo uma peça industrial e uma placa construída. Nada aqui estima generalização.
- Os tempos de programação e as sessões com agentes não foram repetidos.
- A simulação ignora porta-ferramenta, fixação, forças e dinâmica. O avanço rápido através do material foi depois comparado com a contagem de colisões do Fusion (T8).
- Na cópia de S4, a operação Plano1 já estava inválida e o Fusion a omitiu do pós-processamento. Foi regenerada, com as mesmas distâncias do relatório.
- O S4 corrigido não foi guardado como f3d. Ele se refaz com `reparo_fusion.py`.

## Conteúdo

`dados` tem as tabelas T1 a T11 e os registros por ensaio. `scripts` tem o código. `figuras` tem as imagens das quatro rotas. `placa` tem o STEP, o f3d e as trajetórias da placa. Os modelos, as trajetórias e os STL da peça industrial ficaram fora do pacote por revelarem a geometria dela. Os scripts que dependem desses arquivos não rodam só com o pacote. Substitua `PASTA_DO_ENSAIO` e `ID_DA_COPIA_S4` antes de usar os scripts do Fusion.
