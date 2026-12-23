from datetime import datetime, timedelta

import db

INTERVALO_MINUTOS = 30

NOMES_DIAS = ["Seg", "Ter", "Qua", "Qui", "Sex", "Sáb", "Dom"]
NOMES_DIAS_COMPLETOS = ["Segunda-feira", "Terça-feira", "Quarta-feira", "Quinta-feira",
                        "Sexta-feira", "Sábado", "Domingo"]
NOMES_MESES = ["Janeiro", "Fevereiro", "Março", "Abril", "Maio", "Junho",
               "Julho", "Agosto", "Setembro", "Outubro", "Novembro", "Dezembro"]


def horarios_da_semana():
    hoje = datetime.now().weekday()
    funcionamento = db.listar_funcionamento()
    semana = []
    for dia in range(7):
        aberto, abre, fecha = funcionamento[dia]
        if aberto:
            texto = abre.strftime("%H:%M") + " - " + fecha.strftime("%H:%M")
        else:
            texto = "Fechado"
        semana.append({
            "dia": NOMES_DIAS_COMPLETOS[dia],
            "horario": texto,
            "hoje": dia == hoje,
        })
    return semana


def horarios_da_barbearia():
    funcionamento = db.listar_funcionamento()
    dias = []
    for numero in range(7):
        aberto, abre, fecha = funcionamento[numero]
        dia = {
            "numero": numero,
            "nome": NOMES_DIAS_COMPLETOS[numero],
            "abre": "00:00",
            "fecha": "23:59",
            "sugestao_inicio": "09:00",
            "sugestao_fim": "18:00",
            "trabalha": aberto,
            "inicio": "",
            "fim": "",
        }
        if aberto:
            dia["inicio"] = abre.strftime("%H:%M")
            dia["fim"] = fecha.strftime("%H:%M")
        dias.append(dia)
    return dias


def horarios_do_profissional(profissional_id):
    funcionamento = db.listar_funcionamento()
    dias = []
    for numero in range(7):
        aberto, abre, fecha = funcionamento[numero]
        if not aberto:
            continue

        dia = {
            "numero": numero,
            "nome": NOMES_DIAS_COMPLETOS[numero],
            "abre": abre.strftime("%H:%M"),
            "fecha": fecha.strftime("%H:%M"),
        }
        dia["sugestao_inicio"] = dia["abre"]
        dia["sugestao_fim"] = dia["fecha"]
        dia["trabalha"] = True
        dia["inicio"] = dia["abre"]
        dia["fim"] = dia["fecha"]

        disponibilidade = db.buscar_disponibilidade(profissional_id, numero)
        if disponibilidade is not None:
            trabalha, inicio, fim = disponibilidade
            dia["trabalha"] = trabalha and inicio < fecha and fim > abre
            if dia["trabalha"]:
                dia["inicio"] = max(inicio, abre).strftime("%H:%M")
                dia["fim"] = min(fim, fecha).strftime("%H:%M")
        dias.append(dia)
    return dias


def proximos_dias(quantidade=7):
    hoje = datetime.now()
    funcionamento = db.listar_funcionamento()
    dias = []
    for i in range(quantidade):
        dia = hoje + timedelta(days=i)
        dias.append({
            "valor": dia.strftime("%Y-%m-%d"),
            "semana": NOMES_DIAS[dia.weekday()],
            "numero": dia.strftime("%d"),
            "mes": dia.month,
            "ano": dia.year,
            "aberto": funcionamento[dia.weekday()][0],
        })
    return dias


def titulo_do_mes(dias):
    primeiro = dias[0]
    ultimo = dias[-1]
    titulo = NOMES_MESES[primeiro["mes"] - 1]
    if ultimo["mes"] != primeiro["mes"]:
        titulo = titulo + "/" + NOMES_MESES[ultimo["mes"] - 1]
    return titulo + " " + str(ultimo["ano"])


def calcular_horarios_livres(profissional_id, servico_id, data_texto):
    data = datetime.strptime(data_texto, "%Y-%m-%d")
    aberto, abre, fecha = db.listar_funcionamento()[data.weekday()]
    if not aberto:
        return []

    servico = db.buscar_servico(servico_id)
    duracao = timedelta(minutes=servico[3])

    horario = datetime.combine(data.date(), abre)
    fechamento = datetime.combine(data.date(), fecha)

    disponibilidade = db.buscar_disponibilidade(profissional_id, data.weekday())
    if disponibilidade is not None:
        trabalha, inicio_trabalho, fim_trabalho = disponibilidade
        if not trabalha:
            return []
        horario = max(horario, datetime.combine(data.date(), inicio_trabalho))
        fechamento = min(fechamento, datetime.combine(data.date(), fim_trabalho))

    ocupados = db.listar_agendamentos_do_dia(profissional_id, data.date())
    ocupados = ocupados + db.listar_bloqueios_do_periodo(profissional_id, horario, fechamento)
    agora = datetime.now()
    livres = []

    while horario + duracao <= fechamento:
        fim = horario + duracao
        conflito = False
        for inicio_ocupado, fim_ocupado in ocupados:
            if horario < fim_ocupado and fim > inicio_ocupado:
                conflito = True

        if not conflito and horario > agora:
            livres.append(horario.strftime("%H:%M"))

        horario = horario + timedelta(minutes=INTERVALO_MINUTOS)

    return livres
