PROFILES = {
    "Elephant": {
        "active_hours": [17,18,19,20,21,4,5,6],
        "risk_note": "Can destroy entire field in one visit",
        "deterrent": "Chili smoke barriers, beehive fences",
        "typical_group": "Herds of 5-50",
        "alert_seconds": 20
    },
    "Wild_boar": {
        "active_hours": [21,22,23,0,1,2,3],
        "risk_note": "Root damage destroys crops underground",
        "deterrent": "Motion-activated lights",
        "typical_group": "Sounders of 2-20",
        "alert_seconds": 15
    },
    "Lion": {
        "active_hours": [19,20,21,22,23,0,4,5],
        "risk_note": "Livestock threat, dangerous to humans",
        "deterrent": "Bright floodlights, loud sirens",
        "typical_group": "Solitary or pairs",
        "alert_seconds": 10
    },
    "Leopard": {
        "active_hours": [20,21,22,23,0,1,2],
        "risk_note": "Silent stalker, attacks livestock",
        "deterrent": "Motion lights, guard dogs",
        "typical_group": "Solitary",
        "alert_seconds": 10
    },
    "Monkey": {
        "active_hours": [6,7,8,9,15,16,17,18],
        "risk_note": "Daytime crop raider in groups",
        "deterrent": "Scarecrows with reflective strips",
        "typical_group": "Troops of 10-50",
        "alert_seconds": 30
    },
    "Deer": {
        "active_hours": [5,6,17,18,19,20],
        "risk_note": "Dawn/dusk grazer, causes moderate crop loss",
        "deterrent": "Mesh fencing, motion sprinklers",
        "typical_group": "2-10",
        "alert_seconds": 60
    }
}

def get_profile(animal_name: str) -> dict:
    return PROFILES.get(animal_name, {
        "active_hours": list(range(24)),
        "risk_note": "Monitor and assess",
        "deterrent": "Standard perimeter check",
        "typical_group": "Unknown",
        "alert_seconds": 60
    })

def is_off_schedule(animal_name: str, hour: int) -> bool:
    """Returns True if detected outside typical activity hours — higher real threat."""
    profile = get_profile(animal_name)
    return hour not in profile.get("active_hours", list(range(24)))
