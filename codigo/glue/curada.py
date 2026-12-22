from pathlib import Path
import pandas as pd

DADOS = Path(__file__).resolve().parents[2] / "dados"

df = pd.read_parquet(DADOS / "confiavel" / "transacoes.parquet")

# só as aprovadas movimentam dinheiro
df = df[df["status"] == "aprovada"].copy()
df["data"] = df["data_hora"].str[:10]

resumo = df.groupby(["data", "tipo"], as_index=False).agg(
    quantidade=("transacao_id", "count"),
    valor_total=("valor", "sum"),
)

pasta = DADOS / "curada"
pasta.mkdir(parents=True, exist_ok=True)
resumo.to_parquet(pasta / "resumo_diario.parquet", index=False)
resumo.to_csv(pasta / "resumo_diario.csv", index=False)

print(resumo.head(10))
print("Linhas no resumo:", len(resumo))