import psycopg2

import config

DB_CONFIG = {
    "host": "localhost",
    "port": 5432,
    "dbname": "salao",
    "user": "postgres",
    "password": config.BANCO_SENHA,
}

SERVICOS_INICIAIS = [
    ("Cabelo", "Corte de cabelo", "O estilo do corte é combinado na hora com o barbeiro.", 40, 45.00),
    ("Cabelo", "Cabelo raspado", "Corte só na máquina, com um pente só ou na zero.", 20, 30.00),
    ("Cabelo", "Acabamento (pezinho)", "Contorno do cabelo na máquina e na navalha.", 15, 15.00),
    ("Cabelo", "Manutenção de dreads", "Retoque da raiz e alinhamento dos dreads.", 120, 150.00),
    ("Barba", "Barba completa", "Barba feita na navalha, com toalha quente e finalização.", 30, 45.00),
    ("Combos", "Corte e barba", "Corte de cabelo com barba completa.", 60, 90.00),
    ("Combos", "Cabelo raspado e barba", "Cabelo na máquina com barba completa.", 60, 80.00),
    ("Combos", "Corte e sobrancelha", "Corte de cabelo com sobrancelha na navalha.", 50, 60.00),
    ("Combos", "Corte, barba e sobrancelha", "Corte, barba completa e sobrancelha na navalha.", 60, 100.00),
    ("Coloração", "Luzes", "Mechas claras no cabelo, com tonalização.", 90, 120.00),
    ("Coloração", "Platinado", "Descoloração completa até o loiro platinado.", 120, 180.00),
    ("Cuidados", "Sobrancelha na navalha", "Limpeza e alinhamento da sobrancelha com navalha.", 15, 20.00),
    ("Cuidados", "Limpeza de pele", "Limpeza facial com esfoliação e máscara.", 40, 60.00),
]

PROFISSIONAIS_INICIAIS = ["Ana", "Bruno", "Carla", "Daniela", "Eduardo"]

ESTABELECIMENTO_INICIAL = {
    "nome": "Corte Rápido Barbearia",
    "descricao": "Corte, barba e cuidado masculino em um ambiente confortável. "
                 "Atendimento com hora marcada, profissionais experientes e produtos de qualidade.",
    "endereco": "Rua Qualquer, 123 - Centro",
    "telefone": "(51) 99999-0000",
    "pagamentos": "Dinheiro, PIX, Cartão de crédito, Cartão de débito",
    "comodidades": "Wi-Fi, Estacionamento, Atende crianças",
}

FUNCIONAMENTO_INICIAL = [
    (0, True, "09:00", "20:00"),
    (1, True, "09:00", "20:00"),
    (2, True, "09:00", "20:00"),
    (3, True, "09:00", "20:00"),
    (4, True, "09:00", "20:00"),
    (5, True, "09:00", "18:00"),
    (6, False, None, None),
]


def conectar():
    return psycopg2.connect(**DB_CONFIG)


def criar_banco():
    conn = psycopg2.connect(**dict(DB_CONFIG, dbname="postgres"))
    conn.autocommit = True
    cur = conn.cursor()
    cur.execute("SELECT 1 FROM pg_database WHERE datname = %s", (DB_CONFIG["dbname"],))
    if cur.fetchone() is None:
        cur.execute("CREATE DATABASE " + DB_CONFIG["dbname"])
    cur.close()
    conn.close()


def criar_tabelas():
    conn = conectar()
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS usuarios (
            id          SERIAL PRIMARY KEY,
            nome        VARCHAR(100) NOT NULL,
            email       VARCHAR(150) NOT NULL UNIQUE,
            senha_hash  VARCHAR(255) NOT NULL,
            perfil      VARCHAR(20)  NOT NULL DEFAULT 'cliente',
            criado_em   TIMESTAMP    NOT NULL DEFAULT NOW()
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS servicos (
            id               SERIAL PRIMARY KEY,
            nome             VARCHAR(100)  NOT NULL,
            descricao        VARCHAR(255),
            duracao_minutos  INTEGER       NOT NULL,
            preco            NUMERIC(10,2) NOT NULL
        )
        """
    )
    cur.execute("ALTER TABLE servicos ADD COLUMN IF NOT EXISTS area VARCHAR(50)")
    cur.execute("ALTER TABLE servicos ADD COLUMN IF NOT EXISTS ativo BOOLEAN NOT NULL DEFAULT TRUE")

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS profissionais (
            id     SERIAL PRIMARY KEY,
            nome   VARCHAR(100) NOT NULL,
            ativo  BOOLEAN      NOT NULL DEFAULT TRUE
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS agendamentos (
            id               SERIAL PRIMARY KEY,
            cliente_id       INTEGER     NOT NULL REFERENCES usuarios(id),
            profissional_id  INTEGER     NOT NULL REFERENCES profissionais(id),
            servico_id       INTEGER     NOT NULL REFERENCES servicos(id),
            inicio           TIMESTAMP   NOT NULL,
            fim              TIMESTAMP   NOT NULL,
            status           VARCHAR(20) NOT NULL DEFAULT 'pendente',
            criado_em        TIMESTAMP   NOT NULL DEFAULT NOW()
        )
        """
    )
    cur.execute("ALTER TABLE agendamentos ADD COLUMN IF NOT EXISTS lembrete_enviado BOOLEAN NOT NULL DEFAULT FALSE")

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS estabelecimento (
            id           INTEGER PRIMARY KEY,
            nome         VARCHAR(100) NOT NULL,
            descricao    VARCHAR(500) NOT NULL,
            endereco     VARCHAR(200) NOT NULL,
            telefone     VARCHAR(30)  NOT NULL,
            pagamentos   VARCHAR(255) NOT NULL,
            comodidades  VARCHAR(255) NOT NULL
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS funcionamento (
            dia_semana  INTEGER PRIMARY KEY,
            aberto      BOOLEAN NOT NULL,
            hora_abre   TIME,
            hora_fecha  TIME
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS disponibilidades (
            profissional_id  INTEGER NOT NULL REFERENCES profissionais(id),
            dia_semana       INTEGER NOT NULL,
            trabalha         BOOLEAN NOT NULL,
            hora_inicio      TIME,
            hora_fim         TIME,
            PRIMARY KEY (profissional_id, dia_semana)
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS bloqueios (
            id               SERIAL PRIMARY KEY,
            profissional_id  INTEGER      REFERENCES profissionais(id),
            inicio           TIMESTAMP    NOT NULL,
            fim              TIMESTAMP    NOT NULL,
            motivo           VARCHAR(100)
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS codigos (
            email        VARCHAR(150) NOT NULL,
            tipo         VARCHAR(20)  NOT NULL,
            codigo_hash  VARCHAR(255) NOT NULL,
            enviado_em   TIMESTAMP    NOT NULL,
            valido_ate   TIMESTAMP    NOT NULL,
            tentativas   INTEGER      NOT NULL DEFAULT 0,
            PRIMARY KEY (email, tipo)
        )
        """
    )

    conn.commit()
    cur.close()
    conn.close()


def inserir_dados_iniciais():
    conn = conectar()
    cur = conn.cursor()

    cur.execute("SELECT COUNT(*) FROM servicos")
    if cur.fetchone()[0] == 0:
        for area, nome, descricao, duracao, preco in SERVICOS_INICIAIS:
            cur.execute(
                "INSERT INTO servicos (area, nome, descricao, duracao_minutos, preco) VALUES (%s, %s, %s, %s, %s)",
                (area, nome, descricao, duracao, preco),
            )

    cur.execute("SELECT COUNT(*) FROM profissionais")
    if cur.fetchone()[0] == 0:
        for nome in PROFISSIONAIS_INICIAIS:
            cur.execute("INSERT INTO profissionais (nome) VALUES (%s)", (nome,))

    cur.execute("SELECT COUNT(*) FROM estabelecimento")
    if cur.fetchone()[0] == 0:
        cur.execute(
            """
            INSERT INTO estabelecimento (id, nome, descricao, endereco, telefone, pagamentos, comodidades)
            VALUES (1, %(nome)s, %(descricao)s, %(endereco)s, %(telefone)s, %(pagamentos)s, %(comodidades)s)
            """,
            ESTABELECIMENTO_INICIAL,
        )

    cur.execute("SELECT COUNT(*) FROM funcionamento")
    if cur.fetchone()[0] == 0:
        for dia_semana, aberto, abre, fecha in FUNCIONAMENTO_INICIAL:
            cur.execute(
                "INSERT INTO funcionamento (dia_semana, aberto, hora_abre, hora_fecha) VALUES (%s, %s, %s, %s)",
                (dia_semana, aberto, abre, fecha),
            )

    conn.commit()
    cur.close()
    conn.close()


def buscar_estabelecimento():
    conn = conectar()
    cur = conn.cursor()
    cur.execute(
        "SELECT nome, descricao, endereco, telefone, pagamentos, comodidades FROM estabelecimento WHERE id = 1"
    )
    nome, descricao, endereco, telefone, pagamentos, comodidades = cur.fetchone()
    cur.close()
    conn.close()
    return {
        "nome": nome,
        "descricao": descricao,
        "endereco": endereco,
        "telefone": telefone,
        "pagamentos": pagamentos,
        "comodidades": comodidades,
    }


def listar_funcionamento():
    conn = conectar()
    cur = conn.cursor()
    cur.execute("SELECT aberto, hora_abre, hora_fecha FROM funcionamento ORDER BY dia_semana")
    funcionamento = cur.fetchall()
    cur.close()
    conn.close()
    return funcionamento


def editar_estabelecimento(dados, dias):
    conn = conectar()
    cur = conn.cursor()
    cur.execute(
        """
        UPDATE estabelecimento
        SET nome = %(nome)s, descricao = %(descricao)s, endereco = %(endereco)s, telefone = %(telefone)s,
            pagamentos = %(pagamentos)s, comodidades = %(comodidades)s
        WHERE id = 1
        """,
        dados,
    )
    for dia in dias:
        cur.execute(
            "UPDATE funcionamento SET aberto = %s, hora_abre = %s, hora_fecha = %s WHERE dia_semana = %s",
            (dia["trabalha"], dia["inicio"] or None, dia["fim"] or None, dia["numero"]),
        )
    conn.commit()
    cur.close()
    conn.close()


def buscar_usuario_por_email(email):
    conn = conectar()
    cur = conn.cursor()
    cur.execute(
        "SELECT id, nome, email, senha_hash, perfil FROM usuarios WHERE email = %s",
        (email,),
    )
    usuario = cur.fetchone()
    cur.close()
    conn.close()
    return usuario


def criar_usuario(nome, email, senha_hash, perfil="cliente"):
    conn = conectar()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO usuarios (nome, email, senha_hash, perfil) VALUES (%s, %s, %s, %s) RETURNING id",
        (nome, email, senha_hash, perfil),
    )
    novo_id = cur.fetchone()[0]
    conn.commit()
    cur.close()
    conn.close()
    return novo_id


def buscar_email_do_usuario(usuario_id):
    conn = conectar()
    cur = conn.cursor()
    cur.execute("SELECT email FROM usuarios WHERE id = %s", (usuario_id,))
    linha = cur.fetchone()
    cur.close()
    conn.close()
    if linha is None:
        return ""
    return linha[0]


def mudar_senha(email, senha_hash):
    conn = conectar()
    cur = conn.cursor()
    cur.execute("UPDATE usuarios SET senha_hash = %s WHERE email = %s", (senha_hash, email))
    conn.commit()
    cur.close()
    conn.close()


def salvar_codigo(email, tipo, codigo_hash, enviado_em, valido_ate):
    conn = conectar()
    cur = conn.cursor()
    cur.execute("DELETE FROM codigos WHERE email = %s AND tipo = %s", (email, tipo))
    cur.execute(
        "INSERT INTO codigos (email, tipo, codigo_hash, enviado_em, valido_ate) VALUES (%s, %s, %s, %s, %s)",
        (email, tipo, codigo_hash, enviado_em, valido_ate),
    )
    conn.commit()
    cur.close()
    conn.close()


def buscar_envio_do_codigo(email, tipo):
    conn = conectar()
    cur = conn.cursor()
    cur.execute("SELECT enviado_em FROM codigos WHERE email = %s AND tipo = %s", (email, tipo))
    linha = cur.fetchone()
    cur.close()
    conn.close()
    if linha is None:
        return None
    return linha[0]


def usar_tentativa(email, tipo, agora, maximo):
    conn = conectar()
    cur = conn.cursor()
    cur.execute(
        """
        UPDATE codigos SET tentativas = tentativas + 1
        WHERE email = %s AND tipo = %s AND valido_ate > %s AND tentativas < %s
        RETURNING codigo_hash
        """,
        (email, tipo, agora, maximo),
    )
    linha = cur.fetchone()
    conn.commit()
    cur.close()
    conn.close()
    if linha is None:
        return None
    return linha[0]


def apagar_codigo(email, tipo):
    conn = conectar()
    cur = conn.cursor()
    cur.execute("DELETE FROM codigos WHERE email = %s AND tipo = %s", (email, tipo))
    conn.commit()
    cur.close()
    conn.close()


def criar_admin_padrao(senha_hash):
    if buscar_usuario_por_email("admin") is None:
        criar_usuario("Administrador", "admin", senha_hash, "admin")


def listar_servicos():
    conn = conectar()
    cur = conn.cursor()
    cur.execute(
        "SELECT id, nome, descricao, duracao_minutos, preco, area FROM servicos WHERE ativo = TRUE ORDER BY area, nome"
    )
    servicos = cur.fetchall()
    cur.close()
    conn.close()
    return servicos


def buscar_servico(servico_id):
    conn = conectar()
    cur = conn.cursor()
    cur.execute(
        "SELECT id, nome, descricao, duracao_minutos, preco FROM servicos WHERE id = %s AND ativo = TRUE",
        (servico_id,),
    )
    servico = cur.fetchone()
    cur.close()
    conn.close()
    return servico


def listar_todos_servicos():
    conn = conectar()
    cur = conn.cursor()
    cur.execute(
        "SELECT id, nome, area, duracao_minutos, preco, ativo FROM servicos ORDER BY ativo DESC, area, nome"
    )
    servicos = cur.fetchall()
    cur.close()
    conn.close()
    return servicos


def buscar_servico_para_editar(servico_id):
    conn = conectar()
    cur = conn.cursor()
    cur.execute(
        "SELECT area, nome, descricao, duracao_minutos, preco FROM servicos WHERE id = %s",
        (servico_id,),
    )
    servico = cur.fetchone()
    cur.close()
    conn.close()
    return servico


def editar_servico(servico_id, area, nome, descricao, duracao, preco):
    conn = conectar()
    cur = conn.cursor()
    cur.execute(
        """
        UPDATE servicos
        SET area = %s, nome = %s, descricao = %s, duracao_minutos = %s, preco = %s
        WHERE id = %s
        """,
        (area, nome, descricao, duracao, preco, servico_id),
    )
    conn.commit()
    cur.close()
    conn.close()


def existe_servico(nome, ignorar_id=0):
    conn = conectar()
    cur = conn.cursor()
    cur.execute("SELECT id FROM servicos WHERE LOWER(nome) = LOWER(%s) AND id <> %s", (nome, ignorar_id))
    servico = cur.fetchone()
    cur.close()
    conn.close()
    return servico is not None


def criar_servico(area, nome, descricao, duracao, preco):
    conn = conectar()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO servicos (area, nome, descricao, duracao_minutos, preco) VALUES (%s, %s, %s, %s, %s)",
        (area, nome, descricao, duracao, preco),
    )
    conn.commit()
    cur.close()
    conn.close()


def mudar_ativo_servico(servico_id, ativo):
    conn = conectar()
    cur = conn.cursor()
    cur.execute("UPDATE servicos SET ativo = %s WHERE id = %s", (ativo, servico_id))
    conn.commit()
    cur.close()
    conn.close()


def listar_profissionais():
    conn = conectar()
    cur = conn.cursor()
    cur.execute("SELECT id, nome FROM profissionais WHERE ativo = TRUE ORDER BY nome")
    profissionais = cur.fetchall()
    cur.close()
    conn.close()
    return profissionais


def buscar_profissional_removido(nome):
    conn = conectar()
    cur = conn.cursor()
    cur.execute("SELECT id FROM profissionais WHERE LOWER(nome) = LOWER(%s) AND ativo = FALSE", (nome,))
    linha = cur.fetchone()
    cur.close()
    conn.close()
    if linha is None:
        return None
    return linha[0]


def buscar_nome_do_profissional(profissional_id):
    conn = conectar()
    cur = conn.cursor()
    cur.execute("SELECT nome FROM profissionais WHERE id = %s", (profissional_id,))
    linha = cur.fetchone()
    cur.close()
    conn.close()
    if linha is None:
        return None
    return linha[0]


def editar_profissional(profissional_id, nome, dias):
    conn = conectar()
    cur = conn.cursor()
    cur.execute("UPDATE profissionais SET nome = %s WHERE id = %s", (nome, profissional_id))
    cur.execute("DELETE FROM disponibilidades WHERE profissional_id = %s", (profissional_id,))
    for dia in dias:
        cur.execute(
            """
            INSERT INTO disponibilidades (profissional_id, dia_semana, trabalha, hora_inicio, hora_fim)
            VALUES (%s, %s, %s, %s, %s)
            """,
            (profissional_id, dia["numero"], dia["trabalha"], dia["inicio"] or None, dia["fim"] or None),
        )
    conn.commit()
    cur.close()
    conn.close()


def buscar_disponibilidade(profissional_id, dia_semana):
    conn = conectar()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT trabalha, hora_inicio, hora_fim FROM disponibilidades
        WHERE profissional_id = %s AND dia_semana = %s
        """,
        (profissional_id, dia_semana),
    )
    disponibilidade = cur.fetchone()
    cur.close()
    conn.close()
    return disponibilidade


def existe_profissional(nome, ignorar_id=0):
    conn = conectar()
    cur = conn.cursor()
    cur.execute(
        "SELECT id FROM profissionais WHERE LOWER(nome) = LOWER(%s) AND id <> %s AND ativo = TRUE",
        (nome, ignorar_id),
    )
    profissional = cur.fetchone()
    cur.close()
    conn.close()
    return profissional is not None


def criar_profissional(nome):
    conn = conectar()
    cur = conn.cursor()
    cur.execute("INSERT INTO profissionais (nome) VALUES (%s)", (nome,))
    conn.commit()
    cur.close()
    conn.close()


def mudar_ativo_profissional(profissional_id, ativo):
    conn = conectar()
    cur = conn.cursor()
    cur.execute("UPDATE profissionais SET ativo = %s WHERE id = %s", (ativo, profissional_id))
    conn.commit()
    cur.close()
    conn.close()


def criar_bloqueio(profissional_id, inicio, fim, motivo):
    conn = conectar()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO bloqueios (profissional_id, inicio, fim, motivo) VALUES (%s, %s, %s, %s)",
        (profissional_id, inicio, fim, motivo),
    )
    conn.commit()
    cur.close()
    conn.close()


def apagar_bloqueio(bloqueio_id):
    conn = conectar()
    cur = conn.cursor()
    cur.execute("DELETE FROM bloqueios WHERE id = %s", (bloqueio_id,))
    conn.commit()
    cur.close()
    conn.close()


def listar_bloqueios(agora):
    conn = conectar()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT b.id, p.nome, b.inicio, b.fim, b.motivo
        FROM bloqueios b
        LEFT JOIN profissionais p ON p.id = b.profissional_id
        WHERE b.fim > %s
        ORDER BY b.inicio
        """,
        (agora,),
    )
    bloqueios = cur.fetchall()
    cur.close()
    conn.close()
    return bloqueios


def listar_bloqueios_do_periodo(profissional_id, inicio, fim):
    conn = conectar()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT inicio, fim FROM bloqueios
        WHERE (profissional_id = %s OR profissional_id IS NULL)
          AND inicio < %s
          AND fim > %s
        """,
        (profissional_id, fim, inicio),
    )
    bloqueios = cur.fetchall()
    cur.close()
    conn.close()
    return bloqueios


def contar_agendamentos_do_periodo(profissional_id, inicio, fim):
    conn = conectar()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT COUNT(*) FROM agendamentos
        WHERE (profissional_id = %s OR %s IS NULL)
          AND inicio < %s
          AND fim > %s
          AND status IN ('pendente', 'confirmado')
        """,
        (profissional_id, profissional_id, fim, inicio),
    )
    quantidade = cur.fetchone()[0]
    cur.close()
    conn.close()
    return quantidade


def listar_agendamentos_do_dia(profissional_id, data):
    conn = conectar()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT inicio, fim FROM agendamentos
        WHERE profissional_id = %s
          AND DATE(inicio) = %s
          AND status <> 'cancelado'
        """,
        (profissional_id, data),
    )
    agendamentos = cur.fetchall()
    cur.close()
    conn.close()
    return agendamentos


def listar_todos_agendamentos():
    conn = conectar()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT a.id, u.nome, s.nome, p.nome, a.inicio, a.status
        FROM agendamentos a
        JOIN usuarios u ON u.id = a.cliente_id
        JOIN servicos s ON s.id = a.servico_id
        JOIN profissionais p ON p.id = a.profissional_id
        ORDER BY a.inicio
        """
    )
    agendamentos = cur.fetchall()
    cur.close()
    conn.close()
    return agendamentos


def listar_agendamentos_do_profissional(profissional_id):
    conn = conectar()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT a.id, u.nome, s.nome, p.nome, a.inicio, a.status
        FROM agendamentos a
        JOIN usuarios u ON u.id = a.cliente_id
        JOIN servicos s ON s.id = a.servico_id
        JOIN profissionais p ON p.id = a.profissional_id
        WHERE a.profissional_id = %s
        ORDER BY a.inicio
        """,
        (profissional_id,),
    )
    agendamentos = cur.fetchall()
    cur.close()
    conn.close()
    return agendamentos


def listar_agendamentos_do_cliente(cliente_id):
    conn = conectar()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT a.id, u.nome, s.nome, p.nome, a.inicio, a.status
        FROM agendamentos a
        JOIN usuarios u ON u.id = a.cliente_id
        JOIN servicos s ON s.id = a.servico_id
        JOIN profissionais p ON p.id = a.profissional_id
        WHERE a.cliente_id = %s
        ORDER BY a.inicio
        """,
        (cliente_id,),
    )
    agendamentos = cur.fetchall()
    cur.close()
    conn.close()
    return agendamentos


def buscar_status_agendamento(agendamento_id):
    conn = conectar()
    cur = conn.cursor()
    cur.execute("SELECT status FROM agendamentos WHERE id = %s", (agendamento_id,))
    linha = cur.fetchone()
    cur.close()
    conn.close()
    if linha is None:
        return None
    return linha[0]


def mudar_status_agendamento(agendamento_id, status):
    conn = conectar()
    cur = conn.cursor()
    cur.execute("UPDATE agendamentos SET status = %s WHERE id = %s", (status, agendamento_id))
    conn.commit()
    cur.close()
    conn.close()


def concluir_agendamentos_passados(agora):
    conn = conectar()
    cur = conn.cursor()
    cur.execute(
        """
        UPDATE agendamentos SET status = 'concluido'
        WHERE fim < %s AND status IN ('pendente', 'confirmado')
        """,
        (agora,),
    )
    conn.commit()
    cur.close()
    conn.close()


def cancelar_agendamento_do_cliente(agendamento_id, cliente_id, limite):
    conn = conectar()
    cur = conn.cursor()
    cur.execute(
        """
        UPDATE agendamentos SET status = 'cancelado'
        WHERE id = %s
          AND cliente_id = %s
          AND inicio >= %s
          AND status IN ('pendente', 'confirmado')
        """,
        (agendamento_id, cliente_id, limite),
    )
    cancelou = cur.rowcount == 1
    conn.commit()
    cur.close()
    conn.close()
    return cancelou


def separar_lembretes(agora, limite):
    conn = conectar()
    cur = conn.cursor()
    cur.execute(
        """
        UPDATE agendamentos a SET lembrete_enviado = TRUE
        FROM usuarios u, servicos s, profissionais p
        WHERE u.id = a.cliente_id
          AND s.id = a.servico_id
          AND p.id = a.profissional_id
          AND a.lembrete_enviado = FALSE
          AND a.status IN ('pendente', 'confirmado')
          AND a.inicio > %s
          AND a.inicio <= %s
          AND POSITION('@' IN u.email) > 0
        RETURNING a.id, u.email, u.nome, s.nome, p.nome, a.inicio
        """,
        (agora, limite),
    )
    lembretes = cur.fetchall()
    conn.commit()
    cur.close()
    conn.close()
    return lembretes


def devolver_lembrete(agendamento_id):
    conn = conectar()
    cur = conn.cursor()
    cur.execute("UPDATE agendamentos SET lembrete_enviado = FALSE WHERE id = %s", (agendamento_id,))
    conn.commit()
    cur.close()
    conn.close()


def criar_agendamento(cliente_id, profissional_id, servico_id, inicio, fim, lembrete_enviado=False):
    conn = conectar()
    cur = conn.cursor()
    cur.execute(
        """
        INSERT INTO agendamentos (cliente_id, profissional_id, servico_id, inicio, fim, lembrete_enviado)
        VALUES (%s, %s, %s, %s, %s, %s) RETURNING id
        """,
        (cliente_id, profissional_id, servico_id, inicio, fim, lembrete_enviado),
    )
    novo_id = cur.fetchone()[0]
    conn.commit()
    cur.close()
    conn.close()
    return novo_id
