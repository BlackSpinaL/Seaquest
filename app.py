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

# --- SIDEBAR: CONFIGURAÇÃO E PLACAR ---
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

    st.subheader("🏆 Placar Geral")
    for p in state["players"]:
        status = "🟢" if p["alive"] else "☠️"
        st.markdown(
            f"**{status} {p['name']}**: `{p['score']} pts` | "
            f"{'❤️' * p['lives']} | 🤿 {p['divers']}/{MAX_DIVERS}"
        )

    st.divider()
    with st.expander("📖 Como Jogar (Resumo)"):
        st.markdown("""
        - **3 Raios (⚡):** Cada movimento ou tiro gasta 1 raio.
        - **Resgate (🤿):** Passe por cima para pegar. Junte **6/6** e suba até a Superfície para ganhar **+300 pts**!
        - **Oxigênio (🫧):** Ao clicar em *Encerrar Turno* debaixo d'água, você gasta ar. Suba antes de zerar!
        - **Torpedo (🚀):** Atira até 3 casas à frente (só funciona submerso).
        """)
# --- ÁREA PRINCIPAL ---
current_p = SeaquestEngine.get_current_player(state)

if state["game_over"]:
    best_p = max(state["players"], key=lambda x: x["score"])
    st.error(
        f"🏁 FIM DE JOGO! Campeão: **{best_p['name']}** com **{best_p['score']} pontos**! "
        "Clique em '🔄 Nova Partida' no menu esquerdo para jogar de novo."
    )
else:
    col1, col2, col3, col4 = st.columns([1.3, 1.3, 1.4, 1.4])
    with col1:
        st.subheader(f"🎮 {current_p['name']}")
        st.write(f"**Energia:** {'⚡' * current_p['ap']} ({current_p['ap']}/3)")
    with col2:
        st.metric("🏆 Pontuação", f"{current_p['score']} pts", f"Vidas: {'❤️' * current_p['lives']}")
    with col3:
        st.write(f"**Oxigênio ($O_2$):** {current_p['oxygen']}/{MAX_OXYGEN}")
        st.progress(current_p["oxygen"] / MAX_OXYGEN)
    with col4:
        st.write(f"**Mergulhadores:** {current_p['divers']}/{MAX_DIVERS}")
        st.progress(current_p["divers"] / MAX_DIVERS)

    # --- ALERTAS CRÍTICOS (OXIGÊNIO E CASCO CHEIO) ---
    if current_p["row"] > 0:
        if current_p["oxygen"] <= 3:
            st.error(f"🚨 OXIGÊNIO BAIXO ({current_p['oxygen']}/{MAX_OXYGEN})! Suba agora para a superfície! ⬆️")
        elif current_p["oxygen"] <= 5:
            st.warning(f"⚠️ Atenção ao ar ({current_p['oxygen']}/{MAX_OXYGEN})! Comece a voltar para a superfície.")
        elif current_p["divers"] == MAX_DIVERS:
            st.success("🎉 SUBMARINO CHEIO (6/6)! Suba para a superfície agora para ganhar +300 pontos!")

    # --- ALERTA DE FIM DE MOVIMENTOS ---
    if current_p["ap"] == 0:
        st.info("⏳ Seus 3 raios de energia acabaram! Clique no botão **⏭️ Encerrar Turno** abaixo.")

# Renderiza o Tabuleiro
st.markdown(render_board_html(state), unsafe_allow_html=True)
st.write("")

# --- FEEDBACK DA ÚLTIMA AÇÃO (MOVIMENTO INVÁLIDO, TIRO, RESGATE) ---
fb = state.get("feedback", {"type": "info", "msg": ""})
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
    st.subheader("🕹️ Painel de Comando")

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
        dir_arrow = "➡️" if current_p["facing"] == "RIGHT" else "⬅️"
        if st.button(f"🚀 Torpedo {dir_arrow}", use_container_width=True, disabled=state["game_over"]):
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
    end_btn_type = "primary" if current_p["ap"] == 0 else "secondary"
    if st.button(
        "⏭️ Encerrar Turno (Consome O2 & Move Oceano)",
        type=end_btn_type,
        use_container_width=True,
        disabled=state["game_over"]
    ):
        SeaquestEngine.end_turn(state)
        st.rerun()

with log_col:
    st.subheader("📡 Histórico do Sonar")
    log_container = st.container(height=230)
    with log_container:
        for entry in state["logs"]:
            st.text(entry)
