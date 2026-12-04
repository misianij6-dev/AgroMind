"""General, informational guidance per supported class (FR-021). Not a treatment prescription.

Keys are PlantVillage class folder names. Beans are not part of PlantVillage, so bean images are
out of scope for the initial disease model.
"""

GUIDANCE: dict[str, dict] = {
    "Corn_(maize)___Cercospora_leaf_spot Gray_leaf_spot": {
        "crop": "maize", "name": "Grey leaf spot", "healthy": False,
        "summary": "A fungal disease favoured by warm, humid weather and maize residue left in the field.",
        "actions": ["Rotate with non-cereal crops and manage infected residue.",
                    "Use tolerant varieties where available.",
                    "Ask an extension officer whether a registered fungicide is justified."],
    },
    "Corn_(maize)___Common_rust_": {
        "crop": "maize", "name": "Common rust", "healthy": False,
        "summary": "A fungal disease producing reddish-brown pustules on both leaf surfaces; spreads by wind.",
        "actions": ["Plant resistant or tolerant varieties.", "Avoid very late planting where rust is common.",
                    "Seek advice before using fungicides; they are rarely economic on grain maize."],
    },
    "Corn_(maize)___Northern_Leaf_Blight": {
        "crop": "maize", "name": "Northern leaf blight", "healthy": False,
        "summary": "A fungal disease causing long, cigar-shaped grey-green lesions; favoured by cool, wet weather.",
        "actions": ["Use resistant varieties.", "Rotate crops and bury or remove infected residue.",
                    "Consult an extension officer about fungicide timing in high-risk fields."],
    },
    "Corn_(maize)___healthy": {
        "crop": "maize", "name": "Healthy maize leaf", "healthy": True,
        "summary": "No disease pattern detected in this image.",
        "actions": ["Keep scouting regularly; check several plants across the field."],
    },
    "Potato___Early_blight": {
        "crop": "potatoes", "name": "Early blight", "healthy": False,
        "summary": "A fungal disease with dark concentric 'target' rings, usually on older leaves first.",
        "actions": ["Maintain balanced nutrition; stressed plants are more susceptible.",
                    "Rotate crops and remove volunteer plants.", "Seek advice on registered fungicides if spreading."],
    },
    "Potato___Late_blight": {
        "crop": "potatoes", "name": "Late blight", "healthy": False,
        "summary": "A fast-spreading disease (Phytophthora infestans) in cool, wet weather that can destroy a crop "
                   "within days.",
        "actions": ["Act quickly: confirm with an extension officer.", "Use certified seed and resistant varieties.",
                    "Remove infected plants and avoid overhead irrigation late in the day."],
    },
    "Potato___healthy": {
        "crop": "potatoes", "name": "Healthy potato leaf", "healthy": True,
        "summary": "No disease pattern detected in this image.",
        "actions": ["Keep scouting, especially during cool and wet spells (late blight risk)."],
    },
    "Tomato___Bacterial_spot": {
        "crop": "tomatoes", "name": "Bacterial spot", "healthy": False,
        "summary": "A bacterial disease giving small dark water-soaked spots on leaves and fruit; spread by splashing water.",
        "actions": ["Use clean seed and transplants.", "Avoid working in wet plants and overhead irrigation.",
                    "Ask for advice on copper-based products and resistant varieties."],
    },
    "Tomato___Early_blight": {
        "crop": "tomatoes", "name": "Early blight", "healthy": False,
        "summary": "A fungal disease with concentric ring lesions, starting on lower leaves.",
        "actions": ["Remove lower infected leaves and mulch to reduce soil splash.", "Rotate crops.",
                    "Seek advice on registered fungicides."],
    },
    "Tomato___Late_blight": {
        "crop": "tomatoes", "name": "Late blight", "healthy": False,
        "summary": "A destructive disease in cool, humid weather causing large greasy dark lesions.",
        "actions": ["Confirm quickly with an extension officer.", "Remove and destroy infected plants.",
                    "Improve air flow and avoid wetting leaves."],
    },
    "Tomato___Leaf_Mold": {
        "crop": "tomatoes", "name": "Leaf mould", "healthy": False,
        "summary": "A fungal disease with yellow patches above and olive mould below leaves, mostly in humid greenhouses.",
        "actions": ["Ventilate to reduce humidity.", "Remove infected leaves.", "Use resistant varieties."],
    },
    "Tomato___Septoria_leaf_spot": {
        "crop": "tomatoes", "name": "Septoria leaf spot", "healthy": False,
        "summary": "Many small circular spots with dark borders and pale centres on lower leaves.",
        "actions": ["Remove infected leaves and plant debris.", "Avoid overhead watering.", "Rotate crops."],
    },
    "Tomato___Spider_mites Two-spotted_spider_mite": {
        "crop": "tomatoes", "name": "Spider mites", "healthy": False,
        "summary": "Tiny mites cause fine yellow stippling and webbing, worse in hot dry conditions.",
        "actions": ["Check leaf undersides with a hand lens.", "Reduce dust and water stress.",
                    "Ask for advice on suitable miticides or biological control."],
    },
    "Tomato___Target_Spot": {
        "crop": "tomatoes", "name": "Target spot", "healthy": False,
        "summary": "A fungal disease with brown lesions showing concentric rings on leaves and fruit.",
        "actions": ["Improve air circulation.", "Remove crop debris.", "Seek advice on fungicides."],
    },
    "Tomato___Tomato_Yellow_Leaf_Curl_Virus": {
        "crop": "tomatoes", "name": "Tomato yellow leaf curl virus", "healthy": False,
        "summary": "A virus spread by whiteflies causing upward leaf curling, yellowing and stunting.",
        "actions": ["Control whiteflies and remove infected plants.", "Use resistant varieties and insect-proof nurseries.",
                    "Virus diseases cannot be cured with sprays."],
    },
    "Tomato___Tomato_mosaic_virus": {
        "crop": "tomatoes", "name": "Tomato mosaic virus", "healthy": False,
        "summary": "A virus causing light/dark green mottling; spreads on hands, tools and seed.",
        "actions": ["Remove infected plants.", "Wash hands and disinfect tools.", "Use certified seed."],
    },
    "Tomato___healthy": {
        "crop": "tomatoes", "name": "Healthy tomato leaf", "healthy": True,
        "summary": "No disease pattern detected in this image.",
        "actions": ["Keep scouting regularly."],
    },
}

DISCLAIMER = ("This is an AI-assisted prediction, not a diagnosis. Confirm with a qualified agricultural officer "
              "before making costly decisions, especially when the confidence is low.")


def crop_of(class_name: str) -> str | None:
    g = GUIDANCE.get(class_name)
    if g:
        return g["crop"]
    low = class_name.lower()
    for key, crop in (("corn", "maize"), ("maize", "maize"), ("potato", "potatoes"), ("tomato", "tomatoes"),
                      ("bean", "beans")):
        if low.startswith(key):
            return crop
    return None
