#!/usr/bin/env python3
"""
OtherHead - app9.py
All fixes + Enemy/Bonus effects + structured pickup lines with icons
"""

from flask import Flask, render_template, request, redirect, url_for, session, flash
import json
import random
import argparse
from game_classes import Player, spawn_w, react_to_pickup, PICKUP_LINES

app = Flask(__name__)
app.secret_key = "***"

DEBUG_MODE = False

try:
    with open("W_Profiles.json", encoding="utf-8") as f:
        PROFILES = {p["name"]: p for p in json.load(f)["profiles"]}
except Exception:
    PROFILES = {}


def get_game():
    """Create game state only once."""
    if "game" not in session:
        player = Player()
        women = []
        used_names = set()

        def add_unique(is_enemy=False, is_bonus=False):
            w = spawn_w(is_enemy=is_enemy, is_bonus=is_bonus, exclude_names=used_names)
            used_names.add(w["name"])
            women.append(w)

        for _ in range(6):
            add_unique()
        for _ in range(2):
            add_unique(is_enemy=True)
        add_unique(is_bonus=True)

        session["game"] = {
            "player": player.to_dict(),
            "women": women,
            "turn_count": 0
        }
    return session["game"]


def save_game(game):
    session["game"] = game
    session.modified = True


# TO DO: a woman, for example Brooke (or w_id=W9719) is spawned as w_type Normal, grade 8, other stats and prefs; she leaves the room; does the same Brooke re-enters the room or now Brooke may be an Enemy ?
# Answer: No, the same Brooke (name + original w_id/stats/prefs) will never re-enter. spawn_w() always draws a fresh random name from WNames, a new random w_id (W####), fresh grade/cup/ass/perceived_grade/prefs, and sets type based on the is_enemy/is_bonus flags. handle_dynamic_women() maintains all_names = {w["name"] for w in women} (includes exited women). New spawns always pass exclude_names=all_names, and the if new_w["name"] not in all_names guard prevents duplicates. Once Brooke leaves (exited=True), her name stays in all_names forever → she is permanently excluded. Dynamic spawns call spawn_w() with no flags → always type="normal". The 2 enemies + 1 bonus are only created at initial game setup (get_game() and /setup). Result: Brooke is gone for good. Any new entrant is a completely different woman (new name, new w_id, normal type, fresh random stats).

# Implementation solution for same Brooke (from address_book) to return:
# 1. Change all_names to active_names = {w["name"] for w in women if not w.get("exited", False)} so only currently present women are excluded.
# 2. Maintain a seen_names set (or derive from player.address_book.keys() + historical) but allow re-spawn for names that exist in player.address_book.
# 3. In spawn_w or post-spawn, if the chosen name matches an address_book entry and is currently exited, reuse/restore her original w dict (or w_id) instead of generating fresh stats/prefs/type; set exited=False.
# 4. Update handle_dynamic_women + get_game/setup to pass player.address_book to spawn logic and check for re-entry eligibility.
# 5. Optionally persist full woman state in address_book on first meet so exact Brooke (grade 8, prefs, etc.) returns unchanged.


def handle_dynamic_women(game):
    """Only called on Turn action. Keep room populated."""
    women = game["women"]
    turn = game.get("turn_count", 0)

    active = [w for w in women if not w.get("exited", False)]
    all_names = {w["name"] for w in women}

    # Always try to keep at least 6 women
    if len(active) < 6:
        new_w = spawn_w(exclude_names=all_names)
        if new_w["name"] not in all_names:
            women.append(new_w)
            flash(f"{new_w['name']} enters the room.", "info")

    # Occasional natural turnover (less aggressive)
    if turn > 0 and turn % random.choice([3, 4, 5]) == 0:
        if len(active) > 6 and active:
            leaving = random.choice(active)
            leaving["exited"] = True
            flash(f"{leaving['name']} leaves the room.", "info")

        if len(active) < 8:
            new_w = spawn_w(exclude_names=all_names)
            if new_w["name"] not in all_names:
                women.append(new_w)
                flash(f"{new_w['name']} enters the room.", "info")

    game["women"] = women
    return game


@app.route("/")
def room():
    game = get_game()
    player = Player(**game["player"])

    # Force setup if preferences not chosen yet
    if player.pref_cup is None or player.pref_ass is None:
        return redirect(url_for("setup"))

    game_over = player.character <= 0
    active_women = [w for w in game["women"] if not w.get("exited", False)][:8]

    numbered_women = []
    for w in active_women:
        w_copy = w.copy()
        w_copy["label"] = w["name"]
        w_copy["has_had_sex"] = (
            w.get("has_had_sex", False)
            or (w["id"] in player.address_book and player.address_book[w["id"]].get("has_had_sex", False))
        )
        numbered_women.append(w_copy)

    return render_template(
        "room.html",
        player=player,
        women=numbered_women,
        turn=game.get("turn_count", 0),
        game_over=game_over
    )


@app.route("/talk/<w_id>", methods=["GET", "POST"])
def talk(w_id):
    game = get_game()
    player = Player(**game["player"])
    women = game["women"]

    w = next((x for x in women if x["id"] == w_id), None)
    if not w:
        return redirect(url_for("room"))

    # Helper
    def has_sex_with(w):
        return (
            w.get("has_had_sex", False)
            or (w["id"] in player.address_book and player.address_book[w["id"]].get("has_had_sex", False))
        )

    has_had_sex = has_sex_with(w)
    if DEBUG_MODE:
        flash(f"[DEBUG talk] w_id={w_id} has_had_sex={has_had_sex} mode={request.args.get('mode')} method={request.method}")

    # Non-normal women show Entry first; Talk button leads directly to After

    # ---------- Normal women ----------
    used_key = f"used_lines_{w_id}"
    used_lines = session.get(used_key, [])

    if request.method == "POST":
        line_text = request.form.get("line")
        if line_text:
            used_lines.append(line_text)
            session[used_key] = used_lines

            line_style = line_text.split()[0].lower() if line_text else None
            reaction = react_to_pickup(
                w,
                player.character,
                player_size=player.size,          # ← new parameter
                line_style=line_style,
                pref_cup=player.pref_cup,
                pref_ass=player.pref_ass
            )

            if reaction == "exit":
                w["exited"] = True
                game["player"] = player.to_dict()
                save_game(game)
                if DEBUG_MODE:
                    flash("[DEBUG talk] -> After (reject)")
                return render_template("talk_after.html", w=w, player=player, rejected=True)

            else:  # proceed or open_sex (both count as accept)
                flash(f"{w['name']} smiles and waits for more...", "info")
                if DEBUG_MODE:
                    flash("[DEBUG talk] -> Pre (accept)")
                return render_template("talk_pre.html", w=w, player=player, has_had_sex=False)

    # Build available lines
    available = [l for l in PICKUP_LINES if l["text"] not in used_lines]
    if not available:
        available = PICKUP_LINES[:]
        session[used_key] = []

    # Decide which template to show
    if has_had_sex:
        if DEBUG_MODE:
            flash("[DEBUG talk] -> After (has_had_sex=True)")
        if getattr(player, 'last_learned', None):
            kind, item = player.last_learned
            flash(f"You learned a new {kind}: {item}", "success")
        had_bonus = getattr(player, 'last_bonus', False)
        return render_template("talk_after.html", w=w, player=player, has_had_sex=True, had_bonus=had_bonus)

    if request.args.get("mode") == "complete":
        if DEBUG_MODE:
            flash("[DEBUG talk] -> After via mode=complete")
        player.have_sex(w)
        w["exited"] = True
        if getattr(player, 'last_learned', None):
            kind, item = player.last_learned
            flash(f"You learned a new {kind}: {item}", "success")
        # Thumbs up if player set preferences (pragmatic bonus)
        had_bonus = bool(getattr(player, 'pref_cup', None) or getattr(player, 'pref_ass', None))
        flash(f"You had an intimate moment with {w['name']}.", "success")
        game["player"] = player.to_dict()
        save_game(game)
        return render_template("talk_after.html", w=w, player=player, has_had_sex=True, had_bonus=had_bonus)

    if request.args.get("mode") == "list":
        if DEBUG_MODE:
            flash("[DEBUG talk] -> List")
        # End of turn when starting conversation
        game["turn_count"] = game.get("turn_count", 0) + 1
        game = handle_dynamic_women(game)
        return render_template("talk_list.html", w=w, player=player, lines=available, has_had_sex=False)

    # Default: show Entry first (full image + stats), user clicks Talk → List
    if DEBUG_MODE:
        flash("[DEBUG talk] -> Entry (default/fallback)")
    return render_template("talk_entry.html", w=w, player=player, has_had_sex=False, debug=DEBUG_MODE)


@app.route("/status")
def status():
    game = get_game()
    player = Player(**game["player"])

    address_book = []
    for wid, data in player.address_book.items():
        address_book.append({
            "name": data.get("name", wid),
            "original_grade": data.get("original_grade"),
            "perceived_grade": data.get("perceived_grade"),
            "type": data.get("type", "normal"),
            "hits": data.get("hits", 0),
            "has_had_sex": data.get("has_had_sex", False),
            "had_sex_count": data.get("had_sex_count", 0),
            "cup": data.get("cup"),
            "ass": data.get("ass"),
            "type": data.get("type", "normal")
        })

    return render_template("status.html", player=player, address_book=address_book)


@app.route("/action/<action>")
def action(action):
    game = get_game()
    player = Player(**game["player"])

    if action == "turn":
        player.advance_turn()
        game["turn_count"] = game.get("turn_count", 0) + 1
        game = handle_dynamic_women(game)
        flash("Time passes...", "info")
    elif action == "masturbate":
        player.masturbate()
        game["turn_count"] = game.get("turn_count", 0) + 1
        game = handle_dynamic_women(game)
        flash("You take a moment for yourself. Turn ends.", "info")

    # Game Over check after any end-of-turn action
    game_over = player.character <= 0
    if game_over:
        flash("GAME OVER - Your character has reached zero.", "error")
    elif action == "save":
        flash("Game saved (session only).", "success")
    elif action == "load":
        flash("Load not fully implemented yet.", "warning")
    elif action == "new":
        session.pop("game", None)
        return redirect(url_for("setup"))

    game["player"] = player.to_dict()
    save_game(game)
    return redirect(url_for("room"))


@app.route("/setup", methods=["GET", "POST"])
def setup():
    if request.method == "POST":
        pref_cup = request.form.get("pref_cup")
        pref_ass = int(request.form.get("pref_ass"))

        player = Player(pref_cup=pref_cup, pref_ass=pref_ass)
        women = []
        used_names = set()

        def add_unique(is_enemy=False, is_bonus=False):
            w = spawn_w(is_enemy=is_enemy, is_bonus=is_bonus, exclude_names=used_names)
            used_names.add(w["name"])
            women.append(w)

        for _ in range(6):
            add_unique()
        for _ in range(2):
            add_unique(is_enemy=True)
        add_unique(is_bonus=True)

        session["game"] = {
            "player": player.to_dict(),
            "women": women,
            "turn_count": 0
        }
        flash("Preferences saved. New game started.", "success")
        return redirect(url_for("room"))

    return render_template("player_setup.html")


@app.route("/complete_choices/<w_id>", methods=["POST"])
def complete_choices(w_id):
    game = get_game()
    player = Player(**game["player"])
    women = game["women"]

    w = next((x for x in women if x["id"] == w_id), None)
    if not w:
        return redirect(url_for("room"))

    position = request.form.get("position")
    skill = request.form.get("skill")
    girth = request.form.get("girth")

    # Convert girth to size for matching (0=thin/long, 2=thick/short)
    size = int(girth) if girth else None

    player.have_sex(w, skill=skill, position=position, size=size)
    w["exited"] = True

    game["turn_count"] = game.get("turn_count", 0) + 1
    game = handle_dynamic_women(game)

    if getattr(player, 'last_learned', None):
        kind, item = player.last_learned
        flash(f"You learned a new {kind}: {item}", "success")

    had_bonus = getattr(player, 'last_bonus', False)
    flash(f"You had an intimate moment with {w['name']}.", "success")
    game["player"] = player.to_dict()
    save_game(game)

    return render_template("talk_after.html", w=w, player=player, has_had_sex=True, had_bonus=had_bonus)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument('-d', '--debug', '--d', action='store_true', help='Enable debug mode')
    args = parser.parse_args()
    DEBUG_MODE = args.debug
    app.run(debug=DEBUG_MODE, port=5000)
