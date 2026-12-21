import streamlit as st
from config import (
    GRID_ROWS, GRID_COLS, MAX_OXYGEN, MAX_DIVERS,
    MAX_TURNS, TARGET_SCORE,
    ENTITY_SHARK, ENTITY_ENEMY_SUB, ENTITY_DIVER
)
from game_engine import SeaquestEngine

st.set_page_config(page_title="Seaquest Online", page_icon="🚤", layout="wide")

@st.cache_resource
def get_rooms_store() -> dict:
    return {}

rooms = get_rooms_store()

# --- SIDEBAR: ENTRAR NA SALA ONLINE ---
with st.sidebar:
    st.title("🌐 Seaquest Online")
    st.caption("Jogue cada um no seu celular ou PC!")

    room_code = st.text_input("🔑 Código da Sala", value="OCEANO").strip().upper()
    if not room_code:
        room_code = "OCEANO"

    num_p = st.selectbox("Total de Jogadores na Sala", options=[1, 2, 3, 4], index=1)

    if room_code not in rooms:
        rooms[room_code] = SeaquestEngine.init_game(num_players=num_p)

    if st.button("🔄 Reiniciar Sala", use_container_width=True):
        rooms[room_code] = SeaquestEngine.init_game(num_players=num_p)
        st.rerun()

    state = rooms[room_code]

    st.divider()
    player_options = {f"Submarino {i+1}": i for i in range(state["num_players"])}
    selected_label = st.selectbox("👤 Quem é você nesta tela?", options=list(player_options.keys()))
    my_player_idx = player_options[selected_label]

    st.divider()
    rodadas_restantes = max(0, MAX_TURNS - state["turn_number"] + 1)
    st.metric(
        f"Sala: {room_code}",
        f"Faltam {rodadas_restantes} rodadas",
        f"Meta: {TARGET_SCORE} pts | Ameaça Nv.{state['threat_level']}"
    )

    st.subheader("🏆 Placar da Sala")
    for p in state["players"]:
        status = "🟢" if p["alive"] else "☠️"
        you_tag = " *(Você)*" if (p["id"] - 1) == my_player_idx else ""
        st.markdown(
            f"**{status} {p['name']}{you_tag}**: `{p['score']} pts` | "
            f"{'❤️' * p['lives']} | 🤿 {p['divers']}/{MAX_DIVERS}"
        )

    st.divider()
    with st.expander("📖 Regras Rápidas"):
        st.markdown(f"""
        - **Como Vencer:** Faça **{TARGET_SCORE} pontos** ou tenha mais pontos ao fim de **{MAX_TURNS} rodadas**!
        - **Sala Online:** Digite o mesmo código nos dois aparelhos e escolha submarinos diferentes.
        - **Resgate (🤿):** Junte **6/6** e suba até a Superfície para ganhar **+300 pts**!
        - **Oxigênio (🫧):** Suba antes de zerar o tanque ao clicar em *Encerrar Turno*.
        """)

def render_board_html(game_state: dict) -> str:
    depth_colors = ["#7dd3fc", "#0284c7", "#1e3a8a", "#0f172a"]
    depth_names = ["SUPERFÍCIE (O2)", "ZONA RASA", "ZONA MÉDIA", "ZONA ABISSAL (-2 O2)"]

    html = """
    <style>
        .sea-table { width: 100%; border-collapse: collapse; table-layout: fixed; }
        .sea-cell {
            height: 85px;
            border: 1px solid rgba(255,255,255,0.2);
            text-align: center;
            vertical-align: middle;
            font-size: 28px;
            border-radius: 6px;
        }
        .depth-label {
            width: 135px;
            font-size: 12px;
            font-weight: bold;
            color: white;
            text-align: center;
            background-color: #1e293b;
            border: 1px solid #334155;
        }
        .dir-badge { font-size: 12px; display: block; color: #f8fafc; font-weight: bold; }
    </style>
    <table class="sea-table">
    """

    for r in range(GRID_ROWS):
        html += f"<tr><td class='depth-label'>{depth_names[r]}</td>"
        for c in range(GRID_COLS):
            bg = depth_colors[r]
            content = ""
            sub_label = ""

            players_here = [
                p for p in game_state["players"]
                if p["alive"] and p["row"] == r and p["col"] == c
            ]
            if players_here:
                p = players_here[0]
                arrow = "➡️" if p["facing"] == "RIGHT" else "⬅️"
                content = "🚤"
                sub_label = f"P{p['id']} {arrow}"
            else:
                cell = game_state["grid"][r][c]
                if cell is not None:
                    arrow = "→" if cell["dir"] == "RIGHT" else "←"
                    if cell["type"] == ENTITY_SHARK:
                        content = "🦈"
                        sub_label = arrow
                    elif cell["type"] == ENTITY_ENEMY_SUB:
                        content = "👾"
                        sub_label = arrow
                    elif cell["type"] == ENTITY_DIVER:
                        content = "🤿"
                        sub_label = arrow

            html += (
                f"<td class='sea-cell' style='background-color: {bg};'>"
                f"{content}<span class='dir-badge'>{sub_label}</span></td>"
            )
        html += "</tr>"
    html += "</table>"
    return html
# --- ÁREA SINCRONIZADA EM TEMPO REAL (ATUALIZA A CADA 2 SEGUNDOS) ---
@st.fragment(run_every=2)
def render_live_game(code: str, player_idx: int):
    game_state = rooms[code]
    current_p = SeaquestEngine.get_current_player(game_state)
    my_p = game_state["players"][min(player_idx, len(game_state["players"]) - 1)]
    is_my_turn = (game_state["current_player_idx"] == player_idx) and not game_state["game_over"]

    if game_state["game_over"]:
        best_p = max(game_state["players"], key=lambda x: x["score"])
        reason = game_state.get("win_reason", "Partida encerrada!")
        st.success(
            f"🏆 FIM DE JOGO ({reason}) — Campeão: **{best_p['name']}** com **{best_p['score']} pontos**! "
            "Clique em '🔄 Reiniciar Sala' no menu esquerdo para jogar novamente."
        )
    else:
        col1, col2, col3, col4 = st.columns([1.3, 1.3, 1.4, 1.4])
        with col1:
            st.subheader(f"🎮 Vez de: {current_p['name']}")
            st.write(f"**Energia:** {'⚡' * current_p['ap']} ({current_p['ap']}/3)")
        with col2:
            st.metric(
                f"🏆 Seus Pontos ({my_p['name']})",
                f"{my_p['score']} / {TARGET_SCORE}",
                f"Vidas: {'❤️' * my_p['lives']}"
            )
        with col3:
            st.write(f"**Seu Oxigênio ($O_2$):** {my_p['oxygen']}/{MAX_OXYGEN}")
            st.progress(my_p["oxygen"] / MAX_OXYGEN)
        with col4:
            st.write(f"**Seus Mergulhadores:** {my_p['divers']}/{MAX_DIVERS}")
            st.progress(my_p["divers"] / MAX_DIVERS)

        # Alertas pessoais do jogador desta tela
        if my_p["alive"] and my_p["row"] > 0:
            if my_p["oxygen"] <= 3:
                st.error(f"🚨 OXIGÊNIO BAIXO ({my_p['oxygen']}/{MAX_OXYGEN})! Suba agora para a superfície! ⬆️")
            elif my_p["oxygen"] <= 5:
                st.warning(f"⚠️ Atenção ao ar ({my_p['oxygen']}/{MAX_OXYGEN})! Comece a voltar para a superfície.")
            elif my_p["divers"] == MAX_DIVERS:
                st.success("🎉 SEU SUBMARINO ESTÁ CHEIO (6/6)! Suba para ganhar +300 pontos!")

        if is_my_turn and current_p["ap"] == 0:
            st.info("⏳ Seus 3 raios de energia acabaram! Clique em **⏭️ Encerrar Turno**.")

    # Renderiza o Tabuleiro Compartilhado
    st.markdown(render_board_html(game_state), unsafe_allow_html=True)
    st.write("")

    # Feedback da última ação da sala
    fb = game_state.get("feedback", {"type": "info", "msg": ""})
    if fb["msg"]:
        if fb["type"] == "error":
            st.error(fb["msg"])
        elif fb["type"] == "warning":
            st.warning(fb["msg"])
        elif fb["type"] == "success":
            st.success(fb["msg"])
        else:
            st.info(fb["msg"])

    # --- CONTROLES TÁTICOS ---
    ctrl_col, log_col = st.columns([1.2, 1])

    with ctrl_col:
        st.subheader(f"🕹️ Controles ({my_p['name']})")

        if not is_my_turn and not game_state["game_over"]:
            st.warning(f"⏳ Aguardando jogada de **{current_p['name']}**... (A tela atualiza sozinha)")

        _, up_col, _ = st.columns(3)
        with up_col:
            if st.button("⬆️ Subir (1 PA)", use_container_width=True, disabled=not is_my_turn):
                SeaquestEngine.move_player(game_state, -1, 0)
                st.rerun()

        left_col, fire_col, right_col = st.columns(3)
        with left_col:
            if st.button("⬅️ Esq (1 PA)", use_container_width=True, disabled=not is_my_turn):
                SeaquestEngine.move_player(game_state, 0, -1)
                st.rerun()
        with fire_col:
            dir_arrow = "➡️" if my_p["facing"] == "RIGHT" else "⬅️"
            if st.button(f"🚀 Torpedo {dir_arrow}", use_container_width=True, disabled=not is_my_turn):
                SeaquestEngine.fire_torpedo(game_state)
                st.rerun()
        with right_col:
            if st.button("➡️ Dir (1 PA)", use_container_width=True, disabled=not is_my_turn):
                SeaquestEngine.move_player(game_state, 0, 1)
                st.rerun()

        _, down_col, _ = st.columns(3)
        with down_col:
            if st.button("⬇️ Descer (1 PA)", use_container_width=True, disabled=not is_my_turn):
                SeaquestEngine.move_player(game_state, 1, 0)
                st.rerun()

        st.write("")
        end_btn_type = "primary" if (is_my_turn and current_p["ap"] == 0) else "secondary"
        if st.button(
            "⏭️ Encerrar Turno (Consome O2 & Move Oceano)",
            type=end_btn_type,
            use_container_width=True,
            disabled=not is_my_turn
        ):
            SeaquestEngine.end_turn(game_state)
            st.rerun()

    with log_col:
        st.subheader("📡 Histórico do Sonar")
        log_container = st.container(height=230)
        with log_container:
            for entry in game_state["logs"]:
                st.text(entry)

render_live_game(room_code, my_player_idx)
