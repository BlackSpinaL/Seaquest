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
