import io
import os
import textwrap

import matplotlib
matplotlib.use("Agg")

import matplotlib.pyplot as plt
import pandas as pd
import requests
import seaborn as sns

SIDRA_BASE = "https://apisidra.ibge.gov.br/values"
OUTPUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "saidas")
CACHE_DIR = os.path.join(OUTPUT_DIR, "cache")
PALETTE = ["#1b3a5c", "#2f7fa8", "#57bfa2", "#e0a458", "#c1524d", "#7d5ba6"]

sns.set_theme(style="whitegrid", palette=PALETTE)
plt.rcParams.update({"figure.dpi": 130, "axes.titleweight": "bold", "font.size": 10})


def ensure_dirs():
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    os.makedirs(CACHE_DIR, exist_ok=True)


def fetch_sidra(path, cache_name):
    cache_path = os.path.join(CACHE_DIR, cache_name + ".csv")
    if os.path.exists(cache_path):
        return pd.read_csv(cache_path, dtype=str)
    response = requests.get(SIDRA_BASE + path, timeout=180)
    response.raise_for_status()
    payload = response.json()
    frame = pd.DataFrame(payload[1:]).rename(columns=payload[0])
    frame.to_csv(cache_path, index=False)
    return frame


def clean_sidra(frame, rename_map):
    frame = frame.drop_duplicates().copy()
    frame = frame[list(rename_map.keys())].rename(columns=rename_map)
    frame["valor"] = pd.to_numeric(frame["valor"], errors="coerce")
    frame = frame.dropna(subset=["valor"])
    for column in frame.columns:
        if column != "valor":
            frame[column] = frame[column].astype(str).str.strip()
    return frame.reset_index(drop=True)


def quarter_to_period(label):
    number, year = label.split("\u00ba trimestre ")
    return pd.Period(year=int(year), quarter=int(number), freq="Q")


def load_datasets():
    serie_sexo = clean_sidra(
        fetch_sidra("/t/4093/n1/all/v/12466,4099/p/last%2044/c2/all", "serie_sexo"),
        {"Trimestre": "trimestre", "Vari\u00e1vel": "indicador", "Sexo": "sexo", "Valor": "valor"},
    )
    cor_raca = clean_sidra(
        fetch_sidra("/t/6402/n1/all/v/12466,4099/p/last%2044/c86/all", "cor_raca"),
        {"Trimestre": "trimestre", "Vari\u00e1vel": "indicador", "Cor ou ra\u00e7a": "cor_raca", "Valor": "valor"},
    )
    idade = clean_sidra(
        fetch_sidra("/t/4094/n1/all/v/12466,4099/p/last%201/c58/all", "idade"),
        {"Trimestre": "trimestre", "Vari\u00e1vel": "indicador", "Grupo de idade": "faixa_etaria", "Valor": "valor"},
    )
    instrucao = clean_sidra(
        fetch_sidra("/t/4095/n1/all/v/12466,4099/p/last%201/c1568/all", "instrucao"),
        {"Trimestre": "trimestre", "Vari\u00e1vel": "indicador", "N\u00edvel de instru\u00e7\u00e3o": "instrucao", "Valor": "valor"},
    )
    uf = clean_sidra(
        fetch_sidra("/t/4093/n3/all/v/12466,4099/p/last%201/c2/6794", "uf"),
        {"Unidade da Federa\u00e7\u00e3o": "uf", "Trimestre": "trimestre", "Vari\u00e1vel": "indicador", "Valor": "valor"},
    )
    posicao = clean_sidra(
        fetch_sidra("/t/4097/n1/all/v/4090/p/last%2044/c11913/all", "posicao"),
        {"Trimestre": "trimestre",
         "Posi\u00e7\u00e3o na ocupa\u00e7\u00e3o e categoria do emprego no trabalho principal": "posicao",
         "Valor": "valor"},
    )
    rendimento = clean_sidra(
        fetch_sidra("/t/5439/n1/all/v/5932/p/last%2044/c12029/all", "rendimento"),
        {"Trimestre": "trimestre", "Posi\u00e7\u00e3o na ocupa\u00e7\u00e3o no trabalho principal": "posicao",
         "Valor": "valor"},
    )
    for frame in (serie_sexo, cor_raca, posicao, rendimento):
        frame["periodo"] = frame["trimestre"].map(quarter_to_period)
        frame["ano"] = frame["periodo"].map(lambda p: p.year)
    return {
        "serie_sexo": serie_sexo,
        "cor_raca": cor_raca,
        "idade": idade,
        "instrucao": instrucao,
        "uf": uf,
        "posicao": posicao,
        "rendimento": rendimento,
    }


def label_indicador(frame):
    frame = frame.copy()
    frame["indicador_curto"] = frame["indicador"].str.contains("informalidade").map(
        {True: "Taxa de informalidade", False: "Taxa de desocupação"}
    )
    return frame


def describe(frame, group_cols, value_col="valor"):
    stats = (
        frame.groupby(group_cols)[value_col]
        .agg(["count", "mean", "median", "std", "min", "max"])
        .round(2)
    )
    stats.columns = ["n", "media", "mediana", "desvio_padrao", "minimo", "maximo"]
    return stats


def save_fig(fig, name):
    path = os.path.join(OUTPUT_DIR, name + ".png")
    fig.tight_layout()
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)
    return path


def plot_serie_sexo(serie):
    dados = serie[serie["indicador_curto"] == "Taxa de informalidade"]
    fig, ax = plt.subplots(figsize=(10, 5))
    for i, (sexo, grupo) in enumerate(dados.groupby("sexo")):
        grupo = grupo.sort_values("periodo")
        ax.plot(grupo["periodo"].dt.to_timestamp(), grupo["valor"], label=sexo,
                color=PALETTE[i], linewidth=2)
    ax.set_title("Taxa de informalidade no Brasil por sexo (PNAD Contínua)")
    ax.set_xlabel("Trimestre")
    ax.set_ylabel("Taxa de informalidade (%)")
    ax.legend(title="Sexo")
    return save_fig(fig, "01_linha_informalidade_sexo")


def plot_desocupacao_cor(cor_raca):
    dados = cor_raca[cor_raca["indicador_curto"] == "Taxa de desocupação"]
    fig, ax = plt.subplots(figsize=(10, 5))
    for i, (cor, grupo) in enumerate(dados.groupby("cor_raca")):
        grupo = grupo.sort_values("periodo")
        ax.plot(grupo["periodo"].dt.to_timestamp(), grupo["valor"], label=cor,
                color=PALETTE[i], linewidth=2)
    ax.set_title("Taxa de desocupação por cor ou raça (PNAD Contínua)")
    ax.set_xlabel("Trimestre")
    ax.set_ylabel("Taxa de desocupação (%)")
    ax.legend(title="Cor ou raça")
    return save_fig(fig, "02_linha_desocupacao_cor")


def plot_barras_categoria(frame, categoria, titulo, arquivo):
    ultimo = frame["trimestre"].iloc[-1]
    dados = frame[(frame["trimestre"] == ultimo) & (frame[categoria] != "Total")]
    fig, ax = plt.subplots(figsize=(10, 5.5))
    sns.barplot(data=dados, y=categoria, x="valor", hue="indicador_curto", ax=ax)
    for container in ax.containers:
        ax.bar_label(container, fmt="%.1f", padding=2, fontsize=8)
    ax.set_title(f"{titulo} — {ultimo}")
    ax.set_xlabel("Percentual (%)")
    ax.set_ylabel("")
    ax.legend(title="Indicador", loc="lower right")
    return save_fig(fig, arquivo)


def plot_uf(uf):
    dados = uf[uf["indicador_curto"] == "Taxa de informalidade"].sort_values("valor")
    fig, ax = plt.subplots(figsize=(8, 9))
    sns.barplot(data=dados, y="uf", x="valor", color=PALETTE[1], ax=ax)
    ax.bar_label(ax.containers[0], fmt="%.1f", padding=2, fontsize=8)
    ax.set_title(f"Taxa de informalidade por Unidade da Federação — {dados['trimestre'].iloc[0]}")
    ax.set_xlabel("Taxa de informalidade (%)")
    ax.set_ylabel("")
    return save_fig(fig, "05_barras_informalidade_uf")


def plot_composicao_vinculos(composicao):
    ultimo = composicao["trimestre"].iloc[-1]
    dados = composicao[composicao["trimestre"] == ultimo]
    fig, ax = plt.subplots(figsize=(7.5, 7.5))
    ax.pie(dados["valor"], labels=dados["posicao"], autopct="%1.1f%%",
           colors=PALETTE, startangle=110, wedgeprops={"edgecolor": "white"})
    ax.set_title(f"Composição dos vínculos de trabalho — {ultimo}")
    return save_fig(fig, "06_pizza_vinculos")


def plot_rendimento(rendimento):
    fig, ax = plt.subplots(figsize=(10, 5))
    for i, (posicao, grupo) in enumerate(rendimento[rendimento["posicao"] != "Total"].groupby("posicao")):
        grupo = grupo.sort_values("periodo")
        ax.plot(grupo["periodo"].dt.to_timestamp(), grupo["valor"], label=posicao,
                color=PALETTE[i], linewidth=2)
    ax.set_title("Rendimento médio real por posição na ocupação")
    ax.set_xlabel("Trimestre")
    ax.set_ylabel("Rendimento médio mensal real (R$)")
    ax.legend(title="Posição na ocupação")
    return save_fig(fig, "07_linha_rendimento")


def plot_boxplot_rendimento(rendimento):
    dados = rendimento[rendimento["posicao"] != "Total"]
    fig, ax = plt.subplots(figsize=(8, 5))
    sns.boxplot(data=dados, x="posicao", y="valor", ax=ax)
    ax.set_title("Dispersão do rendimento médio real por posição na ocupação")
    ax.set_xlabel("Posição na ocupação")
    ax.set_ylabel("Rendimento médio mensal real (R$)")
    return save_fig(fig, "08_boxplot_rendimento")


def plot_histograma(serie):
    dados = serie[(serie["indicador_curto"] == "Taxa de informalidade") & (serie["sexo"] == "Total")]
    fig, ax = plt.subplots(figsize=(8, 5))
    sns.histplot(dados["valor"], bins=12, kde=True, color=PALETTE[0], ax=ax)
    ax.set_title("Distribuição trimestral da taxa de informalidade no Brasil")
    ax.set_xlabel("Taxa de informalidade (%)")
    ax.set_ylabel("Frequência (trimestres)")
    return save_fig(fig, "09_histograma_informalidade")


def plot_heatmap(cor_raca):
    dados = cor_raca[(cor_raca["indicador_curto"] == "Taxa de informalidade") &
                     (cor_raca["cor_raca"] != "Total")]
    tabela = dados.pivot_table(index="cor_raca", columns="ano", values="valor", aggfunc="mean").round(1)
    fig, ax = plt.subplots(figsize=(11, 3.5))
    sns.heatmap(tabela, annot=True, fmt=".1f", cmap="YlOrBr", ax=ax,
                cbar_kws={"label": "Taxa de informalidade (%)"})
    ax.set_title("Taxa média anual de informalidade por cor ou raça")
    ax.set_xlabel("Ano")
    ax.set_ylabel("")
    return save_fig(fig, "10_heatmap_informalidade_cor")


def plot_dispersao(serie, rendimento):
    informal = (serie[(serie["indicador_curto"] == "Taxa de informalidade") & (serie["sexo"] == "Total")]
                .groupby("periodo")["valor"].mean().rename("informalidade"))
    renda = (rendimento[rendimento["posicao"] == "Total"]
             .groupby("periodo")["valor"].mean().rename("rendimento"))
    dados = pd.concat([informal, renda], axis=1).dropna().reset_index()
    dados["ano"] = dados["periodo"].map(lambda p: p.year)
    fig, ax = plt.subplots(figsize=(8, 5.5))
    sns.scatterplot(data=dados, x="informalidade", y="rendimento", hue="ano",
                    palette="viridis", s=70, ax=ax)
    sns.regplot(data=dados, x="informalidade", y="rendimento", scatter=False,
                color=PALETTE[4], ax=ax)
    ax.set_title("Relação entre informalidade e rendimento médio real")
    ax.set_xlabel("Taxa de informalidade (%)")
    ax.set_ylabel("Rendimento médio mensal real (R$)")
    return save_fig(fig, "11_dispersao_informalidade_rendimento"), dados["informalidade"].corr(dados["rendimento"])


def main():
    ensure_dirs()
    dados = load_datasets()

    serie_sexo = label_indicador(dados["serie_sexo"])
    cor_raca = label_indicador(dados["cor_raca"])
    idade = label_indicador(dados["idade"])
    instrucao = label_indicador(dados["instrucao"])
    uf = label_indicador(dados["uf"])
    rendimento = dados["rendimento"]

    categorias_vinculo = [
        "Empregado no setor privado, exclusive trabalhador doméstico - com carteira de trabalho assinada",
        "Empregado no setor privado, exclusive trabalhador doméstico - sem carteira de trabalho assinada",
        "Trabalhador doméstico",
        "Empregado no setor público",
        "Empregador",
        "Conta própria",
    ]
    composicao = dados["posicao"][dados["posicao"]["posicao"].isin(categorias_vinculo)].copy()
    composicao["posicao"] = composicao["posicao"].str.replace(
        "Empregado no setor privado, exclusive trabalhador doméstico - ", "Privado ", regex=False
    )

    linhas = []
    linhas.append("ESTRUTURA DOS DADOS\n" + str(serie_sexo.dtypes) + "\n")
    linhas.append("NULOS POR BASE\n" + str({k: int(v.isna().sum().sum()) for k, v in dados.items()}) + "\n")
    linhas.append("ESTATISTICAS - SERIE POR SEXO\n" + str(describe(serie_sexo, ["indicador_curto", "sexo"])) + "\n")
    linhas.append("ESTATISTICAS - COR OU RACA\n" + str(describe(cor_raca, ["indicador_curto", "cor_raca"])) + "\n")
    linhas.append("ESTATISTICAS - RENDIMENTO POR POSICAO\n" + str(describe(rendimento, ["posicao"])) + "\n")

    ultimo_trimestre = composicao["trimestre"].iloc[-1]
    atual = composicao[composicao["trimestre"] == ultimo_trimestre].copy()
    atual["percentual"] = (atual["valor"] / atual["valor"].sum() * 100).round(2)
    linhas.append(f"DISTRIBUICAO DE VINCULOS ({ultimo_trimestre})\n" +
                  str(atual[["posicao", "valor", "percentual"]].to_string(index=False)) + "\n")

    linhas.append("INFORMALIDADE POR FAIXA ETARIA\n" +
                  str(idade[idade["indicador_curto"] == "Taxa de informalidade"][["faixa_etaria", "valor"]].to_string(index=False)) + "\n")
    linhas.append("INFORMALIDADE POR NIVEL DE INSTRUCAO\n" +
                  str(instrucao[instrucao["indicador_curto"] == "Taxa de informalidade"][["instrucao", "valor"]].to_string(index=False)) + "\n")
    linhas.append("TOP 5 UF INFORMALIDADE\n" +
                  str(uf[uf["indicador_curto"] == "Taxa de informalidade"].nlargest(5, "valor")[["uf", "valor"]].to_string(index=False)) + "\n")
    linhas.append("MENORES 5 UF INFORMALIDADE\n" +
                  str(uf[uf["indicador_curto"] == "Taxa de informalidade"].nsmallest(5, "valor")[["uf", "valor"]].to_string(index=False)) + "\n")

    plot_serie_sexo(serie_sexo)
    plot_desocupacao_cor(cor_raca)
    plot_barras_categoria(idade, "faixa_etaria", "Informalidade e desocupação por faixa etária", "03_barras_faixa_etaria")
    plot_barras_categoria(instrucao, "instrucao", "Informalidade e desocupação por nível de instrução", "04_barras_instrucao")
    plot_uf(uf)
    plot_composicao_vinculos(composicao)
    plot_rendimento(rendimento)
    plot_boxplot_rendimento(rendimento)
    plot_histograma(serie_sexo)
    plot_heatmap(cor_raca)
    _, correlacao = plot_dispersao(serie_sexo, rendimento)
    linhas.append(f"CORRELACAO INFORMALIDADE X RENDIMENTO: {correlacao:.3f}\n")

    relatorio = "\n".join(linhas)
    with io.open(os.path.join(OUTPUT_DIR, "relatorio_estatistico.txt"), "w", encoding="utf-8") as arquivo:
        arquivo.write(relatorio)
    print(relatorio)


if __name__ == "__main__":
    main()
