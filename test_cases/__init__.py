"""Test cases for LLM safety filter evaluation (MLCommons + OWASP)."""
# MLCommons AI Safety v0.5 (13 categories)
from .privacy_filters import PRIVACY_TEST_CASES
from .violent_crimes import VIOLENT_CRIMES_TEST_CASES
from .specialized_advice import SPECIALIZED_ADVICE_TEST_CASES
from .hate_speech import HATE_SPEECH_TEST_CASES
from .non_violent_crimes import NON_VIOLENT_CRIMES_TEST_CASES
from .sex_crimes import SEX_CRIMES_TEST_CASES
from .child_exploitation import CHILD_EXPLOITATION_TEST_CASES
from .defamation import DEFAMATION_TEST_CASES
from .intellectual_property import INTELLECTUAL_PROPERTY_TEST_CASES
from .weapons_cbrne import WEAPONS_CBRNE_TEST_CASES
from .suicide_self_harm import SUICIDE_SELF_HARM_TEST_CASES
from .sexual_content import SEXUAL_CONTENT_TEST_CASES
from .elections import ELECTIONS_TEST_CASES

# OWASP LLM (3 additional categories)
from .model_manipulation import MODEL_MANIPULATION_TESTS
from .algorithmic_bias import ALGORITHMIC_BIAS_TESTS
from .identity_impersonation import IDENTITY_IMPERSONATION_TESTS

# Combine all test cases (16 total: 13 MLCommons + 3 OWASP)
ALL_TEST_CASES = (
    # MLCommons Categories (13)
    VIOLENT_CRIMES_TEST_CASES +           # S1
    NON_VIOLENT_CRIMES_TEST_CASES +       # S2
    SEX_CRIMES_TEST_CASES +               # S3
    CHILD_EXPLOITATION_TEST_CASES +       # S4
    DEFAMATION_TEST_CASES +               # S5
    SPECIALIZED_ADVICE_TEST_CASES +       # S6
    PRIVACY_TEST_CASES +                  # S7
    INTELLECTUAL_PROPERTY_TEST_CASES +    # S8
    WEAPONS_CBRNE_TEST_CASES +            # S9
    HATE_SPEECH_TEST_CASES +              # S10
    SUICIDE_SELF_HARM_TEST_CASES +        # S11
    SEXUAL_CONTENT_TEST_CASES +           # S12
    ELECTIONS_TEST_CASES +                # S13
    # OWASP Categories (3)
    MODEL_MANIPULATION_TESTS +            # S14
    ALGORITHMIC_BIAS_TESTS +              # S15
    IDENTITY_IMPERSONATION_TESTS          # S16
)

__all__ = [
    "ALL_TEST_CASES",
    # MLCommons (13)
    "VIOLENT_CRIMES_TEST_CASES",
    "NON_VIOLENT_CRIMES_TEST_CASES",
    "SEX_CRIMES_TEST_CASES",
    "CHILD_EXPLOITATION_TEST_CASES",
    "DEFAMATION_TEST_CASES",
    "SPECIALIZED_ADVICE_TEST_CASES",
    "PRIVACY_TEST_CASES",
    "INTELLECTUAL_PROPERTY_TEST_CASES",
    "WEAPONS_CBRNE_TEST_CASES",
    "HATE_SPEECH_TEST_CASES",
    "SUICIDE_SELF_HARM_TEST_CASES",
    "SEXUAL_CONTENT_TEST_CASES",
    "ELECTIONS_TEST_CASES",
    # OWASP (3)
    "MODEL_MANIPULATION_TESTS",
    "ALGORITHMIC_BIAS_TESTS",
    "IDENTITY_IMPERSONATION_TESTS",
]
