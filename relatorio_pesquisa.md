# Precarização do Trabalho no Brasil — Análise de Dados (PNAD Contínua / IBGE)

Fonte: IBGE — PNAD Contínua Trimestral, via API SIDRA (dados abertos, gratuitos).
Recorte: 44 trimestres (2015T2 a 2026T1). Todos os números abaixo saíram da execução do script.

## Etapa 1 — Escolha da base
Base escolhida: **PNAD Contínua (IBGE), acessada pela API SIDRA**.

Tabelas usadas:
- 4093 — informalidade, desocupação e força de trabalho **por sexo** (Brasil e UF)
- 6402 — mesmos indicadores **por cor ou raça**
- 4094 — **faixa etária**
- 4095 — **nível de instrução**
- 4097 — **posição na ocupação** (vínculos: com/sem carteira, doméstico, público, conta própria, empregador)
- 5439 — **rendimento médio real** por posição na ocupação

Por que essa base: é a única fonte oficial que reúne, na mesma pesquisa, *taxa de informalidade* (indicador direto de precarização), desemprego, tipo de vínculo, rendimento e todos os recortes sociodemográficos pedidos (sexo, cor/raça, idade, escolaridade, região), com série trimestral desde 2012, amostra probabilística nacional e acesso programático estável (JSON, sem cadastro). RAIS/CAGED cobrem apenas o emprego formal — justamente o que não capta informalidade; DIEESE e IPEA em grande parte reprocessam a própria PNADC.

## Etapa 2 — Preparação
Download automático via `requests` (JSON do SIDRA, cache local em CSV) → `DataFrame`; renomeação de colunas para snake_case; `Valor` convertido para numérico com `errors="coerce"`; remoção de duplicidades e de linhas sem valor; trimestre ("1º trimestre 2026") convertido para `pd.Period` trimestral; seleção apenas das variáveis relevantes (indicador, categoria, período, valor). **Valores nulos após limpeza: 0 em todas as sete bases.**

## Etapa 3 — Filtragem
Filtros aplicados: indicador (informalidade × desocupação); sexo; cor ou raça; faixa etária; nível de instrução; 27 UFs; categorias de vínculo; posição na ocupação para renda; recorte temporal (série completa × último trimestre).

## Etapa 4 — Análise exploratória (resultados)

Taxa de informalidade (%) — média da série:
| Grupo | Média | Mín | Máx |
|---|---|---|---|
| Total | 39,3 | 36,6 | 41,0 |
| Homens | 40,6 | 38,1 | 42,1 |
| Mulheres | 37,5 | 34,6 | 39,6 |
| Branca | 33,2 | 30,9 | 34,7 |
| Preta | 41,9 | 38,3 | 43,9 |
| Parda | 45,0 | 41,6 | 46,9 |

Taxa de desocupação (%) — média da série: Total 10,4; Homens 8,7; Mulheres 12,4; Branca 8,3; Preta 12,8; Parda 11,9.

Rendimento médio mensal real (R$) por posição: Empregador 8.220 (dp 495); Total 3.206; Empregado 3.130 (dp 131); Conta própria 2.547 (dp 210).

Composição dos vínculos (1º tri 2026, % dos ocupados nas categorias analisadas): privado com carteira 38,9%; **conta própria 25,8%**; privado sem carteira 13,2%; setor público 12,6%; doméstico 5,4%; empregador 4,2%.

Informalidade por idade: 14–17 anos 72,8%; 60+ 52,2%; 18–24 39,4%; 40–59 35,8%; 25–39 33,5%.

Informalidade por instrução: sem instrução 70,8%; fundamental incompleto 62,6%; médio incompleto 52,2%; médio completo 34,3%; **superior completo 19,0%**.

Informalidade por UF: maiores — Maranhão 57,6%, Pará 56,5%, Amazonas 53,2%, Bahia 50,6%, Piauí 50,2%; menores — Santa Catarina 25,4%, DF 28,1%, MS 29,8%, SP 30,0%, RS 30,2%.

Correlação informalidade × rendimento médio real: **r = −0,68**.

## Etapa 5 — Visualizações geradas
Linha (informalidade por sexo), linha (desocupação por cor/raça), barras (faixa etária), barras (instrução), barras (27 UFs), pizza (vínculos), linha (rendimento por posição), boxplot (dispersão de rendimento), histograma (distribuição da informalidade), heatmap (informalidade média anual por cor/raça), dispersão com regressão (informalidade × rendimento). Arquivos em `saidas/`.

## Etapa 6 — Interpretação
1. **Patamar estrutural.** A informalidade oscila numa faixa estreita (36,6%–41,0%) em 11 anos: não é choque conjuntural, é característica estrutural do mercado de trabalho brasileiro. Cerca de 4 em cada 10 ocupados estão fora da proteção previdenciária e trabalhista.
2. **Sexo.** Homens têm informalidade maior (40,6% vs 37,5%), mas mulheres têm desocupação muito superior (12,4% vs 8,7%). A precarização é assimétrica: eles em vínculos frágeis, elas na exclusão do emprego e na sobrerrepresentação do trabalho doméstico (5,4% dos vínculos).
3. **Raça.** Pretos e pardos têm informalidade 9 a 12 p.p. acima dos brancos e desocupação até 55% maior. O heatmap mostra que a distância se mantém ano a ano — desigualdade persistente, não flutuação amostral.
4. **Idade.** O pico em 14–17 anos (72,8%) indica entrada no mercado já sem contrato; o repique em 60+ (52,2%) mostra reinserção precária de aposentados e idosos, empurrados pela insuficiência de renda.
5. **Escolaridade.** Gradiente quase monotônico: 70,8% sem instrução contra 19,0% com superior completo. Escolaridade é o principal filtro de acesso ao vínculo formal, o que transmite desigualdade educacional para o mercado de trabalho.
6. **Região.** Informalidade no Maranhão (57,6%) é mais que o dobro de Santa Catarina (25,4%), reproduzindo a divisão econômica Norte/Nordeste × Sul/Sudeste-CO.
7. **Vínculos e renda.** Um quarto dos ocupados é conta própria — categoria com o menor rendimento (R$ 2.547) e sem garantias (férias, FGTS, seguro-desemprego). A correlação negativa (−0,68) entre informalidade e rendimento médio indica que períodos de maior informalização coincidem com pior remuneração agregada: a informalidade não é apenas ausência de contrato, é rebaixamento de renda.

**Impactos:** menor arrecadação e desequilíbrio previdenciário; famílias sem proteção contra desemprego, doença e maternidade; menor produtividade e menor qualificação (baixo incentivo a treinar mão de obra sem vínculo); reprodução intergeracional da desigualdade racial e regional.

## Etapa 7 — Conclusão
Os dados da PNAD Contínua mostram que a precarização no Brasil é estrutural, estável em torno de 39% de informalidade, e distribuída de forma desigual: atinge mais pretos e pardos, adolescentes e idosos, pessoas de baixa escolaridade e residentes do Norte/Nordeste. O crescimento do trabalho por conta própria (25,8% dos vínculos) combinado ao seu rendimento mais baixo (R$ 2.547, 21% abaixo dos empregados) e à correlação negativa entre informalidade e renda (r = −0,68) sustenta a tese de que a flexibilização dos vínculos, na prática observada, associa-se a menor proteção social e menor remuneração — e não a maior autonomia econômica do trabalhador.

## Execução
```bash
pip install pandas matplotlib seaborn requests
python analise_precarizacao.py
```
O download é automático (API SIDRA, sem cadastro). Saídas em `saidas/` (11 PNGs + `relatorio_estatistico.txt`); dados brutos ficam em cache em `saidas/cache/`.
