from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = "sqlite:///./rdv.db"
    app_env: str = "development"  # set "production" on Coolify: disables docs/debug surfaces
    # Guards the admin API until real auth (slice 2) replaces it. Empty = admin closed.
    admin_api_token: str = ""
    # Admin API prefix, read from env so the path is not discoverable from source.
    admin_path: str = "/admin"
    # Optional TOTP second factor for admin calls (pyotp secret). Set in production.
    admin_totp_secret: str = ""
    # Slice-2 account auth. In production AUTH_SECRET must be set or auth returns 503.
    auth_secret: str = ""
    access_token_hours: int = 24
    reset_token_minutes: int = 60
    seed_on_startup: bool = False
    # Public website address, used for links in emails. Empty = first CORS origin.
    public_url: str = ""
    # Address of the self-hosted Excalidraw board (empty = whiteboards switched off).
    whiteboard_url: str = ""
    cors_origins: str = "http://localhost:3000"
    # Trust X-Forwarded-For (true behind Coolify/Traefik). Client IP drives rate limits.
    trust_proxy_headers: bool = True
    # Enquiry intake hardening (global_test.md item 1)
    email_deliverability_check: bool = True
    enquiry_dedupe_minutes: int = 10
    public_post_per_minute_per_ip: int = 5
    max_daily_public_posts: int = 1000
    # Failed admin auth lockout (item 3)
    admin_fail_max: int = 5
    admin_fail_window_minutes: int = 15
    # Outbound mail (item 7). Empty host = mail not configured; sends raise, never fake.
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    smtp_from: str = "admin@rdvtutors.co.uk"
    smtp_tls: bool = True
    # Bank-transfer payments (until/unless Stripe is connected). Shareable
    # account details shown to a customer only after they place an order.
    bank_sort_code: str = ""
    bank_account_name: str = ""
    bank_account_number: str = ""
    # AI study assistant (OpenAI-compatible). Set AI_API_KEY on the server only;
    # never commit a real key. Defaults target NVIDIA NIM; AI_BASE_URL/AI_MODEL
    # repoint to OpenAI or another provider without code changes.
    ai_api_key: str = ""
    ai_base_url: str = "https://integrate.api.nvidia.com/v1"
    ai_model: str = "minimaxai/minimax-m3.1-flash"  # verified live 2026-12-12; env-overridable
    ai_per_user_per_minute: int = 10
    ai_daily_cap: int = 500
    ai_vision_model: str = "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning"  # verified live; empty = reuse ai_model
    upload_dir: str = "uploads"
    max_upload_mb: int = 10
    # Shared secret for the reminder scheduler (Coolify cron -> internal endpoint).
    cron_secret: str = ""
    # Where new-enquiry alerts are emailed (empty = no alert; screen still works).
    admin_notify_email: str = ""
    # Stripe (optional; bank transfer works without it). Server-side only.
    stripe_secret_key: str = ""
    stripe_webhook_secret: str = ""

    model_config = {"env_file": ".env", "extra": "ignore"}

    @property
    def site_url(self) -> str:
        return (self.public_url or self.cors_origins.split(",")[0]).strip().rstrip("/")

    @property
    def admin_prefix(self) -> str:
        return "/" + self.admin_path.strip("/")


settings = Settings()
