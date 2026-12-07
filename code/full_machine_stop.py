import time, glob, math, cv2
from picamera2 import Picamera2
from edge_impulse_linux.image import ImageImpulseRunner
from pydobotplus import Dobot
from gate2 import TwoFlaps

MODEL = "/home/aarthi/tomato/model.eim"
CONF = 0.8          # how sure the model must be
SEEN = 0.5          # a tomato has arrived under the camera
CHECK_S = 4.0       # max time to check the still tomato
TRAVEL_S = 5.0      # belt restart -> flaps (Ripe gets extra in gate2.py)
UNRIPE_DELAY = 0.5   # extra wait for the purple flap
ROTTEN_RUN = 6.0   # keep belt running so rotten falls off the end

PICK  = (237.9, 20.6, -15.3)  # tomato spot (2 mm lower than touching)
PLACE = (29.1, -260.6, 63.0)  # belt, before the camera
SAFE_Z = 90

d = Dobot(port=glob.glob("/dev/ttyACM*")[0])
d.speed(50, 50)

def go(x, y, z):
    r = math.degrees(math.atan2(y, x))
    d.move_to(x, y, z, r, wait=True)

def belt(on):
    d.conveyor_belt(0.5 if on else 0, direction=-1, interface=1)

def pick_and_place():
    go(PICK[0], PICK[1], SAFE_Z)
    go(*PICK)
    d.suck(True); time.sleep(1.5)
    go(PICK[0], PICK[1], SAFE_Z)
    go(PLACE[0], PLACE[1], SAFE_Z)
    go(*PLACE)
    d.suck(False); time.sleep(0.3)
    go(PLACE[0], PLACE[1], SAFE_Z)
    go(PICK[0], PICK[1], SAFE_Z)       # move arm out of the camera view

def classify(runner, cam):
    img = cv2.cvtColor(cam.capture_array(), cv2.COLOR_BGR2RGB)
    f, _ = runner.get_features_from_image_auto_studio_settings(img)
    s = runner.classify(f)["result"]["classification"]
    best = max(s, key=s.get)
    return best, s[best]

with ImageImpulseRunner(MODEL) as runner, TwoFlaps() as flaps:
    runner.init()
    cam = Picamera2()
    cam.configure(cam.create_preview_configuration(main={"size": (640, 480), "format": "RGB888"}))
    cam.start(); time.sleep(2)
    print("Machine ready (stop-at-camera version).")
    try:
        while True:
            k = input("Enter = Dobot loads tomato, h = place by hand, q = quit: ").strip().lower()
            if k == "q":
                break
            if k == "h":
                print("Place the tomato on the belt now.")
            else:
                print("Dobot: picking tomato...")
                pick_and_place()

            # 1. run the belt until a tomato is under the camera
            belt(True)
            print("Watching camera...")
            seen, start = False, time.time()
            while time.time() - start < 25:
                best, score = classify(runner, cam)
                if best != "Empty" and score >= SEEN:
                    seen = True
                    break
                time.sleep(0.1)
            belt(False)
            if not seen:
                print("No tomato seen - check the camera")
                continue
            print("Tomato under camera - belt stopped")

            # 2. check the still tomato
            time.sleep(0.5)
            last, label, tally = None, None, {}
            end = time.time() + CHECK_S
            while time.time() < end:
                best, score = classify(runner, cam)
                print("  ", best, round(score, 2))
                if best != "Empty":
                    tally[best] = tally.get(best, 0) + score
                    if score >= CONF and best == last:
                        label = best
                        break
                last = best
                time.sleep(0.2)
            if label is None:
                label = max(tally, key=tally.get) if tally else "Rotten"
                print("Not fully sure - best guess:", label)

            # 3. start the belt again and sort
            print("Tomato:", label, "-> sorting")
            belt(True)
            time.sleep(TRAVEL_S)
            if label == "Unripe": time.sleep(UNRIPE_DELAY)
            flaps.sort(label)
            if label == "Rotten": time.sleep(ROTTEN_RUN)
            belt(False)
            print("Done:", label)
    finally:
        belt(False)
        d.suck(False)
        d.close()
        cam.stop()
        print("Machine stopped.")
