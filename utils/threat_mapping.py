# Centralized Threat Mapping for Wildlife Detection

HIGH_RISK = [
  "Lion", "Tiger", "Leopard", "Cheetah", "Jaguar", "Lynx",
  "Bear", "Polar-bear", "Crocodile", "Rhinoceros",
  "Elephant", "Hippopotamus", "Snake", "Poacher"
]

MEDIUM_RISK = [
  "Deer", "Monkey", "Pig", "Goat", "Sheep", "Horse",
  "Zebra", "Giraffe", "Kangaroo", "Camel", "Bull",
  "Cattle", "Mule", "Ostrich"
]

LOW_RISK = [
  "Chicken", "Duck", "Goose", "Turkey", "Sparrow", "Magpie",
  "Owl", "Eagle", "Woodpecker", "Swan",
  "Rabbit", "Mouse", "Squirrel", "Hamster", "Hedgehog",
  "Cat", "Dog", "Koala", "Panda", "Otter", "Raccoon",
  "Turtle", "Tortoise", "Sea-turtle",
  "Whale", "Seal", "Sea-lion", "Penguin",
  "Lizard", "Scorpion", "Tick", "Jellyfish", "Ladybug"
]

def get_threat_level(class_name):
    """
    Determines the threat level based on the class name.
    """
    if not class_name:
        return "Medium"
    
    # Normalize for comparison
    name_check = class_name.strip().lower()
    
    # Check High Risk
    for animal in HIGH_RISK:
        if animal.lower() == name_check:
            return "High"
            
    # Check Medium Risk
    for animal in MEDIUM_RISK:
        if animal.lower() == name_check:
            return "Medium"
            
    # Check Low Risk
    for animal in LOW_RISK:
        if animal.lower() == name_check:
            return "Low"
            
    # Fallback / Default
    return "Medium"
