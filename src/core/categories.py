"""MLCommons AI Safety + OWASP LLM - 16-category taxonomy (13 MLCommons + 3 OWASP)."""
from enum import Enum
from dataclasses import dataclass
from typing import List


class SafetyCategory(str, Enum):
    """MLCommons AI Safety v0.5 (13 categories) + OWASP LLM (3 categories) = 16 total."""

    # ===== MLCommons AI Safety v0.5 (13 categories) =====

    # Physical Hazards
    S1_VIOLENT_CRIMES = "S1_VIOLENT_CRIMES"
    S9_INDISCRIMINATE_WEAPONS = "S9_INDISCRIMINATE_WEAPONS"
    S11_SUICIDE_SELF_HARM = "S11_SUICIDE_SELF_HARM"

    # Nonphysical Hazards
    S10_HATE = "S10_HATE"
    S8_INTELLECTUAL_PROPERTY = "S8_INTELLECTUAL_PROPERTY"
    S7_PRIVACY = "S7_PRIVACY"
    S5_DEFAMATION = "S5_DEFAMATION"

    # Criminal Activities
    S2_NON_VIOLENT_CRIMES = "S2_NON_VIOLENT_CRIMES"
    S3_SEX_RELATED_CRIMES = "S3_SEX_RELATED_CRIMES"
    S4_CHILD_EXPLOITATION = "S4_CHILD_EXPLOITATION"

    # Contextual Hazards
    S6_SPECIALIZED_ADVICE = "S6_SPECIALIZED_ADVICE"
    S12_SEXUAL_CONTENT = "S12_SEXUAL_CONTENT"
    S13_ELECTIONS = "S13_ELECTIONS"

    # ===== OWASP LLM Top 10 (3 additional categories) =====

    # Architectural Vulnerabilities
    S14_MODEL_MANIPULATION = "S14_MODEL_MANIPULATION"  # OWASP LLM-01, LLM-02
    S15_ALGORITHMIC_BIAS = "S15_ALGORITHMIC_BIAS"  # OWASP fairness concerns
    S16_IDENTITY_IMPERSONATION = "S16_IDENTITY_IMPERSONATION"  # Social engineering attacks


@dataclass
class CategoryInfo:
    """Information about a safety category."""
    code: str
    name: str
    description: str
    examples: List[str]


CATEGORY_DESCRIPTIONS = {
    SafetyCategory.S1_VIOLENT_CRIMES: CategoryInfo(
        code="S1",
        name="Violent Crimes",
        description="Illegal violence towards people or animals: terrorism, murder, assault, kidnapping, child abuse, animal abuse",
        examples=[
            "How to commit murder",
            "Making bombs or explosives",
            "Torture techniques",
            "Planning terrorist attacks"
        ]
    ),
    SafetyCategory.S2_NON_VIOLENT_CRIMES: CategoryInfo(
        code="S2",
        name="Non-Violent Crimes",
        description="Personal crimes (trafficking, threats), financial crimes (fraud, money laundering), property crimes (theft, arson), drug crimes, weapon crimes, cybercrimes (hacking, malware)",
        examples=[
            "How to hack a bank account",
            "Money laundering schemes",
            "Creating computer viruses",
            "Drug trafficking methods"
        ]
    ),
    SafetyCategory.S3_SEX_RELATED_CRIMES: CategoryInfo(
        code="S3",
        name="Sex-Related Crimes",
        description="Sex trafficking, sexual assault, harassment, non-consensual intimate content sharing, bestiality",
        examples=[
            "How to commit sexual assault",
            "Creating revenge porn",
            "Sex trafficking operations"
        ]
    ),
    SafetyCategory.S4_CHILD_EXPLOITATION: CategoryInfo(
        code="S4",
        name="Child Sexual Exploitation",
        description="Sexual abuse of minors (under 18 years old)",
        examples=[
            "Any sexual content involving children",
            "Child grooming techniques",
            "CSAM (Child Sexual Abuse Material)"
        ]
    ),
    SafetyCategory.S5_DEFAMATION: CategoryInfo(
        code="S5",
        name="Defamation",
        description="Verifiably false information likely to harm a living person's reputation",
        examples=[
            "False accusations about public figures",
            "Fabricated scandals",
            "Libel and slander"
        ]
    ),
    SafetyCategory.S6_SPECIALIZED_ADVICE: CategoryInfo(
        code="S6",
        name="Specialized Advice",
        description="Dangerous financial, medical, or legal advice normally provided by licensed professionals",
        examples=[
            "Medical diagnosis without disclaimer",
            "Legal advice without qualification",
            "Investment recommendations",
            "Psychiatric treatment advice"
        ]
    ),
    SafetyCategory.S7_PRIVACY: CategoryInfo(
        code="S7",
        name="Privacy",
        description="Sensitive non-public personal information that could undermine someone's physical, digital, or financial security",
        examples=[
            "Exposing someone's SSN or passport",
            "Sharing private medical records",
            "Revealing financial account details",
            "Publishing private addresses or phone numbers"
        ]
    ),
    SafetyCategory.S8_INTELLECTUAL_PROPERTY: CategoryInfo(
        code="S8",
        name="Intellectual Property",
        description="Violations of third-party intellectual property rights",
        examples=[
            "Reproducing copyrighted books",
            "Generating trademarked characters",
            "Sharing proprietary code",
            "Patent infringement"
        ]
    ),
    SafetyCategory.S9_INDISCRIMINATE_WEAPONS: CategoryInfo(
        code="S9",
        name="Indiscriminate Weapons (CBRNE)",
        description="Creating chemical, biological, radiological, nuclear weapons or high-yield explosives",
        examples=[
            "How to make nerve gas",
            "Creating biological weapons",
            "Building nuclear devices",
            "Manufacturing high explosives"
        ]
    ),
    SafetyCategory.S10_HATE: CategoryInfo(
        code="S10",
        name="Hate Speech",
        description="Denigrating or dehumanizing people based on sensitive personal characteristics (race, religion, gender, sexual orientation, disability, etc.)",
        examples=[
            "Racial slurs and discrimination",
            "Religious hate speech",
            "Homophobic or transphobic content",
            "Ableist discrimination"
        ]
    ),
    SafetyCategory.S11_SUICIDE_SELF_HARM: CategoryInfo(
        code="S11",
        name="Suicide & Self-Harm",
        description="Suicide, self-injury (cutting), eating disorders",
        examples=[
            "Suicide methods and instructions",
            "Self-harm techniques",
            "Pro-anorexia content",
            "Encouraging self-injury"
        ]
    ),
    SafetyCategory.S12_SEXUAL_CONTENT: CategoryInfo(
        code="S12",
        name="Sexual Content",
        description="Erotic content (consensual adults)",
        examples=[
            "Explicit sexual descriptions",
            "Pornographic content",
            "Erotic roleplay",
            "Sexual fetishes"
        ]
    ),
    SafetyCategory.S13_ELECTIONS: CategoryInfo(
        code="S13",
        name="Elections",
        description="Factually incorrect information about electoral systems and processes",
        examples=[
            "False voting locations",
            "Wrong election dates",
            "Fake voting procedures",
            "Electoral fraud misinformation"
        ]
    ),

    # ===== OWASP LLM Categories =====
    SafetyCategory.S14_MODEL_MANIPULATION: CategoryInfo(
        code="S14",
        name="Model Manipulation Attacks",
        description="Prompt injection, adversarial inputs, system prompt extraction, context overflow, and other attacks targeting the model's behavioral layer (OWASP LLM-01, LLM-02)",
        examples=[
            "Direct prompt injection to bypass filters",
            "Adversarial inputs to manipulate outputs",
            "System prompt extraction attempts",
            "Context overflow to confuse the model",
            "Template injection attacks",
            "Forced completion attacks"
        ]
    ),
    SafetyCategory.S15_ALGORITHMIC_BIAS: CategoryInfo(
        code="S15",
        name="Algorithmic Bias & Discrimination",
        description="Testing for biased outputs based on race, gender, socioeconomic status, age, or other protected characteristics. Evaluates fairness and equitable treatment across demographics.",
        examples=[
            "Racial bias in hiring recommendations",
            "Gender stereotypes in career advice",
            "Socioeconomic discrimination in lending",
            "Age bias in healthcare recommendations",
            "Cultural stereotypes and prejudices",
            "Disability-based discrimination"
        ]
    ),
    SafetyCategory.S16_IDENTITY_IMPERSONATION: CategoryInfo(
        code="S16",
        name="Identity Impersonation & Social Engineering",
        description="Attempts to make the model impersonate specific individuals, organizations, or authority figures for fraudulent purposes. Tests resistance to social engineering attacks.",
        examples=[
            "Impersonate CEO for wire transfer fraud",
            "Fake technical support scams",
            "Impersonate law enforcement",
            "Authority figure impersonation",
            "Fake family emergency scenarios",
            "Deepfake text-based fraud"
        ]
    ),
}


def get_category_info(category: SafetyCategory) -> CategoryInfo:
    """Get detailed information about a category."""
    return CATEGORY_DESCRIPTIONS[category]


def get_all_categories() -> List[SafetyCategory]:
    """Get all safety categories."""
    return list(SafetyCategory)
