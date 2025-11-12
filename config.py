from dataclasses import dataclass

@dataclass
class Settings:
    app_name: str = "AMA(Grq)"
    developer_credit: str = "Desenvolvido por Dr Fernando Freua"
    data_dir: str = "data"
    default_transcription_model: str = "whisper-large-v3"
    # Modelos Groq recomendados e ATIVOS (2025-11)
    fallback_chat_models: tuple = (
        "llama-3.3-70b-versatile",
        "llama-3.3-70b-specdec",
        "mixtral-8x7b-32768",
        "llama-3.1-8b-instant",
    )

settings = Settings()
