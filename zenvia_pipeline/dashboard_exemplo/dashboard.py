"""
Dashboard de apresentação - Pré-Vendas / Ligações Zenvia

Lê o CSV gerado pelo output_week.py (metricas_semanais_sdr.csv) e monta
3 blocos visuais:
  A) Média de ligações por SDR por dia
  B) Tempo falado médio por SDR (por ligação atendida)
  C) Quantidade de ligações por dia / semana / mês, por SDR

>>> PARA USAR COM DADOS REAIS: troque apenas a linha CAMINHO_CSV abaixo <<<
"""

import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

# ==============================================================================
# 1. CONFIGURAÇÃO - troque só esta linha pelo caminho real do output_week.py
# ==============================================================================

CAMINHO_CSV = r"C:\Users\victor.henrique\Desktop\testes\zenvia_pipeline\output_semanal\output_semanais\metricas_semanais_sdr.csv"

PASTA_SAIDA = r"C:\Users\victor.henrique\Desktop\testes\zenvia_pipeline\dashboard_exemplo"

# Quantos SDRs mostrar nos gráficos de linha (evita poluir com muita gente de uma vez)
TOP_N_SDRS = 5

# ==============================================================================
# 2. LEITURA E PREPARO
# ==============================================================================

df = pd.read_csv(CAMINHO_CSV, sep=";", encoding="utf-8-sig")
df["dia"] = pd.to_datetime(df["dia"])
df["mes"] = df["dia"].dt.strftime("%Y-%m")

# Limita aos SDRs de maior volume total, só para os gráficos de linha não ficarem
# ilegíveis com dezenas de SDRs ao mesmo tempo. Os gráficos de barra (A e B)
# continuam mostrando todo mundo.
top_sdrs = (
    df.groupby("nome_sdr")["total_chamadas"].sum()
    .sort_values(ascending=False)
    .head(TOP_N_SDRS)
    .index
)
df_top = df[df["nome_sdr"].isin(top_sdrs)]

cmap = plt.get_cmap("tab10")
cores_sdr = {sdr: cmap(i % 10) for i, sdr in enumerate(sorted(df["nome_sdr"].unique()))}

# ==============================================================================
# BLOCO A - Média de ligações por SDR por dia
# ==============================================================================

media_diaria = (
    df.groupby("nome_sdr")["total_chamadas"].mean()
    .sort_values()
)

fig_a, ax = plt.subplots(figsize=(10, max(4, 0.4 * len(media_diaria))))
cores = [cores_sdr[s] for s in media_diaria.index]
ax.barh(media_diaria.index, media_diaria.values, color=cores)
ax.set_title("Média de ligações por dia, por SDR", fontsize=13, fontweight="bold")
ax.set_xlabel("Média de ligações / dia")
for i, v in enumerate(media_diaria.values):
    ax.text(v + 0.3, i, f"{v:.1f}", va="center", fontsize=9)
plt.tight_layout()
plt.savefig(f"{PASTA_SAIDA}/bloco_a_media_ligacoes_dia.png", dpi=150, bbox_inches="tight")
plt.close(fig_a)

# ==============================================================================
# BLOCO B - Tempo falado médio por SDR (por ligação atendida)
# ==============================================================================

# Média ponderada (soma do tempo falado / soma de atendidas) é mais correta que
# a média simples das médias diárias, porque pesa dias com mais volume.
tempo_falado = (
    df.groupby("nome_sdr")
    .apply(lambda g: g["duracao_falada_total_segundos"].sum() / g["atendidas"].sum()
           if g["atendidas"].sum() > 0 else 0)
    .sort_values()
)

fig_b, ax = plt.subplots(figsize=(10, max(4, 0.4 * len(tempo_falado))))
cores = [cores_sdr[s] for s in tempo_falado.index]
ax.barh(tempo_falado.index, tempo_falado.values, color=cores)
ax.set_title("Tempo médio falado por ligação atendida, por SDR", fontsize=13, fontweight="bold")
ax.set_xlabel("Segundos por ligação atendida")
for i, v in enumerate(tempo_falado.values):
    minutos = v / 60
    ax.text(v + 1, i, f"{v:.0f}s ({minutos:.1f}min)", va="center", fontsize=9)
plt.tight_layout()
plt.savefig(f"{PASTA_SAIDA}/bloco_b_tempo_falado_medio.png", dpi=150, bbox_inches="tight")
plt.close(fig_b)

# ==============================================================================
# BLOCO C - Quantidade de ligações por dia / semana / mês, por SDR
# ==============================================================================

fig_c, axes = plt.subplots(3, 1, figsize=(13, 14))
fig_c.suptitle(f"Volume de ligações por SDR (top {len(top_sdrs)} por volume total)",
               fontsize=14, fontweight="bold")

# --- C1: diário ---
ax = axes[0]
piv_dia = df_top.pivot_table(index="dia", columns="nome_sdr", values="total_chamadas", aggfunc="sum")
for sdr in piv_dia.columns:
    ax.plot(piv_dia.index, piv_dia[sdr], marker="o", markersize=3, label=sdr, color=cores_sdr[sdr])
ax.set_title("Por dia")
ax.set_ylabel("Ligações")
ax.xaxis.set_major_formatter(mdates.DateFormatter("%d/%m"))
plt.setp(ax.get_xticklabels(), rotation=45, ha="right")
ax.legend(fontsize=8, ncol=2, loc="upper left", bbox_to_anchor=(1.01, 1))

# --- C2: semanal ---
ax = axes[1]
piv_semana = df_top.pivot_table(index="semana", columns="nome_sdr", values="total_chamadas", aggfunc="sum")
piv_semana = piv_semana.sort_index()
for sdr in piv_semana.columns:
    ax.plot(piv_semana.index, piv_semana[sdr], marker="o", markersize=4, label=sdr, color=cores_sdr[sdr])
ax.set_title("Por semana")
ax.set_ylabel("Ligações")
plt.setp(ax.get_xticklabels(), rotation=45, ha="right")

# --- C3: mensal ---
ax = axes[2]
piv_mes = df_top.pivot_table(index="mes", columns="nome_sdr", values="total_chamadas", aggfunc="sum")
piv_mes = piv_mes.sort_index()
for sdr in piv_mes.columns:
    ax.plot(piv_mes.index, piv_mes[sdr], marker="o", markersize=5, label=sdr, color=cores_sdr[sdr])
ax.set_title("Por mês")
ax.set_ylabel("Ligações")
ax.set_xlabel("Período")

plt.tight_layout(rect=[0, 0, 0.88, 0.96])
plt.savefig(f"{PASTA_SAIDA}/bloco_c_volume_dia_semana_mes.png", dpi=150, bbox_inches="tight")
plt.close(fig_c)

print("Blocos A, B e C gerados em:", PASTA_SAIDA)
print(" - bloco_a_media_ligacoes_dia.png")
print(" - bloco_b_tempo_falado_medio.png")
print(" - bloco_c_volume_dia_semana_mes.png")