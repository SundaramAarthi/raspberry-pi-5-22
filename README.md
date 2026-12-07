# Tomato Sorting Machine using Raspberry Pi

BEng Robotics and Artificial Intelligence – Individual Major Project (6FTC2062)
**Sundaram Aarthi (000DNUKC)** · Supervisor: **Wong Kim Siong** · University of Hertfordshire · 2026

A low-cost machine that sorts tomatoes into **Ripe**, **Unripe** and **Rotten** bins. A Dobot Magician places each tomato on a conveyor belt, a Raspberry Pi AI Camera looks at it, an Edge Impulse model running on a Raspberry Pi 5 decides its class, and two 3D-printed servo flaps push it into the right bin.

---

## How it works

1. The **Dobot Magician** picks a tomato with its suction cup and places it at the start of the belt (rotten tomatoes are placed by hand to keep the shared equipment clean).
2. The belt runs until the **AI Camera** sees a tomato, then **stops the belt under the camera**.
3. The **MobileNetV2** model classifies the still tomato. It needs the same answer twice in a row with at least 0.8 confidence.
4. The belt starts again and, after a fixed delay, the correct flap moves:
   - **Ripe** → back flap (GPIO 18) pushes it into the Ripe bin
   - **Unripe** → front flap (GPIO 13) pushes it into the Unripe bin
   - **Rotten** → no flap moves; it falls off the end into the Rotten bin
5. The program waits for the next tomato.

See `diagrams/` for the block diagram, flowchart, wiring diagram and photos.

---

## Hardware

| Part | Use |
|---|---|
| Raspberry Pi 5 (8 GB) + 27 W USB-C supply | Runs the model and controls everything |
| Raspberry Pi AI Camera (Sony IMX500) | Captures images, on a 3D-printed stand about 30 cm above the belt |
| Dobot Magician V2 + conveyor kit + suction cup | Loads tomatoes; conveyor on Stepper 2 port |
| 2 × SG90 servo | Drive the two sorting flaps |
| 3D-printed parts (PLA) | Servo brackets, 160 mm flaps, camera stand (Fusion 360) |

### Wiring

| Servo wire | Back servo (Ripe) | Front servo (Unripe) |
|---|---|---|
| Orange (signal) | Pin 12 (GPIO 18) | Pin 33 (GPIO 13) |
| Red (5 V) | Pin 2 | Pin 4 |
| Brown (GND) | Pin 6 | Pin 9 |

- AI Camera → CSI port (CAM0)
- Dobot → USB (port found automatically, `/dev/ttyACM*`)
- Dobot suction cup servo → GP3; air pump → GP1 + SW1; conveyor → Stepper 2

---

## Software

- Raspberry Pi OS (64-bit), Python 3, Thonny
- Edge Impulse Studio – MobileNetV2 96×96 (width 0.35), transfer learning, 20 cycles, data augmentation and auto-weight classes, deployed as **float32 Linux (AArch64) `.eim`**
- Libraries: `edge_impulse_linux`, `picamera2`, `opencv-python`, `pydobotplus`, `gpiod`

### Install

```bash
sudo apt install imx500-all python3-libgpiod
pip install edge_impulse_linux pydobotplus opencv-python --break-system-packages
```

Copy the files in `code/` and the model to `/home/aarthi/tomato/` and name the model `model.eim`.

### Code files

| File | Purpose |
|---|---|
| `flap_gate.py` | Low-level servo control using gpiod (50 Hz pulses on the Pi 5) |
| `gate2.py` | Both flaps: angles, hold time and extra wait per flap |
| `move.py` | Type an angle to move one servo (used to calibrate the flaps) |
| `live_test.py` | Prints the live model result from the camera |
| `full_machine_stop.py` | **Final program**: Dobot + camera + model + belt + flaps, stops the belt under the camera |
| `full_machine.py` | Earlier full program (classifies while the belt is moving) |
| `sorter.py` | Camera + model + belt + flaps, without the Dobot |
| `belt_test.py`, `stop_belt.py` | Start / stop the conveyor |
| `kick_test.py`, `test_photo.py`, `capture_photos.sh` | Early flap, model and photo-capture tests |
| `flap_angles.json` | Angles from the early single-flap gate |

### Run

Open `full_machine_stop.py` in Thonny and click **Run**.
- **Enter** – the Dobot loads a tomato from the pick spot
- **h** – place a tomato on the belt by hand (used for rotten tomatoes)
- **q** – quit

### Final settings

| Setting | Value |
|---|---|
| Back flap (Ripe), GPIO 18 | straight 100°, across 40° |
| Front flap (Unripe), GPIO 13 | straight 100°, across 150° |
| Confidence threshold | 0.8, same class twice in a row |
| Belt restart → flaps | 5.0 s (+2.5 s for Ripe, +0.5 s for Unripe) |
| Flap hold time | 7 s |
| Rotten: belt keeps running | 6 s |
| Belt speed / direction | 0.5, direction −1 |
| Dobot pick / place | (237.9, 20.6, −15.3) / (29.1, −260.6, 63.0), safe Z 90 |

---

## Results

- Edge Impulse test set (float32): **96.2 %** (Ripe 94.1 %, Rotten 97.3 %, Unripe 96.8 %) – above the 85 % target
- Live on the belt with the final model: Ripe about 0.93–0.97, Unripe about 0.97, Rotten up to 0.99
- Full cycle working: the Dobot loads, the camera classifies and the flaps sort
- Known limits: Ripe and Rotten are sometimes confused (both red); results depend on lighting and on what is in the camera view, so the model was retrained with photos from the final set-up

## Videos

All videos are on YouTube (unlisted).

**Full machine**
- Ripe sort: https://youtu.be/YgiaIoACyc0
- Unripe sort: https://youtu.be/8fTPk0TchuY
- Rotten sort: https://youtu.be/pKMkcK4Wogo

**Part tests**
- Belt moving check: https://youtu.be/WKhOz71AZ2g
- Dobot movement check: https://youtube.com/shorts/og1ElHbomTk
- Suction power test check: https://youtube.com/shorts/5P5bpVusdg0
- Test servo for ripe: https://youtube.com/shorts/CCUOxvDkxy4
- Servo flapper move check: https://youtube.com/shorts/ev6sSBW_XRE
- Two servo movement check: https://youtube.com/shorts/vCpDa5R85yQ
- Final two servo flapper test: https://youtube.com/shorts/hTvYxyRRAaY

## Model history

| Run | Change |
|---|---|
| 1–2 | Kaggle Tomatoes Dataset only, then augmentation + auto-weight |
| 3–6 | Own belt photos added; Empty class; photos from the final camera position |
| 7 | 20 Rotten belt photos |
| 8 | 20 Ripe + 20 Rotten belt photos |
| 9–10 | 20 Ripe + 20 Rotten photos in the final demo set-up |

---

## Repository contents

- `code/` – Python programs
- `cad/` – Fusion 360 and STL files
- `diagrams/` – block diagram, flowchart and wiring diagrams
- `images/` – photos of the machine and test screenshots
- `results/` – Gantt charts, logbooks, report, slides and test results
- `videos/` – test and demo videos

## Future work

Stronger servos (MG90S) on an external 5 V supply, a lit enclosure around the camera, more varied training photos, a camera for the Dobot to pick from any position, and a sensor at the flaps instead of fixed timing.

## Acknowledgements

Supervisor Wong Kim Siong, Ms Sarina and the laboratory staff. Dataset: Kaggle Tomatoes Dataset (CC0).
