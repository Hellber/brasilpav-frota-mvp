import os
import sqlite3

# Raiz do projeto (ex.: .../terraplanagem_mvp)
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATABASES_DIR = os.path.join(BASE_DIR, "databases")
BACKUPS_DIR = os.path.join(BASE_DIR, "backups")


def listar_empresas_disponiveis() -> list[str]:
    """
    Lista os bancos .db existentes em databases/.
    Garante 'demo' na lista para o ambiente inicial de demonstração.
    """
    os.makedirs(DATABASES_DIR, exist_ok=True)
    arquivos = [
        nome[:-3]
        for nome in sorted(os.listdir(DATABASES_DIR))
        if nome.endswith(".db") and not nome.startswith(".")
    ]
    if "demo" not in arquivos:
        arquivos.insert(0, "demo")
    return arquivos


def get_db_path(empresa_slug: str = "demo") -> str:
    """
    Retorna o caminho completo do arquivo SQLite da empresa informada.
    """
    os.makedirs(DATABASES_DIR, exist_ok=True)
    limpo = "".join(
        c for c in str(empresa_slug or "demo").lower() if c.isalnum() or c in ("_", "-")
    )
    if not limpo:
        limpo = "demo"
    return os.path.join(DATABASES_DIR, f"{limpo}.db")


def get_connection(empresa_slug: str = "demo") -> sqlite3.Connection:
    """
    Abre uma conexão SQLite configurada para trabalhar com dicionários/linhas nomeadas
    e chaves estrangeiras ativas.
    """
    db_path = get_db_path(empresa_slug)
    conn = sqlite3.connect(db_path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn