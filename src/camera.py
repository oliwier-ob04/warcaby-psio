import cv2

def pobierz_klatke(indeks_kamery: int = 2, sciezka_zapisu: str = "data/klatka.png"):
    cap = cv2.VideoCapture(indeks_kamery)
    ret, frame = cap.read()
    cap.release()
    if not ret:
        raise RuntimeError("Nie udało się pobrać obrazu z kamery.")
    cv2.imwrite(sciezka_zapisu, frame)
    return frame

if __name__ == "__main__":
    pobierz_klatke()
