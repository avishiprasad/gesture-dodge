import cv2
import mediapipe as mp

class GestureEngine:
    def __init__(self):
        self.cap = cv2.VideoCapture(0)

        self.mp_hands = mp.solutions.hands
        self.hands = self.mp_hands.Hands(
            max_num_hands=1,
            min_detection_confidence=0.7,
            min_tracking_confidence=0.7
        )

        self.mp_draw = mp.solutions.drawing_utils

    def detect_gesture(self):
        ret, frame = self.cap.read()
        if not ret:
            return None

        frame = cv2.flip(frame, 1)
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = self.hands.process(rgb)

        gesture = None

        if results.multi_hand_landmarks:
            hand_landmarks = results.multi_hand_landmarks[0]
            self.mp_draw.draw_landmarks(frame, hand_landmarks, self.mp_hands.HAND_CONNECTIONS)

            lm = hand_landmarks.landmark

            fingers = []

            # Index
            fingers.append(lm[8].y < lm[6].y)
            # Middle
            fingers.append(lm[12].y < lm[10].y)
            # Ring
            fingers.append(lm[16].y < lm[14].y)
            # Pinky
            fingers.append(lm[20].y < lm[18].y)

            # Thumb (horizontal check)
            fingers.append(lm[4].x < lm[3].x)

            if all(fingers[:4]) and fingers[4]:
                gesture = "palm"

            elif not any(fingers):
                gesture = "fist"

            elif (
                    lm[8].y < lm[6].y and   # index up
                    lm[12].y > lm[10].y and
                    lm[16].y > lm[14].y and
                    lm[20].y > lm[18].y
                ):
    
                gesture = "point"

        if gesture:
            cv2.putText(frame, gesture.upper(), (20, 50),
                        cv2.FONT_HERSHEY_SIMPLEX, 1.5, (0,255,0), 3)

        cv2.imshow("Gesture Camera", frame)
        cv2.waitKey(1)

        return gesture

    def release(self):
        self.cap.release()
        cv2.destroyAllWindows()