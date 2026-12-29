# Parecer do revisor, rodada 8 (V21)

Parecer simulado, não é decisão da revista.

**Veredito: revisão menor.** A Figura 1 ficou mais completa e legível, mas agora diz três coisas que o artigo não diz. As correções são curtas, na figura e na legenda. O resto do artigo continua aceito.

## Obrigatório
1. **Commit or reject.** A pergunta é "What happens to a rejected proposal?" e a primeira resposta é "release". Uma proposta rejeitada não é liberada. Deixar "edit, restart or refer"; a seta para Released plan já mostra a liberação.
2. **Quadro F.** O quadro em volta das cinco funções pode ser lido como prova formal do ciclo inteiro. O artigo diz o contrário: só 4 dos 30 estudos têm F, e nenhum reúne S, V e F explícitos. A legenda não explica o quadro. Acrescentar, por exemplo: "The dashed frame marks F, a property that a study may prove for part of the cycle. It is not a step, and it does not mean that the whole cycle is proved."
3. **Resultados da triagem.** Com "conflict" e "missing" visíveis, a única saída de Withhold leva a Verify. Pela definição de D e por E1, só "pass" segue para a verificação. Acrescentar à legenda, por exemplo: "The figure is simplified: only a proposal that passes goes on to verification, and the direct exits of the screen and the return from the engineer are shown in Fig. 2."
4. **Azul (pedido do Murillo).** Os números de seção dentro da figura estão em azul, por serem links. Usar `\ref*` ou cor cinza.

## Opcional
1. Seção 3, primeira frase: diz que quatro linhas de pesquisa trazem uma pergunta cada e cita a Fig. 1, que agora mostra cinco perguntas, uma por função. Sugestão: "each contributes one question for a planning supervisor. Figure 1 relates their concepts to the five functions."
2. Alinhar a linha de base de "diagnosis" e "state estimation".

## Verificado
- As setas e os sentidos da V20 foram mantidos. A seta de Commit or reject para Engineer concorda com `refer`, e os três motivos são os da Figura 2.
- Omitir a volta por `supply` não engana, desde que a legenda avise (item 3).
- "computed or measured" tem apoio na Seção 4.2, e "recorded links or geometry" na 4.3.
- Os números de seção estão certos: D 4.4, V 4.5, C 4.6, A 4.3, S 4.2.
- A figura é legível no tamanho impresso e em cinza. É densa, mas organizada, e não repete as Figuras 2 e 4.
- Fora da Figura 1 e da legenda, mudaram só rótulos internos e o alinhamento das etiquetas da Figura 4. O texto do suplemento é idêntico. São 30 páginas.

## Não verificado
Não recompilei o pacote Overleaf nem comparei o pacote Fusion desta versão.
