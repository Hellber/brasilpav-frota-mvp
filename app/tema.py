import os
import streamlit as st


def aplicar_estilo_brasilpav(base_dir: str, empresa_slug: str, mostrar_banner: bool = True) -> None:
    st.markdown(
        """
        <style>
            /* Fundo geral em tom de asfalto claro e alta legibilidade */
            [data-testid="stAppViewContainer"] {
                background: linear-gradient(180deg, #E8ECEF 0%, #DFE4E8 100%);
                color: #111827;
            }
            [data-testid="stHeader"] {
                background: rgba(232, 236, 239, 0.88);
            }

            /* Legendas (st.caption) com contraste nítido sobre fundo claro */
            [data-testid="stCaptionContainer"],
            [data-testid="stCaptionContainer"] * {
                color: #374151 !important;
                opacity: 1 !important;
            }

            /* Barra lateral clara com topo verde institucional */
            [data-testid="stSidebar"] {
                background-color: #F8FAFC;
                border-right: 3px solid #1B7A43;
            }
            [data-testid="stSidebar"] * {
                color: #111827;
            }

            /* Campos de entrada (login e formulários) claros e legíveis */
            [data-testid="stTextInput"] input,
            [data-testid="stNumberInput"] input,
            [data-testid="stTextArea"] textarea,
            [data-baseweb="select"] > div {
                background-color: #FFFFFF !important;
                color: #111827 !important;
                border-color: #CBD5E1 !important;
            }

            /* Botão principal em verde BrasilPav */
            .stButton > button[kind="primary"],
            .stFormSubmitButton > button {
                background-color: #1B7A43;
                color: #FFFFFF;
                border: none;
                border-bottom: 3px solid #EAB308;
                font-weight: 700;
            }
            .stButton > button[kind="primary"]:hover,
            .stFormSubmitButton > button:hover {
                background-color: #156235;
                color: #FFFFFF;
            }

            /* Banner superior estilo faixa viária/asfalto claro + verde */
            .bp-header {
                background: linear-gradient(90deg, #1B7A43 0%, #248A4E 55%, #374151 100%);
                border-bottom: 4px solid #EAB308;
                border-radius: 10px;
                padding: 15px 22px;
                margin-bottom: 18px;
                color: #FFFFFF;
                display: flex;
                align-items: center;
                justify-content: space-between;
                box-shadow: 0 3px 10px rgba(17, 24, 39, 0.08);
            }
            .bp-brand-title {
                font-size: 1.4rem;
                font-weight: 800;
                letter-spacing: 0.03em;
                margin: 0;
                color: #FFFFFF;
            }
            .bp-brand-sub {
                font-size: 0.85rem;
                color: #FEF08A;
                margin: 3px 0 0 0;
                font-weight: 500;
            }
            .bp-badge {
                background-color: #FFFFFF;
                color: #1B7A43;
                border: 2px solid #EAB308;
                padding: 5px 12px;
                border-radius: 999px;
                font-size: 0.78rem;
                font-weight: 700;
            }

            /* Cartões de métricas */
            [data-testid="stMetric"] {
                background-color: #FFFFFF;
                border: 1px solid #CBD5E1;
                border-left: 5px solid #1B7A43;
                border-radius: 10px;
                padding: 14px 16px;
                box-shadow: 0 2px 6px rgba(17, 24, 39, 0.05);
            }
            [data-testid="stMetricLabel"] {
                color: #374151 !important;
                font-weight: 700 !important;
            }
            [data-testid="stMetricValue"] {
                color: #111827 !important;
                font-weight: 800 !important;
            }
        </style>
        """,
        unsafe_allow_html=True,
    )

    if not mostrar_banner:
        return

    logo_path = os.path.join(base_dir, "assets", "logo_brasilpav.png")
    if os.path.exists(logo_path):
        col_logo, col_info = st.columns([1, 6])
        with col_logo:
            st.image(logo_path, width="stretch")
        with col_info:
            st.markdown(
                f"""
                <div class="bp-header">
                    <div>
                        <p class="bp-brand-title">BRASILPAV — GESTÃO DE FROTA & TERRAPLANAGEM</p>
                        <p class="bp-brand-sub">Microrrevestimento • Fresagem • Terraplanagem • Controle de Frota</p>
                    </div>
                    <span class="bp-badge">Base: {empresa_slug}</span>
                </div>
                """,
                unsafe_allow_html=True,
            )
    else:
        st.markdown(
            f"""
            <div class="bp-header">
                <div>
                    <p class="bp-brand-title">BRASILPAV — GESTÃO DE FROTA & TERRAPLANAGEM</p>
                    <p class="bp-brand-sub">Microrrevestimento • Fresagem • Terraplanagem • Controle de Frota</p>
                </div>
                <span class="bp-badge">Base: {empresa_slug}</span>
            </div>
            """,
            unsafe_allow_html=True,
        )