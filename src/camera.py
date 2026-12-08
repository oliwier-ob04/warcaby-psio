from http.server import BaseHTTPRequestHandler, HTTPServer
import cv2
from board import znajdz_bialy_prostokat

cap = cv2.VideoCapture(2, cv2.CAP_V4L2)

class StreamHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-type", "multipart/x-mixed-replace; boundary=frame")
        self.end_headers()
        while True:
            ret, frame = cap.read()
            if not ret:
                break
            znajdz_bialy_prostokat(frame)
            _, jpg = cv2.imencode(".jpg", frame)
            self.wfile.write(b"--frame\r\nContent-Type: image/jpeg\r\n\r\n" + jpg.tobytes() + b"\r\n")

print("Otwórz w przeglądarce: http://127.0.0.1:8080")
HTTPServer(("127.0.0.1", 8080), StreamHandler).serve_forever()
