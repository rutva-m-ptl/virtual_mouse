import streamlit as st
import pandas as pd
import math
import time
import csv
import os
from datetime import datetime

# Detect if running locally (with webcam & mouse access) or on Streamlit Cloud
try:
    import cv2
    import mediapipe as mp
    import pyautogui
    pyautogui.FAILSAFE = False
    pyautogui.PAUSE = 0
    LOCAL_CONTROL = True
except Exception:
    LOCAL_CONTROL = False

st.set_page_config(
    page_title="NEURO-CURSOR | AI Virtual Mouse",
    page_icon="🖱️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- Futuristic Dark Obsidian / Neon Cyan CSS ---
st.markdown("""
<style>
    .stApp { background-color: #090D16; color: #E2E8F0; }
    section[data-testid="stSidebar"] { background-color: #0F172A; border-right: 1px solid #1E293B; }
    div[data-testid="stMetric"] {
        background-color: #111827;
        border: 1px solid #1E293B;
        border-radius: 12px;
        padding: 14px 18px;
    }
    div[data-testid="stMetricValue"] { color: #00F5D4; font-family: monospace; }
    .badge-on {
        display: inline-block; padding: 4px 12px; border-radius: 999px;
        background-color: #064E3B; color: #00F5D4; font-weight: 700; font-size: 12px;
    }
    .badge-off {
        display: inline-block; padding: 4px 12px; border-radius: 999px;
        background-color: #1E293B; color: #94A3B8; font-weight: 700; font-size: 12px;
    }
    h1, h2, h3 { color: #F8FAFC !important; }
</style>
""", unsafe_allow_html=True)

HISTORY_FILE = "virtual_mouse_history.csv"

if not os.path.exists(HISTORY_FILE):
    with open(HISTORY_FILE, mode="w", newline="", encoding="utf-8") as f:
        csv.writer(f).writerow(["Timestamp", "Action", "Mode", "Details"])

def log_action(action, mode, details=""):
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with open(HISTORY_FILE, mode="a", newline="", encoding="utf-8") as f:
        csv.writer(f).writerow([ts, action, mode, details])

def load_history():
    try:
        return pd.read_csv(HISTORY_FILE)
    except Exception:
        return pd.DataFrame(columns=["Timestamp", "Action", "Mode", "Details"])

if "running" not in st.session_state:
    st.session_state.running = False

# ==========================================================
# SIDEBAR: FULL CONTROL PANEL
# ==========================================================
with st.sidebar:
    st.markdown("## ⚡ NEURO-CURSOR")
    st.caption("AI GESTURE COMMAND CENTER")
    st.divider()

    # Master ON / OFF Button
    if not st.session_state.running:
        if st.button("▶  TURN VIRTUAL MOUSE ON", use_container_width=True, type="primary"):
            st.session_state.running = True
            st.rerun()
    else:
        if st.button("⏹  TURN VIRTUAL MOUSE OFF", use_container_width=True):
            st.session_state.running = False
            st.rerun()

    st.divider()
    st.markdown("### Operating Mode")
    mode = st.selectbox(
        "Select Preset",
        ["Full Control", "Mouse Only", "Presentation / Media", "Read & Scroll"],
        label_visibility="collapsed"
    )

    presets = {
        "Full Control":         (True,  True,  True,  True,  True,  True,  True),
        "Mouse Only":           (True,  True,  True,  False, False, False, False),
        "Presentation / Media": (True,  False, False, True,  True,  True,  True),
        "Read & Scroll":        (False, False, False, True,  True,  True,  False),
    }
    p = presets[mode]

    st.markdown("### Calibration")
    smooth_alpha = st.slider("Smoothness (Alpha)", 0.10, 0.60, 0.28, 0.02)
    deadzone = st.slider("Anti-Jitter Deadzone", 0, 12, 3)
    click_dist = st.slider("Pinch Click Distance", 18, 55, 32)
    scroll_speed = st.slider("Scroll Velocity", 5, 60, 25)

    st.markdown("### Gesture Modules")
    en_left = st.toggle("Left Click (Idx + Mid)", value=p[0])
    en_right = st.toggle("Right Click (3 Fingers)", value=p[1])
    en_drag = st.toggle("Drag & Drop (Thumb + Idx)", value=p[2])
    en_scroll = st.toggle("Scroll (4 Fingers)", value=p[3])
    en_vol = st.toggle("Volume (Pinky Up)", value=p[4])
    en_zoom = st.toggle("Zoom (Idx + Pinky)", value=p[5])
    en_shot = st.toggle("Screenshot (Fist Hold)", value=p[6])

    st.divider()
    if st.button("🗑️ Clear History Log", use_container_width=True):
        with open(HISTORY_FILE, mode="w", newline="", encoding="utf-8") as f:
            csv.writer(f).writerow(["Timestamp", "Action", "Mode", "Details"])
        st.rerun()

# ==========================================================
# MAIN HEADER & LIVE STATUS
# ==========================================================
col_title, col_badge = st.columns([4, 1])
with col_title:
    st.title("NEURO-CURSOR — Live Control Center")
    st.caption(f"Active Mode: **{mode}**  |  Control Engine: **{'LOCAL HARDWARE READY' if LOCAL_CONTROL else 'CLOUD ANALYTICS MODE'}**")
with col_badge:
    st.write("")
    if st.session_state.running:
        st.markdown('<span class="badge-on">● LIVE TRACKING</span>', unsafe_allow_html=True)
    else:
        st.markdown('<span class="badge-off">● STANDBY</span>', unsafe_allow_html=True)

df = load_history()

# Top KPI Cards
m1, m2, m3, m4 = st.columns(4)
m1.metric("TOTAL ACTIONS", len(df))
m2.metric("LEFT CLICKS", int((df["Action"] == "Left Click").sum()) if not df.empty else 0)
m3.metric("RIGHT CLICKS", int((df["Action"] == "Right Click").sum()) if not df.empty else 0)
m4.metric("SCREENSHOTS", int((df["Action"] == "Screenshot").sum()) if not df.empty else 0)

tab_live, tab_hist = st.tabs(["  🎥 LIVE VISION  ", "  📊 ANALYTICS & HISTORY  "])

# ==========================================================
# TAB 1: LIVE WEBCAM & VIRTUAL MOUSE ENGINE
# ==========================================================
with tab_live:
    frame_placeholder = st.empty()
    status_placeholder = st.empty()

    if not st.session_state.running:
        frame_placeholder.info("Virtual Mouse is **OFF**. Click **▶ TURN VIRTUAL MOUSE ON** in the sidebar to activate your webcam and cursor control.")
    elif not LOCAL_CONTROL:
        st.warning("You are viewing this app on **Streamlit Cloud**. Remote cloud servers do not have access to your laptop's physical webcam or mouse. To control your mouse directly from this exact dashboard, run **`streamlit run streamlit_app.py`** in your VS Code terminal!")
    else:
        screen_w, screen_h = pyautogui.size()
        cam_w, cam_h = 640, 480
        frame_red = 100

        cap = cv2.VideoCapture(0)
        cap.set(3, cam_w)
        cap.set(4, cam_h)

        mp_hands = mp.solutions.hands
        mp_draw = mp.solutions.drawing_utils
        hands = mp_hands.Hands(max_num_hands=1, model_complexity=1,
                               min_detection_confidence=0.75, min_tracking_confidence=0.75)

        prev_x, prev_y = screen_w // 2, screen_h // 2
        dragging = False
        prev_scroll_y = prev_vol_y = prev_zoom_y = fist_start = None
        cooldowns = {"click": 0, "right": 0, "vol": 0, "zoom": 0, "shot": 0, "scroll": 0}
        prev_time = 0

        def is_up(lm, tip, pip):
            return lm[tip][1] < lm[pip][1]

        try:
            while st.session_state.running and cap.isOpened():
                ok, img = cap.read()
                if not ok:
                    status_placeholder.error("Could not read from webcam.")
                    break

                img = cv2.flip(img, 1)
                results = hands.process(cv2.cvtColor(img, cv2.COLOR_BGR2RGB))
                now = time.time()
                action_label = "IDLE"

                cv2.rectangle(img, (frame_red, frame_red), (cam_w - frame_red, cam_h - frame_red), (212, 245, 0), 2)

                if results.multi_hand_landmarks:
                    hlm = results.multi_hand_landmarks[0]
                    mp_draw.draw_landmarks(img, hlm, mp_hands.HAND_CONNECTIONS)
                    h, w, _ = img.shape
                    lm = [(int(l.x * w), int(l.y * h)) for l in hlm.landmark]

                    tx, ty = lm[4]
                    ix, iy = lm[8]
                    mx, my = lm[12]
                    wx, wy = lm[0]

                    idx_up, mid_up = is_up(lm, 8, 6), is_up(lm, 12, 10)
                    ring_up, pnk_up = is_up(lm, 16, 14), is_up(lm, 20, 18)

                    d_ti = math.hypot(ix - tx, iy - ty)
                    d_im = math.hypot(mx - ix, my - iy)

                    def move_smooth(rx, ry):
                        global prev_x, prev_y
                        nx = max(0, min(screen_w, (rx - frame_red) * screen_w / (cam_w - 2 * frame_red)))
                        ny = max(0, min(screen_h, (ry - frame_red) * screen_h / (cam_h - 2 * frame_red)))
                        if abs(nx - prev_x) < deadzone and abs(ny - prev_y) < deadzone:
                            return
                        prev_x += (nx - prev_x) * smooth_alpha
                        prev_y += (ny - prev_y) * smooth_alpha
                        pyautogui.moveTo(prev_x, prev_y)

                    if en_drag and d_ti < click_dist and not ring_up and not pnk_up:
                        action_label = "DRAG"
                        if not dragging:
                            pyautogui.mouseDown()
                            dragging = True
                            log_action("Drag", mode, "Started")
                        move_smooth(ix, iy)
                    else:
                        if dragging:
                            pyautogui.mouseUp()
                            dragging = False

                        if idx_up and not mid_up and not ring_up and not pnk_up:
                            action_label = "MOVE"
                            move_smooth(ix, iy)
                            cv2.circle(img, (ix, iy), 10, (212, 245, 0), cv2.FILLED)

                        elif en_left and idx_up and mid_up and not ring_up and not pnk_up:
                            action_label = "CLICK READY"
                            if d_im < click_dist and now - cooldowns["click"] > 0.4:
                                action_label = "LEFT CLICK"
                                pyautogui.click()
                                cooldowns["click"] = now
                                log_action("Left Click", mode, f"({int(prev_x)}, {int(prev_y)})")

                        elif en_right and idx_up and mid_up and ring_up and not pnk_up:
                            action_label = "RIGHT CLICK"
                            if now - cooldowns["right"] > 0.8:
                                pyautogui.rightClick()
                                cooldowns["right"] = now
                                log_action("Right Click", mode, f"({int(prev_x)}, {int(prev_y)})")

                        elif en_scroll and idx_up and mid_up and ring_up and pnk_up:
                            action_label = "SCROLL"
                            if prev_scroll_y is not None:
                                dy = prev_scroll_y - my
                                if abs(dy) > 4:
                                    pyautogui.scroll(int(dy * scroll_speed / 10))
                                    if now - cooldowns["scroll"] > 1.0:
                                        log_action("Scroll", mode, "Up" if dy > 0 else "Down")
                                        cooldowns["scroll"] = now
                            prev_scroll_y = my

                        elif en_vol and not idx_up and not mid_up and not ring_up and pnk_up:
                            action_label = "VOLUME"
                            if prev_vol_y is not None and now - cooldowns["vol"] > 0.14:
                                dy = prev_vol_y - wy
                                if abs(dy) > 10:
                                    pyautogui.press("volumeup" if dy > 0 else "volumedown")
                                    log_action("Volume", mode, "Up" if dy > 0 else "Down")
                                    cooldowns["vol"] = now
                                    prev_vol_y = wy
                            elif prev_vol_y is None:
                                prev_vol_y = wy

                        elif en_zoom and idx_up and not mid_up and not ring_up and pnk_up:
                            action_label = "ZOOM"
                            if prev_zoom_y is not None and now - cooldowns["zoom"] > 0.25:
                                dy = prev_zoom_y - wy
                                if abs(dy) > 15:
                                    pyautogui.hotkey("ctrl", "+" if dy > 0 else "-")
                                    log_action("Zoom", mode, "In" if dy > 0 else "Out")
                                    cooldowns["zoom"] = now
                                    prev_zoom_y = wy
                            elif prev_zoom_y is None:
                                prev_zoom_y = wy

                        elif en_shot and not idx_up and not mid_up and not ring_up and not pnk_up:
                            action_label = "FIST (SCREENSHOT)"
                            if fist_start is None:
                                fist_start = now
                            elif now - fist_start > 0.6 and now - cooldowns["shot"] > 2.0:
                                fname = f"screenshot_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
                                pyautogui.screenshot(fname)
                                log_action("Screenshot", mode, fname)
                                cooldowns["shot"] = now
                                fist_start = None
                        else:
                            prev_scroll_y = prev_vol_y = prev_zoom_y = fist_start = None

                fps = int(1 / (now - prev_time)) if prev_time > 0 else 0
                prev_time = now
                cv2.putText(img, f"FPS: {fps} | {action_label}", (15, 32),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.75, (212, 245, 0), 2)

                frame_placeholder.image(cv2.cvtColor(img, cv2.COLOR_BGR2RGB), channels="RGB", use_container_width=True)
                status_placeholder.caption(f"FPS: **{fps}**  |  Action: **{action_label}**  |  Mode: **{mode}**")
        finally:
            cap.release()
            hands.close()

# ==========================================================
# TAB 2: ANALYTICS & HISTORY
# ==========================================================
with tab_hist:
    if not df.empty:
        st.subheader("Actions Breakdown")
        st.bar_chart(df["Action"].value_counts(), color="#00F5D4")
        st.subheader("Full Activity Log")
        st.dataframe(df.iloc[::-1], use_container_width=True)
    else:
        st.info("No activity recorded yet. Turn the Virtual Mouse ON and perform a gesture!")