import cv2
import mediapipe as mp
import pyautogui
import time

# ======================
# INIT
# ======================
mp_hands = mp.solutions.hands
hands = mp_hands.Hands(min_detection_confidence=0.75, min_tracking_confidence=0.75)
mp_draw = mp.solutions.drawing_utils

cap = cv2.VideoCapture(0)

# ======================
# SYSTEM STATE
# ======================
gesture_mode = False
action_text = "MODE: OFF 🔴"

last_action_time = 0
cooldown = 0.8

# ======================
# STABILITY SYSTEM
# ======================
gesture_buffer = []
buffer_size = 6

# ======================
# HOLD SYSTEM
# ======================
hold_start_time = None
hold_threshold = 5

# ======================
# PLAY/PAUSE STABILITY
# ======================
open_frames = 0
open_required_frames = 6
last_play_trigger = False

# ======================
# FPS TRACKING
# ======================
prev_time = time.time()


# ======================
# HELPERS
# ======================
def can_trigger():
    global last_action_time
    if time.time() - last_action_time > cooldown:
        last_action_time = time.time()
        return True
    return False


def fingers_up(hand):
    tips = [8, 12, 16, 20]
    fingers = []

    # thumb
    if hand.landmark[4].x < hand.landmark[3].x:
        fingers.append(1)
    else:
        fingers.append(0)

    for tip in tips:
        if hand.landmark[tip].y < hand.landmark[tip - 2].y:
            fingers.append(1)
        else:
            fingers.append(0)

    return fingers


def classify(f):
    total = sum(f)

    if total == 5:
        return "OPEN"
    elif total == 0:
        return "FIST"
    elif total == 1:
        return "INDEX"
    elif total == 2:
        return "TWO"
    elif total == 3:
        return "PREV"
    elif total == 4:
        return "NEXT"
    return "NONE"


def execute(action):
    global action_text

    if not gesture_mode:
        return

    if not can_trigger():
        return

    if action == "INDEX":
        pyautogui.press("volumeup")
        action_text = "Volume Up 🔊"

    elif action == "TWO":
        pyautogui.press("volumedown")
        action_text = "Volume Down 🔉"

    elif action == "PREV":
        pyautogui.hotkey("ctrl", "left")
        action_text = "Previous ⏮️"

    elif action == "NEXT":
        pyautogui.hotkey("ctrl", "right")
        action_text = "Next ⏭️"


# ======================
# LABELS
# ======================
friendly_names = {
    "OPEN": "Open Palm ✋",
    "FIST": "Closed Fist ✊",
    "INDEX": "Index Finger ☝️",
    "TWO": "Two Fingers ✌️",
    "PREV": "Three Fingers 🤟",
    "NEXT": "Four Fingers 🖖",
    "NONE": "No Gesture"
}


# ======================
# MAIN LOOP
# ======================
while True:
    success, img = cap.read()
    if not success:
        break

    img = cv2.flip(img, 1)
    img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)

    results = hands.process(img_rgb)

    detected = "NONE"

    if results.multi_hand_landmarks:

        for handLms in results.multi_hand_landmarks:
            mp_draw.draw_landmarks(img, handLms, mp_hands.HAND_CONNECTIONS)

            f = fingers_up(handLms)
            detected = classify(f)

    # ======================
    # STABILIZATION (FIXED)
    # ======================
    gesture_buffer.append(detected)
    if len(gesture_buffer) > buffer_size:
        gesture_buffer.pop(0)

    detected = max(set(gesture_buffer), key=gesture_buffer.count)

    # ======================
    # HOLD SYSTEM (FIXED)
    # ======================
    valid_hold = ["OPEN", "FIST"]

    if detected in valid_hold:

        if hold_start_time is None:
            hold_start_time = time.time()

        elif time.time() - hold_start_time >= hold_threshold:

            if detected == "OPEN":
                gesture_mode = True
                action_text = "Mode Activated 🟢"

            elif detected == "FIST":
                gesture_mode = False
                action_text = "Mode Disabled 🔴"

            hold_start_time = None

    else:
        hold_start_time = None

    # ======================
    # PLAY / PAUSE
    # ======================
    if gesture_mode and detected == "OPEN":
        open_frames += 1
    else:
        open_frames = 0
        last_play_trigger = False

    if open_frames == open_required_frames and not last_play_trigger:
        pyautogui.press("space")
        action_text = "Play / Pause ▶️⏸️"
        last_play_trigger = True

    execute(detected)

    # ======================
    # FPS
    # ======================
    curr_time = time.time()
    fps = int(1 / (curr_time - prev_time + 0.0001))
    prev_time = curr_time

    # ======================
    # UI
    # ======================
    overlay = img.copy()
    cv2.rectangle(overlay, (15, 15), (760, 270), (15, 15, 15), -1)
    img = cv2.addWeighted(overlay, 0.72, img, 0.28, 0)

    cv2.rectangle(img, (15, 15), (760, 270), (0, 255, 180), 2)

    cv2.putText(img,
                "GESTURE CONTROL SYSTEM",
                (35, 50),
                cv2.FONT_HERSHEY_DUPLEX,
                0.9,
                (0, 255, 255),
                2)

    cv2.putText(img,
                "Vision Based Human Computer Interface",
                (37, 78),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.55,
                (180, 180, 180),
                1)

    mode_color = (0, 255, 0) if gesture_mode else (0, 0, 255)
    mode_text = "ACTIVE" if gesture_mode else "STANDBY"

    cv2.circle(img, (45, 115), 8, mode_color, -1)
    cv2.circle(img, (45, 115), 12, mode_color, 1)

    cv2.putText(img,
                f"SYSTEM MODE : {mode_text}",
                (65, 120),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                mode_color,
                2)

    gesture_label = friendly_names.get(detected, detected)

    cv2.rectangle(img, (35, 145), (350, 195), (30, 30, 30), -1)
    cv2.putText(img,
                f"Gesture : {gesture_label}",
                (50, 178),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (240, 240, 240),
                2)

    cv2.rectangle(img, (375, 145), (735, 195), (30, 30, 30), -1)
    cv2.putText(img,
                f"Action : {action_text}",
                (390, 178),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.68,
                (0, 220, 255),
                2)

    # HOLD BAR
    if hold_start_time is not None:
        elapsed = time.time() - hold_start_time
        progress = min(elapsed / hold_threshold, 1.0)

        cv2.putText(img,
                    "Hold gesture to toggle mode",
                    (35, 235),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.55,
                    (220, 220, 220),
                    1)

        cv2.rectangle(img, (35, 245), (350, 260), (40, 40, 40), -1)
        cv2.rectangle(img,
                      (35, 245),
                      (35 + int(315 * progress), 260),
                      (0, 255, 180),
                      -1)

    # FPS
    cv2.putText(img,
                f"FPS: {fps}",
                (660, 50),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                (255, 255, 255),
                2)

    cv2.imshow("GESTURE CONTROL SYSTEM", img)

    if cv2.waitKey(1) == 27:
        break

cap.release()
cv2.destroyAllWindows()