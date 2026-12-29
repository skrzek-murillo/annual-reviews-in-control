# Supervising the revision of machining process plans

Fontes, dados e ensaios do artigo *Supervising the revision of machining process plans: A review and tutorial from discrete-event control to agent-assisted CAM*, preparado para o periódico Annual Reviews in Control.

Autores: Murillo Skrzek, Leonardo C. Hernandes, João P. J. Prioli e Anderson L. Szejka.

> **Repositório privado, para conferência dos autores.** A pasta `ensaio_fusion/` traz dados da peça industrial. Não torne este repositório público: o histórico do Git também ficaria visível. Para a publicação, crie um repositório novo só com os arquivos liberados.

## Conteúdo

| Pasta | O que há |
|---|---|
| `artigo/` | Projeto LaTeX do Overleaf, versão de 29/12/2026 |
| `artigo/sections/` | Texto do artigo, um arquivo por seção |
| `artigo/figures/`, `artigo/generated/` | Figuras e linhas de tabelas geradas pelos scripts |
| `artigo/supplementary/` | Dados e scripts do suplemento, descritos no `README.md` da pasta |
| `pdf/Annual_Reviews_in_Control_Paper.pdf` | Artigo, correspondente ao texto de `artigo/` (29 páginas) |
| `pdf/Annual_Reviews_in_Control_V21_Supplement.pdf` | Suplemento, sem mudança desde a V21 (16 páginas) |
| `ensaio_fusion/` | Ensaios no Autodesk Fusion: dados, scripts, figuras e placa de teste |
| `notas/` | Mudanças da V21 e pareceres simulados, que não são decisões da revista |

## Como compilar

```
cd artigo
latexmk -pdf main.tex
latexmk -pdf supplement.tex
```

No Overleaf, envie o conteúdo de `artigo/` e escolha `main.tex` como documento principal.

## Direitos

Todos os direitos reservados aos autores. Ainda não há licença de uso definida.
