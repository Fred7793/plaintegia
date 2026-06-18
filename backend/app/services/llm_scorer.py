import json
import anthropic
from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential,
    retry_if_exception_type,
    before_sleep_log,
)
import logging
from app.config import settings
from app.models.complaint import LLMFeatures

logger = logging.getLogger(__name__)

SCORING_PROMPT = """Tu es un expert en analyse de plaintes pour les forces de l'ordre françaises.
Analyse la plainte suivante et retourne UNIQUEMENT un objet JSON valide avec ces champs :

{
  "gravity_score": <0-100, gravité de l'acte rapporté>,
  "vulnerability_score": <0-100, vulnérabilité de la victime : mineur/âgé/handicap/violence conjugale>,
  "urgency_score": <0-100, urgence temporelle : situation en cours vs passée>,
  "credibility_score": <0-100, cohérence et crédibilité du récit, présence de détails concrets>,
  "category": <catégorie principale parmi : "violence_physique", "vol_cambriolage", "harcelement", "abus_de_pouvoir", "violence_conjugale", "accident", "fraude", "autre">,
  "keywords": [<liste de 3-5 mots-clés critiques extraits du texte>],
  "summary": <résumé factuel en 1 phrase max>,
  "explanation": <explication de 1-2 phrases justifiant les scores attribués>
}

Critères de scoring :
- gravity_score élevé (>70) : violence physique grave, arme, homicide, viol, enlèvement
- vulnerability_score élevé (>70) : victime mineure, personne âgée, violences conjugales répétées
- urgency_score élevé (>70) : situation en cours, risque immédiat, victime en danger maintenant
- credibility_score élevé (>70) : dates précises, témoins nommés, preuves physiques mentionnées

Plainte à analyser :
---
{text}
---

Réponds UNIQUEMENT avec le JSON, sans markdown, sans explication.
"""


class LLMScorer:
    def __init__(self):
        self.client = anthropic.Anthropic(api_key=settings.anthropic_api_key)

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        retry=retry_if_exception_type(
            (anthropic.APIError, anthropic.APIConnectionError, anthropic.RateLimitError)
        ),
        before_sleep=before_sleep_log(logger, logging.WARNING),
    )
    def _call_claude(self, text: str) -> str:
        message = self.client.messages.create(
            model="claude-haiku-4-5-20251001",
            max_tokens=512,
            temperature=0,
            messages=[{"role": "user", "content": SCORING_PROMPT.format(text=text)}],
        )
        return message.content[0].text.strip()

    def score(self, text: str) -> LLMFeatures:
        raw = self._call_claude(text)
        try:
            data = json.loads(raw)
            return LLMFeatures(**data)
        except (json.JSONDecodeError, TypeError, ValueError, Exception) as exc:
            logger.warning("llm_json_parse_failed", error=str(exc), raw=raw[:200])
            return self.score_fallback(text)

    def score_fallback(self, text: str) -> LLMFeatures:
        """Heuristic fallback when LLM is unavailable."""
        text_lower = text.lower()
        critical_keywords = ["arme", "couteau", "fusil", "tuer", "mort", "viol", "enlèvement", "kidnap"]
        vulnerable_keywords = ["enfant", "mineur", "bébé", "âgé", "handicap", "conjoint", "femme battue"]
        urgency_keywords = ["maintenant", "en ce moment", "en cours", "actuellement", "toujours là"]

        gravity = min(100, 20 + sum(15 for kw in critical_keywords if kw in text_lower))
        vulnerability = min(100, 10 + sum(20 for kw in vulnerable_keywords if kw in text_lower))
        urgency = min(100, 20 + sum(25 for kw in urgency_keywords if kw in text_lower))

        return LLMFeatures(
            gravity_score=float(gravity),
            vulnerability_score=float(vulnerability),
            urgency_score=float(urgency),
            credibility_score=50.0,
            category="autre",
            keywords=[],
            summary="Analyse heuristique (LLM indisponible)",
            explanation="Score calculé par règles heuristiques — LLM non disponible.",
        )


llm_scorer = LLMScorer()
