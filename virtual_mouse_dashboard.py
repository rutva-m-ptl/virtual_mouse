import cv2
import mediapipe as mp
import pyautogui
import math
import time
import csv
import os
import threading
from datetime import datetime
from PIL import Image
import customtkinter as ctk

# --- Performance Optimization ---
pyautogui.FAILSAFE = False
pyautogui.PAUSE = 0

# --- Futuristic Theme Palette ---
BG_DARK = "#090D16"        # Deep obsidian canvas
BG_SIDEBAR = "#0F172A"     # Elevated dark slate
BG_CARD = "#111827"        # Glass-style card surface
BORDER_CYAN = "#00F5D4"    # Neon cyan accent
BORDER_SUBTLE = "#1E293B"  # Subtle slate border
ACCENT_CYAN = "#00F5D4"
ACCENT_PURPLE = "#7C3AED"
ACCENT_BLUE = "#38BDF8"
ACCENT_RED = "#EF4444"
ACCENT_GREEN = "#10B981"
TEXT_MUTED = "#94A3B8"

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

HISTORY_FILE = "virtual_mouse_history.csv"


class VirtualMouseDashboard(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("NEURO-CURSOR  |  AI Virtual Mouse Command Center")
        self.geometry("1180x720")
        self.minsize(1060, 640)
        self.configure(fg_color=BG_DARK)

        # --- Runtime State ---
        self.is_running = False
        self.cap = None
        self.tracking_thread = None

        # --- Configurable Settings ---
        self.working_mode = ctk.StringVar(value="Full Control")
        self.smooth_alpha = ctk.DoubleVar(value=0.28)
        self.deadzone = ctk.IntVar(value=3)
        self.click_dist = ctk.IntVar(value=32)
        self.scroll_speed = ctk.IntVar(value=25)
        self.frame_reduction = 100
        self.cam_width, self.cam_height = 640, 480

        # --- Enable / Disable Toggles ---
        self.enable_left_click = ctk.BooleanVar(value=True)
        self.enable_right_click = ctk.BooleanVar(value=True)
        self.enable_drag = ctk.BooleanVar(value=True)
        self.enable_scroll = ctk.BooleanVar(value=True)
        self.enable_volume = ctk.BooleanVar(value=True)
        self.enable_zoom = ctk.BooleanVar(value=True)
        self.enable_screenshot = ctk.BooleanVar(value=True)

        # --- Session Counters ---
        self.stats = {
            "Left Click": 0,
            "Right Click": 0,
            "Drag": 0,
            "Scroll": 0,
            "Volume": 0,
            "Zoom": 0,
            "Screenshot": 0,
        }
        self.history_logs = []
        self._init_history_file()

        # --- MediaPipe Setup ---
        self.mp_hands = mp.solutions.hands
        self.mp_draw = mp.solutions.drawing_utils
        self.screen_w, self.screen_h = pyautogui.size()

        # --- Internal Trackers ---
        self.prev_x, self.prev_y = self.screen_w // 2, self.screen_h // 2
        self.dragging = False
        self.prev_scroll_y = None
        self.prev_vol_y = None
        self.prev_zoom_y = None
        self.fist_start_time = None
        self.cooldowns = {"click": 0, "right": 0, "vol": 0, "zoom": 0, "shot": 0}
        self.last_scroll_log = 0

        self._build_ui()
        self.protocol("WM_DELETE_WINDOW", self.on_close)

    # ==========================================================
    # HISTORY FILE MANAGEMENT
    # ==========================================================
    def _init_history_file(self):
        if not os.path.exists(HISTORY_FILE):
            with open(HISTORY_FILE, mode="w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow(["Timestamp", "Action", "Mode", "Details"])

    def log_action(self, action, details=""):
        ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        mode = self.working_mode.get()

        try:
            with open(HISTORY_FILE, mode="a", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow([ts, action, mode, details])
        except Exception:
            pass

        if action in self.stats:
            self.stats[action] += 1

        entry = f"[{ts[11:]}]  {action:<12}  │  {mode:<20}  │  {details}"
        self.history_logs.insert(0, entry)
        if len(self.history_logs) > 250:
            self.history_logs.pop()

        self.after(0, self._refresh_stats_and_history)

    def _refresh_stats_and_history(self):
        total = sum(self.stats.values())
        self.lbl_total_actions.configure(text=str(total))
        self.lbl_clicks.configure(text=f"{self.stats['Left Click']} / {self.stats['Right Click']}")
        self.lbl_media.configure(text=f"{self.stats['Volume']} / {self.stats['Zoom']}")
        self.lbl_shots.configure(text=str(self.stats["Screenshot"]))

        self.history_box.configure(state="normal")
        self.history_box.delete("1.0", "end")
        self.history_box.insert("end", "\n".join(self.history_logs[:80]))
        self.history_box.configure(state="disabled")

    def clear_history(self):
        self.history_logs.clear()
        for k in self.stats:
            self.stats[k] = 0
        with open(HISTORY_FILE, mode="w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["Timestamp", "Action", "Mode", "Details"])
        self._refresh_stats_and_history()

    def export_history_notice(self):
        full_path = os.path.abspath(HISTORY_FILE)
        self.lbl_status_bar.configure(text=f"LOG FILE  ▸  {full_path}")

    # ==========================================================
    # FUTURISTIC DASHBOARD UI
    # ==========================================================
    def _build_ui(self):
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # ---------- LEFT SIDEBAR ----------
        sidebar = ctk.CTkScrollableFrame(
            self, width=310, corner_radius=0,
            fg_color=BG_SIDEBAR, border_width=1, border_color=BORDER_SUBTLE
        )
        sidebar.grid(row=0, column=0, sticky="nsew")

        # Brand Header
        brand_frame = ctk.CTkFrame(sidebar, fg_color="transparent")
        brand_frame.pack(fill="x", padx=16, pady=(20, 14))
        ctk.CTkLabel(
            brand_frame, text="NEURO-CURSOR",
            font=ctk.CTkFont(size=22, weight="bold"), text_color=ACCENT_CYAN
        ).pack(anchor="w")
        ctk.CTkLabel(
            brand_frame, text="AI GESTURE COMMAND CENTER  v4.0",
            font=ctk.CTkFont(size=10, weight="bold"), text_color=TEXT_MUTED
        ).pack(anchor="w", pady=(2, 0))

        # Divider
        ctk.CTkFrame(sidebar, height=1, fg_color=BORDER_SUBTLE).pack(fill="x", padx=16, pady=(0, 16))

        # Primary Start / Stop CTA
        self.btn_toggle = ctk.CTkButton(
            sidebar, text="▶   INITIALIZE CAMERA", height=44,
            fg_color=ACCENT_CYAN, hover_color="#00D1B5",
            text_color="#05080F", corner_radius=8,
            font=ctk.CTkFont(size=13, weight="bold"),
            command=self.toggle_camera
        )
        self.btn_toggle.pack(fill="x", padx=16, pady=(0, 20))

        # Working Mode Selector
        self._section_label(sidebar, "OPERATING MODE")
        self.mode_menu = ctk.CTkOptionMenu(
            sidebar,
            variable=self.working_mode,
            values=["Full Control", "Mouse Only", "Presentation / Media", "Read & Scroll"],
            fg_color=BG_CARD, button_color=ACCENT_PURPLE, button_hover_color="#6D28D9",
            dropdown_fg_color=BG_CARD, dropdown_hover_color=BORDER_SUBTLE,
            corner_radius=8, height=34,
            command=self.on_mode_change
        )
        self.mode_menu.pack(fill="x", padx=16, pady=(0, 18))

        # Sensitivity Sliders
        self._section_label(sidebar, "CALIBRATION & SENSITIVITY")
        self._add_slider(sidebar, "Smoothness (Alpha)", self.smooth_alpha, 0.1, 0.6, is_float=True)
        self._add_slider(sidebar, "Anti-Jitter Deadzone", self.deadzone, 0, 12)
        self._add_slider(sidebar, "Pinch Click Distance", self.click_dist, 18, 55)
        self._add_slider(sidebar, "Scroll Velocity", self.scroll_speed, 5, 60)

        # Feature Toggles
        ctk.CTkFrame(sidebar, height=1, fg_color=BORDER_SUBTLE).pack(fill="x", padx=16, pady=(14, 14))
        self._section_label(sidebar, "GESTURE MODULES")

        toggles = [
            ("Left Click (Idx + Mid)", self.enable_left_click),
            ("Right Click (3 Fingers)", self.enable_right_click),
            ("Drag & Drop (Thumb+Idx)", self.enable_drag),
            ("Scroll (4 Fingers)", self.enable_scroll),
            ("Volume (Pinky Up)", self.enable_volume),
            ("Zoom (Idx + Pinky)", self.enable_zoom),
            ("Screenshot (Fist Hold)", self.enable_screenshot),
        ]
        for label, var in toggles:
            ctk.CTkSwitch(
                sidebar, text=label, variable=var,
                progress_color=ACCENT_CYAN, button_color="#FFFFFF",
                fg_color="#334155", font=ctk.CTkFont(size=12)
            ).pack(anchor="w", padx=16, pady=5)

        # ---------- MAIN AREA ----------
        main_frame = ctk.CTkFrame(self, fg_color="transparent")
        main_frame.grid(row=0, column=1, sticky="nsew", padx=20, pady=16)
        main_frame.grid_rowconfigure(2, weight=1)
        main_frame.grid_columnconfigure(0, weight=1)

        # Top Header Bar with Live Status Badge
        header_bar = ctk.CTkFrame(main_frame, fg_color="transparent")
        header_bar.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        ctk.CTkLabel(
            header_bar, text="SYSTEM TELEMETRY",
            font=ctk.CTkFont(size=14, weight="bold"), text_color="#E2E8F0"
        ).pack(side="left")

        self.status_badge = ctk.CTkLabel(
            header_bar, text="  ●  STANDBY  ",
            fg_color="#1E293B", text_color=TEXT_MUTED,
            corner_radius=12, font=ctk.CTkFont(size=11, weight="bold")
        )
        self.status_badge.pack(side="right")

        # KPI Cards
        stats_frame = ctk.CTkFrame(main_frame, fg_color="transparent")
        stats_frame.grid(row=1, column=0, sticky="ew", pady=(0, 14))
        for i in range(4):
            stats_frame.grid_columnconfigure(i, weight=1)

        self.lbl_total_actions = self._make_stat_card(stats_frame, 0, "TOTAL ACTIONS", "0", ACCENT_CYAN)
        self.lbl_clicks = self._make_stat_card(stats_frame, 1, "LEFT / RIGHT CLICKS", "0 / 0", ACCENT_BLUE)
        self.lbl_media = self._make_stat_card(stats_frame, 2, "VOLUME / ZOOM", "0 / 0", "#A78BFA")
        self.lbl_shots = self._make_stat_card(stats_frame, 3, "SCREENSHOTS", "0", "#34D399")

        # Tabs: Live Vision | Activity Log
        self.tabs = ctk.CTkTabview(
            main_frame, fg_color=BG_CARD,
            segmented_button_fg_color=BG_DARK,
            segmented_button_selected_color=ACCENT_PURPLE,
            segmented_button_selected_hover_color="#6D28D9",
            border_width=1, border_color=BORDER_SUBTLE, corner_radius=12
        )
        self.tabs.grid(row=2, column=0, sticky="nsew")
        tab_cam = self.tabs.add("  LIVE VISION  ")
        tab_hist = self.tabs.add("  ACTIVITY LOG  ")

        # Camera Viewport
        self.video_label = ctk.CTkLabel(
            tab_cam,
            text="[ CAMERA OFFLINE ]\nClick 'INITIALIZE CAMERA' to launch optical tracking",
            font=ctk.CTkFont(family="Consolas", size=14), text_color=TEXT_MUTED
        )
        self.video_label.pack(expand=True, fill="both", padx=12, pady=12)

        # History Tab
        hist_toolbar = ctk.CTkFrame(tab_hist, fg_color="transparent")
        hist_toolbar.pack(fill="x", padx=10, pady=(4, 8))

        ctk.CTkButton(
            hist_toolbar, text="Clear Logs", width=110, height=30,
            fg_color=ACCENT_RED, hover_color="#DC2626", corner_radius=6,
            command=self.clear_history
        ).pack(side="right", padx=5)
        ctk.CTkButton(
            hist_toolbar, text="Locate CSV", width=110, height=30,
            fg_color=BG_DARK, hover_color=BORDER_SUBTLE, border_width=1,
            border_color=ACCENT_CYAN, text_color=ACCENT_CYAN, corner_radius=6,
            command=self.export_history_notice
        ).pack(side="right", padx=5)

        self.history_box = ctk.CTkTextbox(
            tab_hist, font=("Consolas", 12),
            fg_color=BG_DARK, text_color="#E2E8F0",
            border_width=1, border_color=BORDER_SUBTLE, corner_radius=8
        )
        self.history_box.pack(expand=True, fill="both", padx=10, pady=(0, 10))
        self.history_box.configure(state="disabled")

        # Bottom Status Bar
        self.lbl_status_bar = ctk.CTkLabel(
            main_frame, text="SYSTEM READY  ▸  MODE: FULL CONTROL",
            anchor="w", font=ctk.CTkFont(family="Consolas", size=11), text_color=TEXT_MUTED
        )
        self.lbl_status_bar.grid(row=3, column=0, sticky="ew", pady=(10, 0))

    def _section_label(self, parent, text):
        ctk.CTkLabel(
            parent, text=text,
            font=ctk.CTkFont(size=10, weight="bold"), text_color=ACCENT_CYAN
        ).pack(anchor="w", padx=16, pady=(0, 6))

    def _add_slider(self, parent, title, variable, from_, to, is_float=False):
        frame = ctk.CTkFrame(parent, fg_color="transparent")
        frame.pack(fill="x", padx=16, pady=(4, 0))
        val_lbl = ctk.CTkLabel(
            frame, text=f"{variable.get():.2f}" if is_float else f"{variable.get()}",
            width=40, text_color=ACCENT_CYAN, font=ctk.CTkFont(family="Consolas", size=12, weight="bold")
        )
        ctk.CTkLabel(frame, text=title, font=ctk.CTkFont(size=12), text_color="#CBD5E1").pack(side="left")
        val_lbl.pack(side="right")

        def on_slide(v):
            val_lbl.configure(text=f"{float(v):.2f}" if is_float else f"{int(float(v))}")

        ctk.CTkSlider(
            parent, from_=from_, to=to, variable=variable, command=on_slide,
            progress_color=ACCENT_CYAN, button_color="#FFFFFF", fg_color="#1E293B"
        ).pack(fill="x", padx=16, pady=(2, 8))

    def _make_stat_card(self, parent, col, title, initial, accent_color):
        card = ctk.CTkFrame(
            parent, corner_radius=12, fg_color=BG_CARD,
            border_width=1, border_color=BORDER_SUBTLE
        )
        card.grid(row=0, column=col, sticky="ew", padx=6)
        ctk.CTkLabel(
            card, text=title,
            font=ctk.CTkFont(size=10, weight="bold"), text_color=TEXT_MUTED
        ).pack(pady=(12, 2))
        val = ctk.CTkLabel(
            card, text=initial,
            font=ctk.CTkFont(family="Consolas", size=24, weight="bold"), text_color=accent_color
        )
        val.pack(pady=(0, 12))
        return val

    # ==========================================================
    # WORKING MODE PRESETS
    # ==========================================================
    def on_mode_change(self, selected):
        presets = {
            "Full Control":         (True,  True,  True,  True,  True,  True,  True),
            "Mouse Only":           (True,  True,  True,  False, False, False, False),
            "Presentation / Media": (True,  False, False, True,  True,  True,  True),
            "Read & Scroll":        (False, False, False, True,  True,  True,  False),
        }
        vals = presets[selected]
        self.enable_left_click.set(vals[0])
        self.enable_right_click.set(vals[1])
        self.enable_drag.set(vals[2])
        self.enable_scroll.set(vals[3])
        self.enable_volume.set(vals[4])
        self.enable_zoom.set(vals[5])
        self.enable_screenshot.set(vals[6])

        self.lbl_status_bar.configure(text=f"MODE SWITCHED  ▸  {selected.upper()}")
        self.log_action("Mode Switch", f"Changed to {selected}")

    # ==========================================================
    # CAMERA & HAND TRACKING THREAD
    # ==========================================================
    def toggle_camera(self):
        if not self.is_running:
            self.is_running = True
            self.btn_toggle.configure(text="⏹   TERMINATE CAMERA", fg_color=ACCENT_RED, hover_color="#DC2626", text_color="#FFFFFF")
            self.status_badge.configure(text="  ●  LIVE TRACKING  ", fg_color="#064E3B", text_color=ACCENT_CYAN)
            self.tracking_thread = threading.Thread(target=self._tracking_loop, daemon=True)
            self.tracking_thread.start()
        else:
            self.is_running = False
            self.btn_toggle.configure(text="▶   INITIALIZE CAMERA", fg_color=ACCENT_CYAN, hover_color="#00D1B5", text_color="#05080F")
            self.status_badge.configure(text="  ●  STANDBY  ", fg_color="#1E293B", text_color=TEXT_MUTED)
            self.video_label.configure(image="", text="[ CAMERA OFFLINE ]\nClick 'INITIALIZE CAMERA' to launch optical tracking")

    def _get_distance(self, p1, p2):
        return math.hypot(p2[0] - p1[0], p2[1] - p1[1])

    def _is_finger_up(self, lm, tip_id, pip_id):
        return lm[tip_id][1] < lm[pip_id][1]

    def _move_cursor(self, raw_x, raw_y):
        mapped_x = (raw_x - self.frame_reduction) * self.screen_w / (self.cam_width - 2 * self.frame_reduction)
        mapped_y = (raw_y - self.frame_reduction) * self.screen_h / (self.cam_height - 2 * self.frame_reduction)
        mapped_x = max(0, min(self.screen_w, mapped_x))
        mapped_y = max(0, min(self.screen_h, mapped_y))

        dz = self.deadzone.get()
        if abs(mapped_x - self.prev_x) < dz and abs(mapped_y - self.prev_y) < dz:
            return

        alpha = self.smooth_alpha.get()
        curr_x = self.prev_x + (mapped_x - self.prev_x) * alpha
        curr_y = self.prev_y + (mapped_y - self.prev_y) * alpha
        pyautogui.moveTo(curr_x, curr_y)
        self.prev_x, self.prev_y = curr_x, curr_y

    def _reset_trackers(self):
        self.prev_scroll_y = None
        self.prev_vol_y = None
        self.prev_zoom_y = None
        self.fist_start_time = None

    def _tracking_loop(self):
        self.cap = cv2.VideoCapture(0)
        self.cap.set(3, self.cam_width)
        self.cap.set(4, self.cam_height)

        hands = self.mp_hands.Hands(
            max_num_hands=1,
            model_complexity=1,
            min_detection_confidence=0.75,
            min_tracking_confidence=0.75
        )
        prev_time = 0

        while self.is_running and self.cap.isOpened():
            success, img = self.cap.read()
            if not success:
                break

            img = cv2.flip(img, 1)
            img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
            results = hands.process(img_rgb)

            mode_text = "IDLE"
            mode_color = (148, 163, 184)
            now = time.time()

            # Futuristic cyan tracking boundary
            cv2.rectangle(img, (self.frame_reduction, self.frame_reduction),
                          (self.cam_width - self.frame_reduction, self.cam_height - self.frame_reduction),
                          (212, 245, 0), 2)

            if results.multi_hand_landmarks:
                hand_lm = results.multi_hand_landmarks[0]
                self.mp_draw.draw_landmarks(img, hand_lm, self.mp_hands.HAND_CONNECTIONS)

                h, w, _ = img.shape
                lm = [(int(l.x * w), int(l.y * h)) for l in hand_lm.landmark]

                x_thumb, y_thumb = lm[4]
                x_index, y_index = lm[8]
                x_middle, y_middle = lm[12]
                x_wrist, y_wrist = lm[0]

                index_up = self._is_finger_up(lm, 8, 6)
                middle_up = self._is_finger_up(lm, 12, 10)
                ring_up = self._is_finger_up(lm, 16, 14)
                pinky_up = self._is_finger_up(lm, 20, 18)

                thumb_idx_dist = self._get_distance((x_thumb, y_thumb), (x_index, y_index))
                idx_mid_dist = self._get_distance((x_index, y_index), (x_middle, y_middle))
                c_dist = self.click_dist.get()

                if self.enable_drag.get() and thumb_idx_dist < c_dist and not ring_up and not pinky_up:
                    mode_text = "DRAG"
                    mode_color = (0, 165, 255)
                    self._reset_trackers()
                    if not self.dragging:
                        pyautogui.mouseDown()
                        self.dragging = True
                        self.log_action("Drag", "Started dragging")
                    self._move_cursor(x_index, y_index)
                    cv2.circle(img, ((x_thumb + x_index)//2, (y_thumb + y_index)//2), 12, mode_color, cv2.FILLED)
                else:
                    if self.dragging:
                        pyautogui.mouseUp()
                        self.dragging = False

                    if index_up and not middle_up and not ring_up and not pinky_up:
                        mode_text = "MOVE"
                        mode_color = (212, 245, 0)
                        self._reset_trackers()
                        self._move_cursor(x_index, y_index)
                        cv2.circle(img, (x_index, y_index), 10, mode_color, cv2.FILLED)

                    elif self.enable_left_click.get() and index_up and middle_up and not ring_up and not pinky_up:
                        mode_text = "CLICK READY"
                        mode_color = (255, 255, 0)
                        self._reset_trackers()
                        cv2.line(img, (x_index, y_index), (x_middle, y_middle), mode_color, 3)
                        if idx_mid_dist < c_dist:
                            mode_text = "LEFT CLICK"
                            mode_color = (0, 255, 255)
                            if now - self.cooldowns["click"] > 0.4:
                                pyautogui.click()
                                self.cooldowns["click"] = now
                                self.log_action("Left Click", f"Cursor ({int(self.prev_x)}, {int(self.prev_y)})")

                    elif self.enable_right_click.get() and index_up and middle_up and ring_up and not pinky_up:
                        mode_text = "RIGHT CLICK"
                        mode_color = (0, 0, 255)
                        self._reset_trackers()
                        if now - self.cooldowns["right"] > 0.8:
                            pyautogui.rightClick()
                            self.cooldowns["right"] = now
                            self.log_action("Right Click", f"Cursor ({int(self.prev_x)}, {int(self.prev_y)})")

                    elif self.enable_scroll.get() and index_up and middle_up and ring_up and pinky_up:
                        mode_text = "SCROLL"
                        mode_color = (255, 0, 128)
                        self.prev_vol_y = self.prev_zoom_y = self.fist_start_time = None
                        if self.prev_scroll_y is not None:
                            dy = self.prev_scroll_y - y_middle
                            if abs(dy) > 4:
                                pyautogui.scroll(int(dy * self.scroll_speed.get() / 10))
                                if now - self.last_scroll_log > 1.0:
                                    direction = "Up" if dy > 0 else "Down"
                                    self.log_action("Scroll", f"Scrolled {direction}")
                                    self.last_scroll_log = now
                        self.prev_scroll_y = y_middle

                    elif self.enable_volume.get() and not index_up and not middle_up and not ring_up and pinky_up:
                        mode_text = "VOLUME"
                        mode_color = (255, 165, 0)
                        self.prev_scroll_y = self.prev_zoom_y = self.fist_start_time = None
                        if self.prev_vol_y is not None and now - self.cooldowns["vol"] > 0.14:
                            dy = self.prev_vol_y - y_wrist
                            if dy > 10:
                                pyautogui.press("volumeup")
                                self.cooldowns["vol"] = now
                                self.prev_vol_y = y_wrist
                                self.log_action("Volume", "Volume Up")
                            elif dy < -10:
                                pyautogui.press("volumedown")
                                self.cooldowns["vol"] = now
                                self.prev_vol_y = y_wrist
                                self.log_action("Volume", "Volume Down")
                        elif self.prev_vol_y is None:
                            self.prev_vol_y = y_wrist

                    elif self.enable_zoom.get() and index_up and not middle_up and not ring_up and pinky_up:
                        mode_text = "ZOOM"
                        mode_color = (0, 200, 255)
                        self.prev_scroll_y = self.prev_vol_y = self.fist_start_time = None
                        if self.prev_zoom_y is not None and now - self.cooldowns["zoom"] > 0.25:
                            dy = self.prev_zoom_y - y_wrist
                            if dy > 15:
                                pyautogui.hotkey("ctrl", "+")
                                self.cooldowns["zoom"] = now
                                self.prev_zoom_y = y_wrist
                                self.log_action("Zoom", "Zoom In")
                            elif dy < -15:
                                pyautogui.hotkey("ctrl", "-")
                                self.cooldowns["zoom"] = now
                                self.prev_zoom_y = y_wrist
                                self.log_action("Zoom", "Zoom Out")
                        elif self.prev_zoom_y is None:
                            self.prev_zoom_y = y_wrist

                    elif self.enable_screenshot.get() and not index_up and not middle_up and not ring_up and not pinky_up:
                        mode_text = "FIST (SCREENSHOT)"
                        mode_color = (255, 255, 255)
                        self.prev_scroll_y = self.prev_vol_y = self.prev_zoom_y = None
                        if self.fist_start_time is None:
                            self.fist_start_time = now
                        elif now - self.fist_start_time > 0.6 and now - self.cooldowns["shot"] > 2.0:
                            filename = f"screenshot_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
                            pyautogui.screenshot(filename)
                            self.cooldowns["shot"] = now
                            self.fist_start_time = None
                            self.log_action("Screenshot", filename)
                    else:
                        self._reset_trackers()
            else:
                if self.dragging:
                    pyautogui.mouseUp()
                    self.dragging = False
                self._reset_trackers()

            fps = int(1 / (now - prev_time)) if prev_time > 0 else 0
            prev_time = now
            cv2.putText(img, f"FPS: {fps}  |  {mode_text}", (15, 32),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.72, mode_color, 2)

            img_display = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
            pil_img = Image.fromarray(img_display)
            ctk_img = ctk.CTkImage(light_image=pil_img, dark_image=pil_img, size=(700, 490))
            self.after(0, self._update_video_frame, ctk_img, f"LIVE  ▸  FPS: {fps}  |  ACTION: {mode_text}  |  MODE: {self.working_mode.get().upper()}")

        if self.cap:
            self.cap.release()
        hands.close()

    def _update_video_frame(self, ctk_img, status_text):
        if self.is_running:
            self.video_label.configure(image=ctk_img, text="")
            self.video_label.image = ctk_img
            self.lbl_status_bar.configure(text=status_text)

    def on_close(self):
        self.is_running = False
        time.sleep(0.1)
        self.destroy()


if __name__ == "__main__":
    app = VirtualMouseDashboard()
    app.mainloop()