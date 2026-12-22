import csv
import random
from datetime import datetime, timedelta
from pathlib import Path
from faker import Faker

CLIENTES, CONTAS, TRANSACOES = 5_000, 7_000, 200_000

fake = Faker("pt_BR")
Faker.seed(42)
random.seed(42)
SAIDA = Path(__file__).resolve().parents[2] / "dados" / "bruto"

def salvar(nome, linhas):
    SAIDA.mkdir(parents=True, exist_ok=True)
    with open(SAIDA / f"{nome}.csv", "w", newline="", encoding="utf-8") as f:
        escritor = csv.DictWriter(f, fieldnames=linhas[0].keys())
        escritor.writeheader()
        escritor.writerows(linhas)
    print(f"{nome}: {len(linhas)} linhas")

def data_aleatoria():
    dia = datetime(2025, 12, 1) + timedelta(days=random.randrange(365))
    pesos = [1]*6 + [4]*3 + [8]*9 + [5]*4 + [2]*2  # peso de cada hora
    hora = random.choices(range(24), weights=pesos)[0]
    return dia.replace(hour=hora, minute=random.randrange(60), second=random.randrange(60))

clientes = [{"cliente_id": i, "nome": fake.name(), "cpf": fake.cpf(), "cidade": fake.city()}
            for i in range(1, CLIENTES + 1)]

# todo cliente tem pelo menos uma conta
contas = [{"conta_id": i,
           "cliente_id": i if i <= CLIENTES else random.randint(1, CLIENTES),
           "tipo": random.choice(["corrente", "poupanca"])}
          for i in range(1, CONTAS + 1)]

transacoes = []
for _ in range(TRANSACOES):
    tipo = random.choices(["pix", "cartao", "boleto", "ted"], weights=[50, 35, 10, 5])[0]
    valor = random.lognormvariate(4.5, 1.2) * (10 if tipo == "ted" else 1)
    transacoes.append({
        "transacao_id": fake.uuid4(),
        "conta_id": random.randint(1, CONTAS),
        "tipo": tipo,
        "valor": f"{max(valor, 1):.2f}",
        "status": random.choices(["aprovada", "recusada"], weights=[95, 5])[0],
        "data_hora": data_aleatoria().isoformat(),
    })

# erros propositais
for t in random.sample(transacoes, TRANSACOES // 50):
    t["conta_id"] = ""
for t in random.sample(transacoes, TRANSACOES // 100):
    t["valor"] = "-" + t["valor"]
transacoes += random.sample(transacoes, TRANSACOES // 100)
random.shuffle(transacoes)

salvar("clientes", clientes)
salvar("contas", contas)
salvar("transacoes", transacoes)