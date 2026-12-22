# Plataforma de Engenharia de Dados Financeiros: passo a passo

## 1. Objetivo
Uma instituição financeira tem dados espalhados em vários sistemas. O projeto vai juntar, limpar e organizar esses dados para análise. Primeiro tudo roda no computador (VS Code), depois vai para a AWS.

Todos os dados são **sintéticos** (inventados).

## 2. O que já foi feito

### 2.0 Começando do zero
1. Instalar o VS Code, o Python 3 (marcando "Add Python to PATH") e o Git.
2. No VS Code, instalar a extensão Python, da Microsoft.
3. Criar a pasta `financial-data-platform` e abrir em File → Open Folder.
4. Abrir o terminal em Terminal → New Terminal.

### 2.1 Estrutura do projeto
```
financial-data-platform/
├── .venv/              ambiente virtual do Python
├── dados/bruto/        arquivos CSV gerados
├── documentos/         esta documentação
├── infraestrutura/     Terraform (futuro)
├── codigo/
│   ├── gerador/gerar_dados.py
│   ├── glue/           limpeza dos dados
│   └── lambdas/        (futuro)
├── testes/
├── .gitignore
├── README.md
└── requirements.txt
```

O `.gitignore` deve conter `.venv/`, `dados/` e `__pycache__/`, para não enviar esses itens ao GitHub. O `requirements.txt` lista as bibliotecas usadas (`faker`, `pytest`).

### 2.2 Ambiente virtual e bibliotecas
O ambiente virtual guarda as bibliotecas só deste projeto.
```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install faker pytest
```

### 2.3 Geração dos dados
```powershell
.venv\Scripts\python.exe codigo\gerador\gerar_dados.py
```
Resultado: `clientes.csv` (5.000), `contas.csv` (7.000) e `transacoes.csv` (202.000 linhas).

### 2.4 Problema encontrado
`ModuleNotFoundError: No module named 'faker'`: a biblioteca não estava instalada no Python que executou o arquivo. A solução foi instalar e executar usando o Python da `.venv` (comandos acima).

## 3. O código `gerar_dados.py` explicado

### 3.1 Importações: as ferramentas
```python
import csv
import random
from datetime import datetime, timedelta
from pathlib import Path
from faker import Faker
```
- `csv`: grava arquivos CSV.
- `random`: faz sorteios.
- `datetime` e `timedelta`: trabalham com datas e intervalos de tempo.
- `Path`: monta caminhos de pastas.
- `Faker`: inventa nomes, CPFs e cidades.

### 3.2 Configurações
```python
CLIENTES, CONTAS, TRANSACOES = 5_000, 7_000, 200_000

fake = Faker("pt_BR")
Faker.seed(42)
random.seed(42)
SAIDA = Path(__file__).resolve().parents[2] / "dados" / "bruto"
```
- A primeira linha define as quantidades. `5_000` é o mesmo que 5000.
- `Faker("pt_BR")` gera dados no padrão brasileiro.
- `seed(42)` é a "semente": com o mesmo código e as mesmas versões, os sorteios se repetem a cada execução. O 42 é um número qualquer.
- `SAIDA`: parte do local deste arquivo, sobe até a pasta do projeto e entra em `dados/bruto`.

### 3.3 Função que salva
```python
def salvar(nome, linhas):
    SAIDA.mkdir(parents=True, exist_ok=True)
    with open(SAIDA / f"{nome}.csv", "w", newline="", encoding="utf-8") as f:
        escritor = csv.DictWriter(f, fieldnames=linhas[0].keys())
        escritor.writeheader()
        escritor.writerows(linhas)
    print(f"{nome}: {len(linhas)} linhas")
```
Uma função é um bloco reutilizável. Esta:
1. Cria a pasta, se não existir.
2. Abre o arquivo para escrita (`"w"` substitui o anterior), aceitando acentos (`utf-8`).
3. Escreve o cabeçalho com os nomes das colunas.
4. Escreve todas as linhas.
5. Mostra a quantidade no terminal.

### 3.4 Função que sorteia a data
```python
def data_aleatoria():
    dia = datetime(2025, 12, 1) + timedelta(days=random.randrange(365))
    pesos = [1]*6 + [4]*3 + [8]*9 + [5]*4 + [2]*2
    hora = random.choices(range(24), weights=pesos)[0]
    return dia.replace(hour=hora, minute=random.randrange(60), second=random.randrange(60))
```
Sorteia um dia entre 01/12/2025 e 30/11/2026. Os `pesos` dão uma chance para cada uma das 24 horas: madrugada é rara (1) e horário comercial é mais frequente (8).

### 3.5 Clientes
```python
clientes = [{"cliente_id": i, "nome": fake.name(), "cpf": fake.cpf(), "cidade": fake.city()}
            for i in range(1, CLIENTES + 1)]
```
Cria uma lista com um item para cada número de 1 a 5000. Cada item é um dicionário (`coluna: valor`), que vira uma linha do CSV.

### 3.6 Contas
```python
contas = [{"conta_id": i,
           "cliente_id": i if i <= CLIENTES else random.randint(1, CLIENTES),
           "tipo": random.choice(["corrente", "poupanca"])}
          for i in range(1, CONTAS + 1)]
```
As primeiras 5.000 contas vão uma para cada cliente. As 2.000 restantes são sorteadas, então alguns clientes têm mais de uma. O `cliente_id` liga a conta ao cliente.

### 3.7 Transações
```python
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
```
O `for` repete o bloco 200.000 vezes.
- `tipo`: Pix tem 50% de chance, cartão 35%, boleto 10% e TED 5%.
- `valor`: `lognormvariate` gera muitos valores pequenos e poucos grandes. TED é multiplicada por 10.
- `uuid4`: identificador único da transação.
- `max(valor, 1)` garante pelo menos R$ 1; `.2f` deixa duas casas decimais.
- `status`: cerca de 5% são recusadas.
- `isoformat`: escreve a data no formato `2026-03-15T14:30:00`.

### 3.8 Erros propositais
```python
for t in random.sample(transacoes, TRANSACOES // 50):
    t["conta_id"] = ""
for t in random.sample(transacoes, TRANSACOES // 100):
    t["valor"] = "-" + t["valor"]
transacoes += random.sample(transacoes, TRANSACOES // 100)
random.shuffle(transacoes)
```
- 4.000 transações ficam sem conta (`//` é divisão inteira).
- 2.000 ficam com valor negativo.
- 2.000 são copiadas (duplicadas).
- `shuffle` embaralha tudo.

As cópias podem incluir linhas com erro, então as contagens de "sem conta" e "negativo" podem ficar um pouco acima de 4.000 e 2.000.

### 3.9 Gravação
```python
salvar("clientes", clientes)
salvar("contas", contas)
salvar("transacoes", transacoes)
```
Chama a função `salvar` uma vez para cada arquivo.

## 4. Limpeza dos dados (`codigo/glue/tarefa.py`)
**Situação:** código escrito, falta confirmar a execução.

```powershell
.venv\Scripts\python.exe -m pip install pandas pyarrow
.venv\Scripts\python.exe codigo\glue\tarefa.py
```

```python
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
```

- Lê tudo como texto (`dtype=str`) e converte o valor para `Decimal`, que não tem os erros de arredondamento do `float`.
- Mantém uma cópia de cada `transacao_id`.
- Transações sem conta ou com valor zero ou negativo vão para `quarentena`; as demais, para `confiavel`.
- Parquet é um formato compacto, muito usado em Data Lakes.

Conferência: Total = Repetidas + Rejeitadas + Boas.

## 5. Problemas e decisões
- `No module named 'pyspark'`: o `tarefa.py` ainda tinha o código antigo, em PySpark. Solução: trocar pelo código em pandas.
- PySpark no computador exige Java, que decidimos não instalar. A limpeza local usa pandas.
- O PySpark continua previsto para a versão final no AWS Glue.
- Em aberto: continuar no VS Code antes da nuvem (recomendado) ou ir direto para a AWS.

## 6. Próximos passos
- [ ] Executar a limpeza e anotar os quatro números
- [ ] Criar o alerta de orçamento na AWS
- [ ] Criar o S3 e enviar os CSVs
- [ ] Converter a limpeza para PySpark no Glue
- [ ] Consultar os dados no Athena