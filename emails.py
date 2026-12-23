import smtplib
from email.message import EmailMessage

import config
import db


def configurado():
    return config.EMAIL_REMETENTE != "" and config.EMAIL_SENHA_DE_APP != ""


def enviar(destinatario, assunto, texto):
    try:
        if not configurado():
            print("\n--- E-MAIL DE TESTE ---", flush=True)
            print("Para:", destinatario, flush=True)
            print("Assunto:", assunto, flush=True)
            print(texto, flush=True)
            print("-----------------------\n", flush=True)
            return True

        mensagem = EmailMessage()
        mensagem["From"] = config.EMAIL_REMETENTE
        mensagem["To"] = destinatario
        mensagem["Subject"] = assunto
        mensagem.set_content(texto)

        with smtplib.SMTP_SSL(config.EMAIL_SERVIDOR, config.EMAIL_PORTA, timeout=15) as servidor:
            servidor.login(config.EMAIL_REMETENTE, config.EMAIL_SENHA_DE_APP)
            servidor.send_message(mensagem)
        return True
    except (smtplib.SMTPException, OSError, ValueError) as erro:
        print("Erro ao enviar e-mail:", type(erro).__name__, flush=True)
        return False


def montar_resumo(servico, profissional, inicio):
    return (
        f"Serviço: {servico}\n"
        f"Profissional: {profissional}\n"
        f"Data: {inicio.strftime('%d/%m/%Y')}\n"
        f"Hora: {inicio.strftime('%H:%M')}\n"
        f"Endereço: {db.buscar_estabelecimento()['endereco']}\n"
    )


def enviar_codigo(destinatario, codigo, tipo, minutos):
    if tipo == "cadastro":
        assunto = "Confirme seu cadastro"
        motivo = "Use o código abaixo para confirmar seu cadastro"
    else:
        assunto = "Código para trocar a senha"
        motivo = "Use o código abaixo para criar uma nova senha"

    texto = (
        f"{motivo} no site {db.buscar_estabelecimento()['nome']}:\n\n"
        f"{codigo}\n\n"
        f"O código vale por {minutos} minutos.\n"
        "Se não foi você que pediu, ignore este e-mail."
    )
    return enviar(destinatario, assunto, texto)


def enviar_confirmacao(destinatario, nome, servico, profissional, inicio):
    texto = (
        f"Olá, {nome}!\n\n"
        "Seu horário foi marcado:\n\n"
        + montar_resumo(servico, profissional, inicio)
        + "\nSe precisar cancelar, entre no site até 2 horas antes."
    )
    return enviar(destinatario, "Agendamento marcado", texto)


def enviar_lembrete(destinatario, nome, servico, profissional, inicio):
    texto = (
        f"Olá, {nome}!\n\n"
        "Seu horário é daqui a pouco:\n\n"
        + montar_resumo(servico, profissional, inicio)
        + "\nEsperamos você!"
    )
    return enviar(destinatario, "Lembrete do seu horário", texto)
