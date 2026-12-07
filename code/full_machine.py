import time, glob, math, cv2
from picamera2 import Picamera2
from edge_impulse_linux.image import ImageImpulseRunner
from pydobotplus import Dobot
from gate2 import TwoFlaps

MODEL = "/home/aarthi/tomato/model.eim"
CONF = 0.8          # how sure the model must be
TRAVEL_S = 5.0

PICK  = (237.9, 20.6, -15.3)  # tomato spot (2 mm lower than touching)
PLACE = (29.1, -260.6, 63.0)  # belt, before the camera
SAFE_Z = 90

d = Dobot(port=glob.glob("/dev/ttyACM*")[0])
d.speed(50, 50)

def go(x, y, z):
    r = math.degrees(math.atan2(y, x))
    d.move_to(x, y, z, r, wait=True)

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
    d.conveyor_belt(0.5, direction=-1, interface=1)
    print("Machine ready.")
    try:
        while True:
            if input("Put a tomato in place, then press Enter (q to quit): ").strip() == "q":
                break
            print("Dobot: picking tomato...")
            pick_and_place()
            print("Watching camera...")
            last, start = None, time.time()
            label = None
            while time.time() - start < 25:
                best, score = classify(runner, cam)
                if best != "Empty" and score >= CONF and best == last:
                    label = best
                    break
                last = best
                time.sleep(0.1)
            if label is None:
                print("No tomato seen - check the camera")
                continue
            print("Tomato:", label, round(score, 2), "-> sorting")
            time.sleep(TRAVEL_S)
            flaps.sort(label)
            print("Done:", label)
    finally:
        d.conveyor_belt(0, direction=-1, interface=1)
        d.suck(False)
        d.close()
        cam.stop()
        print("Machine stopped.")
