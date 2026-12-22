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