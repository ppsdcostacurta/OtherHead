#!/usr/bin/env python3
"""
OtherHead - game_classes.py
Balanced version (Option B) + Size influences pickup success
"""

import random
import json
from dataclasses import dataclass, field, asdict
from typing import List, Dict, Any, Optional, Set


# ============================================================
# Constants
# ============================================================
CUP_MOD = {"A": -1, "B": 0, "C": 0, "D": 1, "DD": -1}
ENEMY_TYPES = ["Gang", "Cinderella", "StrapOn", "Dominatrix", "Nympho"]
BONUS_TYPES = ["Slave", "Niner", "Friend"]


# ============================================================
# Player
# ============================================================
@dataclass
class Player:
    size: int = 3
    tank: int = 0
    tank_max: int = 10
    character: int = 5
    skills: List[Dict[str, str]] = field(default_factory=list)
    positions: List[Dict[str, str]] = field(default_factory=list)
    address_book: Dict[str, dict] = field(default_factory=dict)
    tank_full_turns: int = 0
    masturbate_count: int = 0
    turn_count: int = 0
    has_had_sex: bool = False
    last_learned: tuple = None
    last_bonus: bool = False
    pref_cup: str = None
    pref_ass: int = None

    def advance_turn(self):
        self.turn_count += 1
        self.tank = min(self.tank_max, self.tank + 1)

        # Critical Tank pressure
        if self.tank >= self.tank_max:
            self.character -= 1
            print(">>> Tank critical (10/10): Character -1")

        if self.character <= 0:
            print(">>> GAME OVER")

    def masturbate(self):
        # Stronger relief
        self.tank = max(0, self.tank - 4)
        self.masturbate_count += 1

        # Penalty every 4 masturbations
        if self.masturbate_count >= 4:
            self.character -= 1
            self.masturbate_count = 0
            print(">>> Masturbate penalty: Character -1")

        self.turn_count += 1

        if self.character <= 0:
            print(">>> GAME OVER")

    # ---- Enemy / Bonus effects ----
    def raped(self):
        """Gang"""
        self.tank = min(self.tank_max, self.tank + 3)
        self.character -= 2
        print(">>> Gang effect: Tank +3, Character -2")

    def robbed(self):
        """Cinderella"""
        self.character -= 2
        print(">>> Cinderella effect: Character -2")

    def fucked(self):
        """StrapOn"""
        self.character -= 1
        self.size = max(1, self.size - 1)
        print(">>> StrapOn effect: Character -1, Size -1")

    def milked(self):
        """Dominatrix or Nympho"""
        self.tank = 0
        self.character -= 1
        print(">>> Dominatrix/Nympho effect: Tank emptied, Character -1")

    def slaved(self):
        """Slave"""
        self.tank = 0
        if self.size < 10:
            self.size += 1
        print(">>> Slave effect: Tank emptied, Size +1 (max 10)")

    def benefit(self):
        """Niner or Friend"""
        self.tank = max(0, self.tank - 2)
        self.character += 1
        print(">>> Niner/Friend effect: Tank -2, Character +1")

    def learn(self, item: str, is_skill: bool):
        target_list = self.skills if is_skill else self.positions
        existing = next((x for x in target_list if x["name"] == item), None)
        if existing:
            existing["level"] = "expert"
        else:
            target_list.append({"name": item, "level": "normal"})

    def have_sex(self, w: dict, skill: str = None, position: str = None, size: int = None):
        # Base rewards
        self.tank = 0
        self.character += 1
        w["has_had_sex"] = True

        # Preference matching bonus
        bonus = 0
        if skill and skill == w.get("skill_pref"):
            bonus += 1
        if position and position == w.get("position_pref"):
            bonus += 1
        if size is not None and size == w.get("size_pref"):
            bonus += 1

        if bonus > 0:
            self.character += bonus
            self.last_bonus = True
            print(f"[DEBUG] Preference match! +{bonus} Character")
        else:
            self.last_bonus = False

        # First time learning
        woman_had_sex = (
            w.get("has_had_sex", False)
            or (w["id"] in self.address_book and self.address_book[w["id"]].get("has_had_sex", False))
        )

        # Learn every time (user request)
        if random.choice([True, False]):
            item = random.choice(SKILLS)
            self.learn(item, is_skill=True)
            self.last_learned = ("skill", item)
        else:
            item = random.choice(POSITIONS)
            self.learn(item, is_skill=False)
            self.last_learned = ("position", item)
        print(f"[DEBUG] Learned: {self.last_learned}")

        self.has_had_sex = True

        # Enemy / Bonus effects
        w_type = w.get("type", "normal")
        if w_type == "Gang":
            self.raped()
        elif w_type == "Cinderella":
            self.robbed()
        elif w_type == "StrapOn":
            self.fucked()
        elif w_type in ("Dominatrix", "Nympho"):
            self.milked()
        elif w_type == "Slave":
            self.slaved()
        elif w_type in ("Niner", "Friend"):
            self.benefit()

        # Address book
        w_id = w["id"]
        existing = self.address_book.get(w_id, {})
        new_count = existing.get("had_sex_count", 0) + 1
        print(f"[DEBUG have_sex] had_sex_count for {w_id} = {new_count}")

        self.address_book[w_id] = {
            "name": w["name"],
            "original_grade": w.get("original_grade"),
            "perceived_grade": w.get("perceived_grade"),
            "cup": w.get("cup"),
            "ass": w.get("ass"),
            "type": w_type,
            "hits": existing.get("hits", 0) + 1,
            "has_had_sex": True,
            "had_sex_count": new_count
        }

    def to_dict(self):
        return asdict(self)


# ============================================================
# Spawn & Reaction
# ============================================================
def spawn_w(is_enemy: bool = False, is_bonus: bool = False,
            exclude_names: Optional[Set[str]] = None) -> dict:
    exclude_names = exclude_names or set()
    for _ in range(60):
        name = random.choice(WNAMES)
        if name in exclude_names:
            continue
        w_id = f"W{random.randint(1000, 9999)}"
        original_grade = random.randint(3, 10)
        cup = random.choice(list(CUP_MOD.keys()))
        ass = random.choice([-1, 0, 1])
        perceived = original_grade + random.choice([-1, 0, 1])
        w_type = "normal"
        if is_enemy:
            w_type = random.choice(ENEMY_TYPES)
        elif is_bonus:
            w_type = random.choice(BONUS_TYPES)

        profile = PROFILES.get(name, {})
        return {
            "id": w_id,
            "name": name,
            "original_grade": original_grade,
            "cup": cup,
            "ass": ass,
            "total_original": original_grade + CUP_MOD[cup] + ass,
            "perceived_grade": perceived,
            "hits": 0,
            "met": False,
            "type": w_type,
            "line_pref": profile.get("line_pref", random.choice(["cheesy", "funny", "pushy"])),
            "size_pref": profile.get("size_pref", "balanced"),
            "skill_pref": profile.get("skill_pref", random.choice(SKILLS)),
            "position_pref": profile.get("position_pref", random.choice(POSITIONS)),
            "exited": False
        }
    return spawn_w(is_enemy=is_enemy, is_bonus=is_bonus, exclude_names=set())


def react_to_pickup(w: dict, player_char: int, player_size: int = 3,
                    line_style: str = None, pref_cup: str = None, pref_ass: int = None) -> str:
    """
    Balanced reaction with Size influence.
    Higher Size makes high-grade women easier.
    """
    grade = w.get("perceived_grade", 5)

    # Base difficulty
    difficulty = grade + 2                          # 5 to 12

    # Player roll
    roll = random.randint(1, 10) + (player_char // 2)

    # Size advantage (important for high grade women)
    # Size 3 = +0, Size 5 = +1, Size 7 = +2, Size 9+ = +3
    size_bonus = max(0, (player_size - 3) // 2)
    roll += size_bonus

    # Style match
    if line_style and line_style == w.get("line_pref"):
        roll += 2

    # Preference matches
    if pref_cup and pref_cup == w.get("cup"):
        roll += 1
    if pref_ass is not None and pref_ass == w.get("ass"):
        roll += 1

    print(f"[DEBUG react] grade={grade} difficulty={difficulty} roll={roll} size_bonus={size_bonus}")

    if roll >= difficulty + 3:
        result = "open_sex"
    elif roll >= difficulty:
        result = "proceed"
    else:
        result = "exit"

    print(f"[DEBUG react] → {result}")
    return result


# ============================================================
# Loaders
# ============================================================
def load_list(path: str, fallback: list) -> list:
    items = []
    try:
        with open(path, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    items.append(line)
    except FileNotFoundError:
        items = fallback
    return items


def load_names_from_profiles(path: str = "W_Profiles.json") -> list:
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        names = [p["name"] for p in data.get("profiles", [])]
        if names:
            return names
    except Exception:
        pass
    return ["Ava", "Bella", "Chloe", "Emma", "Olivia", "Sophia", "Mia",
            "Isabella", "Charlotte", "Amelia", "Camila", "Delilah", "Diana", "Fiona", "Flora"]


def load_pickup_lines(path: str = "PickupLines.json") -> list:
    fallback = [
        {"text": "Did it hurt when you fell from heaven?", "style": "cheesy"},
        {"text": "Are you from Tennessee? Because you're the only ten I see.", "style": "cheesy"},
        {"text": "Is your name Google? Because you have everything I'm searching for.", "style": "funny"},
        {"text": "Do you have a map? I keep getting lost in your eyes.", "style": "cheesy"},
        {"text": "If you were a vegetable, you'd be a cute-cumber.", "style": "funny"},
        {"text": "I'm not a photographer, but I can picture us together.", "style": "pushy"},
    ]
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
            if isinstance(data, list) and data and isinstance(data[0], dict) and "text" in data[0]:
                return data
    except Exception:
        pass
    return fallback


def load_profiles(path: str = "W_Profiles.json") -> dict:
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        return {p["name"]: p for p in data.get("profiles", [])}
    except Exception:
        return {}


# Module-level data
WNAMES = load_names_from_profiles()
SKILLS = load_list("Skills.txt", ["Fellatio", "Cunnilingus", "Sixty-Nine", "Anilingus", "Handjob"])
POSITIONS = load_list("Positions.txt", ["Missionary", "Doggystyle", "Prone", "Spooning", "Woman on top"])
PICKUP_LINES = load_pickup_lines()
PROFILES = load_profiles()
