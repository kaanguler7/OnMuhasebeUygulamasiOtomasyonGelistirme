from pydantic import BaseModel, EmailStr, Field, model_validator


class MailSettingsOut(BaseModel):
    mail_provider: str
    smtp_host: str
    smtp_port: int
    smtp_username: str | None = None
    smtp_sender: str
    smtp_use_tls: bool
    smtp_use_ssl: bool
    smtp_password_set: bool
    default_test_recipient: EmailStr


class MailSettingsUpdate(BaseModel):
    mail_provider: str = Field(pattern="^(console|smtp)$")
    smtp_host: str
    smtp_port: int = Field(ge=1, le=65535)
    smtp_username: str | None = None
    smtp_password: str | None = None
    clear_smtp_password: bool = False
    smtp_sender: EmailStr
    smtp_use_tls: bool = False
    smtp_use_ssl: bool = False

    @model_validator(mode="after")
    def validate_ssl_mode(self) -> "MailSettingsUpdate":
        if self.smtp_use_tls and self.smtp_use_ssl:
            raise ValueError("SMTP SSL ve TLS aynı anda aktif olamaz.")
        return self


class TestEmailRequest(BaseModel):
    recipient_email: EmailStr | None = None
    subject: str = "SMTP denemesi"
    body: str = "Bu bir test e-postasıdır."
