from gesture.gesture_engine import GestureEngine
from game.game_engine import GameEngine

if __name__ == "__main__":
    gesture_engine = GestureEngine()
    game = GameEngine()

    game.run(gesture_engine)

    gesture_engine.release()