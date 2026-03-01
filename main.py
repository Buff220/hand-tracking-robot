import av
import cv2
import mediapipe as mp
import serial
import time
import threading
from queue import Queue, Empty
from enum import Enum, auto

# -----------------------
# RTSP stream
# -----------------------
RTSP_URL = "rtsp://192.168.100.1:8080/?action=stream"
WIDTH, HEIGHT = 640, 360
R = 50
FRAME_CENTER = (WIDTH // 2, HEIGHT // 2)

# -----------------------
# Arduino serial setup
# -----------------------
ser = serial.Serial('/dev/ttyUSB0', 115200, timeout=1)
time.sleep(2)

# -----------------------
# MediaPipe
# -----------------------
mp_hands = mp.solutions.hands
hands = mp_hands.Hands(
    max_num_hands=1,
    min_detection_confidence=0.5,
    min_tracking_confidence=0.5
)

# -----------------------
# Frame queue
# -----------------------
frame_queue = Queue(maxsize=1)
stop_event = threading.Event()

# -----------------------
# Serial helpers
# -----------------------
serial_lock = threading.Lock()
last_cmd = [None]

def send_command(cmd):
    with serial_lock:
        if last_cmd[0] != cmd:
            ser.write(f"{cmd}\n".encode())
            last_cmd[0] = cmd

def stop_car():
    with serial_lock:
        ser.write(b"3\n")
        ser.write(b"6\n")
        last_cmd[0] = 'stop'

def rotate_left():
    send_command('2')
    send_command('4')

def rotate_right():
    send_command('1')
    send_command('5')

def move_forward():
    send_command('1')
    send_command('4')

def move_back():
    send_command('2')
    send_command('5')

# -----------------------
# Capture thread
# -----------------------
def capture_thread():
    while not stop_event.is_set():
        try:
            print("[INFO] Opening RTSP stream...")
            container = av.open(
                RTSP_URL,
                mode="r",
                options={
                    "rtsp_transport": "udp",
                    "fflags": "nobuffer+discardcorrupt",
                    "flags": "low_delay",
                    "max_delay": "0",
                    "reorder_queue_size": "0",
                }
            )
            for packet in container.demux(video=0):
                if stop_event.is_set():
                    break
                for frame in packet.decode():
                    img = frame.to_ndarray(format='bgr24')
                    img = cv2.resize(img, (WIDTH, HEIGHT))
                    if frame_queue.full():
                        try:
                            frame_queue.get_nowait()
                        except Empty:
                            pass
                    frame_queue.put(img)
        except Exception as e:
            print("[CAPTURE ERROR]", e)
            time.sleep(1)

# -----------------------
# Non-blocking search state machine
# -----------------------
class SearchState(Enum):
    IDLE        = auto()
    ROT_LEFT_1  = auto()
    PAUSE_1     = auto()
    ROT_RIGHT   = auto()
    PAUSE_2     = auto()
    ROT_LEFT_2  = auto()
    PAUSE_3     = auto()
    MOVE_BACK   = auto()
    PAUSE_4     = auto()
    DONE        = auto()

# Durations for each step (seconds)
SEARCH_DURATIONS = {
    SearchState.ROT_LEFT_1 : 1.5,
    SearchState.PAUSE_1    : 0.1,
    SearchState.ROT_RIGHT  : 3.0,
    SearchState.PAUSE_2    : 0.1,
    SearchState.ROT_LEFT_2 : 1.5,
    SearchState.PAUSE_3    : 0.1,
    SearchState.MOVE_BACK  : 0.5,
    SearchState.PAUSE_4    : 0.1,
}

SEARCH_SEQUENCE = [
    SearchState.ROT_LEFT_1,
    SearchState.PAUSE_1,
    SearchState.ROT_RIGHT,
    SearchState.PAUSE_2,
    SearchState.ROT_LEFT_2,
    SearchState.PAUSE_3,
    SearchState.MOVE_BACK,
    SearchState.PAUSE_4,
    SearchState.DONE,
]

search_state      = SearchState.IDLE
search_state_time = 0.0
search_attempts   = 0
MAX_SEARCH        = 5

def tick_search():
    """Call every frame when no hand is visible. Non-blocking."""
    global search_state, search_state_time, search_attempts

    now = time.time()

    # Start a new search cycle
    if search_state in (SearchState.IDLE, SearchState.DONE):
        if search_attempts >= MAX_SEARCH:
            stop_car()
            return
        search_state      = SearchState.ROT_LEFT_1
        search_state_time = now
        search_attempts  += 1

    elapsed = now - search_state_time

    # Check if it's time to advance
    if elapsed < SEARCH_DURATIONS.get(search_state, 0):
        # Still in current step — apply action
        if search_state == SearchState.ROT_LEFT_1:
            rotate_left()
        elif search_state == SearchState.ROT_RIGHT:
            rotate_right()
        elif search_state == SearchState.ROT_LEFT_2:
            rotate_left()
        elif search_state == SearchState.MOVE_BACK:
            move_back()
        else:
            stop_car()   # pauses
    else:
        # Advance to next state
        idx = SEARCH_SEQUENCE.index(search_state)
        search_state      = SEARCH_SEQUENCE[idx + 1] if idx + 1 < len(SEARCH_SEQUENCE) else SearchState.DONE
        search_state_time = now
        stop_car()

# -----------------------
# Main
# -----------------------
threading.Thread(target=capture_thread, daemon=True).start()

while True:
    try:
        img = frame_queue.get(timeout=3)
    except Empty:
        print("[WARN] No frame received...")
        continue

    # Always draw the center circle so it never disappears
    cv2.circle(img, FRAME_CENTER, R, (255, 0, 0), 2)

    # Hand detection on half-res
    small = cv2.resize(img, (320, 180))
    rgb = cv2.cvtColor(small, cv2.COLOR_BGR2RGB)
    rgb.flags.writeable = False
    results = hands.process(rgb)
    rgb.flags.writeable = True

    if results.multi_hand_landmarks:
        hand = results.multi_hand_landmarks[0]
        cx = int(sum(lm.x for lm in hand.landmark) / 21 * WIDTH)
        cy = int(sum(lm.y for lm in hand.landmark) / 21 * HEIGHT)
        dx = cx - FRAME_CENTER[0]

        cv2.circle(img, (cx, cy), 8, (0, 0, 255), -1)
        cv2.putText(img, "TRACKING", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)

        if abs(dx) > R:
            rotate_left() if dx < 0 else rotate_right()
        else:
            move_forward()

        # Reset search state when hand reappears
        search_state    = SearchState.IDLE
        search_attempts = 0

    else:
        cv2.putText(img, "SEARCHING...", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 165, 255), 2)
        tick_search()

    cv2.imshow("Hand Tracking", img)
    if cv2.waitKey(1) & 0xFF == 27:
        stop_event.set()
        stop_car()
        break

cv2.destroyAllWindows()
ser.close()