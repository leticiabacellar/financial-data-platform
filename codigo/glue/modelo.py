from pathlib import Path
import pandas as pd

DADOS = Path(__file__).resolve().parents[2] / "dados"
SAIDA = DADOS / "curada"
SAIDA.mkdir(parents=True, exist_ok=True)

# dimensões (o CPF fica de fora por ser dado sensível)
clientes = pd.read_csv(DADOS / "bruto" / "clientes.csv", dtype=str)
dim_cliente = clientes[["cliente_id", "nome", "cidade"]]
dim_conta = pd.read_csv(DADOS / "bruto" / "contas.csv", dtype=str)

# fato
fato = pd.read_parquet(DADOS / "confiavel" / "transacoes.parquet")
fato["data"] = fato["data_hora"].str[:10]

dim_data = pd.DataFrame({"data": sorted(fato["data"].unique())})
dim_data["ano"] = dim_data["data"].str[:4]
dim_data["mes"] = dim_data["data"].str[5:7]

# toda transação precisa ter uma conta que existe
assert fato["conta_id"].isin(dim_conta["conta_id"]).all(), "Conta inexistente"

tabelas = {"dim_cliente": dim_cliente, "dim_conta": dim_conta,
           "dim_data": dim_data, "fato_transacao": fato}
for nome, tabela in tabelas.items():
    tabela.to_parquet(SAIDA / f"{nome}.parquet", index=False)
    print(nome, len(tabela))