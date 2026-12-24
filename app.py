from datetime import date, timedelta
import sqlite3

import streamlit as st

from banco import inicializar, consultar, executar


st.set_page_config(
    page_title="Estágio Hub",
    layout="wide"
)


ETAPAS = [
    "Enviada",
    "Em análise",
    "Entrevista",
    "Aprovada",
    "Encerrada"
]


def criar_tabelas():
    inicializar("""
        CREATE TABLE IF NOT EXISTS vagas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            titulo TEXT NOT NULL,
            empresa TEXT NOT NULL,
            descricao TEXT NOT NULL,
            modalidade TEXT NOT NULL,
            prazo TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS candidatos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE
        );

        CREATE TABLE IF NOT EXISTS candidaturas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            vaga_id INTEGER NOT NULL,
            candidato_id INTEGER NOT NULL,
            status TEXT NOT NULL DEFAULT 'Enviada',

            FOREIGN KEY (vaga_id)
                REFERENCES vagas(id),

            FOREIGN KEY (candidato_id)
                REFERENCES candidatos(id),

            UNIQUE (vaga_id, candidato_id)
        );
    """)


def publicar_vaga(
    titulo,
    empresa,
    descricao,
    modalidade,
    prazo
):
    executar(
        """
        INSERT INTO vagas (
            titulo,
            empresa,
            descricao,
            modalidade,
            prazo
        )
        VALUES (?, ?, ?, ?, ?)
        """,
        (
            titulo.strip(),
            empresa.strip(),
            descricao.strip(),
            modalidade,
            prazo.isoformat()
        )
    )


def cadastrar_candidato(nome, email):
    executar(
        """
        INSERT INTO candidatos (
            nome,
            email
        )
        VALUES (?, ?)
        """,
        (
            nome.strip(),
            email.strip().lower()
        )
    )


def buscar_vagas():
    return consultar(
        """
        SELECT *
        FROM vagas
        WHERE prazo >= ?
        ORDER BY prazo, id
        """,
        (date.today().isoformat(),)
    )


def candidatar(candidato_id, vaga_id):
    executar(
        """
        INSERT INTO candidaturas (
            candidato_id,
            vaga_id
        )
        VALUES (?, ?)
        """,
        (
            candidato_id,
            vaga_id
        )
    )


def atualizar_candidatura(
    candidatura_id,
    status
):
    executar(
        """
        UPDATE candidaturas
        SET status = ?
        WHERE id = ?
        """,
        (
            status,
            candidatura_id
        )
    )


def listar_candidaturas():
    return consultar(
        """
        SELECT
            c.id,
            p.nome AS candidato,
            v.titulo AS vaga,
            v.empresa,
            c.status

        FROM candidaturas c

        JOIN candidatos p
            ON p.id = c.candidato_id

        JOIN vagas v
            ON v.id = c.vaga_id

        ORDER BY c.id DESC
        """
    )


def tela_vagas():
    busca = st.text_input(
        "Buscar vaga ou empresa"
    )

    vagas = buscar_vagas()

    if busca.strip():
        termo = busca.casefold()

        vagas = [
            vaga
            for vaga in vagas
            if termo in vaga["titulo"].casefold()
            or termo in vaga["empresa"].casefold()
        ]

    if not vagas:
        st.info("Nenhuma vaga encontrada.")
        return

    for vaga in vagas:
        with st.container(border=True):
            st.subheader(
                vaga["titulo"]
            )

            st.write(
                vaga["empresa"]
            )

            st.write(
                vaga["descricao"]
            )

            st.caption(
                f"{vaga['modalidade']} · "
                f"Prazo {vaga['prazo']}"
            )


def tela_candidato():
    with st.form(
        "cadastro_candidato",
        clear_on_submit=True
    ):
        nome = st.text_input(
            "Nome do candidato"
        )

        email = st.text_input(
            "E-mail fictício"
        )

        cadastrar = st.form_submit_button(
            "Cadastrar candidato"
        )

    if cadastrar:
        if not nome.strip() or "@" not in email:
            st.error("Preencha nome e e-mail.")
            return

        try:
            cadastrar_candidato(
                nome,
                email
            )

            st.success("Candidato cadastrado.")

        except sqlite3.IntegrityError:
            st.warning("E-mail já cadastrado.")

    candidatos = consultar(
        """
        SELECT *
        FROM candidatos
        ORDER BY nome
        """
    )

    vagas = buscar_vagas()

    if not candidatos or not vagas:
        st.info(
            "Cadastre um candidato e publique uma vaga."
        )
        return

    nomes = {
        item["id"]: item["nome"]
        for item in candidatos
    }

    titulos = {
        item["id"]: item["titulo"]
        for item in vagas
    }

    candidato_id = st.selectbox(
        "Candidato",
        list(nomes),
        format_func=nomes.get
    )

    vaga_id = st.selectbox(
        "Vaga",
        list(titulos),
        format_func=titulos.get
    )

    if st.button("Enviar candidatura"):
        try:
            candidatar(
                candidato_id,
                vaga_id
            )

            st.success("Candidatura registrada.")

        except sqlite3.IntegrityError:
            st.warning(
                "Candidatura duplicada."
            )


def tela_empresa():
    with st.form(
        "publicar_vaga",
        clear_on_submit=True
    ):
        titulo = st.text_input(
            "Título da vaga"
        )

        empresa = st.text_input(
            "Empresa"
        )

        descricao = st.text_area(
            "Descrição da vaga"
        )

        modalidade = st.selectbox(
            "Modalidade",
            [
                "Remoto",
                "Híbrido",
                "Presencial"
            ]
        )

        prazo = st.date_input(
            "Prazo de inscrição",
            date.today() + timedelta(days=30),
            min_value=date.today()
        )

        publicar = st.form_submit_button(
            "Publicar vaga"
        )

    if publicar:
        if not all([
            titulo.strip(),
            empresa.strip(),
            descricao.strip()
        ]):
            st.error("Preencha os campos.")
            return

        publicar_vaga(
            titulo,
            empresa,
            descricao,
            modalidade,
            prazo
        )

        st.success("Vaga publicada.")

        st.rerun()

    candidaturas = listar_candidaturas()

    st.subheader("Candidaturas recebidas")

    if not candidaturas:
        st.info("Nenhuma candidatura.")
        return

    st.dataframe(
        candidaturas,
        hide_index=True,
        use_container_width=True
    )

    opcoes = {
        item["id"]: (
            f"{item['candidato']} · {item['vaga']}"
        )
        for item in candidaturas
    }

    escolhido = st.selectbox(
        "Candidatura",
        list(opcoes),
        format_func=opcoes.get
    )

    status = st.selectbox(
        "Nova etapa",
        ETAPAS
    )

    if st.button("Atualizar etapa"):
        atualizar_candidatura(
            escolhido,
            status
        )

        st.rerun()


def main():
    criar_tabelas()

    st.title("Estágio Hub")

    st.info(
        "Protótipo local. Use dados fictícios. "
        "Esta versão não possui login."
    )

    aba1, aba2, aba3 = st.tabs([
        "Buscar vagas",
        "Candidatos",
        "Empresa"
    ])

    with aba1:
        tela_vagas()

    with aba2:
        tela_candidato()

    with aba3:
        tela_empresa()


if __name__ == "__main__":
    main()