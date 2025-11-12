from typing import Dict, Any, Optional, List
from groq import Groq
import tempfile
import os
import io
import wave
import math

MAX_SINGLE_UPLOAD_BYTES = 25 * 1024 * 1024  # 25MB
CHUNK_SECONDS = 15 * 60  # 15 minutos (~25 MB se WAV mono 16kHz)

class Transcriber:
    def __init__(self, api_key: str, model: str = "whisper-large-v3"):
        self.client = Groq(api_key=api_key)
        self.model = model

    def _save_temp(self, audio_bytes: bytes, suffix: str = ".wav") -> str:
        """Salva bytes em arquivo temporário."""
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
            tmp.write(audio_bytes)
            return tmp.name

    def _read_wave(self, file_path: str) -> wave.Wave_read:
        """Abre o arquivo WAV."""
        return wave.open(file_path, 'rb')

    def _split_wave(self, wav_path: str) -> List[bytes]:
        """Divide o WAV em blocos menores de até CHUNK_SECONDS."""
        wav = self._read_wave(wav_path)
        frame_rate = wav.getframerate()
        frames_per_chunk = frame_rate * CHUNK_SECONDS
        n_channels = wav.getnchannels()
        sampwidth = wav.getsampwidth()
        n_frames = wav.getnframes()

        chunks = []
        for i in range(0, n_frames, int(frames_per_chunk)):
            wav.setpos(i)
            frames = wav.readframes(int(frames_per_chunk))
            with io.BytesIO() as buf:
                with wave.open(buf, 'wb') as w:
                    w.setnchannels(n_channels)
                    w.setsampwidth(sampwidth)
                    w.setframerate(frame_rate)
                    w.writeframes(frames)
                chunks.append(buf.getvalue())
        wav.close()
        return chunks

    def _send_bytes(self, audio_bytes: bytes, language: str) -> Dict[str, Any]:
        """Envia bytes diretamente para a API."""
        with tempfile.NamedTemporaryFile(delete=False, suffix=".wav") as tmp:
            tmp.write(audio_bytes)
            tmp.flush()
            tmp_path = tmp.name
        try:
            with open(tmp_path, "rb") as f:
                resp = self.client.audio.transcriptions.create(
                    model=self.model,
                    file=f,
                    response_format="verbose_json",
                    language=language
                )
            result = {}
            if hasattr(resp, "text"):
                result["text"] = resp.text or ""
            if hasattr(resp, "segments"):
                result["segments"] = resp.segments or []
            if not result and isinstance(resp, dict):
                result = resp
            return result
        finally:
            if os.path.exists(tmp_path):
                os.unlink(tmp_path)

    def transcribe_bytes(
        self, audio_bytes: bytes, filename_hint: str = "audio.wav", language: Optional[str] = "pt"
    ) -> Dict[str, Any]:
        """Transcreve com divisão automática de chunks (sem FFmpeg)."""
        suffix = "." + filename_hint.split(".")[-1].lower() if "." in filename_hint else ".wav"
        tmp_path = self._save_temp(audio_bytes, suffix=suffix)
        try:
            if os.path.getsize(tmp_path) <= MAX_SINGLE_UPLOAD_BYTES:
                return self._send_bytes(audio_bytes, language or "pt")

            chunks = self._split_wave(tmp_path)
            texts, segments = [], []
            offset = 0.0
            for i, chunk_bytes in enumerate(chunks, start=1):
                resp = self._send_bytes(chunk_bytes, language or "pt")
                texts.append(resp.get("text", ""))
                segs = resp.get("segments", [])
                for s in segs:
                    if isinstance(s, dict):
                        if "start" in s:
                            s["start"] += offset
                        if "end" in s:
                            s["end"] += offset
                segments.extend(segs)
                # estimativa de tempo acumulado (em segundos)
                offset += CHUNK_SECONDS
            return {"text": " ".join(texts).strip(), "segments": segments}
        finally:
            if os.path.exists(tmp_path):
                os.unlink(tmp_path)
