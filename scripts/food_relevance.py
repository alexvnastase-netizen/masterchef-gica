
import re
import unicodedata
from html import unescape


# ==========================================
# MASTERCHEF GICA - FOOD RELEVANCE V1
# ==========================================

def normalize(value):
    value = unescape(str(value or ""))
    value = re.sub(r"<[^>]+>", " ", value)

    value = unicodedata.normalize(
        "NFKD", value.lower()
    )

    value = "".join(
        c for c in value
        if not unicodedata.combining(c)
    )

    return re.sub(
        r"[^a-z0-9]+", " ", value
    ).strip()


def slugify(value):
    return normalize(value).replace(" ", "-")


def contains(text, term):
    text = " " + normalize(text) + " "
    term = " " + normalize(term) + " "
    return term in text


def contains_any(text, terms):
    return any(
        contains(text, term)
        for term in terms
    )


# ==========================================
# INGREDIENTE SI SINONIME
# ==========================================

CHICKEN = (
    "chicken", "pollo", "poulet",
    "pui", "ayam", "huhn", "hahnchen"
)

PORK = (
    "pork", "porc", "cerdo",
    "schwein", "schweinefleisch"
)

BEEF = (
    "beef", "boeuf", "res",
    "ternera", "vita", "rindfleisch"
)

SEAFOOD = (
    "shrimp", "shrimps",
    "prawn", "prawns",
    "seafood", "scampi",
    "crevette", "crevettes",
    "gambas", "camarones",
    "garnelen", "creveti",
    "squid", "octopus",
    "mussels", "lobster",
    "calamari", "crab",
    "tuna", "salmon"
)

RICE = (
    "rice", "arroz", "riz",
    "orez", "nasi", "reis"
)

NOODLES = (
    "noodle", "noodles",
    "nouilles", "fideos", "nudeln"
)

PASTA = (
    "pasta", "paste", "spaghetti",
    "spaghete", "espaguetis",
    "tagliatelle", "penne",
    "pappardelle", "fettuccine"
)

POTATOES = (
    "potato", "potatoes",
    "cartofi", "patatas",
    "pommes de terre", "kartoffeln"
)

VEGETABLES = (
    "vegetables", "vegetable",
    "legume", "legumes",
    "verduras", "gemuse"
)

MEATBALLS = (
    "meatball", "meatballs",
    "albondigas", "boulettes",
    "chiftelute"
)

GRILLED = (
    "grilled", "grill", "grille",
    "gratar", "parrilla",
    "plancha", "gegrillt"
)

FRIED = (
    "fried", "frito", "frita",
    "frit", "prajit", "goreng",
    "saute"
)

STEW = (
    "stew", "ragout",
    "guisado", "tocanita"
)

SAUCE = (
    "sauce", "sos", "salsa"
)

BOLOGNESE = (
    "bolognese", "bolognaise",
    "bolonesa", "bolognesa",
    "ragu alla bolognese"
)

PORK_CHOP = (
    "pork chop", "pork chops",
    "pork cutlet", "cotlet",
    "chuleta de cerdo",
    "cotelette de porc"
)

PEAS = (
    "peas", "green peas",
    "mazare", "guisantes",
    "petits pois"
)

TOMATO = (
    "tomato", "tomatoes",
    "tomate", "tomates", "rosii"
)

GARLIC = (
    "garlic", "ajo", "ail",
    "usturoi"
)

WRAP = (
    "wrap", "wraps", "tortilla wrap"
)


# ==========================================
# CONTINUT NEPOTRIVIT
# ==========================================

GLOBAL_EXCLUSIONS = (
    "logo",
    "diagram",
    "illustration",
    "drawing",
    "advertisement",
    "restaurant interior",
    "restaurant exterior",
    "raw meat",
    "raw chicken",
    "uncooked",
    "packaging",
    "menu cover",
    "empty plate",
    "ingredient packaging",
    "food label"
)


# ==========================================
# REGULI INDIVIDUALE
# ==========================================

def rule(required, forbidden=(), optional=()):
    return {
        "required": required,
        "forbidden": forbidden,
        "optional": optional
    }


RULES = {

    "paste-bolognese": rule(
        required=(BOLOGNESE, PASTA),
        forbidden=SEAFOOD + CHICKEN + (
            "carbonara",
            "alfredo",
            "pesto",
            "vegetarian",
            "vegan"
        ),
        optional=(
            "minced meat",
            "ground beef",
            "meat sauce",
            "tomato sauce",
            "ragu"
        )
    ),

    "quesadilla-cu-pui": rule(
        required=(
            ("quesadilla", "quesadillas"),
            CHICKEN
        ),
        forbidden=BEEF + PORK + SEAFOOD,
        optional=("cheese", "tortilla")
    ),

    "orez-prajit-cu-pui-si-legume": rule(
        required=(RICE, FRIED, CHICKEN),
        forbidden=SEAFOOD + BEEF + PORK,
        optional=VEGETABLES
    ),

    "noodles-cu-pui-si-legume": rule(
        required=(NOODLES, CHICKEN),
        forbidden=SEAFOOD + BEEF + PORK,
        optional=VEGETABLES
    ),

    "pui-teriyaki": rule(
        required=(CHICKEN, ("teriyaki",)),
        forbidden=BEEF + PORK + SEAFOOD,
        optional=RICE
    ),

    "pui-la-gratar-cu-orez": rule(
        required=(CHICKEN, GRILLED, RICE),
        forbidden=BEEF + PORK + SEAFOOD
    ),

    "ostropel-de-porc": rule(
        required=(PORK, TOMATO, GARLIC),
        forbidden=CHICKEN + SEAFOOD,
        optional=STEW
    ),

    "tocanita-de-porc-cu-orez": rule(
        required=(PORK, STEW, RICE),
        forbidden=CHICKEN + BEEF + SEAFOOD
    ),

    "mazare-cu-carne-de-porc": rule(
        required=(PORK, PEAS),
        forbidden=CHICKEN + SEAFOOD,
        optional=STEW
    ),

    "cotlet-cu-cartofi-la-ninja": rule(
        required=(PORK_CHOP, POTATOES),
        forbidden=CHICKEN + BEEF + SEAFOOD,
        optional=GRILLED
    ),

    "cotlet-cu-legume-in-sos-de-soia": rule(
        required=(
            PORK_CHOP,
            VEGETABLES,
            ("soy sauce", "soya sauce",
             "sos de soia", "salsa de soja")
        ),
        forbidden=CHICKEN + BEEF + SEAFOOD
    ),

    "fasii-de-porc-cu-noodles": rule(
        required=(PORK, NOODLES),
        forbidden=CHICKEN + BEEF + SEAFOOD
    ),

    "chiftelute-cu-sos-si-orez": rule(
        required=(MEATBALLS, RICE, SAUCE),
        forbidden=SEAFOOD,
        optional=TOMATO
    ),

    "musaca-de-cartofi": rule(
        required=(
            ("moussaka", "musaca", "mousaka"),
            POTATOES
        ),
        forbidden=(
            "vegan", "vegetarian",
            "eggplant only"
        ),
        optional=(
            "minced meat",
            "ground meat",
            "ground beef"
        )
    ),

    "crispy-de-pui-cu-cartofi": rule(
        required=(CHICKEN, POTATOES, FRIED),
        forbidden=BEEF + PORK + SEAFOOD,
        optional=(
            "crispy", "breaded",
            "tenders", "crunchy"
        )
    ),

    "wrap-cu-pui-la-gratar": rule(
        required=(CHICKEN, WRAP, GRILLED),
        forbidden=BEEF + PORK + SEAFOOD
    ),

    "tocanita-de-cartofi-cu-porc": rule(
        required=(PORK, POTATOES, STEW),
        forbidden=CHICKEN + BEEF + SEAFOOD
    ),

    "cotlet-de-porc-la-gratar": rule(
        required=(PORK_CHOP, GRILLED),
        forbidden=CHICKEN + BEEF + SEAFOOD
    ),

    "chiftelute-marinate": rule(
        required=(MEATBALLS, TOMATO, SAUCE),
        forbidden=SEAFOOD
    ),

    "shaorma-de-casa-cu-pui": rule(
        required=(
            CHICKEN,
            ("shawarma", "shaorma", "shwarma")
        ),
        forbidden=BEEF + PORK + SEAFOOD
    ),

    "somon-la-cuptor": rule(
        required=(
            ("salmon", "somon", "saumon"),
            ("baked", "oven", "roasted",
             "horno", "four", "cuptor")
        ),
        forbidden=CHICKEN + BEEF + PORK
    ),

    "ostropel-de-pui": rule(
        required=(CHICKEN, TOMATO, GARLIC),
        forbidden=BEEF + PORK + SEAFOOD,
        optional=STEW
    ),

    "pizza": rule(
        required=(("pizza",),),
        forbidden=(
            "pizza box",
            "pizza dough",
            "frozen pizza packaging"
        )
    ),

    "snitel-de-pui": rule(
        required=(
            CHICKEN,
            ("schnitzel", "snitel",
             "breaded cutlet",
             "breaded chicken",
             "pane", "panee")
        ),
        forbidden=BEEF + PORK + SEAFOOD
    )
}


# ==========================================
# EVALUAREA CANDIDATULUI
# ==========================================

def evaluate_food_relevance(
    dish_name,
    title,
    description="",
    categories=""
):

    key = slugify(dish_name)

    title = normalize(title)
    description = normalize(description)

    primary_text = title + " " + description

    for term in GLOBAL_EXCLUSIONS:

        if contains(primary_text, term):
            return {
                "accepted": False,
                "bonus": 0,
                "reason": "excluded_content:" + term
            }

    selected_rule = RULES.get(key)

    # Preparatele noi, fara reguli dedicate,
    # raman la evaluarea generala din motor.

    if selected_rule is None:
        return {
            "accepted": True,
            "bonus": 0,
            "reason": "generic_rule"
        }

    # Ingredientele incompatibile elimina
    # fotografia chiar daca titlul pare corect.

    for term in selected_rule["forbidden"]:

        if contains(primary_text, term):
            return {
                "accepted": False,
                "bonus": 0,
                "reason": "incompatible:" + term
            }

    required = selected_rule["required"]

    # Categoriile Wikimedia nu sunt suficiente
    # pentru confirmarea ingredientelor esentiale.

    for group in required:

        if not contains_any(primary_text, group):
            return {
                "accepted": False,
                "bonus": 0,
                "reason": "missing_required:" + group[0]
            }

    # Cel putin un concept esential trebuie
    # sa fie prezent chiar in titlul fotografiei.

    title_matches = sum(
        1 for group in required
        if contains_any(title, group)
    )

    if title_matches == 0:
        return {
            "accepted": False,
            "bonus": 0,
            "reason": "weak_image_title"
        }

    # Regula speciala pentru Paste bolognese:
    # denumirea sosului trebuie sa fie in titlu.

    if key == "paste-bolognese":

        if not contains_any(title, BOLOGNESE):
            return {
                "accepted": False,
                "bonus": 0,
                "reason": "missing_bolognese_in_title"
            }

    bonus = 25 + title_matches * 15

    optional_matches = sum(
        1
        for term in selected_rule["optional"]
        if contains(primary_text, term)
    )

    bonus += min(optional_matches * 4, 20)

    return {
        "accepted": True,
        "bonus": bonus,
        "reason": "strict_rule_passed"
    }


# ==========================================
# TESTE LOCALE
# ==========================================

def self_test():

    tests = [

        (
            "Paste bolognese",
            "Spaghetti bolognese with meat sauce",
            "",
            True
        ),

        (
            "Paste bolognese",
            "Spaghetti bolognese with prawns",
            "",
            False
        ),

        (
            "Paste bolognese",
            "Spaghetti with seafood",
            "Bolognese style pasta",
            False
        ),

        (
            "Paste bolognese",
            "Spaghetti carbonara",
            "",
            False
        ),

        (
            "Quesadilla cu pui",
            "Chicken quesadilla",
            "",
            True
        ),

        (
            "Quesadilla cu pui",
            "Beef quesadilla",
            "",
            False
        ),

        (
            "Orez prajit cu pui si legume",
            "Chicken fried rice with vegetables",
            "",
            True
        ),

        (
            "Orez prajit cu pui si legume",
            "Chicken and shrimp fried rice",
            "",
            False
        ),

        (
            "Cotlet de porc la gratar",
            "Grilled pork chop",
            "",
            True
        ),

        (
            "Cotlet de porc la gratar",
            "Grilled chicken breast",
            "",
            False
        ),

        (
            "Paste bolognese",
            "Spaghetti with sauce",
            "",
            False
        )
    ]

    passed = 0

    for dish, title, description, expected in tests:

        result = evaluate_food_relevance(
            dish,
            title,
            description
        )

        success = result["accepted"] == expected

        if success:
            passed += 1

        print(
            "[OK]" if success else "[FAIL]",
            dish,
            "|",
            title,
            "|",
            result["reason"]
        )

    print(
        f"[RESULT] {passed}/{len(tests)} tests passed"
    )

    if passed != len(tests):
        raise SystemExit(1)


if __name__ == "__main__":
    self_test()
