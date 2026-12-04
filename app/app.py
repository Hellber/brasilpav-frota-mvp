from datetime import date, datetime
import os
import sys

import pandas as pd
import streamlit as st

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APP_DIR = os.path.dirname(os.path.abspath(__file__))
for caminho in (BASE_DIR, APP_DIR):
    if caminho not in sys.path:
        sys.path.insert(0, caminho)

from auth import exigir_login, tem_permissao
from db import get_connection, listar_empresas_disponiveis
from models import seed_dados_iniciais
from tema import aplicar_estilo_brasilpav

st.set_page_config(
    page_title="BrasilPav — Frota & Equipamentos",
    page_icon="🚧",
    layout="wide",
)

empresas = listar_empresas_disponiveis()
with st.sidebar:
    st.header("🏢 Empresa / Ambiente")
    empresa_selecionada = st.selectbox(
        "Base de dados (SQLite)",
        options=empresas,
        index=0,
        help="Cada empresa pode usar seu próprio arquivo .db na pasta databases/.",
    )

seed_dados_iniciais(empresa_selecionada)
aplicar_estilo_brasilpav(BASE_DIR, empresa_selecionada, mostrar_banner=False)

usuario = exigir_login(empresa_selecionada)
if not usuario:
    st.stop()

aplicar_estilo_brasilpav(BASE_DIR, empresa_selecionada, mostrar_banner=True)

perfil = usuario["perfil"]
modulos_permitidos = [
    ("Dashboard", "dashboard"),
    ("Máquinas", "maquinas"),
    ("Horímetro", "horimetro"),
    ("Manutenções", "manutencao"),
    ("Seguros", "seguros"),
    ("Abastecimento", "abastecimento"),
]
labels_menu = [label for label, chave in modulos_permitidos if tem_permissao(perfil, chave)]

with st.sidebar:
    st.success(f"👤 **{usuario['nome']}** (`{perfil}`)")
    if st.button("Sair", width="stretch"):
        st.session_state.pop("usuario_logado", None)
        st.rerun()
    st.divider()
    pagina = st.radio("Módulos", labels_menu)

conn = get_connection(empresa_selecionada)
df_maquinas = pd.read_sql("SELECT * FROM maquinas ORDER BY id ASC", conn)
df_horimetros = pd.read_sql(
    """
    SELECT h.*, m.codigo, m.equipamento
    FROM horimetros h
    JOIN maquinas m ON m.id = h.maquina_id
    ORDER BY h.id DESC
    """,
    conn,
)
df_manutencoes = pd.read_sql(
    """
    SELECT mn.*, m.codigo, m.equipamento
    FROM manutencoes mn
    JOIN maquinas m ON m.id = mn.maquina_id
    ORDER BY mn.id DESC
    """,
    conn,
)
df_abastecimentos = pd.read_sql(
    """
    SELECT a.*, m.codigo, m.equipamento
    FROM abastecimentos a
    JOIN maquinas m ON m.id = a.maquina_id
    ORDER BY a.id DESC
    """,
    conn,
)
df_seguros = pd.read_sql(
    """
    SELECT s.*, m.codigo, m.equipamento
    FROM seguros s
    JOIN maquinas m ON m.id = s.maquina_id
    ORDER BY s.data_vencimento ASC
    """,
    conn,
)
conn.close()

hoje = date.today()


def _num_ou_none(val):
    if val is None or pd.isna(val) or val == "":
        return None
    try:
        return float(val)
    except (TypeError, ValueError):
        return None


def _texto_limpo(val) -> str:
    if val is None or pd.isna(val):
        return ""
    return str(val).strip()


def _tabela_limpa(df: pd.DataFrame, colunas: list[str] | None = None) -> pd.DataFrame:
    if df.empty:
        return df
    alvo = df[colunas].copy() if colunas else df.copy()
    for col in alvo.columns:
        alvo[col] = alvo[col].apply(
            lambda v: "" if (v is None or pd.isna(v) or str(v).strip().lower() == "none") else v
        )
    return alvo


alertas_seguros = []
if not df_seguros.empty:
    def _classificar_seguro(row):
        venc_str = _texto_limpo(row["data_vencimento"])[:10]
        venc = date.fromisoformat(venc_str)
        dias_restantes = (venc - hoje).days
        alerta_cfg = int(_num_ou_none(row["dias_alerta"]) or 30)
        if dias_restantes < 0:
            return dias_restantes, "Vencido"
        if dias_restantes <= alerta_cfg:
            return dias_restantes, "A Renovar"
        return dias_restantes, "Vigente"

    calculados = df_seguros.apply(_classificar_seguro, axis=1)
    df_seguros["dias_restantes"] = [c[0] for c in calculados]
    df_seguros["status_renovacao"] = [c[1] for c in calculados]
    for _, r in df_seguros[df_seguros["status_renovacao"] != "Vigente"].iterrows():
        alertas_seguros.append(
            f"{r['codigo']} ({r['equipamento']}) — Apólice `{r['numero_apolice']}` ({r['seguradora']}): "
            f"**{r['status_renovacao']}** ({int(r['dias_restantes'])} dias | Venc.: {r['data_vencimento']})"
        )

# ==================================================
# DASHBOARD GERENCIAL
# ==================================================
if pagina == "Dashboard":
    st.title("Dashboard Gerencial — BrasilPav")
    st.caption(
        f"Base: `{empresa_selecionada}` | Total de itens na frota: `{len(df_maquinas)}` | "
        f"Atualizado em {datetime.now().strftime('%d/%m/%Y %H:%M')}"
    )

    situacoes = df_maquinas["situacao"].fillna("").astype(str).str.strip() if not df_maquinas.empty else pd.Series(dtype=str)
    ativas = int((situacoes == "Operando").sum())
    paradas = int((situacoes == "Parado").sum())
    em_manut = int((situacoes == "Em Manutenção").sum())
    sem_situacao = int((situacoes == "").sum())

    man_abertas = int(df_manutencoes["status"].isin(["Aberta", "Em Andamento"]).sum()) if not df_manutencoes.empty else 0
    man_concluidas = int((df_manutencoes["status"] == "Concluída").sum()) if not df_manutencoes.empty else 0

    gasto_comb = float(df_abastecimentos["valor_total"].fillna(0).sum()) if not df_abastecimentos.empty else 0.0
    gasto_manut = float(df_manutencoes["custo"].fillna(0).sum()) if not df_manutencoes.empty else 0.0
    premio_total_seg = float(df_seguros["valor_premio"].fillna(0).sum()) if not df_seguros.empty else 0.0
    custo_mensal_seg_rateado = premio_total_seg / 12.0
    custo_total_mes = gasto_comb + gasto_manut + custo_mensal_seg_rateado

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Máquinas Ativas", ativas)
    c2.metric("Paradas / Manutenção", f"{paradas} / {em_manut}", delta=f"{sem_situacao} sem situação", delta_color="off")
    c3.metric("Manutenções Abertas", man_abertas, delta=f"{man_concluidas} concluídas", delta_color="off")
    c4.metric("Apólices a Renovar/Venc.", len(alertas_seguros))

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Combustível", f"R$ {gasto_comb:,.2f}")
    k2.metric("Manutenções", f"R$ {gasto_manut:,.2f}")
    k3.metric("Seguros (Rateio/Mês)", f"R$ {custo_mensal_seg_rateado:,.2f}")
    k4.metric("Custo Total Estimado", f"R$ {custo_total_mes:,.2f}")

    st.divider()
    st.subheader("Alertas de Renovação de Seguros e Revisões")
    if alertas_seguros:
        for alerta in alertas_seguros:
            st.warning(alerta)
    else:
        st.info("Nenhuma apólice próxima do vencimento ou vencida cadastrada no momento.")

    prox_revisoes = []
    if not df_maquinas.empty:
        for _, m in df_maquinas.iterrows():
            hor_atual = _num_ou_none(m["horimetro_atual"])
            ult_rev = _num_ou_none(m["ultimo_horimetro_revisao"])
            intervalo = _num_ou_none(m["intervalo_revisao_horas"])
            if hor_atual is not None and ult_rev is not None and intervalo is not None:
                prox_h = ult_rev + intervalo
                restante_h = prox_h - hor_atual
                if restante_h <= 50.0:
                    prox_revisoes.append(
                        f"**{m['codigo']} ({m['equipamento']})**: horímetro atual `{hor_atual:.1f}h` | "
                        f"próxima revisão em `{prox_h:.1f}h` (faltam `{restante_h:.1f}h`)."
                    )
    for rev in prox_revisoes:
        st.info(rev)

    st.subheader("Situação da Frota")
    if not df_maquinas.empty:
        cols_dash = [
            col for col in [
                "codigo", "equipamento", "fabricante", "modelo",
                "placa", "horimetro_atual", "situacao", "obra_atual"
            ] if col in df_maquinas.columns
        ]
        st.dataframe(_tabela_limpa(df_maquinas, cols_dash), width="stretch", hide_index=True)
    else:
        st.info("Nenhum equipamento cadastrado.")

# ==================================================
# MÁQUINAS
# ==================================================
elif pagina == "Máquinas":
    st.title("Cadastro de Máquinas e Equipamentos")
    st.dataframe(_tabela_limpa(df_maquinas), width="stretch", hide_index=True)

    if perfil in ("admin", "gestor"):
        st.subheader("Cadastrar Novo Equipamento")
        with st.form("form_nova_maquina"):
            col1, col2, col3 = st.columns(3)
            codigo = col1.text_input("Prefixo / Código*", placeholder="ESC-02")
            equipamento = col2.text_input("Equipamento / Descrição*", placeholder="Escavadeira Hidráulica")
            fabricante = col3.text_input("Marca / Fabricante*", placeholder="Caterpillar")

            col4, col5, col6 = st.columns(3)
            modelo = col4.text_input("Modelo*", placeholder="320")
            ano = col5.number_input("Ano (0 se não informado)", min_value=0, max_value=2035, value=0, step=1)
            situacao = col6.selectbox("Situação", ["", "Operando", "Em Manutenção", "Parado", "Alugado", "Vendido"])

            col7, col8, col9 = st.columns(3)
            numero_serie = col7.text_input("Chassi / Número de Série")
            placa = col8.text_input("Placa / Série")
            horimetro_inicial = col9.number_input("Horímetro Atual (h)", min_value=0.0, value=0.0, step=0.5)

            obra_atual = st.text_input("Frente / Obra Atual")
            if st.form_submit_button("Salvar Equipamento"):
                if not codigo.strip() or not equipamento.strip() or not fabricante.strip() or not modelo.strip():
                    st.error("Preencha Prefixo/Código, Equipamento, Marca/Fabricante e Modelo.")
                else:
                    ano_val = int(ano) if int(ano) > 0 else None
                    ano_ref_val = str(ano_val) if ano_val is not None else ""
                    conn_w = get_connection(empresa_selecionada)
                    try:
                        conn_w.execute(
                            """
                            INSERT INTO maquinas (
                                codigo, equipamento, fabricante, modelo, ano, ano_referencia,
                                numero_serie, placa, horimetro_atual, situacao, obra_atual,
                                ultimo_horimetro_revisao
                            )
                            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                            """,
                            (
                                codigo.strip().upper(),
                                equipamento.strip(),
                                fabricante.strip(),
                                modelo.strip(),
                                ano_val,
                                ano_ref_val,
                                numero_serie.strip(),
                                placa.strip(),
                                float(horimetro_inicial),
                                situacao.strip(),
                                obra_atual.strip(),
                                float(horimetro_inicial),
                            ),
                        )
                        conn_w.commit()
                        st.success("Equipamento cadastrado com sucesso!")
                        st.rerun()
                    except Exception as exc:
                        st.error(f"Erro ao salvar equipamento: {exc}")
                    finally:
                        conn_w.close()

# ==================================================
# HORÍMETRO
# ==================================================
elif pagina == "Horímetro":
    st.title("Controle de Horímetro")

    if df_maquinas.empty:
        st.warning("Cadastre uma máquina antes de lançar horímetro.")
    else:
        opcoes_maq = {}
        for _, r in df_maquinas.iterrows():
            hor_val = _num_ou_none(r["horimetro_atual"])
            hor_label = f"{hor_val:.1f}h" if hor_val is not None else "não informado"
            label = f"{r['codigo']} — {r['equipamento']} (Atual: {hor_label})"
            opcoes_maq[label] = r

        escolha_label = st.selectbox("Selecione o Equipamento", list(opcoes_maq.keys()))
        maq_sel = opcoes_maq[escolha_label]
        hor_ant_raw = _num_ou_none(maq_sel["horimetro_atual"])
        hor_ant = float(hor_ant_raw) if hor_ant_raw is not None else 0.0

        with st.form("form_horimetro"):
            c1, c2, c3 = st.columns(3)
            data_leitura = c1.date_input("Data da Leitura", value=hoje)
            c2.number_input("Horímetro Anterior (h)", value=hor_ant, disabled=True)
            hor_novo = c3.number_input("Horímetro Atual (h)", min_value=0.0, value=hor_ant, step=0.5)

            operador = st.text_input("Responsável / Operador", value=usuario["nome"])
            obs = st.text_input("Observação da leitura")

            if st.form_submit_button("Registrar Horímetro"):
                if float(hor_novo) < hor_ant:
                    st.error(
                        f"Redução de horímetro não permitida! Atual registrado: {hor_ant:.1f}h | Informado: {float(hor_novo):.1f}h."
                    )
                else:
                    horas_trab = round(float(hor_novo) - hor_ant, 2)
                    conn_w = get_connection(empresa_selecionada)
                    conn_w.execute(
                        """
                        INSERT INTO horimetros (
                            maquina_id, data_leitura, horimetro_anterior, horimetro_atual,
                            horas_trabalhadas, operador, observacao
                        )
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            int(maq_sel["id"]),
                            data_leitura.isoformat(),
                            hor_ant,
                            float(hor_novo),
                            horas_trab,
                            operador.strip() or usuario["nome"],
                            obs.strip(),
                        ),
                    )
                    conn_w.execute(
                        "UPDATE maquinas SET horimetro_atual = ? WHERE id = ?",
                        (float(hor_novo), int(maq_sel["id"])),
                    )
                    conn_w.commit()
                    conn_w.close()
                    st.success(f"Leitura registrada! Horas trabalhadas calculadas: +{horas_trab:.2f}h.")
                    st.rerun()

    st.subheader("Histórico de Leituras")
    st.dataframe(_tabela_limpa(df_horimetros), width="stretch", hide_index=True)

# ==================================================
# MANUTENÇÕES
# ==================================================
elif pagina == "Manutenções":
    st.title("Manutenções Preventivas e Corretivas")
    st.dataframe(_tabela_limpa(df_manutencoes), width="stretch", hide_index=True)

    if perfil in ("admin", "gestor") and not df_maquinas.empty:
        st.subheader("Nova Manutenção")
        mapa_id = {f"{r['codigo']} — {r['equipamento']}": int(r["id"]) for _, r in df_maquinas.iterrows()}
        with st.form("form_manutencao"):
            c1, c2, c3 = st.columns(3)
            maq_nome = c1.selectbox("Equipamento", list(mapa_id.keys()))
            tipo_man = c2.selectbox("Tipo", ["Preventiva", "Corretiva"])
            status_man = c3.selectbox("Situação", ["Aberta", "Em Andamento", "Concluída"])

            c4, c5, c6 = st.columns(3)
            data_man = c4.date_input("Data", value=hoje)
            custo_man = c5.number_input("Custo (R$)", min_value=0.0, value=0.0, step=50.0)
            resp_man = c6.text_input("Responsável", value="")

            desc_man = st.text_area("Descrição do serviço*")
            if st.form_submit_button("Salvar Manutenção"):
                if not desc_man.strip():
                    st.error("Informe a descrição da manutenção.")
                else:
                    conn_w = get_connection(empresa_selecionada)
                    conn_w.execute(
                        """
                        INSERT INTO manutencoes (
                            maquina_id, data_abertura, tipo, descricao, responsavel, custo, status
                        )
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            mapa_id[maq_nome],
                            data_man.isoformat(),
                            tipo_man,
                            desc_man.strip(),
                            resp_man.strip(),
                            float(custo_man),
                            status_man,
                        ),
                    )
                    conn_w.commit()
                    conn_w.close()
                    st.success("Manutenção registrada!")
                    st.rerun()

# ==================================================
# SEGUROS E RENOVAÇÃO
# ==================================================
elif pagina == "Seguros":
    st.title("Seguros de Equipamentos e Alertas de Renovação")

    if alertas_seguros:
        for alerta in alertas_seguros:
            st.warning(alerta)

    if not df_seguros.empty:
        cols_seg = [
            "codigo", "equipamento", "seguradora", "numero_apolice",
            "cobertura_franquia", "valor_premio", "data_inicio",
            "data_vencimento", "dias_restantes", "status_renovacao"
        ]
        st.dataframe(_tabela_limpa(df_seguros, cols_seg), width="stretch", hide_index=True)

    if perfil in ("admin", "gestor") and not df_maquinas.empty:
        st.subheader("Cadastrar Apólice de Seguro")
        mapa_id = {f"{r['codigo']} — {r['equipamento']}": int(r["id"]) for _, r in df_maquinas.iterrows()}
        with st.form("form_seguro"):
            c1, c2, c3 = st.columns(3)
            maq_nome = c1.selectbox("Equipamento", list(mapa_id.keys()))
            seguradora = c2.text_input("Seguradora*")
            apolice = c3.text_input("Número da Apólice*")

            c4, c5, c6 = st.columns(3)
            valor_premio = c4.number_input("Valor do Seguro / Prêmio (R$)", min_value=0.0, value=0.0, step=100.0)
            data_ini = c5.date_input("Início da Vigência", value=hoje)
            data_venc = c6.date_input("Vencimento / Renovação", value=hoje)

            c7, c8 = st.columns(2)
            cobertura = c7.text_input("Cobertura / Franquia", value="")
            dias_alerta = c8.number_input("Alertar com antecedência (dias)", min_value=1, max_value=120, value=30)

            if st.form_submit_button("Salvar Apólice"):
                if not seguradora.strip() or not apolice.strip():
                    st.error("Informe Seguradora e Número da Apólice.")
                elif data_venc < data_ini:
                    st.error("Data de vencimento não pode ser anterior ao início da vigência.")
                else:
                    conn_w = get_connection(empresa_selecionada)
                    conn_w.execute(
                        """
                        INSERT INTO seguros (
                            maquina_id, seguradora, numero_apolice, cobertura_franquia,
                            valor_premio, data_inicio, data_vencimento, dias_alerta
                        )
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            mapa_id[maq_nome],
                            seguradora.strip(),
                            apolice.strip(),
                            cobertura.strip(),
                            float(valor_premio),
                            data_ini.isoformat(),
                            data_venc.isoformat(),
                            int(dias_alerta),
                        ),
                    )
                    conn_w.commit()
                    conn_w.close()
                    st.success("Apólice registrada com sucesso!")
                    st.rerun()

# ==================================================
# ABASTECIMENTO
# ==================================================
elif pagina == "Abastecimento":
    st.title("Controle de Abastecimento")

    if not df_maquinas.empty:
        mapa_id = {f"{r['codigo']} — {r['equipamento']}": int(r["id"]) for _, r in df_maquinas.iterrows()}
        with st.form("form_abastecimento"):
            c1, c2, c3, c4 = st.columns(4)
            maq_nome = c1.selectbox("Equipamento", list(mapa_id.keys()))
            data_ab = c2.date_input("Data", value=hoje)
            litros = c3.number_input("Litros (L)", min_value=0.1, value=100.0, step=5.0)
            valor_total = c4.number_input("Valor Total (R$)", min_value=0.01, value=0.01, step=10.0)

            resp_ab = st.text_input("Responsável pelo Abastecimento", value=usuario["nome"])
            if st.form_submit_button("Registrar Abastecimento"):
                vl_litro = round(float(valor_total) / float(litros), 4)
                conn_w = get_connection(empresa_selecionada)
                conn_w.execute(
                    """
                    INSERT INTO abastecimentos (
                        data_abastecimento, maquina_id, litros, valor_total, valor_litro, responsavel
                    )
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (
                        data_ab.isoformat(),
                        mapa_id[maq_nome],
                        float(litros),
                        round(float(valor_total), 2),
                        vl_litro,
                        resp_ab.strip() or usuario["nome"],
                    ),
                )
                conn_w.commit()
                conn_w.close()
                st.success(f"Abastecimento salvo! Valor por litro: R$ {vl_litro:.2f}.")
                st.rerun()

    st.subheader("Histórico de Abastecimentos")
    st.dataframe(_tabela_limpa(df_abastecimentos), width="stretch", hide_index=True)