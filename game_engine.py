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

    @staticmethod
    def end_turn(state: dict):
        if state["game_over"]:
            return

        player = SeaquestEngine.get_current_player(state)

        if player["alive"] and player["row"] > 0:
            o2_cost = 2 if player["row"] == 3 else 1
            player["oxygen"] = max(0, player["oxygen"] - o2_cost)
            SeaquestEngine.log(state, f"🫧 {player['name']} gastou {o2_cost} O2 (Restante: {player['oxygen']}).")

            if player["oxygen"] == 0:
                SeaquestEngine.log(state, f"💀 {player['name']} ficou sem oxigênio!")
                SeaquestEngine._damage_player(state, player)

        if state["game_over"]:
            return

        for _ in range(state["num_players"]):
            next_idx = (state["current_player_idx"] + 1) % state["num_players"]
            state["current_player_idx"] = next_idx

            if next_idx == 0:
                SeaquestEngine._ocean_phase(state)
                if state["game_over"]:
                    return

                state["turn_number"] += 1
                if state["turn_number"] > MAX_TURNS:
                    state["game_over"] = True
                    state["win_reason"] = f"Fim das {MAX_TURNS} rodadas!"
                    SeaquestEngine.log(state, f"⏱️ TEMPO ESGOTADO! Fim das {MAX_TURNS} rodadas!")
                    return

            next_player = SeaquestEngine.get_current_player(state)
            if next_player["alive"]:
                next_player["ap"] = ACTION_POINTS_PER_TURN
                SeaquestEngine.set_feedback(
                    state, "info", f"⚡ Vez de {next_player['name']}! Você tem 3 raios de energia."
                )
                break
    @staticmethod
    def _resolve_cell_interaction(state: dict, player: dict):
        r, c = player["row"], player["col"]
        cell = state["grid"][r][c]
        if cell is None:
            return

        if cell["type"] == ENTITY_DIVER:
            if player["divers"] < MAX_DIVERS:
                player["divers"] += 1
                player["score"] += POINTS_DIVER_PICKUP
                state["grid"][r][c] = None
                msg = f"🤿 Mergulhador a bordo! ({player['divers']}/{MAX_DIVERS}) +{POINTS_DIVER_PICKUP} pts"
                SeaquestEngine.set_feedback(state, "success", msg)
                SeaquestEngine.log(state, msg)
            else:
                msg = "⚠️ Submarino lotado (6/6)! Suba para a superfície para entregar!"
                SeaquestEngine.set_feedback(state, "warning", msg)
                SeaquestEngine.log(state, msg)
        elif cell["type"] in (ENTITY_SHARK, ENTITY_ENEMY_SUB):
            state["grid"][r][c] = None
            SeaquestEngine._damage_player(state, player)

    @staticmethod
    def _resolve_surface(state: dict, player: dict):
        if player["divers"] == MAX_DIVERS:
            player["score"] += POINTS_FULL_SQUAD_BONUS
            player["divers"] = 0
            player["oxygen"] = MAX_OXYGEN
            state["threat_level"] += 1
            msg = f"🏆 RESGATE PERFEITO (6/6)! +{POINTS_FULL_SQUAD_BONUS} PONTOS! Ameaça Nível {state['threat_level']}!"
            SeaquestEngine.set_feedback(state, "success", msg)
            SeaquestEngine.log(state, msg)
        elif player["divers"] > 0:
            rescued = player["divers"] - 1
            pts = rescued * POINTS_DIVER_DELIVERY
            player["score"] += pts
            player["divers"] = 0
            player["oxygen"] = MAX_OXYGEN
            msg = f"⚠️ Subiu antes de encher (6/6): 1 mergulhador escapou, mas salvou {rescued} (+{pts} pts) e encheu o ar!"
            SeaquestEngine.set_feedback(state, "warning", msg)
            SeaquestEngine.log(state, msg)
        else:
            if player["oxygen"] < MAX_OXYGEN:
                player["oxygen"] = MAX_OXYGEN
                msg = "🌬️ Tanque de Oxigênio (O2) 100% cheio novamente!"
                SeaquestEngine.set_feedback(state, "success", msg)
                SeaquestEngine.log(state, msg)

    @staticmethod
    def _damage_player(state: dict, player: dict):
        player["lives"] -= 1
        player["divers"] = 0
        player["score"] = max(0, player["score"] - PENALTY_DEATH)

        if player["lives"] <= 0:
            player["alive"] = False
            msg = f"☠️ {player['name']} perdeu todos os corações!"
            SeaquestEngine.set_feedback(state, "error", msg)
            SeaquestEngine.log(state, msg)
            SeaquestEngine._check_all_eliminated(state)
        else:
            player["row"] = 0
            player["oxygen"] = MAX_OXYGEN
            msg = f"💥 Bateu! Perdeu 1 coração (restam {player['lives']} ❤️) e voltou para a superfície."
            SeaquestEngine.set_feedback(state, "error", msg)
            SeaquestEngine.log(state, msg)

    @staticmethod
    def _ocean_phase(state: dict):
        new_grid = [[None for _ in range(GRID_COLS)] for _ in range(GRID_ROWS)]

        for r in range(1, GRID_ROWS):
            for c in range(GRID_COLS):
                cell = state["grid"][r][c]
                if cell is not None:
                    step = 1 if cell["dir"] == "RIGHT" else -1
                    new_c = c + step

                    if 0 <= new_c < GRID_COLS:
                        if new_grid[r][new_c] is None:
                            new_grid[r][new_c] = cell
                        elif new_grid[r][c] is None:
                            new_grid[r][c] = cell

        state["grid"] = new_grid

        for p in state["players"]:
            if p["alive"] and p["row"] > 0:
                SeaquestEngine._resolve_cell_interaction(state, p)

        spawns = min(4, 1 + state["threat_level"])
        SeaquestEngine._spawn_entities(state, count=spawns)

    @staticmethod
    def _spawn_entities(state: dict, count: int):
        for _ in range(count):
            r = random.randint(1, GRID_ROWS - 1)
            side = random.choice(["LEFT", "RIGHT"])
            c = 0 if side == "LEFT" else GRID_COLS - 1
            direction = "RIGHT" if side == "LEFT" else "LEFT"

            occupied_by_player = any(
                p["alive"] and p["row"] == r and p["col"] == c for p in state["players"]
            )
            if state["grid"][r][c] is None and not occupied_by_player:
                roll = random.random()
                if roll < 0.35:
                    etype = ENTITY_DIVER
                elif roll < 0.75:
                    etype = ENTITY_SHARK
                else:
                    etype = ENTITY_ENEMY_SUB
                state["grid"][r][c] = {"type": etype, "dir": direction}

    @staticmethod
    def _check_score_victory(state: dict):
        for p in state["players"]:
            if p["alive"] and p["score"] >= TARGET_SCORE:
                state["game_over"] = True
                state["win_reason"] = f"{p['name']} atingiu {TARGET_SCORE} pontos!"
                SeaquestEngine.log(state, f"🏆 VITÓRIA! {state['win_reason']}")
                return

    @staticmethod
    def _check_all_eliminated(state: dict):
        if not any(p["alive"] for p in state["players"]):
            state["game_over"] = True
            state["win_reason"] = "Todos os submarinos perderam seus corações!"
            SeaquestEngine.log(state, "🏁 FIM DE JOGO! Todos foram eliminados.")
