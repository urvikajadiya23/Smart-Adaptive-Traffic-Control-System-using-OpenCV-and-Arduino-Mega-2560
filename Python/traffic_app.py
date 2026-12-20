"""Tabletop traffic prototype: OpenCV camera, Flask dashboard, Arduino serial."""
import os
import threading
import time
import cv2
import numpy as np
import serial
from flask import Flask, Response, jsonify, render_template_string

app = Flask(__name__)
URL = os.getenv('CAMERA_URL', 'http://10.134.82.143:8080/video')
PORT = os.getenv('ARDUINO_PORT', 'COM5')
BAUD = 9600
DIRECTIONS = ('N', 'E', 'S', 'W')
MIN_GREEN, MAX_GREEN, SECONDS_PER_CAR = 5, 20, 2.5
SEND_INTERVAL = 3
lock = threading.Lock()
latest_frame = None
frame_time = 0.0
counts = {d: 0 for d in DIRECTIONS}
connected = False
arduino_status = 'Unknown'


def green_seconds(n):
    return min(MAX_GREEN, max(MIN_GREEN, n * SECONDS_PER_CAR))


def regions(frame):
    h, w = frame.shape[:2]
    x0, x1 = int(.2*w), int(.8*w)
    square = frame[:, x0:x1]
    h, w = square.shape[:2]
    sh = int(.4*h)
    # Tune these regions to match the camera view of the road model.
    return {'N': square[:sh, w//4:3*w//4],
            'E': square[h//2-sh//2:h//2+sh//2, max(0,w-sh):w],
            'S': square[h-sh:, w//4:3*w//4],
            'W': square[h//2-sh//2:h//2+sh//2, :min(sh,w)]}


def detect(region):
    hsv = cv2.cvtColor(region, cv2.COLOR_BGR2HSV)
    mask = cv2.inRange(hsv, np.array([5,100,100]), np.array([30,255,255]))
    kernel = np.ones((5,5), np.uint8)
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    return [cv2.boundingRect(c) for c in contours if cv2.contourArea(c)>500]


def capture():
    global latest_frame, frame_time
    while True:
        cap = cv2.VideoCapture(URL)
        try:
            while cap.isOpened():
                ok, frame = cap.read()
                if not ok or frame is None:
                    break
                with lock:
                    latest_frame = frame
                    frame_time = time.monotonic()
        finally:
            cap.release()
            with lock:
                latest_frame = None
                frame_time = 0
        time.sleep(1)


def snapshot():
    with lock:
        if latest_frame is None or time.monotonic()-frame_time > 5:
            return None
        return latest_frame.copy()


def control():
    global counts, connected, arduino_status
    board = None
    while True:
        frame = snapshot()
        if frame is not None:
            try:
                zones = regions(frame)
                new_counts = {d: len(detect(zones[d])) for d in DIRECTIONS}
                with lock:
                    counts = new_counts
            except cv2.error as exc:
                print('Detection error:', exc)
                frame = None
        if board is None:
            try:
                board = serial.Serial(PORT, BAUD, timeout=0.1, write_timeout=1)
                time.sleep(2)  # Mega may reset on opening serial
                with lock:
                    connected = True
            except (serial.SerialException, OSError) as exc:
                print('Serial unavailable:', exc)
        if board is not None:
            try:
                # Do not send stale camera counts; Arduino uses its timeout fallback.
                if frame is not None:
                    msg = ','.join(str(new_counts[d]) for d in DIRECTIONS)+'\n'
                    board.write(msg.encode('ascii'))
                while board.in_waiting:
                    line = board.readline().decode(errors='replace').strip()
                    if line.startswith('MODE '):
                        with lock:
                            arduino_status = line[5:]
                    elif line:
                        print('Arduino:', line)
            except (serial.SerialException, OSError) as exc:
                print('Serial error:', exc)
                try:
                    board.close()
                except OSError:
                    pass
                board = None
                with lock:
                    connected = False
                    arduino_status = 'Unknown'
        time.sleep(SEND_INTERVAL)


def frames(direction):
    while True:
        frame = snapshot()
        if frame is None:
            time.sleep(.2)
            continue
        try:
            region = regions(frame)[direction].copy()
            for x,y,w,h in detect(region):
                cv2.rectangle(region,(x,y),(x+w,y+h),(0,255,0),2)
            ok, jpg = cv2.imencode('.jpg',region)
            if ok:
                yield b'--frame\r\nContent-Type: image/jpeg\r\n\r\n'+jpg.tobytes()+b'\r\n'
        except cv2.error:
            pass
        time.sleep(.05)


@app.route('/video_feed/<direction>')
def video_feed(direction):
    if direction not in DIRECTIONS:
        return 'Invalid direction', 404
    return Response(frames(direction), mimetype='multipart/x-mixed-replace; boundary=frame')


@app.route('/api/status')
def status():
    with lock:
        c = counts.copy()
        ok = connected
        mode = arduino_status
    return jsonify(counts=c, timings={d:green_seconds(c[d]) for d in DIRECTIONS},
                   camera_online=snapshot() is not None, serial_connected=ok, mode=mode)


@app.route('/')
def index():
    return render_template_string('''<!doctype html><html><head><meta name="viewport" content="width=device-width, initial-scale=1"><title>Traffic dashboard</title>
    <style>body{background:#111827;color:#eee;font-family:monospace;text-align:center}.grid{display:grid;grid-template-columns:1fr 1fr;gap:12px;max-width:800px;margin:auto}.box{border:2px solid #34d399;padding:10px;border-radius:8px}img{width:100%}</style></head><body>
    <h1>Smart Traffic Control</h1><p id="status">Connecting...</p><div class="grid">
    {% for d in directions %}<div class="box"><img src="{{url_for('video_feed',direction=d)}}"><p id="{{d}}">{{d}}</p></div>{% endfor %}</div>
    <p>Camera counts and estimated green times (not night-mode IR counts).</p>
    <script>async function update(){try{let r=await fetch('/api/status');let s=await r.json();
    document.getElementById('status').textContent='Camera: '+(s.camera_online?'online':'offline')+' | Arduino: '+(s.serial_connected?'connected':'offline')+' | Mode: '+s.mode;
    for(let d of ['N','E','S','W'])document.getElementById(d).textContent=d+' - '+(s.camera_online?s.counts[d]+' cars - '+s.timings[d]+'s':'camera offline');
    }catch(e){console.warn(e)}}update();setInterval(update,1000);</script></body></html>''', directions=DIRECTIONS)


if __name__ == '__main__':
    threading.Thread(target=capture, daemon=True).start()
    threading.Thread(target=control, daemon=True).start()
    app.run(host='127.0.0.1', port=5900, threaded=True, use_reloader=False)
