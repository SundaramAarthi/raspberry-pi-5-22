import time
from flap_gate import Flap

S1 = {"pin": 18, "straight": 100, "across": 40}   # servo 1, back side -> Ripe (new servo)
S2 = {"pin": 13, "straight": 100, "across": 150}  # servo 2, front side -> Unripe
HOLD_S = 7.0
BACK_S = 1.0      # time to hold the flap straight so it fully reaches the edge
EXTRA = {"ripe": 2.5, "unripe": 0.0}   # extra wait before the flap moves (seconds)

def hold(f, angle, secs):
    end = time.time() + secs
    while time.time() < end:
        f.goto(angle)     # keep sending so the servo really gets there

class TwoFlaps:
    def __init__(self):
        self.f1 = Flap(pin=S1["pin"])
        self.f2 = Flap(pin=S2["pin"])
        hold(self.f1, S1["straight"], BACK_S)
        hold(self.f2, S2["straight"], BACK_S)

    def straight(self):
        hold(self.f1, S1["straight"], BACK_S)
        hold(self.f2, S2["straight"], BACK_S)

    def sort(self, label, hold_s=HOLD_S):
        key = str(label).strip().lower()
        if key == "ripe":
            f, s = self.f1, S1
        elif key == "unripe":
            f, s = self.f2, S2
        else:
            self.straight()   # Rotten: make sure both flaps are at the edge
            return
        time.sleep(EXTRA[key])           # wait a little more for this flap
        hold(f, s["across"], hold_s)     # push across and hold firm
        hold(f, s["straight"], BACK_S)   # go fully back to the edge

    def close(self):
        self.f1.close(); self.f2.close()
    def __enter__(self): return self
    def __exit__(self, *a): self.close()

if __name__ == "__main__":
    with TwoFlaps() as g:
        for label in ("Rotten", "Ripe", "Unripe", "Rotten"):
            print("sorting:", label); g.sort(label); time.sleep(0.5)
