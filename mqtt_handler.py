import paho.mqtt.client as mqtt

BROKER = "192.168.0.63"

CMD_TOPIC = "robot/1/cmd"
TEL_TOPIC = "robot/1/telemetry"

class MQTTHandler:
    def __init__(self):
        self.client = mqtt.Client()
        self.callback = None

        self.client.on_connect = self.on_connect
        self.client.on_message = self.on_message

    def set_callback(self, cb):
        self.callback = cb

    def start(self):
        self.client.connect(BROKER, 1883, 60)
        self.client.loop_start()

    def on_connect(self, client, userdata, flags, rc):
        print("MQTT Connected rc =", rc)
        client.subscribe(TEL_TOPIC)
        print("Subscribed:", TEL_TOPIC)

    def on_message(self, client, userdata, msg):
        payload = msg.payload.decode(errors="ignore")
        if self.callback:
            self.callback(msg.topic, payload)

    def send_cmd(self, cmd):
        self.client.publish(CMD_TOPIC, cmd)