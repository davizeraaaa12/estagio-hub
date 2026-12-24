import sqlite3
from contextlib import contextmanager
from pathlib import Path



CAMINHO_BANCO = Path(__file__).with_name("dados.db")



@contextmanager
def conectar():
  conexao = sqlite3.connect(CAMINHO_BANCO, timeout=10)

  conexao.row_factory = sqlite3.Row
  conexao.execute("PRAGMA foreign_keys = ON")


  try:
    with conexao:
      yield conexao

  finally:
    conexao.close()


def inicializar(sql):
  with conectar() as conexao:
      conexao.executescript(sql)



def consultar(sql, parametros = ()):
  with conectar() as conexao:
    cursor = conexao.execute(sql, parametros)

    return[
      dict(linha)
      for linha in cursor.fetchall()
    ]


def executar (sql, parametros=()):
  with conectar() as conexao:
    cursor = conexao.execute(sql, parametros)

    return cursor.lastrowid




  