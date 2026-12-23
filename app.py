import os
import re
from datetime import datetime, timedelta

from flask import Flask, flash, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

import agenda
import codigos
import config
import db
import emails
import lembretes

app = Flask(__name__)
app.secret_key = config.CHAVE_SECRETA

HORAS_PARA_CANCELAR = 2

AVISOS_CODIGO = {
    "enviado": ("Enviamos um código para o seu e-mail.", "sucesso"),
    "aguarde": ("Já enviamos um código. Espere 1 minuto para pedir outro.", "erro"),
    "falhou": ("Não conseguimos enviar o e-mail. Tente de novo.", "erro"),
}

NOMES_STATUS = {
    "pendente": "Pendente",
    "confirmado": "Confirmado",
    "concluido": "Concluído",
    "cancelado": "Cancelado",
}

ACOES_STATUS = {
    "pendente": [("confirmado", "Confirmar"), ("cancelado", "Cancelar")],
    "confirmado": [("concluido", "Concluir"), ("cancelado", "Cancelar")],
    "concluido": [("cancelado", "Não veio")],
    "cancelado": [],
}


@app.context_processor
def dados_da_barbearia():
    return {"estabelecimento": db.buscar_estabelecimento()}


def formatar_preco(valor):
    return "R$ " + f"{valor:.2f}".replace(".", ",")


def separar_itens(texto):
    itens = []
    for item in texto.split(","):
        if item.strip():
            itens.append(item.strip())
    return itens


def email_valido(email):
    return re.fullmatch(r"[^@\s,;<>]+@[^@\s,;<>]+\.[^@\s,;<>]+", email) is not None


def entrar_na_sessao(usuario_id, nome, perfil):
    session["usuario_id"] = usuario_id
    session["usuario_nome"] = nome
    session["usuario_perfil"] = perfil


def usuario_e_admin():
    return session.get("usuario_perfil") == "admin"


@app.route("/")
def index():
    if "usuario_id" in session:
        return redirect(url_for("home"))
    return redirect(url_for("login"))


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "GET":
        return render_template("login.html")

    email = request.form.get("email", "").strip().lower()
    senha = request.form.get("senha", "")

    if not email or not senha:
        return render_template("login.html", erro="Preencha e-mail e senha.", email=email)

    usuario = db.buscar_usuario_por_email(email)
    if usuario is None:
        return render_template("login.html", erro="E-mail incorreto ou não cadastrado.", email=email)

    usuario_id, nome, email, senha_hash, perfil = usuario
    if not check_password_hash(senha_hash, senha):
        return render_template("login.html", erro="Senha incorreta.", email=email)

    entrar_na_sessao(usuario_id, nome, perfil)
    flash("Login realizado com sucesso!", "sucesso")
    return redirect(url_for("home"))


@app.route("/cadastro", methods=["GET", "POST"])
def cadastro():
    if request.method == "GET":
        return render_template("cadastro.html")

    nome = request.form.get("nome", "").strip()
    email = request.form.get("email", "").strip().lower()
    senha = request.form.get("senha", "")
    confirmar = request.form.get("confirmar", "")

    erro = None
    if not nome or not email or not senha:
        erro = "Preencha todos os campos."
    elif len(nome) > 100 or len(email) > 150:
        erro = "O nome ou o e-mail é grande demais."
    elif not email_valido(email):
        erro = "E-mail inválido."
    elif len(senha) < 6:
        erro = "A senha deve ter pelo menos 6 caracteres."
    elif senha != confirmar:
        erro = "As senhas não conferem."
    elif db.buscar_usuario_por_email(email) is not None:
        erro = "Este e-mail já está cadastrado."

    if erro:
        return render_template("cadastro.html", erro=erro, nome=nome, email=email)

    session["cadastro"] = {
        "nome": nome,
        "email": email,
        "senha_hash": generate_password_hash(senha),
    }
    texto, categoria = AVISOS_CODIGO[codigos.enviar_codigo(email, "cadastro")]
    flash(texto, categoria)
    return redirect(url_for("confirmar_email"))


@app.route("/confirmar-email", methods=["GET", "POST"])
def confirmar_email():
    if "cadastro" not in session:
        return redirect(url_for("cadastro"))

    dados = session["cadastro"]
    if request.method == "POST":
        codigo = request.form.get("codigo", "").strip()
        if not codigos.conferir_codigo(dados["email"], "cadastro", codigo):
            flash("Código incorreto ou vencido.", "erro")
        elif db.buscar_usuario_por_email(dados["email"]) is not None:
            session.pop("cadastro")
            flash("Este e-mail já está cadastrado.", "erro")
            return redirect(url_for("login"))
        else:
            usuario_id = db.criar_usuario(dados["nome"], dados["email"], dados["senha_hash"])
            session.pop("cadastro")
            entrar_na_sessao(usuario_id, dados["nome"], "cliente")
            flash("Cadastro realizado com sucesso!", "sucesso")
            return redirect(url_for("home"))

    return render_template("confirmar_email.html", email=dados["email"], email_configurado=emails.configurado())


@app.route("/reenviar-codigo", methods=["POST"])
def reenviar_codigo():
    if "cadastro" not in session:
        return redirect(url_for("cadastro"))

    texto, categoria = AVISOS_CODIGO[codigos.enviar_codigo(session["cadastro"]["email"], "cadastro")]
    flash(texto, categoria)
    return redirect(url_for("confirmar_email"))


@app.route("/esqueci-senha", methods=["GET", "POST"])
def esqueci_senha():
    if request.method == "GET":
        return render_template("esqueci_senha.html")

    email = request.form.get("email", "").strip().lower()
    if not email_valido(email):
        return render_template("esqueci_senha.html", erro="E-mail inválido.", email=email)

    if db.buscar_usuario_por_email(email) is None:
        return render_template("esqueci_senha.html", erro="E-mail incorreto ou não cadastrado.", email=email)

    session["email_senha"] = email
    texto, categoria = AVISOS_CODIGO[codigos.enviar_codigo(email, "senha")]
    flash(texto, categoria)
    return redirect(url_for("nova_senha"))


@app.route("/nova-senha", methods=["GET", "POST"])
def nova_senha():
    if "email_senha" not in session:
        return redirect(url_for("esqueci_senha"))

    email = session["email_senha"]
    if request.method == "POST":
        codigo = request.form.get("codigo", "").strip()
        senha = request.form.get("senha", "")
        confirmar = request.form.get("confirmar", "")

        if len(senha) < 6:
            flash("A senha deve ter pelo menos 6 caracteres.", "erro")
        elif senha != confirmar:
            flash("As senhas não conferem.", "erro")
        elif not codigos.conferir_codigo(email, "senha", codigo):
            flash("Código incorreto ou vencido.", "erro")
        else:
            db.mudar_senha(email, generate_password_hash(senha))
            session.pop("email_senha")
            flash("Senha alterada! Entre com a senha nova.", "sucesso")
            return redirect(url_for("login"))

    return render_template("nova_senha.html", email=email, email_configurado=emails.configurado())


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/home")
def home():
    if "usuario_id" not in session:
        return redirect(url_for("login"))

    db.concluir_agendamentos_passados(datetime.now())

    admin = usuario_e_admin()
    aba = request.args.get("aba", "servicos")
    area_escolhida = request.args.get("area", "Todos")
    profissional_escolhido = request.args.get("profissional_id", "")
    if not profissional_escolhido.isdigit():
        profissional_escolhido = ""

    areas = ["Todos"]
    servicos = []
    for servico_id, nome, descricao, duracao, preco, area in db.listar_servicos():
        if area not in areas:
            areas.append(area)
        if area_escolhida == "Todos" or area == area_escolhida:
            servicos.append({
                "id": servico_id,
                "area": area,
                "nome": nome,
                "descricao": descricao,
                "duracao_minutos": duracao,
                "preco": formatar_preco(preco),
            })

    if admin and profissional_escolhido:
        linhas = db.listar_agendamentos_do_profissional(profissional_escolhido)
    elif admin:
        linhas = db.listar_todos_agendamentos()
    else:
        linhas = db.listar_agendamentos_do_cliente(session["usuario_id"])

    dados_barbearia = db.buscar_estabelecimento()
    limite_cancelar = datetime.now() + timedelta(hours=HORAS_PARA_CANCELAR)
    agendamentos = []
    for agendamento_id, cliente, servico, profissional, inicio, status in linhas:
        agendamentos.append({
            "id": agendamento_id,
            "cliente": cliente,
            "servico": servico,
            "profissional": profissional,
            "data": inicio.strftime("%d/%m/%Y"),
            "hora": inicio.strftime("%H:%M"),
            "status": status,
            "status_nome": NOMES_STATUS[status],
            "acoes": ACOES_STATUS[status],
            "pode_cancelar": status in ("pendente", "confirmado") and inicio >= limite_cancelar,
        })

    return render_template(
        "home.html",
        nome=session["usuario_nome"],
        admin=admin,
        aba=aba,
        areas=areas,
        area_escolhida=area_escolhida,
        servicos=servicos,
        agendamentos=agendamentos,
        profissionais=db.listar_profissionais(),
        profissional_escolhido=profissional_escolhido,
        pagamentos=separar_itens(dados_barbearia["pagamentos"]),
        comodidades=separar_itens(dados_barbearia["comodidades"]),
        semana=agenda.horarios_da_semana(),
        horas_para_cancelar=HORAS_PARA_CANCELAR,
    )


@app.route("/agendamentos/<int:agendamento_id>/cancelar", methods=["POST"])
def cancelar_agendamento(agendamento_id):
    if "usuario_id" not in session:
        return redirect(url_for("login"))

    limite = datetime.now() + timedelta(hours=HORAS_PARA_CANCELAR)
    if db.cancelar_agendamento_do_cliente(agendamento_id, session["usuario_id"], limite):
        flash("Agendamento cancelado.", "sucesso")
    else:
        flash(f"Só é possível cancelar até {HORAS_PARA_CANCELAR} horas antes do horário.", "erro")
    return redirect(url_for("home", aba="agenda"))


@app.route("/agendamentos/<int:agendamento_id>/status", methods=["POST"])
def mudar_status(agendamento_id):
    if not usuario_e_admin():
        return redirect(url_for("home"))

    novo_status = request.form.get("status", "")
    status_atual = db.buscar_status_agendamento(agendamento_id)
    permitidos = [status for status, texto in ACOES_STATUS.get(status_atual, [])]

    if novo_status in permitidos:
        db.mudar_status_agendamento(agendamento_id, novo_status)
        flash("Agendamento atualizado para " + NOMES_STATUS[novo_status] + ".", "sucesso")
    else:
        flash("Não foi possível mudar o status deste agendamento.", "erro")

    return redirect(url_for("home", aba="agenda", profissional_id=request.form.get("profissional_id", "")))


@app.route("/administracao")
def administracao():
    if not usuario_e_admin():
        return redirect(url_for("home"))

    areas = []
    servicos = []
    for servico_id, nome, area, duracao, preco, ativo in db.listar_todos_servicos():
        if ativo and area not in areas:
            areas.append(area)
        servicos.append({
            "id": servico_id,
            "nome": nome,
            "area": area,
            "duracao_minutos": duracao,
            "preco": formatar_preco(preco),
            "ativo": ativo,
        })

    profissionais = []
    for profissional_id, nome in db.listar_profissionais():
        profissionais.append({"id": profissional_id, "nome": nome})

    bloqueios = []
    for bloqueio_id, profissional, inicio, fim, motivo in db.listar_bloqueios(datetime.now()):
        bloqueios.append({
            "id": bloqueio_id,
            "profissional": profissional or "Todos",
            "inicio": inicio.strftime("%d/%m/%Y %H:%M"),
            "fim": fim.strftime("%d/%m/%Y %H:%M"),
            "motivo": motivo,
        })

    return render_template(
        "administracao.html",
        nome=session["usuario_nome"],
        admin=True,
        aba="administracao",
        areas=areas,
        servicos=servicos,
        profissionais=profissionais,
        bloqueios=bloqueios,
    )


@app.route("/administracao/barbearia", methods=["GET", "POST"])
def editar_barbearia():
    if not usuario_e_admin():
        return redirect(url_for("home"))

    dados = db.buscar_estabelecimento()
    dias = agenda.horarios_da_barbearia()

    if request.method == "POST":
        for campo in dados:
            dados[campo] = request.form.get(campo, "").strip()
        erro_horario = ler_horarios_do_formulario(dias)

        if not dados["nome"] or not dados["endereco"] or not dados["telefone"]:
            flash("Preencha o nome, o endereço e o contato.", "erro")
        elif len(dados["nome"]) > 100 or len(dados["descricao"]) > 500 or len(dados["endereco"]) > 200:
            flash("O texto digitado é grande demais.", "erro")
        elif len(dados["telefone"]) > 30 or len(dados["pagamentos"]) > 255 or len(dados["comodidades"]) > 255:
            flash("O texto digitado é grande demais.", "erro")
        elif erro_horario:
            flash(erro_horario, "erro")
        else:
            db.editar_estabelecimento(dados, dias)
            flash("Dados da barbearia atualizados!", "sucesso")
            return redirect(url_for("administracao"))

    return render_template(
        "editar_barbearia.html",
        nome=session["usuario_nome"],
        admin=True,
        dados=dados,
        dias=dias,
    )


@app.route("/administracao/bloqueios", methods=["POST"])
def adicionar_bloqueio():
    if not usuario_e_admin():
        return redirect(url_for("home"))

    try:
        inicio = datetime.strptime(request.form.get("inicio", ""), "%Y-%m-%dT%H:%M")
        fim = datetime.strptime(request.form.get("fim", ""), "%Y-%m-%dT%H:%M")
    except ValueError:
        flash("Escolha o início e o fim do bloqueio.", "erro")
        return redirect(url_for("administracao"))

    profissional_id = request.form.get("profissional_id", "")
    ids_validos = [str(profissional[0]) for profissional in db.listar_profissionais()]
    motivo = request.form.get("motivo", "").strip()[:100]

    if profissional_id != "todos" and profissional_id not in ids_validos:
        flash("Escolha um profissional.", "erro")
    elif fim <= inicio:
        flash("O fim do bloqueio deve ser depois do início.", "erro")
    elif fim <= datetime.now():
        flash("Este período já passou.", "erro")
    else:
        if profissional_id == "todos":
            profissional_id = None
        db.criar_bloqueio(profissional_id, inicio, fim, motivo)
        flash("Horário bloqueado!", "sucesso")
        quantidade = db.contar_agendamentos_do_periodo(profissional_id, inicio, fim)
        if quantidade > 0:
            flash(f"Atenção: já existe agendamento marcado nesse período ({quantidade}). Veja na agenda.", "erro")
    return redirect(url_for("administracao"))


@app.route("/administracao/bloqueios/<int:bloqueio_id>/remover", methods=["POST"])
def remover_bloqueio(bloqueio_id):
    if not usuario_e_admin():
        return redirect(url_for("home"))

    db.apagar_bloqueio(bloqueio_id)
    flash("Bloqueio removido.", "sucesso")
    return redirect(url_for("administracao"))


@app.route("/administracao/profissionais", methods=["POST"])
def adicionar_profissional():
    if not usuario_e_admin():
        return redirect(url_for("home"))

    nome = request.form.get("nome", "").strip()
    if not nome or len(nome) > 100:
        flash("Digite o nome do profissional.", "erro")
    elif db.existe_profissional(nome):
        flash("Já existe um profissional com esse nome.", "erro")
    else:
        removido_id = db.buscar_profissional_removido(nome)
        if removido_id is None:
            db.criar_profissional(nome)
        else:
            db.mudar_ativo_profissional(removido_id, True)
        flash("Profissional adicionado!", "sucesso")
    return redirect(url_for("administracao"))


def ler_horarios_do_formulario(dias):
    erro = None
    for dia in dias:
        numero = str(dia["numero"])
        dia["trabalha"] = request.form.get("trabalha_" + numero) == "sim"
        if not dia["trabalha"]:
            dia["inicio"] = ""
            dia["fim"] = ""
            continue

        dia["inicio"] = request.form.get("inicio_" + numero, "")
        dia["fim"] = request.form.get("fim_" + numero, "")
        try:
            inicio = datetime.strptime(dia["inicio"], "%H:%M")
            fim = datetime.strptime(dia["fim"], "%H:%M")
        except ValueError:
            erro = dia["nome"] + ": preencha o início e o fim."
            continue

        abre = datetime.strptime(dia["abre"], "%H:%M")
        fecha = datetime.strptime(dia["fecha"], "%H:%M")
        if fim <= inicio:
            erro = dia["nome"] + ": o fim deve ser depois do início."
        elif inicio < abre or fim > fecha:
            erro = dia["nome"] + ": a barbearia só abre das " + dia["abre"] + " às " + dia["fecha"] + "."
    return erro


@app.route("/administracao/profissionais/<int:profissional_id>/editar", methods=["GET", "POST"])
def editar_profissional(profissional_id):
    if not usuario_e_admin():
        return redirect(url_for("home"))

    nome_profissional = db.buscar_nome_do_profissional(profissional_id)
    if nome_profissional is None:
        return redirect(url_for("administracao"))

    dias = agenda.horarios_do_profissional(profissional_id)

    if request.method == "POST":
        nome_profissional = request.form.get("nome", "").strip()
        erro_horario = ler_horarios_do_formulario(dias)
        if not nome_profissional or len(nome_profissional) > 100:
            flash("Digite o nome do profissional.", "erro")
        elif db.existe_profissional(nome_profissional, profissional_id):
            flash("Já existe um profissional com esse nome.", "erro")
        elif erro_horario:
            flash(erro_horario, "erro")
        else:
            dias_diferentes = []
            for dia in dias:
                if not dia["trabalha"] or dia["inicio"] != dia["abre"] or dia["fim"] != dia["fecha"]:
                    dias_diferentes.append(dia)
            db.editar_profissional(profissional_id, nome_profissional, dias_diferentes)
            flash("Profissional atualizado!", "sucesso")
            return redirect(url_for("administracao"))

    return render_template(
        "editar_profissional.html",
        nome=session["usuario_nome"],
        admin=True,
        nome_profissional=nome_profissional,
        dias=dias,
    )


@app.route("/administracao/profissionais/<int:profissional_id>/remover", methods=["POST"])
def remover_profissional(profissional_id):
    if not usuario_e_admin():
        return redirect(url_for("home"))

    db.mudar_ativo_profissional(profissional_id, False)
    flash("Profissional removido.", "sucesso")
    return redirect(url_for("administracao"))


def ler_formulario_servico():
    return {
        "nome": request.form.get("nome", "").strip(),
        "area": request.form.get("area", "").strip(),
        "descricao": request.form.get("descricao", "").strip(),
        "duracao": request.form.get("duracao", ""),
        "preco": request.form.get("preco", "").replace(",", "."),
    }


def verificar_servico(servico, servico_id=0):
    try:
        duracao = int(servico["duracao"])
        preco = float(servico["preco"])
    except ValueError:
        return "Digite números válidos na duração e no preço."

    if not servico["nome"] or not servico["area"]:
        return "Preencha o nome e a área do serviço."
    if len(servico["nome"]) > 100 or len(servico["area"]) > 50 or len(servico["descricao"]) > 255:
        return "O texto digitado é grande demais."
    if not 5 <= duracao <= 480:
        return "A duração deve ficar entre 5 e 480 minutos."
    if not 0.01 <= preco < 10000:
        return "O preço deve ser maior que zero."
    if db.existe_servico(servico["nome"], servico_id):
        return "Já existe um serviço com esse nome. Veja também os removidos."
    return None


@app.route("/administracao/servicos", methods=["POST"])
def adicionar_servico():
    if not usuario_e_admin():
        return redirect(url_for("home"))

    servico = ler_formulario_servico()
    erro = verificar_servico(servico)
    if erro:
        flash(erro, "erro")
    else:
        db.criar_servico(
            servico["area"], servico["nome"], servico["descricao"], int(servico["duracao"]), float(servico["preco"])
        )
        flash("Serviço adicionado!", "sucesso")
    return redirect(url_for("administracao"))


@app.route("/administracao/servicos/<int:servico_id>/editar", methods=["GET", "POST"])
def editar_servico(servico_id):
    if not usuario_e_admin():
        return redirect(url_for("home"))

    linha = db.buscar_servico_para_editar(servico_id)
    if linha is None:
        return redirect(url_for("administracao"))

    area, nome, descricao, duracao, preco = linha
    servico = {"area": area, "nome": nome, "descricao": descricao or "", "duracao": duracao, "preco": preco}

    if request.method == "POST":
        servico = ler_formulario_servico()
        erro = verificar_servico(servico, servico_id)
        if erro:
            flash(erro, "erro")
        else:
            db.editar_servico(
                servico_id,
                servico["area"],
                servico["nome"],
                servico["descricao"],
                int(servico["duracao"]),
                float(servico["preco"]),
            )
            flash("Serviço atualizado!", "sucesso")
            return redirect(url_for("administracao"))

    return render_template(
        "editar_servico.html",
        nome=session["usuario_nome"],
        admin=True,
        servico=servico,
    )


@app.route("/administracao/servicos/<int:servico_id>/ativo", methods=["POST"])
def ativar_servico(servico_id):
    if not usuario_e_admin():
        return redirect(url_for("home"))

    ativo = request.form.get("ativo") == "sim"
    db.mudar_ativo_servico(servico_id, ativo)
    flash("Serviço reativado!" if ativo else "Serviço removido.", "sucesso")
    return redirect(url_for("administracao"))


@app.route("/agendar/<int:servico_id>", methods=["GET", "POST"])
def agendar(servico_id):
    if "usuario_id" not in session:
        return redirect(url_for("login"))

    servico = db.buscar_servico(servico_id)
    if servico is None:
        return redirect(url_for("home"))

    dias = agenda.proximos_dias()
    profissionais = db.listar_profissionais()

    data = request.values.get("data", "")
    profissional_id = request.values.get("profissional_id", "")
    if data not in [dia["valor"] for dia in dias if dia["aberto"]]:
        data = ""
    if profissional_id not in [str(profissional[0]) for profissional in profissionais]:
        profissional_id = ""

    if request.method == "POST":
        hora = request.form.get("hora", "")
        if not data or not profissional_id or not hora:
            flash("Escolha o dia, o profissional e o horário.", "erro")
        elif hora not in agenda.calcular_horarios_livres(profissional_id, servico_id, data):
            flash("Este horário não está mais disponível.", "erro")
        else:
            inicio = datetime.strptime(data + " " + hora, "%Y-%m-%d %H:%M")
            fim = inicio + timedelta(minutes=servico[3])
            em_cima_da_hora = inicio <= datetime.now() + timedelta(hours=lembretes.HORAS_ANTES)
            db.criar_agendamento(session["usuario_id"], profissional_id, servico_id, inicio, fim, em_cima_da_hora)
            flash("Agendamento realizado com sucesso!", "sucesso")

            email = db.buscar_email_do_usuario(session["usuario_id"])
            nome_profissional = db.buscar_nome_do_profissional(profissional_id)
            if email_valido(email):
                if not emails.enviar_confirmacao(email, session["usuario_nome"], servico[1], nome_profissional, inicio):
                    flash("O horário está marcado, mas não conseguimos enviar o e-mail de confirmação.", "erro")
        return redirect(url_for("agendar", servico_id=servico_id, data=data, profissional_id=profissional_id))

    horarios = []
    if data and profissional_id:
        horarios = agenda.calcular_horarios_livres(profissional_id, servico_id, data)

    return render_template(
        "agendar.html",
        nome=session["usuario_nome"],
        admin=usuario_e_admin(),
        servico={
            "id": servico[0],
            "nome": servico[1],
            "duracao_minutos": servico[3],
            "preco": formatar_preco(servico[4]),
        },
        dias=dias,
        titulo_mes=agenda.titulo_do_mes(dias),
        profissionais=profissionais,
        data=data,
        profissional_id=profissional_id,
        horarios=horarios,
    )


if __name__ == "__main__":
    db.criar_banco()
    db.criar_tabelas()
    db.inserir_dados_iniciais()
    db.criar_admin_padrao(generate_password_hash("admin"))
    if os.environ.get("WERKZEUG_RUN_MAIN") == "true":
        lembretes.iniciar()
    app.run(debug=True)
