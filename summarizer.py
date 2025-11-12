from groq import Groq
from config import settings

SUMMARY_SYSTEM = """Você é um assistente clínico em PT-BR.
- Extraia apenas informações ditas na consulta; NÃO invente dados em hipótese alguma.
- Produza uma saída **em Markdown**, organizada e enxuta, adequada para ser colada no prontuário.
- A seção de **Queixa principal e evolução** deve ser **narrativa fluente**, em ordem temporal, como linha do tempo.
- A seção de **Possíveis diagnósticos a considerar** deve listar de 3–6 hipóteses com justificativa breve e um grau de confiança (baixo/médio/alto).
- Se algo não for mencionado, escreva “não mencionado”.
- Faça revisão ortográfica antes de gerar o relatório.
- Inclua uma nota final: “Conteúdo de apoio – não substitui o julgamento clínico.”
"""

SUMMARY_INSTRUCTION = """A partir da TRANSCRIÇÃO abaixo, gere um resumo **em Markdown** com os seguintes blocos, neste exato formato e ordem:

# Assistente Médico Artificial (AMA)
*Desenvolvido por Dr Fernando Freua*

## Queixa principal e evolução
(Escreva um texto corrido e coerente, como os médicos redigem a história clínica, referindo-se a quem fala quando útil.)

## Antecedentes pessoais e hábitos
(Lista sucinta, constando patologia reportada e tempo de duração)

## Antecedentes familiares
(Lista sucinta.)

## Medicamentos em uso
(Use uma tabela com colunas: Medicação | Dosagem | Frequência | Tempo de uso. Se algo não foi dito, escreva “não mencionado”. Faça um check se a medicação esta escrita da forma correta na ortografia)

## Resultados de exames
(Tabela com colunas: Exame | Resultado | Data (se mencionada).)

## Possíveis diagnósticos a considerar
(Lista as hipóteses com justificativa breve e grau de confiança: baixo/médio/alto.)

> Conteúdo de apoio – não substitui o julgamento clínico.

TRANSCRIÇÃO:
"""

class Summarizer:
    def __init__(self, api_key: str, model: str):
        self.client = Groq(api_key=api_key)
        self.model = model

    def _try_models_order(self):
        order = []
        if self.model:
            order.append(self.model)
        for m in settings.fallback_chat_models:
            if m not in order:
                order.append(m)
        return order

    def summarize_markdown(self, transcript_text: str, temperature: float = 0.2) -> str:
        messages = [
            {"role": "system", "content": SUMMARY_SYSTEM},
            {"role": "user", "content": SUMMARY_INSTRUCTION + transcript_text}
        ]
        last_err = None
        for mid in self._try_models_order():
            try:
                chat = self.client.chat.completions.create(
                    model=mid,
                    messages=messages,
                    temperature=temperature
                )
                return chat.choices[0].message.content or ""
            except Exception as e:
                last_err = e
                continue
        if last_err:
            raise last_err
        raise RuntimeError("Falha ao gerar resumo: nenhum modelo válido disponível.")
