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
            raise ValueError("SMTP SSL ve TLS ayni anda aktif olamaz.")
        return self


class TestEmailRequest(BaseModel):
    recipient_email: EmailStr | None = None
    subject: str = "SMTP denemesi"
    body: str = "Bu bir test e-postasidir."


class SystemSettingsOut(BaseModel):
    ocr_provider: str
    llm_provider: str
    openai_model: str
    mistral_model: str
    openai_api_key_set: bool
    mistral_api_key_set: bool
    demo_admin_email: EmailStr


class SystemSettingsUpdate(BaseModel):
    ocr_provider: str = Field(pattern="^(mock|openai_vision|paddleocr|mistral_ocr_2)$")
    llm_provider: str = Field(pattern="^(heuristic|openai|mistral)$")
    openai_model: str = Field(min_length=1, max_length=120)
    mistral_model: str = Field(min_length=1, max_length=120)
    openai_api_key: str | None = None
    clear_openai_api_key: bool = False
    mistral_api_key: str | None = None
    clear_mistral_api_key: bool = False
    demo_admin_email: EmailStr


class IntegrationSettingsOut(BaseModel):
    accounting_provider: str
    accounting_base_url: str
    accounting_username: str | None = None
    accounting_company_code: str | None = None
    accounting_auto_export: bool
    accounting_api_key_set: bool
    accounting_password_set: bool


class IntegrationSettingsUpdate(BaseModel):
    accounting_provider: str = Field(pattern="^(none|logo|parasut|mikro)$")
    accounting_base_url: str = ""
    accounting_username: str | None = None
    accounting_company_code: str | None = None
    accounting_auto_export: bool = False
    accounting_api_key: str | None = None
    clear_accounting_api_key: bool = False
    accounting_password: str | None = None
    clear_accounting_password: bool = False
