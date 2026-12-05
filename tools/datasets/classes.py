BACKGROUND = "unlabelled"

TARGET_CLASSES = [BACKGROUND, "baby_cry", "glass_breaking", "siren", "water_leak"]

ESC50_MAP = {
    "crying_baby": "baby_cry",
    "glass_breaking": "glass_breaking",
    "siren": "siren",
    "water_drops": "water_leak",
    "pouring_water": "water_leak",
}

US8K_MAP = {
    "siren": "siren",
}

ESC50_SPLIT = {1: "train", 2: "train", 3: "train", 4: "val", 5: "test"}

US8K_SPLIT = {9: "val", 10: "test"}


def esc50_label(category):
    return ESC50_MAP.get(category, BACKGROUND)


def us8k_label(category):
    return US8K_MAP.get(category, BACKGROUND)


def esc50_split(fold):
    return ESC50_SPLIT[int(fold)]


def us8k_split(fold):
    return US8K_SPLIT.get(int(fold), "train")
