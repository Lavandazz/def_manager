
from fastapi_mail import ConnectionConfig, FastMail, MessageSchema, MessageType
from shared.config.settings_email import mail_settings


mail_conf = ConnectionConfig(
    MAIL_USERNAME = mail_settings.MAIL_FROM,
    MAIL_PASSWORD = mail_settings.EMAIL_PASSWORD, # type: ignore
    MAIL_FROM = mail_settings.MAIL_FROM,
    MAIL_PORT = 587,
    MAIL_SERVER = "smtp.mail.ru",
    MAIL_FROM_NAME="Security Arbitr Online",
    MAIL_STARTTLS = True,
    MAIL_SSL_TLS = False,
    USE_CREDENTIALS = True,
    VALIDATE_CERTS = True
)


async def send_verification_email_async(to_email: str, code: str) -> None:
    """
    Отправка письма.
    recipients передаём списком строк — FastMail сам их преобразует в NameEmail.
    """
    html = f"""
    <p>Здравствуйте!</p>
    <p>Ваш код подтверждения регистрации на портале Arbitr Online:</p>
    <h2 style="letter-spacing: 4px;">{code}</h2>
    <p>Код действителен 15 минут. Если вы не запрашивали регистрацию — просто проигнорируйте письмо.</p>
    """
    print("====== FastMail отправка письма ")
    message = MessageSchema(
        subject="Подтверждение регистрации Arbitr Online",
        recipients=[to_email],          # список email-строк, MessageSchema email принимает как список
        body=html,
        subtype=MessageType.html,
    )

    fm = FastMail(mail_conf)
    await fm.send_message(message)


async def send_mail_to_admin(to_email: str, subject: str, body_html: str) -> None:
    """Отправка письма администратору. body_html — готовый HTML."""
    message = MessageSchema(
        subject=subject,
        recipients=[to_email],
        body=body_html,
        subtype=MessageType.html,
    )
    fm = FastMail(mail_conf)
    await fm.send_message(message)