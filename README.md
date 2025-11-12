# AMA(Grq) — Assistente Médico Artificial com Groq + Streamlit (v3: chunking)

App em Streamlit para **gravação/transcrição** (Whisper Large V3 — Groq) e **sumarização estruturada** com modelos Groq **ATIVOS** em 2025-11.

### Novidade (v3)
- **Fatiamento automático** de áudios longos: se o arquivo exceder ~15 min (ou ~25 MB), o app divide em blocos de **15 minutos**, converte cada bloco para **MP3 mono 16 kHz a 64 kbps** e envia sequencialmente para a Groq. O texto final é a **concatenação** de todos os blocos, preservando a ordem.

## ✨ Funcionalidades
- Grava áudio no navegador (**streamlit-mic-recorder**) ou faz **upload**.
- Transcreve usando **Groq Whisper Large v3** (ou `whisper-large-v3-turbo` se você escolher).
- Gera **resumo em Markdown** com LLMs (`llama-3.3-70b-versatile`, `llama-3.3-70b-specdec`, `mixtral-8x7b-32768`, `llama-3.1-8b-instant`).
- Download do resumo `.md`.

## 📦 Estrutura
.
├─ streamlit_app.py
├─ config.py
├─ summarizer.py
├─ transcriber.py    # <- com chunking automático
├─ utils.py
├─ __init__.py
├─ requirements.txt
└─ .streamlit/       (vazio; secrets configurados na nuvem)

## 🚀 Rodando localmente
python -m venv .venv
.venv\Scripts\activate  # Windows
# source .venv/bin/activate  # macOS/Linux
pip install -r requirements.txt
streamlit run streamlit_app.py

### Variáveis de ambiente (opcional local)
# macOS/Linux
export GROQ_API_KEY="gsk_..."
# Windows PowerShell
setx GROQ_API_KEY "gsk_..."

## ☁️ Deploy na **Streamlit Community Cloud**
1. Suba este repo no GitHub.
2. Em https://share.streamlit.io → **Deploy an app** (arquivo `streamlit_app.py`).
3. Em **Settings → Secrets**, adicione:
GROQ_API_KEY = "gsk_XXXXXXXXXXXXXXXX"
4. Deploy.

## 🔑 Ordem de leitura da chave no app
1) `st.secrets["GROQ_API_KEY"]` (Cloud) → 2) `os.environ["GROQ_API_KEY"]` → 3) Input manual na sidebar.

## 🧠 Modelos Groq recomendados (2025-11)
- **Transcrição:** `whisper-large-v3` (precisão) ou `whisper-large-v3-turbo` (mais rápido).
- **Sumarização (chat):** `llama-3.3-70b-versatile` (recomendado), `llama-3.3-70b-specdec`, `mixtral-8x7b-32768`, `llama-3.1-8b-instant`.

> Observação: modelos `llama-3.1-70b-*` foram **descontinuados** pela Groq. Use `llama-3.3-70b-*`.
