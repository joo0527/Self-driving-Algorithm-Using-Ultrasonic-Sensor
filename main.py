import tkinter as tk

from gui_display import RobotGUI
from mqtt_handler import MQTTHandler
from auto_driver import AutoDriver


# =========================
# MQTT / AUTO DRIVER
# =========================
mqtt = MQTTHandler()
auto_driver = AutoDriver(mqtt)


# =========================
# GUI 명령 처리
# =========================
def handle_cmd(cmd: str):
    """
    RobotGUI에서 버튼/키 입력 등으로 넘어오는 명령을 처리.
    mqtt_handler.py의 CMD_TOPIC(예: robot/1/cmd)로 publish 됨.
    """

    if cmd == "F":
        mqtt.send_cmd("D,120")

    elif cmd == "B":
        mqtt.send_cmd("D,-120")

    elif cmd == "L":
        mqtt.send_cmd("T,-120")

    elif cmd == "R":
        mqtt.send_cmd("T,120")

    elif cmd == "STOP":
        # 정지: 속도/조향 모두 0
        mqtt.send_cmd("D,0")
        mqtt.send_cmd("T,0")

    elif cmd == "X":
        # 즉시 정지(아두이노 정책에 따라)
        mqtt.send_cmd("X")

    elif cmd == "START":
        # 자동주행 시작
        auto_driver.start()


# =========================
# MQTT 센서 수신 -> GUI 반영(스레드 안전)
# =========================
# 최신값 유지(레이더를 누적 표시하고 싶으면 사용)
latest = {
    "US1": None,
    "US2": None,
    "US3": None,
    "USA": None,
    "SAFE": None,
}


def telemetry_callback(topic: str, msg: str):
    """
    mqtt_handler.py에서 on_message -> callback(topic, payload)로 들어옴.
    ⚠️ Paho MQTT는 loop_start() 사용 시 콜백이 다른 스레드에서 실행될 수 있음.
       따라서 Tkinter(=gui) 업데이트는 root.after로 메인스레드에서만 처리.
    """

    # 디버그: 지금 수신 자체가 되는지 확인용 (원하면 주석 처리)
    print("RX:", topic, msg)

    def ui_update():
        try:
            parts = msg.split(",")

            # 형식 예)
            # US1,120
            # US2,4
            # US3,115
            # USA,79
            # SAFE,DEADMAN
            kind = parts[0].strip()

            if kind in ("US1", "US2", "US3", "USA"):
                # 숫자 값
                if len(parts) >= 2:
                    try:
                        val = int(parts[1])
                    except ValueError:
                        val = None

                    latest[kind] = val

                    # AutoDriver는 US1만 쓰는 구조일 가능성이 높아서 US1만 업데이트
                    if kind == "US1" and val is not None:
                        auto_driver.update_distance(val)

                    # 레이더는 누적 표시가 더 직관적이라 최신값을 모두 전달
                    radar_payload = {}
                    for k in ("US1", "US2", "US3"):
                        if latest[k] is not None:
                            radar_payload[k] = latest[k]

                    # radar_payload가 비어있지 않을 때만 그리기
                    if radar_payload:
                        gui.draw_radar(radar_payload)

            elif kind == "SAFE":
                # SAFE,DEADMAN / SAFE,HARD_STOP / SAFE,RELEASE 등
                status = parts[1].strip() if len(parts) >= 2 else ""
                latest["SAFE"] = status

                # GUI에 상태 표시 기능이 있으면 호출(없으면 로그만)
                if hasattr(gui, "set_status"):
                    gui.set_status(f"SAFE: {status}")

            # 로그는 항상 남기기
            gui.write_log(msg)

        except Exception as e:
            # 디버그를 위해 에러는 묻지 말고 로그로 남김
            gui.write_log(f"[TELEM_ERR] {e} / msg={msg}")

    # Tkinter 메인 스레드에서 실행
    root.after(0, ui_update)


# =========================
# GUI 시작
# =========================
root = tk.Tk()
root.title("Smart Robot Control")

gui = RobotGUI(root, handle_cmd)

# MQTT 콜백 연결 후 시작
mqtt.set_callback(telemetry_callback)
mqtt.start()

root.mainloop()