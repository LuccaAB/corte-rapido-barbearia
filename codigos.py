import secrets
from datetime import datetime, timedelta

from werkzeug.security import check_password_hash, generate_password_hash

import db
import emails

MINUTOS_VALIDADE = 15
MAXIMO_TENTATIVAS = 5
SEGUNDOS_ENTRE_ENVIOS = 60


def enviar_codigo(email, tipo):
    agora = datetime.now()
    ultimo_envio = db.buscar_envio_do_codigo(email, tipo)
    if ultimo_envio is not None and agora < ultimo_envio + timedelta(seconds=SEGUNDOS_ENTRE_ENVIOS):
        return "aguarde"

    codigo = f"{secrets.randbelow(1000000):06d}"
    validade = agora + timedelta(minutes=MINUTOS_VALIDADE)
    db.salvar_codigo(email, tipo, generate_password_hash(codigo), agora, validade)

    if emails.enviar_codigo(email, codigo, tipo, MINUTOS_VALIDADE):
        return "enviado"

    db.apagar_codigo(email, tipo)
    return "falhou"


def conferir_codigo(email, tipo, codigo):
    codigo_hash = db.usar_tentativa(email, tipo, datetime.now(), MAXIMO_TENTATIVAS)
    if codigo_hash is None or not check_password_hash(codigo_hash, codigo):
        return False

    db.apagar_codigo(email, tipo)
    return True
