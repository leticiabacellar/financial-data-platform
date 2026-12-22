from decimal import Decimal
from pathlib import Path
import pandas as pd

DADOS = Path(__file__).resolve().parents[2] / "dados"

df = pd.read_csv(DADOS / "bruto" / "transacoes.csv", dtype=str)
total = len(df)

# 1. remove as repetidas
df = df.drop_duplicates(subset="transacao_id")
repetidas = total - len(df)

# 2. separa as com problema
df["valor"] = df["valor"].map(Decimal)
ruim = df["conta_id"].isna() | (df["valor"] <= 0)
rejeitadas = df[ruim]
boas = df[~ruim]

# 3. salva em Parquet
for pasta, tabela in [("confiavel", boas), ("quarentena", rejeitadas)]:
    (DADOS / pasta).mkdir(parents=True, exist_ok=True)
    tabela.to_parquet(DADOS / pasta / "transacoes.parquet", index=False)

print("Total:", total)
print("Repetidas:", repetidas)
print("Rejeitadas:", len(rejeitadas))
print("Boas:", len(boas))