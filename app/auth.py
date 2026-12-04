import streamlit as st

from db import get_connection
from models import seed_dados_iniciais, verificar_senha


def autenticar_usuario(empresa_slug: str, username: str, senha: str) -> dict | None:
    """
    Valida as credenciais do usuário no banco SQLite da empresa informada.
    """
    seed_dados_iniciais(empresa_slug)
    conn = get_connection(empresa_slug)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT id, nome, username, password_hash, perfil, ativo
        FROM usuarios
        WHERE LOWER(username) = LOWER(?)
        """,
        (username.strip(),),
    )
    row = cur.fetchone()
    conn.close()

    if not row or not int(row["ativo"]):
        return None
    if not verificar_senha(senha, row["password_hash"]):
        return None

    return {
        "id": row["id"],
        "nome": row["nome"],
        "username": row["username"],
        "perfil": row["perfil"],
        "empresa": empresa_slug,
    }


def exigir_login(empresa_slug: str) -> dict | None:
    """
    Exibe o formulário de login caso o usuário ainda não esteja autenticado
    na empresa selecionada.
    """
    usuario = st.session_state.get("usuario_logado")
    if usuario and usuario.get("empresa") == empresa_slug:
        return usuario

    st.title("🚜 Gestão de Frota & Terraplanagem (MVP)")
    st.caption("Acesso responsivo para campo e gestão — ambiente multiempresa SQLite.")

    with st.form("form_login_mvp"):
        username = st.text_input("Usuário", value="demo")
        senha = st.text_input("Senha", type="password", value="demo123")
        entrar = st.form_submit_button("Entrar no Sistema", type="primary")

    st.info("Credenciais iniciais de demonstração: usuário **`demo`** | senha **`demo123`** (Administrador).")

    if entrar:
        user_auth = autenticar_usuario(empresa_slug, username, senha)
        if user_auth:
            st.session_state["usuario_logado"] = user_auth
            st.rerun()
        else:
            st.error("Usuário ou senha inválidos (ou usuário inativo).")

    return None


def tem_permissao(perfil: str, modulo: str) -> bool:
    """
    Define os módulos liberados por perfil de acesso.
    """
    regras = {
        "admin": {
            "dashboard",
            "maquinas",
            "horimetro",
            "manutencao",
            "seguros",
            "abastecimento",
            "relatorios",
            "usuarios",
        },
        "gestor": {
            "dashboard",
            "maquinas",
            "horimetro",
            "manutencao",
            "seguros",
            "abastecimento",
            "relatorios",
        },
        "operador": {
            "horimetro",
            "abastecimento",
        },
    }
    return modulo in regras.get(perfil, set())