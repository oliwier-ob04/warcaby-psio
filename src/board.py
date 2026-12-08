import cv2

def znajdz_bialy_prostokat(frame):
    szary = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    rozmyty = cv2.GaussianBlur(szary, (5, 5), 0)
    _, prog = cv2.threshold(rozmyty, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    kontury, _ = cv2.findContours(prog, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    for kontur in sorted(kontury, key=cv2.contourArea, reverse=True):
        if cv2.contourArea(kontur) < 5000:
            break
        obwod = cv2.arcLength(kontur, True)
        wierzcholki = cv2.approxPolyDP(kontur, 0.02 * obwod, True)
        if len(wierzcholki) == 4:
            cv2.drawContours(frame, [wierzcholki], -1, (0, 255, 0), 3)
            return wierzcholki
    return None
