import threading
import time
from datetime import datetime, timedelta

import psycopg2

import db
import emails

HORAS_ANTES = 2
SEGUNDOS_ENTRE_VERIFICACOES = 60


def enviar_lembretes():
    agora = datetime.now()
    limite = agora + timedelta(hours=HORAS_ANTES)
    for agendamento_id, email, nome, servico, profissional, inicio in db.separar_lembretes(agora, limite):
        if not emails.enviar_lembrete(email, nome, servico, profissional, inicio):
            db.devolver_lembrete(agendamento_id)


def repetir():
    while True:
        try:
            enviar_lembretes()
        except psycopg2.Error as erro:
            print("Erro ao verificar lembretes:", type(erro).__name__, flush=True)
        time.sleep(SEGUNDOS_ENTRE_VERIFICACOES)


def iniciar():
    threading.Thread(target=repetir, daemon=True).start()
