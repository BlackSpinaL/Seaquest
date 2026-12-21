import random
from config import (
    GRID_ROWS, GRID_COLS, MAX_OXYGEN, MAX_DIVERS, INITIAL_LIVES,
    ACTION_POINTS_PER_TURN, TORPEDO_RANGE, MAX_TURNS, TARGET_SCORE,
    POINTS_SHARK, POINTS_ENEMY_SUB, POINTS_DIVER_PICKUP,
    POINTS_DIVER_DELIVERY, POINTS_FULL_SQUAD_BONUS,
    PENALTY_DEATH, ENTITY_SHARK, ENTITY_ENEMY_SUB, ENTITY_DIVER
)

class SeaquestEngine:
    @staticmethod
    def init_game(num_players: int = 2) -> dict:
        players = []
        start_cols = [1, 5, 2, 4]
        for i in range(num_players):
            players.append({
                "id": i + 1,
                "name": f"Submarino {i + 1}",
                "row": 0,
                "col": start_cols[i % len(start_cols)],
                "facing": "RIGHT",
                "oxygen": MAX_OXYGEN,
                "divers": 0,
                "lives": INITIAL_LIVES,
                "score": 0,
                "ap": ACTION_POINTS_PER_TURN,
                "alive": True
            })

        grid = [[None for _ in range(GRID_COLS)] for _ in range(GRID_ROWS)]

        state = {
            "num_players": num_players,
            "players": players,
            "current_player_idx": 0,
            "turn_number": 1,
            "threat_level": 1,
            "grid": grid,
            "game_over": False,
            "win_reason": "",
            "feedback": {"type": "info", "msg": "🌊 Missão iniciada! Use as setas para mergulhar."},
            "logs": ["🌊 Missão iniciada! Faça 1.000 pts ou vença ao final de 15 rodadas."]
        }

        SeaquestEngine._spawn_entities(state, count=4)
        return state

    @staticmethod
    def set_feedback(state: dict, fb_type: str, message: str):
        state["feedback"] = {"type": fb_type, "msg": message}

    @staticmethod
    def log(state: dict, message: str):
        state["logs"].insert(0, f"[R{state['turn_number']}] {message}")
        state["logs"] = state["logs"][:15]

    @staticmethod
    def get_current_player(state: dict) -> dict:
        return state["players"][state["current_player_idx"]]

    @staticmethod
    def move_player(state: dict, d_row: int, d_col: int) -> bool:
        if state["game_over"]:
            return False

        player = SeaquestEngine.get_current_player(state)
        if not player["alive"]:
            return False

        if player["ap"] < 1:
            msg = "🛑 Sem raios de energia (0/3 PA)! Clique em 'Encerrar Turno' para passar a vez."
            SeaquestEngine.set_feedback(state, "warning", msg)
            SeaquestEngine.log(state, msg)
            return False

        if d_col < 0:
            player["facing"] = "LEFT"
        elif d_col > 0:
            player["facing"] = "RIGHT"

        new_r = player["row"] + d_row
        new_c = player["col"] + d_col

        if not (0 <= new_r < GRID_ROWS and 0 <= new_c < GRID_COLS):
            msg = "🚫 Movimento inválido! Você chegou na borda do oceano (não gastou energia)."
            SeaquestEngine.set_feedback(state, "warning", msg)
            SeaquestEngine.log(state, msg)
            return False

        player["row"] = new_r
        player["col"] = new_c
        player["ap"] -= 1
        SeaquestEngine.set_feedback(state, "info", f"🚤 Submarino movido! Energia restante: {player['ap']}/3 PA.")

        SeaquestEngine._resolve_cell_interaction(state, player)

        if player["row"] == 0 and player["alive"]:
            SeaquestEngine._resolve_surface(state, player)

        SeaquestEngine._check_score_victory(state)
        return True

    @staticmethod
    def fire_torpedo(state: dict) -> bool:
        if state["game_over"]:
            return False

        player = SeaquestEngine.get_current_player(state)
        if not player["alive"]:
            return False

        if player["ap"] < 1:
            msg = "🛑 Sem energia para atirar (0/3 PA)! Clique em 'Encerrar Turno'."
            SeaquestEngine.set_feedback(state, "warning", msg)
            SeaquestEngine.log(state, msg)
            return False

        if player["row"] == 0:
            msg = "🚫 Tiro inválido! Torpedos só funcionam debaixo d'água. Desça primeiro!"
            SeaquestEngine.set_feedback(state, "warning", msg)
            SeaquestEngine.log(state, msg)
            return False

        player["ap"] -= 1
        step = 1 if player["facing"] == "RIGHT" else -1
        hit = False

        for dist in range(1, TORPEDO_RANGE + 1):
            target_c = player["col"] + (step * dist)
            if not (0 <= target_c < GRID_COLS):
                break

            cell = state["grid"][player["row"]][target_c]
            if cell is not None:
                if cell["type"] == ENTITY_SHARK:
                    player["score"] += POINTS_SHARK
                    state["grid"][player["row"]][target_c] = None
                    msg = f"💥 ACERTOU! Tubarão espantado! (+{POINTS_SHARK} pts)"
                    SeaquestEngine.set_feedback(state, "success", msg)
                    SeaquestEngine.log(state, msg)
                    hit = True
                    break
                elif cell["type"] == ENTITY_ENEMY_SUB:
                    player["score"] += POINTS_ENEMY_SUB
                    state["grid"][player["row"]][target_c] = None
                    msg = f"💥 ALVO DESTRUÍDO! Submarino inimigo abatido! (+{POINTS_ENEMY_SUB} pts)"
                    SeaquestEngine.set_feedback(state, "success", msg)
                    SeaquestEngine.log(state, msg)
                    hit = True
                    break
                elif cell["type"] == ENTITY_DIVER:
                    msg = "🛡️ Tiro travado! Havia um mergulhador amigo na frente."
                    SeaquestEngine.set_feedback(state, "warning", msg)
                    SeaquestEngine.log(state, msg)
                    hit = True
                    break

        if not hit:
            msg = "💨 O torpedo passou direto na água sem atingir nada."
            SeaquestEngine.set_feedback(state, "info", msg)
            SeaquestEngine.log(state, msg)

        SeaquestEngine._check_score_victory(state)
        return True
