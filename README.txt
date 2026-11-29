OtherHead
=========

A browser-based flirtation / dating sim game built with Flask. The player manages stats, preferences, and social dynamics while interacting with procedurally spawned women in a virtual room.


This game still has more things to fix than I have tokens for,so, if anyone, by any chance, decide to work on it please let me (ppsdcostacurta@gmail.com) know. Thanks.



Goals
-----
- Build an address book of women by successfully talking to them.
- Match the player's cup/ass preferences and pickup line styles for bonuses.
- Manage "tank" (arousal) and "character" (mental health) — avoid reaching 0 character.
- Learn new skills and positions through intimate encounters.
- Survive enemy encounters and benefit from bonus women types.

Core Logic & Flow
-----------------
1. Setup: Choose preferred cup size and ass type (affects matching rolls).
2. Room view: Up to 8 active women. Use "Turn" or "Masturbate" actions to advance time and trigger natural turnover.
3. Talk flow:
   - Normal women → Entry screen (stats + optional debug prefs block) → List of pickup lines → Pre/After result.
   - Special types trigger different paths (enemies may reduce stats; bonuses give size/tank effects).
4. Pickup resolution (react_to_pickup): Difficulty = perceived_grade + 2. Roll = 1d10 + (character//2) + size_bonus + style/pref matches. Outcomes: exit (reject), proceed, or open_sex.
5. Dynamic population (handle_dynamic_women): Maintains ≥6 active women; occasional exits + new spawns on certain turns. Names of previously seen women are excluded unless re-entry logic is implemented.
6. End states: Game over on character ≤ 0. Success measured by address_book size, skills/positions learned, and had_sex_count.

Chances & Balance
-----------------
- Base success is tuned so higher-grade women (up to 10) require good rolls + bonuses.
- Size (3–10) gives +0 to +3 on rolls.
- Style/pref matches add +1 or +2.
- Enemies (Gang, Cinderella, StrapOn, Dominatrix, Nympho) apply penalties; bonus types (Slave, Niner, Friend) give advantages.
- Natural turnover happens every 3–5 turns when >6 women present.

Implementation Notes
--------------------
- Main app: OtherHead.py (Flask routes for room, talk, setup, action, status; debug mode via -d/--debug).
- Core classes & spawn logic: game_classes.py (Player dataclass, spawn_w, react_to_pickup, enemy/bonus effects).
- Data: W_Profiles.json, PickupLines.json, Skills.txt, Positions.txt, WNames.txt.
- Frontend: Jinja2 templates (Tailwind CSS) + per-woman images served via static/images symlink.
- Debug: -d flag enables flash messages for flow tracing and shows the Preferences block in talk_entry.html.
- Run: python3 OtherHead.py [-d]

Subfolders
----------
- images/ — Woman portrait JPGs (named after the woman, e.g. Brooke.jpg). Symlinked from static/.
- screenshots/ — Development/playtest captures.
- static/ — CSS/JS assets + images symlink (now relative: ../images).
- templates/ — All Jinja2 HTML views (room.html, talk_*.html, player_setup.html, status.html, etc.).

