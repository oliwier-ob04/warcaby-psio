import json
from pathlib import Path


# Obliczanie długości pojedynczego ruchu
def dlugosc_ruchu(ruch):
    poczatek = ruch["from"]
    koniec = ruch["to"]

    dx = abs(ord(koniec[0]) - ord(poczatek[0]))
    dy = abs(int(koniec[1]) - int(poczatek[1]))

    return max(dx, dy)


# Obliczanie średniej długości ruchu gracza
def srednia_dlugosc_ruchu(ruchy, gracz):
    dlugosci = []

    for ruch in ruchy:
        if ruch["player"] == gracz:
            dlugosci.append(dlugosc_ruchu(ruch))

    if len(dlugosci) == 0:
        return 0

    return sum(dlugosci) / len(dlugosci)


# Testowanie funkcji
if __name__ == "__main__":
    sciezka = Path(__file__).parent / "test_data.json"

    with open(sciezka, encoding="utf-8") as plik:
        ruchy = json.load(plik)

    print("Średnia długość ruchu:")
    print("Białe:", srednia_dlugosc_ruchu(ruchy, "white"))
    print("Czarne:", srednia_dlugosc_ruchu(ruchy, "black"))
