# Consolidar os retornos em um entregável ranqueado

O pai não escreve o relatório a partir de "o que ficou na cabeça depois de ler os retornos".
Ele monta um dataset, confere procedência por campo e só então ranqueia. Os erros abaixo
são os que sobrevivem a um `audit` verde — todos produzem relatório bonito e bem citado com
o ranking errado.

## Cada campo vem do filho cujo ÂNGULO era aquele campo

Com vários filhos em eixos diferentes, o mesmo campo sai em vários arquivos com procedência
distinta, e o pai tende a consolidar o **primeiro que abre**. O caso clássico é um campo que
o filho lateral preenche de passagem: o valor "baixo" dele quase sempre significa
**"não procurei"**, não "não existe".

Regra:
- Escolha a fonte **pelo ângulo declarado no dispatch**, não pela ordem de leitura.
- Registre de qual filho veio cada campo (`campo_autor`, `_src`) e imprima a contagem de
  campos com fonte oficial vs. com fonte fraca.
- Onde só o filho lateral respondeu, grave `null` + nota. Não promova estimativa de passagem
  a valor medido para "não deixar o campo vazio".

## Campo contaminado dentro de fórmula de score é erro lavado

Um score composto (`nota×10 + peso_a/25 − penalidade_b`) transforma o valor ruim em ordenação
numérica, que lê como medição. Duas obrigações:

1. Audite a procedência de **cada insumo** antes de rodar a fórmula.
2. Quando um insumo mudar, **refaça o ranking inteiro** com o script — não reordene à mão só
   os itens que você notou. Correção manual deixa o resto da lista no ordenamento antigo e
   cria uma tabela que contradiz a própria nota.

Imprima o ranking completo (não só o top 10) depois de qualquer mudança de insumo: é onde se
vê o item que pulou 15 posições por um campo que ninguém conferiu.

## Antes de publicar, re-derive os números você mesmo

Receita que pega o erro que o `audit` não pega (ele confere URL, não cálculo):

```python
# para cada ficha: recalcule o campo numérico do zero e compare com o declarado
for n in fichas:
    if n.get("valor") is None:
        continue
    esperado = round(t * n["taxa_pct"] / 100, 2)   # troque pela fórmula do campo
    if abs(esperado - n["valor"]) / max(n["valor"], 1) > 0.02:
        print(n["id"], n["valor"], esperado)
```

Tolerância de 2% separa arredondamento de erro real. Corrija a ficha, não o texto do
relatório — e diga no entregável qual foi a base de cálculo.

## Contradição entre filhos: desempate na fonte, não no voto

Quando dois filhos leem o mesmo objeto em sentidos opostos, o desempate é uma sonda primária,
não a escolha do número mais conveniente. Duas armadilhas simétricas:

- **Vence o mais específico, não o mais recente.** Dois valores legítimos podem descrever
  objetos diferentes — resolva nomeando o objeto, não escolhendo um valor.
- **O valor pode não ser nenhuma das duas hipóteses.** Antes de escolher entre A e B, verifique
  se existe uma terceira classificação oficial que explica os dois.

Se a sonda não existir, deixe o slot `contradito` e **escreva os dois valores com a condição de
cada um** no relatório. Escolher em silêncio para o `audit` passar é o pior dos três desfechos.

## O relatório tem que aceitar a própria correção

Quando você descobre que um número anterior seu estava errado, a correção **abre a resposta** e
entra nominalmente na seção de frases não sustentadas — não fica no rodapé nem some. Quem lê
decide com base no que foi entregue; um erro corrigido em silêncio faz ele decidir sobre o
número velho.

Consequência de forma: se a correção derruba um item do top, o substituto precisa entrar com
ficha completa e as contagens em prosa têm de ser regeradas do dataset — inclusive a frase que
citava o item derrubado.
