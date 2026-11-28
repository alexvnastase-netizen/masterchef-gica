
import re
import unicodedata
from html import unescape


# ==========================================
# MASTERCHEF GICA - FOOD RELEVANCE V2
# Strict metadata validation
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

    term = normalize(term)

    if not term:
        return False

    return (
        " " + term + " "
        in " " + normalize(text) + " "
    )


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
    "pui", "ayam", "huhn", "hahnchen",
    "chicken breast", "chicken thigh"
)

PORK = (
    "pork", "porc", "cerdo",
    "schwein", "schweinefleisch",
    "pork chop", "pork chops",
    "pork belly", "pork ribs"
)

BEEF = (
    "beef", "boeuf", "res",
    "ternera", "vita", "rindfleisch",
    "veal", "kalb", "veau"
)

LAMB = (
    "lamb", "mutton", "agneau",
    "cordero", "miel", "lamm"
)

TURKEY = (
    "turkey meat", "turkey breast",
    "curcan", "dinde", "pavo"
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
    "tuna", "salmon", "somon",
    "fish", "peste", "poisson",
    "pescado", "fisch",
    "trout", "pastrav",
    "midii", "fructe de mare",
    "sardines", "anchovies"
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
    "pappardelle", "fettuccine",
    "macaroni"
)

POTATOES = (
    "potato", "potatoes",
    "cartof", "cartofi", "patatas",
    "pommes de terre", "kartoffeln"
)

MASHED_POTATOES = (
    "mashed potatoes",
    "potato mash",
    "piure de cartofi",
    "puree de pommes de terre",
    "kartoffelpuree"
)

VEGETABLES = (
    "vegetables", "vegetable",
    "legume", "legumes",
    "verduras", "gemuse"
)

MEATBALLS = (
    "meatball", "meatballs",
    "albondigas", "boulettes",
    "chiftelute", "chiftele",
    "polpette"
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

BAKED = (
    "baked", "oven", "roasted",
    "horno", "four", "cuptor",
    "gebacken"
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
    "pork cutlet", "cotlet de porc",
    "chuleta de cerdo",
    "cotelette de porc",
    "schweinekotelett"
)

PORK_RIBS = (
    "pork ribs", "spare ribs",
    "baby back ribs",
    "coaste de porc",
    "costillas de cerdo",
    "schweinerippchen"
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
    "usturoi", "knoblauch"
)

ONION = (
    "onion", "onions",
    "ceapa", "oignon",
    "cebolla", "zwiebel"
)

WRAP = (
    "wrap", "wraps", "tortilla wrap"
)

SOUP = (
    "soup", "supa", "soupe",
    "sopa", "suppe"
)

CREAMY = (
    "cream", "creamy", "crema",
    "creme", "veloute",
    "pureed", "blended"
)

SALMON = (
    "salmon", "somon",
    "saumon", "lachs"
)

TROUT = (
    "trout", "pastrav",
    "truite", "forelle"
)

MUSSELS = (
    "mussels", "midii",
    "moules", "mejillones"
)

SHAWARMA = (
    "shawarma", "shaorma",
    "shwarma", "schawarma"
)

CRISPY = (
    "crispy", "breaded",
    "crunchy", "tenders",
    "pane", "panee",
    "schnitzel"
)

SOY_SAUCE = (
    "soy sauce", "soya sauce",
    "sos de soia", "salsa de soja"
)

VEGETARIAN = (
    "vegetarian", "vegan",
    "meatless", "plant based",
    "fara carne"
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
    "raw pork",
    "raw beef",
    "uncooked",
    "packaging",
    "menu cover",
    "empty plate",
    "ingredient packaging",
    "food label",
    "recipe book cover",
    "cookbook cover",
    "food collage",
    "food infographic",
    "nutrition label",
    "butcher shop",
    "raw ingredients"
)


# ==========================================
# STRUCTURA REGULILOR
# ==========================================

def rule(
    required,
    forbidden=(),
    optional=(),
    title_required=()
):

    return {
        "required": required,
        "forbidden": forbidden,
        "optional": optional,
        "title_required": title_required
    }


NO_CHICKEN_ALTERNATIVES = (
    BEEF + PORK + SEAFOOD +
    LAMB + TURKEY + VEGETARIAN
)

NO_PORK_ALTERNATIVES = (
    CHICKEN + BEEF + SEAFOOD +
    LAMB + TURKEY + VEGETARIAN
)


# ==========================================
# REGULI INDIVIDUALE
# ==========================================

RULES = {

    "paste-bolognese": rule(
        required=(BOLOGNESE, PASTA),
        forbidden=(
            SEAFOOD + CHICKEN +
            VEGETARIAN + (
                "carbonara",
                "alfredo",
                "pesto"
            )
        ),
        optional=(
            "minced meat",
            "ground beef",
            "meat sauce",
            "tomato sauce",
            "ragu"
        ),
        title_required=(BOLOGNESE,)
    ),

    "quesadilla-cu-pui": rule(
        required=(
            ("quesadilla", "quesadillas"),
            CHICKEN
        ),
        forbidden=NO_CHICKEN_ALTERNATIVES,
        optional=("cheese", "tortilla"),
        title_required=(
            ("quesadilla", "quesadillas"),
        )
    ),

    "orez-prajit-cu-pui-si-legume": rule(
        required=(
            RICE, FRIED, CHICKEN,
            VEGETABLES
        ),
        forbidden=NO_CHICKEN_ALTERNATIVES,
        title_required=(RICE,)
    ),

    "noodles-cu-pui-si-legume": rule(
        required=(
            NOODLES, CHICKEN,
            VEGETABLES
        ),
        forbidden=NO_CHICKEN_ALTERNATIVES,
        title_required=(NOODLES,)
    ),

    "pui-teriyaki": rule(
        required=(
            CHICKEN, ("teriyaki",)
        ),
        forbidden=NO_CHICKEN_ALTERNATIVES,
        optional=RICE,
        title_required=(("teriyaki",),)
    ),

    "pui-la-gratar-cu-orez": rule(
        required=(
            CHICKEN, GRILLED, RICE
        ),
        forbidden=NO_CHICKEN_ALTERNATIVES,
        title_required=(CHICKEN,)
    ),

    "ostropel-de-porc": rule(
        required=(
            PORK, TOMATO, GARLIC
        ),
        forbidden=NO_PORK_ALTERNATIVES,
        optional=STEW,
        title_required=(PORK,)
    ),

    "ostropel-de-porc-cu-piure": rule(
        required=(
            PORK, TOMATO, GARLIC,
            MASHED_POTATOES
        ),
        forbidden=NO_PORK_ALTERNATIVES,
        title_required=(PORK,)
    ),

    "tocanita-de-porc-cu-orez": rule(
        required=(PORK, STEW, RICE),
        forbidden=NO_PORK_ALTERNATIVES,
        title_required=(STEW,)
    ),

    "mazare-cu-carne-de-porc": rule(
        required=(PORK, PEAS),
        forbidden=NO_PORK_ALTERNATIVES,
        optional=STEW,
        title_required=(PEAS,)
    ),

    "cotlet-cu-cartofi-la-ninja": rule(
        required=(
            PORK_CHOP, POTATOES
        ),
        forbidden=NO_PORK_ALTERNATIVES,
        optional=GRILLED,
        title_required=(PORK_CHOP,)
    ),

    "cotlet-cu-legume-in-sos-de-soia": rule(
        required=(
            PORK_CHOP,
            VEGETABLES,
            SOY_SAUCE
        ),
        forbidden=NO_PORK_ALTERNATIVES,
        title_required=(PORK_CHOP,)
    ),

    "fasii-de-porc-cu-noodles": rule(
        required=(PORK, NOODLES),
        forbidden=NO_PORK_ALTERNATIVES,
        title_required=(NOODLES,)
    ),

    "chiftelute-cu-sos-si-orez": rule(
        required=(
            MEATBALLS, RICE, SAUCE
        ),
        forbidden=SEAFOOD + VEGETARIAN,
        optional=TOMATO,
        title_required=(MEATBALLS,)
    ),

    "musaca-de-cartofi": rule(
        required=(
            ("moussaka", "musaca", "mousaka"),
            POTATOES,
            (
                "minced meat",
                "ground meat",
                "ground beef",
                "carne tocata"
            )
        ),
        forbidden=VEGETARIAN + (
            "eggplant only",
        ),
        title_required=(
            ("moussaka", "musaca", "mousaka"),
        )
    ),

    "crispy-de-pui-cu-cartofi": rule(
        required=(
            CHICKEN, POTATOES, CRISPY
        ),
        forbidden=NO_CHICKEN_ALTERNATIVES,
        optional=FRIED,
        title_required=(CHICKEN,)
    ),

    "wrap-cu-pui-la-gratar": rule(
        required=(
            CHICKEN, WRAP, GRILLED
        ),
        forbidden=NO_CHICKEN_ALTERNATIVES,
        title_required=(WRAP,)
    ),

    "tocanita-de-cartofi-cu-porc": rule(
        required=(
            PORK, POTATOES, STEW
        ),
        forbidden=NO_PORK_ALTERNATIVES,
        title_required=(STEW,)
    ),

    "cotlet-de-porc-la-gratar": rule(
        required=(PORK_CHOP, GRILLED),
        forbidden=NO_PORK_ALTERNATIVES,
        title_required=(PORK_CHOP,)
    ),

    "chiftelute-marinate": rule(
        required=(
            MEATBALLS, TOMATO, SAUCE
        ),
        forbidden=SEAFOOD + VEGETARIAN,
        title_required=(MEATBALLS,)
    ),

    "shaorma-de-casa-cu-pui": rule(
        required=(CHICKEN, SHAWARMA),
        forbidden=NO_CHICKEN_ALTERNATIVES,
        title_required=(SHAWARMA,)
    ),

    "somon-la-cuptor": rule(
        required=(SALMON, BAKED),
        forbidden=(
            CHICKEN + BEEF + PORK +
            LAMB + TROUT
        ),
        title_required=(SALMON,)
    ),

    "pastrav-la-cuptor": rule(
        required=(TROUT, BAKED),
        forbidden=(
            CHICKEN + BEEF + PORK +
            SALMON
        ),
        title_required=(TROUT,)
    ),

    "pastrav-la-gratar": rule(
        required=(TROUT, GRILLED),
        forbidden=(
            CHICKEN + BEEF + PORK +
            SALMON
        ),
        title_required=(TROUT,)
    ),

    "ostropel-de-pui": rule(
        required=(
            CHICKEN, TOMATO, GARLIC
        ),
        forbidden=NO_CHICKEN_ALTERNATIVES,
        optional=STEW,
        title_required=(CHICKEN,)
    ),

    "pizza": rule(
        required=(("pizza",),),
        forbidden=(
            "pizza box",
            "pizza dough",
            "frozen pizza packaging"
        ),
        title_required=(("pizza",),)
    ),

    "snitel-de-pui": rule(
        required=(CHICKEN, CRISPY),
        forbidden=NO_CHICKEN_ALTERNATIVES,
        title_required=(CHICKEN,)
    ),

    "supa-crema-de-usturoi": rule(
        required=(
            SOUP, GARLIC, CREAMY
        ),
        forbidden=(
            "onion soup",
            "french onion soup",
            "tomato soup",
            "mushroom soup",
            "pumpkin soup",
            "supa de ceapa",
            "supa de rosii"
        ),
        title_required=(GARLIC,)
    ),

    "coaste-de-porc-la-ninja": rule(
        required=(PORK_RIBS,),
        forbidden=(
            CHICKEN + BEEF + SEAFOOD +
            LAMB + VEGETARIAN
        ),
        optional=GRILLED + BAKED,
        title_required=(PORK_RIBS,)
    ),

    "coaste-de-porc-la-cuptor": rule(
        required=(PORK_RIBS, BAKED),
        forbidden=(
            CHICKEN + BEEF + SEAFOOD +
            LAMB + VEGETARIAN
        ),
        title_required=(PORK_RIBS,)
    ),

    "pomana-porcului": rule(
        required=(
            ("pomana porcului",),
            PORK
        ),
        forbidden=NO_PORK_ALTERNATIVES,
        title_required=(
            ("pomana porcului",),
        )
    ),

    "midii-in-sos-de-vin-alb": rule(
        required=(
            MUSSELS,
            (
                "white wine",
                "vin alb",
                "vin blanc",
                "vino blanco"
            )
        ),
        forbidden=(
            CHICKEN + BEEF + PORK +
            ("shrimp", "prawns")
        ),
        optional=GARLIC,
        title_required=(MUSSELS,)
    ),

    "supa-crema-de-ciuperci": rule(
        required=(
            SOUP,
            CREAMY,
            (
                "mushroom",
                "mushrooms",
                "ciuperci",
                "champignons"
            )
        ),
        forbidden=(
            "onion soup",
            "tomato soup",
            "pumpkin soup"
        ),
        title_required=(
            ("mushroom", "mushrooms",
             "ciuperci", "champignons"),
        )
    ),

    "pilaf-cu-aripioare-de-pui": rule(
        required=(
            RICE,
            (
                "chicken wings",
                "aripioare de pui",
                "ailes de poulet"
            )
        ),
        forbidden=NO_CHICKEN_ALTERNATIVES,
        title_required=(RICE,)
    ),

    "pulpe-de-pui-la-gratar": rule(
        required=(
            (
                "chicken thigh",
                "chicken thighs",
                "chicken legs",
                "pulpe de pui"
            ),
            GRILLED
        ),
        forbidden=NO_CHICKEN_ALTERNATIVES
    ),

    "pulpe-de-pui-la-cuptor": rule(
        required=(
            (
                "chicken thigh",
                "chicken thighs",
                "chicken legs",
                "pulpe de pui"
            ),
            BAKED
        ),
        forbidden=NO_CHICKEN_ALTERNATIVES
    )
}


# ==========================================
# ALIASURI CONTROLATE
# ==========================================

ALIASES = {

    "spaghete-bolognese":
        "paste-bolognese",

    "spaghetti-bolognese":
        "paste-bolognese",

    "paste-cu-sos-bolognese":
        "paste-bolognese",

    "shaorma-cu-pui":
        "shaorma-de-casa-cu-pui",

    "cotlet-de-porc-la-ninja":
        "cotlet-de-porc-la-gratar",

    "coaste-de-porc-la-air-fryer":
        "coaste-de-porc-la-ninja"

}


# ==========================================
# REZULTATE STANDARDIZATE
# ==========================================

def rejected(reason):

    return {
        "accepted": False,
        "bonus": 0,
        "reason": reason
    }


def accepted(bonus):

    return {
        "accepted": True,
        "bonus": bonus,
        "reason": "strict_rule_passed"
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

    key = ALIASES.get(key, key)

    title = normalize(title)

    description = normalize(description)

    categories = normalize(categories)

    primary_text = (
        title + " " + description
    )

    if not title:

        return rejected(
            "missing_image_title"
        )

    for term in GLOBAL_EXCLUSIONS:

        if contains(primary_text, term):

            return rejected(
                "excluded_content:" + term
            )

    selected_rule = RULES.get(key)

    # V2 - FAIL CLOSED
    #
    # Preparatele necunoscute nu sunt
    # acceptate automat.
    #
    # Raman in coada de generare AI.

    if selected_rule is None:

        return rejected(
            "unknown_dish_requires_ai_image"
        )

    # Verificam ingredientele incompatibile
    # in titlu si descriere.

    for term in selected_rule["forbidden"]:

        if contains(primary_text, term):

            return rejected(
                "incompatible:" + term
            )

    required = selected_rule["required"]

    # Toate conceptele esentiale trebuie
    # confirmate in titlu sau descriere.
    #
    # Categoriile Wikimedia nu pot suplini
    # ingredientele lipsa.

    for group in required:

        if not contains_any(
            primary_text,
            group
        ):

            return rejected(
                "missing_required:" + group[0]
            )

    # Cel putin un concept esential
    # trebuie confirmat in titlu.

    title_matches = sum(

        1 for group in required

        if contains_any(title, group)

    )

    if title_matches == 0:

        return rejected(
            "weak_image_title"
        )

    # Pentru anumite preparate impunem
    # identificarea exacta in titlu.

    for group in selected_rule[
        "title_required"
    ]:

        if not contains_any(title, group):

            return rejected(
                "missing_title_required:"
                + group[0]
            )

    # Scor suplimentar numai dupa ce
    # toate regulile obligatorii au trecut.

    bonus = 25 + title_matches * 15

    optional_matches = sum(

        1

        for term in selected_rule["optional"]

        if contains(primary_text, term)

    )

    bonus += min(
        optional_matches * 4,
        20
    )

    # Categoriile pot adauga un bonus mic,
    # dar nu pot valida o imagine respinsa.

    category_matches = sum(

        1 for group in required

        if contains_any(categories, group)

    )

    bonus += min(
        category_matches * 2,
        10
    )

    return accepted(bonus)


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
            "Paste bolognese",
            "Spaghetti with sauce",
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
            "Vegetables",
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
            "Noodles cu pui si legume",
            "Chicken noodles with vegetables",
            "",
            True
        ),

        (
            "Noodles cu pui si legume",
            "Chicken noodles with shrimp",
            "Vegetables",
            False
        ),

        (
            "Supa crema de usturoi",
            "Creamy garlic soup",
            "",
            True
        ),

        (
            "Supa crema de usturoi",
            "French onion soup",
            "Garlic and cream",
            False
        ),

        (
            "Shaorma de casa cu pui",
            "Chicken shawarma",
            "",
            True
        ),

        (
            "Shaorma de casa cu pui",
            "Beef shawarma",
            "",
            False
        ),

        (
            "Chiftelute marinate",
            "Meatballs in tomato sauce",
            "",
            True
        ),

        (
            "Chiftelute marinate",
            "Fried meatballs",
            "",
            False
        ),

        (
            "Coaste de porc la Ninja",
            "Grilled pork ribs",
            "",
            True
        ),

        (
            "Coaste de porc la Ninja",
            "Grilled beef ribs",
            "",
            False
        ),

        (
            "Somon la cuptor",
            "Oven baked salmon",
            "",
            True
        ),

        (
            "Somon la cuptor",
            "Oven baked trout",
            "",
            False
        ),

        (
            "Pizza",
            "Pizza box packaging",
            "",
            False
        ),

        (
            "Pizza",
            "Freshly baked pizza",
            "",
            True
        ),

        (
            "Preparat necunoscut",
            "Delicious homemade food",
            "",
            False
        ),

        (
            "Pui teriyaki",
            "Raw chicken teriyaki",
            "",
            False
        ),

        (
            "Pui teriyaki",
            "Chicken teriyaki",
            "",
            True
        ),

        (
            "Spaghete bolognese",
            "Spaghetti bolognese",
            "",
            True
        ),

        (
            "Paste bolognese",
            "Vegan spaghetti bolognese",
            "",
            False
        ),

        (
            "Cotlet de porc la gratar",
            "Grilled beef cutlet",
            "",
            False
        ),

        (
            "Supa crema de ciuperci",
            "Creamy mushroom soup",
            "",
            True
        ),

        (
            "Midii in sos de vin alb",
            "Mussels in white wine",
            "",
            True
        ),

        (
            "Midii in sos de vin alb",
            "Shrimp in white wine",
            "",
            False
        ),

        (
            "Musaca de cartofi",
            "Potato moussaka",
            "Made with ground beef",
            True
        ),

        (
            "Musaca de cartofi",
            "Vegetarian potato moussaka",
            "",
            False
        ),

        (
            "Noodles cu pui si legume",
            "Chicken noodles",
            "",
            False
        ),

        (
            "Paste bolognese",
            "Spaghetti",
            "Bolognese sauce",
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

        success = (
            result["accepted"] == expected
        )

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
