import cv2
import mediapipe as mp

print("Starting program...")

cap = cv2.VideoCapture(0)

if not cap.isOpened():
    print("Camera failed to open")
else:
    print("Camera opened successfully")

mp_hands = mp.solutions.hands
hands = mp_hands.Hands()
mp_draw = mp.solutions.drawing_utils

print("Entering loop...")

while True:
    ret, frame = cap.read()
    if not ret:
        print("Frame not received")
        break

    print("Frame received")

    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    results = hands.process(rgb)

    print("Processed frame")

    if results.multi_hand_landmarks:
        print("Hand detected")
        for hand_landmarks in results.multi_hand_landmarks:
            mp_draw.draw_landmarks(frame, hand_landmarks, mp_hands.HAND_CONNECTIONS)

    cv2.imshow("MediaPipe Test", frame)

    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()