import json
import os
import bcrypt

from db import get_connection


def gerar_hash_senha(senha: str) -> str:
    return bcrypt.hashpw(senha.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verificar_senha(senha: str, password_hash: str) -> bool:
    if not senha or not password_hash:
        return False
    try:
        return bcrypt.checkpw(senha.encode("utf-8"), password_hash.encode("utf-8"))
    except ValueError:
        return False


def _garantir_tabelas_e_colunas(conn) -> None:
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS usuarios (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome TEXT NOT NULL,
            username TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            perfil TEXT NOT NULL DEFAULT 'operador',
            ativo INTEGER NOT NULL DEFAULT 1
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS maquinas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            codigo TEXT NOT NULL UNIQUE,
            equipamento TEXT NOT NULL,
            fabricante TEXT NOT NULL,
            modelo TEXT NOT NULL,
            ano INTEGER,
            ano_referencia TEXT DEFAULT '',
            numero_serie TEXT DEFAULT '',
            placa TEXT DEFAULT '',
            renavam TEXT DEFAULT '',
            crv_dut TEXT DEFAULT '',
            horimetro_atual REAL,
            situacao TEXT DEFAULT '',
            obra_atual TEXT DEFAULT '',
            ultimo_horimetro_revisao REAL,
            intervalo_revisao_horas REAL
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS horimetros (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            maquina_id INTEGER NOT NULL,
            data_leitura TEXT NOT NULL,
            horimetro_anterior REAL NOT NULL,
            horimetro_atual REAL NOT NULL,
            horas_trabalhadas REAL NOT NULL,
            operador TEXT NOT NULL,
            observacao TEXT DEFAULT '',
            FOREIGN KEY (maquina_id) REFERENCES maquinas (id)
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS manutencoes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            maquina_id INTEGER NOT NULL,
            data_abertura TEXT NOT NULL,
            tipo TEXT NOT NULL,
            descricao TEXT NOT NULL,
            responsavel TEXT DEFAULT '',
            custo REAL NOT NULL DEFAULT 0.0,
            status TEXT NOT NULL DEFAULT 'Aberta',
            FOREIGN KEY (maquina_id) REFERENCES maquinas (id)
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS seguros (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            maquina_id INTEGER NOT NULL,
            seguradora TEXT NOT NULL,
            numero_apolice TEXT NOT NULL,
            cobertura_franquia TEXT DEFAULT '',
            valor_premio REAL NOT NULL DEFAULT 0.0,
            data_inicio TEXT NOT NULL,
            data_vencimento TEXT NOT NULL,
            dias_alerta INTEGER NOT NULL DEFAULT 30,
            FOREIGN KEY (maquina_id) REFERENCES maquinas (id)
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS abastecimentos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            data_abastecimento TEXT NOT NULL,
            maquina_id INTEGER NOT NULL,
            litros REAL NOT NULL,
            valor_total REAL NOT NULL,
            valor_litro REAL NOT NULL,
            responsavel TEXT NOT NULL,
            FOREIGN KEY (maquina_id) REFERENCES maquinas (id)
        )
        """
    )

    conn.commit()


def _carregar_frota_brasilpav() -> list[dict]:
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    json_path = os.path.join(base_dir, "data_seed", "brasilpav_frota.json")
    if os.path.exists(json_path):
        with open(json_path, "r", encoding="utf-8") as f:
            conteudo = json.load(f)
            if isinstance(conteudo, list):
                return conteudo
    return []


def seed_dados_iniciais(empresa_slug: str) -> None:
    """
    Cria as tabelas se necessário e popula apenas usuários iniciais e a frota
    real da BrasilPav quando a base estiver vazia, sem inserir dados de teste.
    """
    conn = get_connection(empresa_slug)
    _garantir_tabelas_e_colunas(conn)
    cur = conn.cursor()

    cur.execute("SELECT COUNT(*) AS total FROM usuarios")
    total_usuarios = cur.fetchone()["total"]
    if total_usuarios == 0:
        usuarios_seed = [
            ("Administrador BrasilPav", "admin", gerar_hash_senha("brasilpav123"), "admin", 1),
            ("Gestor de Frota", "gestor", gerar_hash_senha("gestor123"), "gestor", 1),
            ("Operador de Campo", "operador", gerar_hash_senha("operador123"), "operador", 1),
        ]
        cur.executemany(
            """
            INSERT INTO usuarios (nome, username, password_hash, perfil, ativo)
            VALUES (?, ?, ?, ?, ?)
            """,
            usuarios_seed,
        )

    cur.execute("SELECT COUNT(*) AS total FROM maquinas")
    total_maquinas = cur.fetchone()["total"]
    if total_maquinas == 0:
        frota = _carregar_frota_brasilpav()
        for item in frota:
            cur.execute(
                """
                INSERT INTO maquinas (
                    codigo, equipamento, fabricante, modelo, ano, ano_referencia,
                    numero_serie, placa, renavam, crv_dut,
                    horimetro_atual, situacao, obra_atual,
                    ultimo_horimetro_revisao, intervalo_revisao_horas
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    item.get("codigo", ""),
                    item.get("equipamento", ""),
                    item.get("fabricante", ""),
                    item.get("modelo", ""),
                    item.get("ano"),
                    item.get("ano_referencia", ""),
                    item.get("numero_serie", ""),
                    item.get("placa", ""),
                    item.get("renavam", ""),
                    item.get("crv_dut", ""),
                    item.get("horimetro_atual"),
                    item.get("situacao", ""),
                    item.get("obra_atual", ""),
                    item.get("ultimo_horimetro_revisao"),
                    item.get("intervalo_revisao_horas"),
                ),
            )

    conn.commit()
    conn.close()