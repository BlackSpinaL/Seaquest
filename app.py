import streamlit as st
from config import (
    GRID_ROWS, GRID_COLS, MAX_OXYGEN, MAX_DIVERS,
    ENTITY_SHARK, ENTITY_ENEMY_SUB, ENTITY_DIVER
)
from game_engine import SeaquestEngine

st.set_page_config(page_title="Seaquest: Board Game", page_icon="🚤", layout="wide")

if "game_state" not in st.session_state:
    st.session_state.game_state = SeaquestEngine.init_game(num_players=1)

state = st.session_state.game_state


def render_board_html(game_state: dict) -> str:
    depth_colors = [
        "#7dd3fc",  # Linha 0: Superfície
        "#0284c7",  # Linha 1: Rasa
        "#1e3a8a",  # Linha 2: Média
        "#0f172a"   # Linha 3: Abissal
    ]
    depth_names = [
        "SUPERFÍCIE (O2)",
        "ZONA RASA",
        "ZONA MÉDIA",
        "ZONA ABISSAL (-2 O2)"
    ]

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


# --- SIDEBAR: CONFIGURAÇÃO E STATUS ---
with st.sidebar:
    st.title("🚤 Seaquest Tactical")

    num_p = st.selectbox(
        "Número de Jogadores",
        options=[1, 2, 3, 4],
        index=state["num_players"] - 1
    )
    if st.button("🔄 Nova Partida", use_container_width=True):
        st.session_state.game_state = SeaquestEngine.init_game(num_players=num_p)
        st.rerun()

    st.divider()
    st.metric(
        "Nível de Ameaça Global",
        f"Nível {state['threat_level']}",
        f"Rodada {state['turn_number']}"
    )

    st.subheader("Placar dos Jogadores")
    for p in state["players"]:
        status = "🟢" if p["alive"] else "☠️"
        st.markdown(
            f"**{status} {p['name']}**: `{p['score']} PV` | "
            f"❤️ {p['lives']} | 🤿 {p['divers']}/{MAX_DIVERS}"
        )
# --- ÁREA PRINCIPAL ---
current_p = SeaquestEngine.get_current_player(state)

if state["game_over"]:
    st.error("🏁 FIM DE JOGO! Confira a pontuação final na barra lateral e clique em 'Nova Partida'.")
else:
    col_info1, col_info2, col_info3 = st.columns(3)
    with col_info1:
        st.subheader(f"Turno: {current_p['name']}")
        st.write(f"**Pontos de Ação (PA):** {'⚡' * current_p['ap']} ({current_p['ap']}/3)")
    with col_info2:
        st.write(f"**Tanque de Oxigênio ($O_2$):** {current_p['oxygen']}/{MAX_OXYGEN}")
        st.progress(current_p["oxygen"] / MAX_OXYGEN)
    with col_info3:
        st.write(f"**Mergulhadores a Bordo:** {current_p['divers']}/{MAX_DIVERS}")
        st.progress(current_p["divers"] / MAX_DIVERS)

# Renderiza o Tabuleiro
st.markdown(render_board_html(state), unsafe_allow_html=True)
st.write("")

# --- CONTROLES TÁTICOS ---
ctrl_col, log_col = st.columns([1.2, 1])

with ctrl_col:
    st.subheader("🎮 Painel de Comando")

    _, up_col, _ = st.columns(3)
    with up_col:
        if st.button("⬆️ Subir (1 PA)", use_container_width=True, disabled=state["game_over"]):
            SeaquestEngine.move_player(state, -1, 0)
            st.rerun()

    left_col, fire_col, right_col = st.columns(3)
    with left_col:
        if st.button("⬅️ Esq (1 PA)", use_container_width=True, disabled=state["game_over"]):
            SeaquestEngine.move_player(state, 0, -1)
            st.rerun()
    with fire_col:
        if st.button("🚀 Torpedo (1 PA)", type="primary", use_container_width=True, disabled=state["game_over"]):
            SeaquestEngine.fire_torpedo(state)
            st.rerun()
    with right_col:
        if st.button("➡️ Dir (1 PA)", use_container_width=True, disabled=state["game_over"]):
            SeaquestEngine.move_player(state, 0, 1)
            st.rerun()

    _, down_col, _ = st.columns(3)
    with down_col:
        if st.button("⬇️ Descer (1 PA)", use_container_width=True, disabled=state["game_over"]):
            SeaquestEngine.move_player(state, 1, 0)
            st.rerun()

    st.write("")
    if st.button(
        "⏭️ Encerrar Turno (Consome O2 & Move Oceano)",
        use_container_width=True,
        disabled=state["game_over"]
    ):
        SeaquestEngine.end_turn(state)
        st.rerun()

with log_col:
    st.subheader("📡 Sonar & Log de Combate")
    log_container = st.container(height=230)
    with log_container:
        for entry in state["logs"]:
            st.text(entry)
