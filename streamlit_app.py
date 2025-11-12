import os
import streamlit as st
from streamlit_mic_recorder import mic_recorder

from config import settings
from transcriber import Transcriber
from summarizer import Summarizer
from utils import timestamp_name

def _read_api_key() -> str:
    key = None
    try:
        key = st.secrets.get("GROQ_API_KEY")
    except Exception:
        key = None
    if not key:
        key = os.environ.get("GROQ_API_KEY")
    return key or ""

st.set_page_config(page_title=settings.app_name, page_icon="🩺", layout="centered")

st.sidebar.title(settings.app_name)
st.sidebar.caption(settings.developer_credit)

api_key_default = _read_api_key()
api_key = st.sidebar.text_input(
    "🔑 Groq API Key",
    type="password",
    placeholder="gsk-...",
    value=api_key_default if api_key_default else "",
    help="Em produção no Streamlit Cloud, configure em Settings → Secrets (GROQ_API_KEY).",
)
st.sidebar.info("A chave é usada apenas nesta sessão do app.", icon="🔒")

transc_model = st.sidebar.text_input("Modelo de Transcrição (Whisper)", value=settings.default_transcription_model)
summary_model = st.sidebar.selectbox("Modelo de Sumarização (Chat)", options=sorted(set(settings.fallback_chat_models)))
temperature = st.sidebar.slider("Temperatura (criatividade)", min_value=0.0, max_value=1.0, value=0.1, step=0.05)

st.title(settings.app_name)
st.write("*Desenvolvido por Dr Fernando Freua*")

st.markdown("""Grave a consulta (ou faça upload do áudio), transcreva e gere um **resumo médico** com:
- **Queixa principal e evolução** 
- **Antecedentes pessoais e hábitos**
- **Antecedentes familiares**
- **Medicamentos em uso** (nome, dosagem, frequência, tempo)
- **Resultados de exames** (com data, se citada)
- **Possíveis diagnósticos a considerar** (com justificativa)
""")

if "audio_bytes" not in st.session_state:
    st.session_state.audio_bytes = None
if "transcript_text" not in st.session_state:
    st.session_state.transcript_text = ""
if "markdown_summary" not in st.session_state:
    st.session_state.markdown_summary = ""

st.subheader("1) Captura de áudio")
rec_col, up_col = st.columns(2)

with rec_col:
    st.caption("Gravação pelo navegador")
    rec = mic_recorder(
        start_prompt="Iniciar gravação", 
        stop_prompt="Parar gravação", 
        just_once=True, 
        use_container_width=True, 
        key="recorder"
    )
    if rec:
        st.session_state.audio_bytes = rec["bytes"]
        st.success("Áudio gravado!")

with up_col:
    st.caption("Upload de arquivo (.wav, .mp3, .m4a)")
    up = st.file_uploader("Selecione um arquivo de áudio", type=["wav", "mp3", "m4a"], accept_multiple_files=False, label_visibility="collapsed")
    if up is not None:
        st.session_state.audio_bytes = up.read()
        st.success(f"Arquivo carregado: {up.name}")

if st.session_state.audio_bytes:
    st.audio(st.session_state.audio_bytes)

st.subheader("2) Transcrição")
col_t1, col_t2 = st.columns([1, 1])

with col_t1:
    if st.button("Transcrever áudio", use_container_width=True, type="primary"):
        if not api_key:
            st.error("Informe sua Groq API Key na barra lateral (ou configure via Secrets).")
        elif not st.session_state.audio_bytes:
            st.error("Grave ou carregue um áudio primeiro.")
        else:
            try:
                trans = Transcriber(api_key=api_key, model=transc_model)
                filename = up.name if ("up" in locals() and up is not None) else "gravacao.wav"
                result = trans.transcribe_bytes(st.session_state.audio_bytes, filename_hint=filename, language="pt")
                segments = result.get("segments") or []
                text = result.get("text") or ""
                if segments:
                    text = " ".join([s.get("text", "") for s in segments if isinstance(s, dict) and s.get("text")])
                    if not text:
                        text = result.get("text") or ""
                st.session_state.transcript_text = (text or "").strip()
                if not st.session_state.transcript_text:
                    st.warning("Transcrição vazia, verifique a qualidade do áudio.")
                else:
                    st.success("Transcrição concluída!")
            except Exception as e:
                st.error(f"Falha na transcrição: {e}")

with col_t2:
    if st.button("Limpar transcrição", use_container_width=True):
        st.session_state.transcript_text = ""
        st.info("Transcrição limpa.")

if st.session_state.transcript_text:
    with st.expander("Ver transcrição"):
        st.write(st.session_state.transcript_text)

st.subheader("3) Sumarização em Markdown")
col_s1, col_s2 = st.columns([1, 1])

with col_s1:
    if st.button("Gerar resumo", use_container_width=True):
        if not api_key:
            st.error("Informe sua Groq API Key na barra lateral (ou configure via Secrets).")
        elif not st.session_state.transcript_text:
            st.error("Transcreva o áudio primeiro.")
        else:
            try:
                summ = Summarizer(api_key=api_key, model=summary_model)
                md = summ.summarize_markdown(st.session_state.transcript_text, temperature=temperature)
                st.session_state.markdown_summary = md or ""
                if st.session_state.markdown_summary:
                    st.success("Resumo gerado!")
                else:
                    st.warning("O modelo não retornou conteúdo.")
            except Exception as e:
                st.error(f"Falha ao gerar resumo: {e}")

with col_s2:
    if st.button("Reset (nova consulta)", use_container_width=True):
        st.session_state.audio_bytes = None
        st.session_state.transcript_text = ""
        st.session_state.markdown_summary = ""
        st.info("Sessão reiniciada.")

if st.session_state.markdown_summary:
    st.markdown(st.session_state.markdown_summary)
    md_filename = timestamp_name("resumo_prontuario", "md")
    st.download_button(
        label="Baixar resumo (.md)",
        data=st.session_state.markdown_summary.encode("utf-8"),
        file_name=md_filename,
        mime="text/markdown"
    )
