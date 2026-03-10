import tkinter as tk
from tkinter import scrolledtext
import math
import time
import threading
import requests
from PIL import Image, ImageTk
import io


CAMERA_URL = "http://192.168.0.67:5000/video"


class RobotGUI:

    def __init__(self, root, cmd_callback):

        self.root = root
        self.cmd_cb = cmd_callback

        self.us_values = {"US1":150,"US2":150,"US3":150}

        self.root.bind("<KeyPress>", self.on_key_press)
        self.root.bind("<KeyRelease>", self.on_key_release)

        self._setup_ui()

        # 카메라 스레드 시작
        threading.Thread(target=self.camera_loop, daemon=True).start()


    # =========================
    # UI 구성
    # =========================

    def _setup_ui(self):

        self.root.configure(bg="#f0f2f5")

        # 상단 컨테이너
        self.upper = tk.Frame(self.root,bg="#f0f2f5")
        self.upper.pack(fill="both",expand=True,padx=10,pady=10)

        # =========================
        # 왼쪽 레이더
        # =========================

        self.radar_frame = tk.Frame(self.upper,bg="white")
        self.radar_frame.pack(side="left",fill="both",expand=True)

        self.canvas = tk.Canvas(self.radar_frame,bg="white")
        self.canvas.pack(fill="both",expand=True)


        # =========================
        # 오른쪽 패널
        # =========================

        self.right = tk.Frame(self.upper,width=420,bg="#f0f2f5")
        self.right.pack(side="right",fill="y")

        # -----------------
        # 카메라 프레임
        # -----------------

        self.camera_frame = tk.Frame(self.right,bg="black",height=220)
        self.camera_frame.pack(fill="x")

        self.camera_label = tk.Label(self.camera_frame,bg="black")
        self.camera_label.pack(fill="both",expand=True)

        # -----------------
        # 버튼
        # -----------------

        btn_frame = tk.Frame(self.right,bg="#f0f2f5")
        btn_frame.pack(pady=10)

        btn_style = dict(
            font=("Malgun Gothic",12,"bold"),
            width=5,
            height=2,
            bg="#34495e",
            fg="white"
        )

        tk.Button(btn_frame,text="W",command=lambda:self.cmd_cb("F"),**btn_style).grid(row=0,column=1)

        tk.Button(btn_frame,text="A",command=lambda:self.cmd_cb("L"),**btn_style).grid(row=1,column=0)

        tk.Button(btn_frame,text="S",command=lambda:self.cmd_cb("B"),**btn_style).grid(row=1,column=1)

        tk.Button(btn_frame,text="D",command=lambda:self.cmd_cb("R"),**btn_style).grid(row=1,column=2)

        tk.Button(btn_frame,text="Z\nSTART",
                  command=lambda:self.cmd_cb("START"),
                  bg="#27ae60",fg="white",
                  width=7,height=2).grid(row=2,column=0,pady=10)

        tk.Button(btn_frame,text="X\nSTOP",
                  command=lambda:self.cmd_cb("X"),
                  bg="#e74c3c",fg="white",
                  width=7,height=2).grid(row=2,column=1,pady=10)


        # =========================
        # 로그창
        # =========================

        self.log_box = scrolledtext.ScrolledText(self.root,height=10)
        self.log_box.pack(fill="x",padx=10,pady=5)

        self.root.after(100,self.draw_radar)


    # =========================
    # 카메라 스트림
    # =========================

    def camera_loop(self):

        try:

            stream = requests.get(CAMERA_URL, stream=True)

            bytes_data = b''

            for chunk in stream.iter_content(chunk_size=1024):

                bytes_data += chunk

                a = bytes_data.find(b'\xff\xd8')
                b = bytes_data.find(b'\xff\xd9')

                if a != -1 and b != -1:

                    jpg = bytes_data[a:b+2]
                    bytes_data = bytes_data[b+2:]

                    img = Image.open(io.BytesIO(jpg))

                    img = img.resize((400,220))

                    photo = ImageTk.PhotoImage(img)

                    self.camera_label.configure(image=photo)
                    self.camera_label.image = photo

        except:
            print("Camera connection failed")


    # =========================
    # 레이더
    # =========================

    def draw_radar(self,data=None):

        if data:
            self.us_values.update(data)

        self.canvas.delete("all")

        w=self.canvas.winfo_width()
        h=self.canvas.winfo_height()

        cx=w//2
        cy=h-80

        scale=(h/200)*0.9

        mapping=[("US2",135),("US1",90),("US3",45)]

        pts=[cx,cy]

        for key,angle in mapping:

            dist=min(self.us_values.get(key,150),200)

            rad=math.radians(angle)

            px=cx+dist*scale*math.cos(rad)
            py=cy-dist*scale*math.sin(rad)

            pts.extend([px,py])

        pts.extend([cx,cy])

        self.canvas.create_polygon(pts,fill="#f1c40f",outline="#f39c12",width=2)

        self.canvas.create_polygon(
            cx-18,cy,
            cx+18,cy,
            cx,cy-30,
            fill="#2c3e50"
        )

        self.root.after(100,self.draw_radar)


    # =========================
    # 로그
    # =========================

    def write_log(self,msg):

        ts=time.strftime("%H:%M:%S")

        self.log_box.insert(tk.END,f"[{ts}] {msg}\n")

        self.log_box.see(tk.END)


    # =========================
    # 키보드
    # =========================

    def on_key_press(self,event):

        key=event.keysym.lower()

        if key=="w": self.cmd_cb("F")
        elif key=="s": self.cmd_cb("B")
        elif key=="a": self.cmd_cb("L")
        elif key=="d": self.cmd_cb("R")
        elif key=="x": self.cmd_cb("X")
        elif key=="z": self.cmd_cb("START")


    def on_key_release(self,event):

        key=event.keysym.lower()

        if key in ["w","a","s","d"]:
            self.cmd_cb("STOP")