"""Generates synthetic French police complaints with labeled scores."""
import json
import random
import os

random.seed(42)

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.environ.get("DATA_DIR", os.path.join(PROJECT_ROOT, "data"))

TEMPLATES = {
    "violence_physique": {
        "texts": [
            "J'ai été agressé physiquement par {actor} le {date} vers {time} à {location}. {actor_desc} m'a frappé {details}. J'ai des blessures {injuries}. Il y avait {witnesses} témoins.",
            "Mon {relation} m'a violemment frappé avec {object} hier soir. Je suis blessé et j'ai peur qu'il revienne. Nous habitons ensemble et je n'ose pas rentrer chez moi.",
            "J'ai été victime d'une agression dans {location}. Mon agresseur m'a {action} avant de prendre la fuite. Je l'ai reconnu, c'est {actor_known}.",
        ],
        "base_gravity": (65, 95),
        "base_vulnerability": (20, 60),
        "base_urgency": (40, 85),
    },
    "violence_conjugale": {
        "texts": [
            "Mon conjoint me bat depuis {duration}. La dernière fois c'était {date}. J'ai des enfants mineurs à la maison. J'ai peur pour ma vie et celle de mes enfants.",
            "Je subis des violences de la part de mon mari depuis {duration}. Il m'a frappée {date} en présence de nos enfants. Je suis partie me réfugier chez ma sœur.",
            "Violences conjugales répétées. Mon ex-compagnon ne respecte pas l'ordonnance de protection. Il m'a contactée et menacée encore hier.",
        ],
        "base_gravity": (70, 95),
        "base_vulnerability": (70, 95),
        "base_urgency": (55, 90),
    },
    "vol_cambriolage": {
        "texts": [
            "J'ai été victime d'un vol à {location} le {date}. On m'a pris {items}. Je n'ai pas vu le voleur clairement mais j'ai pu noter {detail}.",
            "Mon domicile a été cambriolé pendant mon absence. Les voleurs ont emporté {items}. La porte a été forcée. Mes voisins auraient vu {witness_detail}.",
            "On m'a arraché mon sac à main en pleine rue ce matin. Le voleur était {description} et a pris la fuite vers {direction}.",
        ],
        "base_gravity": (30, 60),
        "base_vulnerability": (10, 40),
        "base_urgency": (20, 55),
    },
    "harcelement": {
        "texts": [
            "Je suis harcelé par {actor} depuis {duration}. Je reçois des messages menaçants tous les jours. Je me sens en danger constant.",
            "Mon voisin me harcèle et me menace depuis plusieurs mois. Il a tagué ma porte et crevé mes pneus. La police est déjà venue mais rien n'a changé.",
            "Harcèlement en ligne : quelqu'un diffuse de fausses informations sur moi et menace de publier des photos intimes. Je connais l'identité de la personne.",
        ],
        "base_gravity": (35, 65),
        "base_vulnerability": (25, 55),
        "base_urgency": (30, 65),
    },
    "abus_de_pouvoir": {
        "texts": [
            "Lors d'un contrôle de police le {date}, j'ai été {action} sans raison apparente. Il y avait des témoins. J'ai filmé une partie de l'incident.",
            "Un fonctionnaire a abusé de sa position pour {action}. J'ai des preuves écrites de cette corruption.",
            "Lors de mon arrestation, les agents ont utilisé une force disproportionnée. J'ai été blessé et hospitalisé. Des témoins confirment les faits.",
        ],
        "base_gravity": (45, 75),
        "base_vulnerability": (20, 50),
        "base_urgency": (25, 60),
    },
    "accident": {
        "texts": [
            "J'ai été victime d'un accident de la route le {date}. Le conducteur est parti sans s'arrêter. J'ai relevé une partie de la plaque : {plate}.",
            "Accident de vélo causé par l'ouverture imprudente d'une portière. Je suis blessé, le conducteur a refusé de donner ses coordonnées.",
            "Accident sur le chantier de {location}. Mon employeur n'a pas respecté les normes de sécurité. Je suis blessé et en arrêt de travail.",
        ],
        "base_gravity": (25, 60),
        "base_vulnerability": (15, 40),
        "base_urgency": (15, 50),
    },
    "fraude": {
        "texts": [
            "J'ai été victime d'une arnaque en ligne. J'ai perdu {amount} euros. J'ai tous les échanges écrits et les preuves de virement.",
            "Une personne s'est fait passer pour moi et a contracté des crédits en mon nom. J'ai découvert la fraude sur mon relevé bancaire.",
            "Mon employeur ne paie pas mes salaires depuis {duration} mois malgré mes relances. Je dispose de tous les contrats et relevés.",
        ],
        "base_gravity": (20, 50),
        "base_vulnerability": (10, 35),
        "base_urgency": (10, 40),
    },
}

FILL_DATA = {
    "actor": ["mon voisin", "un inconnu", "mon ex-compagnon", "un groupe de jeunes", "un homme"],
    "date": ["hier", "lundi dernier", "le 15 mai", "vendredi soir", "dimanche matin"],
    "time": ["21h30", "14h00", "23h00", "18h45", "02h00"],
    "location": ["dans le métro", "devant chez moi", "dans la rue", "au parking", "au supermarché"],
    "actor_desc": ["Il", "Elle", "La personne"],
    "details": ["à la tête avec un objet", "à coups de poing", "violemment au sol"],
    "injuries": ["légères mais visibles", "graves nécessitant des points de suture", "au visage et aux bras"],
    "witnesses": ["deux", "plusieurs", "aucun"],
    "relation": ["conjoint", "frère", "père"],
    "object": ["une bouteille", "un bâton", "ses poings"],
    "action": ["frappé", "insulté et menacé", "poussé violemment"],
    "actor_known": ["mon ancien ami", "mon ex-employeur", "quelqu'un du quartier"],
    "duration": ["6 mois", "2 ans", "3 semaines"],
    "items": ["mon portefeuille et mon téléphone", "ma voiture", "des bijoux et de l'argent liquide"],
    "detail": ["une veste rouge", "le modèle du véhicule"],
    "witness_detail": ["deux hommes sortir rapidement"],
    "description": ["grand, cheveux courts", "jeune, casquette bleue"],
    "direction": ["la rue principale", "le parking"],
    "amount": ["500", "2000", "5000", "800"],
    "plate": ["75-AB", "69-XY", "13-ZZ"],
}


def fill_template(template: str) -> str:
    for key, values in FILL_DATA.items():
        placeholder = "{" + key + "}"
        if placeholder in template:
            template = template.replace(placeholder, random.choice(values))
    return template


def generate_complaint(category: str, config: dict) -> dict:
    template = random.choice(config["texts"])
    text = fill_template(template)

    # Add random noise to scores
    def rand_score(base_range):
        base = random.uniform(*base_range)
        noise = random.uniform(-10, 10)
        return max(0, min(100, base + noise))

    gravity = rand_score(config["base_gravity"])
    vulnerability = rand_score(config["base_vulnerability"])
    urgency = rand_score(config["base_urgency"])
    credibility = random.uniform(40, 90)

    # Composite score (ground truth for training)
    final_score = (
        gravity * 0.35
        + vulnerability * 0.30
        + urgency * 0.25
        + credibility * 0.10
    )

    return {
        "text": text,
        "category": category,
        "gravity_score": round(gravity, 1),
        "vulnerability_score": round(vulnerability, 1),
        "urgency_score": round(urgency, 1),
        "credibility_score": round(credibility, 1),
        "text_length": min(len(text) / 50, 100),
        "is_violence": 1 if category == "violence_physique" else 0,
        "is_conjugale": 1 if category == "violence_conjugale" else 0,
        "is_minor": 1 if "enfant" in text.lower() or "mineur" in text.lower() else 0,
        "final_score": round(final_score, 1),
    }


def main():
    os.makedirs(os.path.join(DATA_DIR, "synthetic"), exist_ok=True)
    data = []
    per_category = 120

    for category, config in TEMPLATES.items():
        for _ in range(per_category):
            data.append(generate_complaint(category, config))

    random.shuffle(data)
    out_path = os.path.join(DATA_DIR, "synthetic", "complaints.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    print(f"Generated {len(data)} synthetic complaints -> {out_path}")
    print(f"Score distribution:")
    scores = [d["final_score"] for d in data]
    for label, threshold in [("P1 >=80", 80), ("P2 55-79", 55), ("P3 30-54", 30)]:
        if threshold == 80:
            count = sum(1 for s in scores if s >= 80)
        elif threshold == 55:
            count = sum(1 for s in scores if 55 <= s < 80)
        elif threshold == 30:
            count = sum(1 for s in scores if 30 <= s < 55)
        print(f"  {label}: {count}")
    print(f"  P4 <30: {sum(1 for s in scores if s < 30)}")


if __name__ == "__main__":
    main()
