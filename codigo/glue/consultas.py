from pathlib import Path
import duckdb

PASTA = Path(__file__).resolve().parents[2] / "dados" / "curada"

for nome in ["dim_cliente", "dim_conta", "fato_transacao"]:
    duckdb.read_parquet(str(PASTA / f"{nome}.parquet")).create_view(nome)

consultas = {
    "Total por tipo": """
        SELECT tipo, COUNT(*) AS quantidade, SUM(valor) AS total
        FROM fato_transacao WHERE status = 'aprovada'
        GROUP BY tipo ORDER BY total DESC
    """,
    "Percentual de recusa": """
        SELECT tipo,
               ROUND(100 * AVG(CASE WHEN status = 'recusada' THEN 1 ELSE 0 END), 2) AS recusa
        FROM fato_transacao GROUP BY tipo
    """,
    "10 clientes que mais movimentam": """
        SELECT c.cliente_id, c.nome, SUM(f.valor) AS total
        FROM fato_transacao f
        JOIN dim_conta ct ON f.conta_id = ct.conta_id
        JOIN dim_cliente c ON ct.cliente_id = c.cliente_id
        WHERE f.status = 'aprovada'
        GROUP BY c.cliente_id, c.nome ORDER BY total DESC LIMIT 10
    """,
}

for titulo, sql in consultas.items():
    print("\n" + titulo)
    print(duckdb.sql(sql))