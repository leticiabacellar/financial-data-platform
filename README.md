# Plataforma de Engenharia de Dados Financeiros: passo a passo

## 1. Objetivo
Uma instituição financeira tem dados espalhados em vários sistemas. O projeto vai juntar, limpar e organizar esses dados para análise. Primeiro tudo roda no computador (VS Code), depois vai para a AWS.

**Situação em 21/12/2026:** fase local concluída (dados, limpeza, camada curada e publicação no GitHub). A fase AWS ainda não começou.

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

O `.gitignore` deve conter `.venv/`, `dados/` e `__pycache__/`, para não enviar esses itens ao GitHub. O `requirements.txt` lista as bibliotecas usadas (`faker`, `pandas`, `pyarrow`, `duckdb`, `pytest`).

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
**Situação:** executado com sucesso. Comando que funcionou: `python codigo\glue\tarefa.py`.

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

### Explicação linha por linha da limpeza
| Código | O que faz |
|---|---|
| `from decimal import Decimal` | Traz o tipo de número exato, próprio para dinheiro |
| `from pathlib import Path` | Traz a ferramenta de caminhos de pastas |
| `import pandas as pd` | Traz o pandas (tabelas), com o apelido `pd` |
| `DADOS = ...parents[2] / "dados"` | Sobe até a pasta do projeto e aponta para `dados` |
| `pd.read_csv(..., dtype=str)` | Lê o CSV com todas as colunas como texto |
| `total = len(df)` | Conta as linhas. `df` é a tabela |
| `df.drop_duplicates(subset="transacao_id")` | Deixa uma linha por identificador |
| `repetidas = total - len(df)` | Calcula quantas foram removidas |
| `df["valor"].map(Decimal)` | Converte cada valor de texto para número |
| `df["conta_id"].isna()` | Marca as linhas sem conta |
| `(df["valor"] <= 0)` | Marca valor zero ou negativo. O `\|` entre as duas condições significa "ou" |
| `df[ruim]` e `df[~ruim]` | Separa as ruins e as boas. `~` significa "não" |
| `for pasta, tabela in [...]` | Repete o salvamento para as duas tabelas |
| `mkdir(parents=True, exist_ok=True)` | Cria a pasta, se não existir |
| `to_parquet(..., index=False)` | Salva em Parquet, sem a numeração das linhas |
| `print(...)` | Mostra o resultado no terminal |

## 4.1 Camada curada (`codigo/glue/curada.py`)
**Situação:** executado com sucesso.

```powershell
python codigo\glue\curada.py
```

O código lê os dados confiáveis, mantém só as transações aprovadas, agrupa por dia e tipo e calcula a quantidade e o valor total. O resultado fica em `dados/curada/`, em CSV e Parquet.

```python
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
```

Fluxo completo no computador: **bruto → confiável (e quarentena) → curada**.

### Explicação linha por linha da camada curada
| Código | O que faz |
|---|---|
| `from pathlib import Path` e `import pandas as pd` | Trazem as ferramentas de caminhos e de tabelas |
| `DADOS = ...` | Aponta para a pasta `dados` |
| `pd.read_parquet(...)` | Lê as transações limpas |
| `df[df["status"] == "aprovada"].copy()` | Mantém só as aprovadas, em uma nova tabela |
| `df["data_hora"].str[:10]` | Pega os 10 primeiros caracteres: a data, sem a hora |
| `groupby(["data", "tipo"], as_index=False)` | Agrupa por dia e tipo, mantendo-os como colunas |
| `("transacao_id", "count")` | Conta as transações de cada grupo |
| `("valor", "sum")` | Soma os valores de cada grupo |
| `mkdir(...)` | Cria a pasta `curada` |
| `to_parquet` e `to_csv` | Salvam o resumo nos dois formatos |
| `resumo.head(10)` | Mostra as 10 primeiras linhas |
| `len(resumo)` | Conta as linhas do resumo |

## 4.2 Modelo dimensional (`codigo/glue/modelo.py`)
**Situação:** executado.

```powershell
python codigo\glue\modelo.py
```

```python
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
```

- **Fato** (`fato_transacao`): o que aconteceu, com valor, tipo, status e data.
- **Dimensões** (`dim_cliente`, `dim_conta`, `dim_data`): quem, qual conta e quando.
- O `assert` interrompe o programa se alguma transação apontar para uma conta que não existe.
- O CPF não vai para a dimensão de clientes, por ser um dado sensível.

## 4.3 Consultas de negócio (`codigo/glue/consultas.py`)
**Situação:** executado.

```python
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
```

- `create_view` dá um nome de tabela a cada arquivo, para usar no SQL.
- `WHERE` filtra, `GROUP BY` agrupa, `ORDER BY` ordena e `JOIN` junta tabelas.

### Resultados (dados sintéticos)
| Tipo | Transações aprovadas | Total (R$) | Recusa |
|---|---|---|---|
| TED | 9.157 | 17.693.927,43 | 5,23% |
| Pix | 92.030 | 16.923.508,11 | 4,96% |
| Cartão | 64.549 | 11.877.846,48 | 5,02% |
| Boleto | 18.636 | 3.413.932,67 | 4,86% |

O Pix lidera em quantidade e a TED em valor.

## 4.4 Execução com um comando (`codigo/executar.py`)
**Situação:** executado com sucesso.

```powershell
python codigo\executar.py
```

```python
import subprocess
import sys
from datetime import datetime
from pathlib import Path

CODIGO = Path(__file__).resolve().parent
ETAPAS = ["gerador/gerar_dados.py", "glue/tarefa.py", "glue/curada.py",
          "glue/modelo.py", "glue/consultas.py"]

def registrar(mensagem):
    print(f"{datetime.now():%H:%M:%S} {mensagem}", flush=True)

for etapa in ETAPAS:
    for tentativa in (1, 2):
        registrar(f"Iniciando {etapa} (tentativa {tentativa})")
        resultado = subprocess.run([sys.executable, str(CODIGO / etapa)])
        if resultado.returncode == 0:
            registrar(f"OK: {etapa}")
            break
    else:
        registrar(f"FALHOU: {etapa}. Processo interrompido.")
        sys.exit(1)

registrar("Projeto executado com sucesso!")
```

Roda as etapas em ordem, tenta cada uma até duas vezes e para se continuar falhando. `sys.executable` usa o mesmo Python nas etapas.

### Reconciliação
202.000 lidas = 2.000 repetidas + 5.956 rejeitadas + 194.044 boas.

## 5. Problemas e decisões
- `No module named 'pyspark'`: o `tarefa.py` ainda tinha o código antigo, em PySpark. Solução: trocar pelo código em pandas.
- PySpark no computador exige Java, que decidimos não instalar. A limpeza local usa pandas.
- O PySpark continua previsto para a versão final no AWS Glue.
- Decisão: concluir a fase local no VS Code antes de ir para a AWS.

- O PowerShell não encontrou `.venv\Scripts\python.exe`. Solução: entrar na pasta do projeto e usar o `python` instalado no computador. Os comandos com `.venv` das seções anteriores podem ser trocados por `python`.

## 5.1 Envio para o GitHub
**Situação:** concluído. Repositório: https://github.com/leticiabacellar/financial-data-platform

O `.gitignore` deve ter `.venv/`, `dados/` e `__pycache__/`. Criar no GitHub um repositório vazio chamado `financial-data-platform` e rodar:

```powershell
git init
git add .
git commit -m "Fluxo local: bruto, confiavel e curada"
git branch -M main
git remote add origin https://github.com/leticiabacellar/financial-data-platform.git
git push -u origin main
```

### O que é Git e GitHub
Git guarda o histórico de versões do projeto no seu computador. GitHub é o site que guarda uma cópia desse histórico na internet.

| Comando | Para que serve |
|---|---|
| `git init` | Começa a controlar as versões da pasta. Usado uma vez |
| `git add .` | Seleciona as mudanças para a próxima versão. O ponto significa a pasta atual inteira |
| `git commit -m "mensagem"` | Salva uma versão no computador, com uma descrição (`-m`) |
| `git branch -M main` | Renomeia o ramo (linha do histórico) atual para `main` |
| `git remote add origin URL` | Liga o projeto ao repositório do GitHub, com o apelido `origin` |
| `git push -u origin main` | Envia os commits ao GitHub. O `-u` memoriza o destino |

Nas próximas mudanças, bastam três comandos: `git add .`, `git commit -m "o que mudou"` e `git push`.

### Comandos do terminal usados
| Comando | Para que serve |
|---|---|
| `cd "caminho"` | Entra em uma pasta |
| `python -m venv .venv` | Cria um ambiente virtual |
| `python -m pip install nome` | Instala uma biblioteca |
| `python arquivo.py` | Executa um código Python |

## 6. Próximos passos
- [x] Limpeza, camada curada e GitHub
- [x] Modelo dimensional
- [x] Consultas de negócio em SQL
- [x] Executar tudo em ordem, com tratamento de falhas
- [ ] Cargas incrementais
- [ ] Testes
- [ ] Simulação de eventos em tempo real
- [ ] Painel no Power BI
- [ ] Adaptar para a AWS (somente com o projeto local pronto)

## 7. Histórico do que foi feito
1. Definimos o projeto e a arquitetura na AWS.
2. Decidimos desenvolver primeiro no VS Code.
3. Criamos pastas e arquivos com nomes em português.
4. Escrevemos o gerador, começando pequeno e depois aumentando para cerca de 202 mil transações.
5. Corrigimos a falta da biblioteca `faker` e geramos os dados.
6. Tentamos PySpark, que não estava instalado, e trocamos por pandas.
7. Resolvemos o erro da `.venv` usando `python` direto.
8. Executamos a limpeza e a camada curada.
9. Criamos a documentação.
10. Publicamos o projeto no GitHub.

11. O `README.md` foi parar na pasta `testes` e depois sumiu do projeto. Foi recuperado pelo histórico do Git, que guarda o que já recebeu commit.

### Erros resolvidos na publicação
- `src refspec main does not match any`: o terminal estava na pasta errada e não havia commit. Solução: entrar na pasta do projeto.
- `Authentication failed`: o GitHub não aceita a senha da conta no terminal. Solução: login pelo Git Credential Manager.
- `Repository not found`: criar o repositório vazio no site antes do `git push`.