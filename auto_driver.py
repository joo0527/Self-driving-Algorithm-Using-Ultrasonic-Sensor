import time
import threading


class AutoDriver:

    def __init__(self, mqtt):

        self.mqtt = mqtt
        self.running = False
        self.auto_enabled = False
        self.thread = None

        self.us1 = None

        self.auto_state = "FORWARD"
        self.state_t0 = 0

        self.FORWARD_SPEED = 120
        self.REVERSE_SPEED = 90
        self.TURN_SPEED = 120

        self.AVOID_CM = 50
        self.HARD_STOP_CM = 25

    def update_distance(self, us1):
        self.us1 = us1

    def start(self):

        if self.running:
            return

        self.running = True
        self.auto_enabled = True

        self.thread = threading.Thread(target=self.loop)
        self.thread.daemon = True
        self.thread.start()

    def stop(self):

        self.auto_enabled = False
        self.running = False

        self.mqtt.send_cmd("X")

    def loop(self):

        while self.running:

            if not self.auto_enabled:
                time.sleep(0.1)
                continue

            if self.us1 is None:
                time.sleep(0.1)
                continue

            if self.us1 <= self.HARD_STOP_CM:
                self.mqtt.send_cmd("X")
                self.auto_enabled = False
                continue

            if self.us1 <= self.AVOID_CM:

                self.mqtt.send_cmd("T,-120")
                time.sleep(1)

                self.mqtt.send_cmd("D,-90")
                time.sleep(1.5)

                self.mqtt.send_cmd("T,120")
                time.sleep(1)

            else:

                self.mqtt.send_cmd("D,120")
                self.mqtt.send_cmd("T,0")

            time.sleep(0.05)