"""Aplicação web Streamlit — MVP de Gestão de Doações e Voluntariado (Associação Lar Ternura)."""

from datetime import date
from pathlib import Path
import streamlit as st

from src.auth import (
    alterar_senha,
    autenticar_usuario,
    criar_usuario,
    ensure_default_admin,
    registrar_auditoria,
)
from src.database import DEFAULT_DB_PATH, init_db
from src.services import (
    AREAS_VOLUNTARIADO,
    CATEGORIAS_PADRAO,
    atualizar_status_voluntario,
    cadastrar_voluntario,
    exportar_csv_bytes,
    listar_auditoria,
    listar_estoque,
    listar_movimentacoes,
    listar_voluntarios,
    obter_alertas_estoque,
    obter_resumo_indicadores,
    registrar_entrada,
    registrar_saida,
)

st.set_page_config(
    page_title="Lar Ternura — Gestão de Doações e Voluntariado",
    page_icon="🤝",
    layout="wide",
)

# Inicialização segura do banco e do administrador padrão
init_db(DEFAULT_DB_PATH)
ensure_default_admin(DEFAULT_DB_PATH)

if "usuario_logado" not in st.session_state:
    st.session_state.usuario_logado = None


def tela_login() -> None:
    """Renderiza tela de autenticação (Pilar Proteger)."""
    col_esq, col_centro, col_dir = st.columns([1, 1.4, 1])
    with col_centro:
        st.title("🤝 Associação Lar Ternura")
        st.caption("Sistema de Apoio à Gestão de Doações, Estoque e Voluntariado")
        st.divider()
        with st.form("form_login"):
            username = st.text_input("Usuário", placeholder="Ex.: admin")
            password = st.text_input("Senha", type="password")
            submitted = st.form_submit_button("Entrar", use_container_width=True, type="primary")
            if submitted:
                user = autenticar_usuario(username, password, DEFAULT_DB_PATH)
                if user:
                    st.session_state.usuario_logado = user
                    st.rerun()
                else:
                    st.error("Usuário ou senha inválidos.")
        st.info(
            "Acesso inicial padrão: usuário `admin` | senha `larternura2026`. "
            "Altere a senha após o primeiro acesso na aba Segurança e Backup."
        )


def pagina_painel() -> None:
    """Painel de indicadores e alertas (Pilar Entender)."""
    st.header("📊 Painel de Indicadores e Necessidades")
    resumo = obter_resumo_indicadores(DEFAULT_DB_PATH)

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Itens Cadastrados", resumo["total_itens_cadastrados"])
    c2.metric("Estoque Baixo (Alerta)", resumo["itens_estoque_baixo"])
    c3.metric("Validade Crítica (≤30 dias)", resumo["itens_validade_critica"])
    c4.metric("Voluntários Ativos", resumo["voluntarios_ativos"])

    alertas = obter_alertas_estoque(dias_vencimento=30, db_path=DEFAULT_DB_PATH)
    col_a, col_b = st.columns(2)

    with col_a:
        st.subheader("⚠️ Itens Abaixo do Estoque Mínimo")
        if alertas["estoque_baixo"].empty:
            st.success("Nenhum item abaixo do estoque mínimo no momento.")
        else:
            st.dataframe(
                alertas["estoque_baixo"][["nome", "categoria", "quantidade", "unidade", "estoque_minimo"]],
                use_container_width=True,
                hide_index=True,
            )

    with col_b:
        st.subheader("⏳ Validade Próxima ou Vencida")
        if alertas["validade_critica"].empty:
            st.success("Nenhum item com validade crítica nos próximos 30 dias.")
        else:
            st.dataframe(
                alertas["validade_critica"][["nome", "categoria", "quantidade", "unidade", "data_validade", "dias_para_vencer"]],
                use_container_width=True,
                hide_index=True,
            )

    st.subheader("📦 Distribuição de Estoque por Categoria")
    df_est = listar_estoque(DEFAULT_DB_PATH)
    if df_est.empty:
        st.info("Ainda não há itens registados no estoque. Utilize a aba 'Doações e Estoque' para iniciar.")
    else:
        por_cat = df_est.groupby("categoria")["quantidade"].sum()
        st.bar_chart(por_cat)


def pagina_doacoes_estoque(usuario: dict) -> None:
    """Gestão de entrada, saída e consulta de estoque (Pilar Automatizar)."""
    st.header("📦 Gestão de Doações e Estoque")
    tab_entrada, tab_saida, tab_estoque, tab_historico = st.tabs(
        ["➕ Registrar Entrada", "➖ Registrar Saída / Uso", "📋 Estoque Atual", "🕒 Histórico"]
    )

    with tab_entrada:
        with st.form("form_entrada", clear_on_submit=True):
            col1, col2 = st.columns(2)
            nome = col1.text_input("Nome do Item*", placeholder="Ex.: Fralda Geriátrica G")
            categoria = col2.selectbox("Categoria*", CATEGORIAS_PADRAO)

            col3, col4, col5 = st.columns(3)
            quantidade = col3.number_input("Quantidade*", min_value=0.1, step=1.0, value=1.0)
            unidade = col4.text_input("Unidade*", value="un", placeholder="un, kg, L, pct")
            estoque_min = col5.number_input("Estoque Mínimo", min_value=0.0, step=1.0, value=5.0)

            col6, col7 = st.columns(2)
            tem_validade = col6.checkbox("Item possui data de validade?")
            data_val = col6.date_input("Data de Validade", value=date.today()) if tem_validade else None
            doador = col7.text_input("Doador (opcional)", value="Anônimo")
            obs = st.text_input("Observações", placeholder="Ex.: Lote entregue na recepção")

            if st.form_submit_button("Registrar Entrada", type="primary"):
                try:
                    registrar_entrada(
                        nome=nome,
                        categoria=categoria,
                        quantidade=quantidade,
                        unidade=unidade,
                        usuario=usuario["username"],
                        estoque_minimo=estoque_min,
                        data_validade=data_val.strftime("%Y-%m-%d") if data_val else None,
                        doador=doador,
                        observacao=obs,
                        db_path=DEFAULT_DB_PATH,
                    )
                    st.success(f"Entrada de '{nome}' registada com sucesso.")
                except ValueError as err:
                    st.error(str(err))

    with tab_saida:
        df_est = listar_estoque(DEFAULT_DB_PATH)
        disponiveis = df_est[df_est["quantidade"] > 0] if not df_est.empty else df_est
        if disponiveis.empty:
            st.info("Não há itens com saldo disponível para saída.")
        else:
            opcoes = {
                f"{row['nome']} ({row['categoria']}) — Saldo: {row['quantidade']} {row['unidade']}": int(row["id"])
                for _, row in disponiveis.iterrows()
            }
            with st.form("form_saida", clear_on_submit=True):
                item_label = st.selectbox("Selecione o Item*", list(opcoes.keys()))
                col1, col2 = st.columns(2)
                qtd_saida = col1.number_input("Quantidade de Saída*", min_value=0.1, step=1.0, value=1.0)
                destino = col2.text_input("Destino / Setor*", value="Uso interno / Abrigo")
                obs_saida = st.text_input("Observação")

                if st.form_submit_button("Registrar Saída", type="primary"):
                    try:
                        novo_saldo = registrar_saida(
                            item_id=opcoes[item_label],
                            quantidade=qtd_saida,
                            destino=destino,
                            usuario=usuario["username"],
                            observacao=obs_saida,
                            db_path=DEFAULT_DB_PATH,
                        )
                        st.success(f"Saída registada. Novo saldo do item: {novo_saldo}.")
                    except ValueError as err:
                        st.error(str(err))

    with tab_estoque:
        df_est = listar_estoque(DEFAULT_DB_PATH)
        if df_est.empty:
            st.info("Estoque vazio.")
        else:
            cat_filtro = st.multiselect("Filtrar por categoria", CATEGORIAS_PADRAO, default=[])
            busca = st.text_input("Buscar por nome do item")
            filtrado = df_est.copy()
            if cat_filtro:
                filtrado = filtrado[filtrado["categoria"].isin(cat_filtro)]
            if busca.strip():
                filtrado = filtrado[filtrado["nome"].str.contains(busca.strip(), case=False, na=False)]
            st.dataframe(filtrado, use_container_width=True, hide_index=True)

    with tab_historico:
        df_mov = listar_movimentacoes(limite=100, db_path=DEFAULT_DB_PATH)
        if df_mov.empty:
            st.info("Nenhuma movimentação registada.")
        else:
            st.dataframe(df_mov, use_container_width=True, hide_index=True)


def pagina_voluntarios(usuario: dict) -> None:
    """Cadastro e consulta de voluntários com proteção LGPD."""
    st.header("🙋 Gestão de Voluntários")
    col_form, col_lista = st.columns([1, 1.6])

    with col_form:
        st.subheader("Novo Voluntário")
        with st.form("form_voluntario", clear_on_submit=True):
            nome = st.text_input("Nome Completo*")
            contato = st.text_input("Telefone ou E-mail*")
            area = st.selectbox("Área de Atuação*", AREAS_VOLUNTARIADO)
            disponibilidade = st.text_input("Disponibilidade", placeholder="Ex.: Sábados pela manhã")
            if st.form_submit_button("Cadastrar Voluntário", type="primary"):
                try:
                    cadastrar_voluntario(
                        nome=nome,
                        contato=contato,
                        area_atuacao=area,
                        disponibilidade=disponibilidade,
                        usuario=usuario["username"],
                        db_path=DEFAULT_DB_PATH,
                    )
                    st.success(f"Voluntário '{nome}' cadastrado.")
                except ValueError as err:
                    st.error(str(err))

    with col_lista:
        st.subheader("Voluntários Registados")
        ver_contato_completo = False
        if usuario["perfil"] == "admin":
            ver_contato_completo = st.checkbox("Exibir contatos completos (acesso administrador)", value=False)
        df_vol = listar_voluntarios(
            apenas_ativos=False,
            mascarar_contato=not ver_contato_completo,
            db_path=DEFAULT_DB_PATH,
        )
        if df_vol.empty:
            st.info("Nenhum voluntário cadastrado ainda.")
        else:
            st.dataframe(df_vol, use_container_width=True, hide_index=True)
            with st.expander("Alterar status (Ativar / Inativar)"):
                mapa_vol = {f"#{r['id']} - {r['nome']} ({'Ativo' if r['ativo'] else 'Inativo'})": int(r["id"]) for _, r in df_vol.iterrows()}
                escolha = st.selectbox("Voluntário", list(mapa_vol.keys()))
                novo_status = st.radio("Novo status", ["Ativo", "Inativo"], horizontal=True)
                if st.button("Atualizar Status"):
                    atualizar_status_voluntario(
                        voluntario_id=mapa_vol[escolha],
                        ativo=(novo_status == "Ativo"),
                        usuario=usuario["username"],
                        db_path=DEFAULT_DB_PATH,
                    )
                    st.success("Status atualizado.")
                    st.rerun()


def pagina_seguranca_backup(usuario: dict) -> None:
    """Exportação de backups, auditoria e controle de usuários (Pilar Proteger)."""
    st.header("🔒 Segurança, LGPD e Backup")

    st.subheader("1. Exportação de Backup (CSV e Banco SQLite)")
    anonimizar = st.checkbox("Anonimizar dados pessoais na exportação CSV (recomendado LGPD)", value=True)
    c1, c2, c3, c4 = st.columns(4)

    if c1.download_button(
        "⬇️ Estoque (CSV)",
        data=exportar_csv_bytes("estoque", anonimizar=anonimizar, db_path=DEFAULT_DB_PATH),
        file_name="backup_estoque_lar_ternura.csv",
        mime="text/csv",
    ):
        registrar_auditoria(usuario["username"], "BACKUP_CSV", "Exportação de estoque", DEFAULT_DB_PATH)

    if c2.download_button(
        "⬇️ Movimentações (CSV)",
        data=exportar_csv_bytes("movimentacoes", anonimizar=anonimizar, db_path=DEFAULT_DB_PATH),
        file_name="backup_movimentacoes_lar_ternura.csv",
        mime="text/csv",
    ):
        registrar_auditoria(usuario["username"], "BACKUP_CSV", "Exportação de movimentações", DEFAULT_DB_PATH)

    if c3.download_button(
        "⬇️ Voluntários (CSV)",
        data=exportar_csv_bytes("voluntarios", anonimizar=anonimizar, db_path=DEFAULT_DB_PATH),
        file_name="backup_voluntarios_lar_ternura.csv",
        mime="text/csv",
    ):
        registrar_auditoria(usuario["username"], "BACKUP_CSV", "Exportação de voluntários", DEFAULT_DB_PATH)

    db_file = Path(DEFAULT_DB_PATH)
    if db_file.exists() and usuario["perfil"] == "admin":
        c4.download_button(
            "⬇️ Banco Completo (.db)",
            data=db_file.read_bytes(),
            file_name="lar_ternura_backup.db",
            mime="application/octet-stream",
        )

    st.divider()
    col_pwd, col_usr = st.columns(2)

    with col_pwd:
        st.subheader("2. Alterar Minha Senha")
        with st.form("form_senha", clear_on_submit=True):
            nova_senha = st.text_input("Nova Senha (mínimo 6 caracteres)", type="password")
            confirma = st.text_input("Confirmar Nova Senha", type="password")
            if st.form_submit_button("Atualizar Senha"):
                if nova_senha != confirma:
                    st.error("As senhas não coincidem.")
                else:
                    try:
                        alterar_senha(usuario["username"], nova_senha, DEFAULT_DB_PATH)
                        st.success("Senha alterada com sucesso.")
                    except ValueError as err:
                        st.error(str(err))

    with col_usr:
        st.subheader("3. Cadastrar Novo Usuário")
        if usuario["perfil"] != "admin":
            st.info("Apenas administradores podem cadastrar novos usuários.")
        else:
            with st.form("form_novo_usuario", clear_on_submit=True):
                novo_user = st.text_input("Nome de usuário*")
                novo_nome = st.text_input("Nome completo*")
                novo_perfil = st.selectbox("Perfil", ["operador", "admin"])
                senha_usr = st.text_input("Senha inicial*", type="password")
                if st.form_submit_button("Criar Usuário"):
                    try:
                        criar_usuario(novo_user, novo_nome, novo_perfil, senha_usr, usuario["username"], DEFAULT_DB_PATH)
                        st.success(f"Usuário '{novo_user}' criado.")
                    except Exception as err:
                        st.error(f"Erro ao criar usuário: {err}")

    st.divider()
    st.subheader("4. Registo de Auditoria")
    df_aud = listar_auditoria(limite=100, db_path=DEFAULT_DB_PATH)
    st.dataframe(df_aud, use_container_width=True, hide_index=True)


# Fluxo principal
if st.session_state.usuario_logado is None:
    tela_login()
else:
    user = st.session_state.usuario_logado
    with st.sidebar:
        st.title("🤝 Lar Ternura")
        st.caption(f"Conectado como: **{user['nome_completo']}** ({user['perfil']})")
        menu = st.radio(
            "Navegação",
            [
                "📊 Painel de Indicadores",
                "📦 Doações e Estoque",
                "🙋 Voluntários",
                "🔒 Segurança e Backup",
            ],
        )
        st.divider()
        if st.button("Sair", use_container_width=True):
            st.session_state.usuario_logado = None
            st.rerun()

    if menu == "📊 Painel de Indicadores":
        pagina_painel()
    elif menu == "📦 Doações e Estoque":
        pagina_doacoes_estoque(user)
    elif menu == "🙋 Voluntários":
        pagina_voluntarios(user)
    elif menu == "🔒 Segurança e Backup":
        pagina_seguranca_backup(user)
