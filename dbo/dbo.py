import os
from concurrent.futures import ThreadPoolExecutor

import pyodbc
from dotenv import load_dotenv


# Carrega variáveis do .env
load_dotenv()

server = os.getenv('SERVER')
database = os.getenv('DATABASE')
username = os.getenv('USERNAMEDB')
password = os.getenv('PASSWORD')
DB = (f"DRIVER={{ODBC Driver 18 for SQL Server}};"
      f"SERVER={server};"
      f"DATABASE={database};"
      f"UID={username};"
      f"PWD={password};"
      f"TrustServerCertificate=yes;")

# Conexão com o banco
conn = pyodbc.connect(DB)

cursor = conn.cursor()

def carregar_agentes_do_banco(conn_str, max_workers=10):
    """
    Carrega agentes do banco e cria objetos AgenteGTI em paralelo.
    """
    from GTI.instancia_GTI import AgenteGTI

    query = """
        SELECT TELEFONE, SENHA
        FROM [NEWWORK].[dbo].[ROTA]
        WHERE SERVICO='MATURACAO' 
          AND  TELEFONE LIKE 'web%'
    """

    try:
        with pyodbc.connect(conn_str) as conn:
            with conn.cursor() as cursor:
                cursor.execute(query)
                registros = list(cursor)  # Pegamos todos, mas ainda rápido

        agentes = []

        def criar_agente(telefone_senha):
            telefone, senha = telefone_senha
            return AgenteGTI(nome=telefone, token=senha)

        # Cria agentes em paralelo
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            agentes = list(executor.map(criar_agente, registros))

        return agentes

    except Exception as e:
        print(f"❌ Erro ao carregar agentes: {e}")
        return []
