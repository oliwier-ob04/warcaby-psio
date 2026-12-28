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
# Zliczanie liczby bić gracza
def liczba_bic(ruchy, gracz):
    licznik = 0

    for ruch in ruchy:
        if ruch["player"] == gracz:
            licznik += ruch["captures"]

    return licznik
# Zliczanie promocji na damkę
def liczba_damek(ruchy, gracz):
    licznik = 0

    for ruch in ruchy:
        if ruch["player"] == gracz and ruch["promotion"]:
            licznik += 1

    return licznik
# Obliczanie średniego czasu ruchu gracza
def sredni_czas_ruchu(ruchy, gracz):
    czasy = []

    for ruch in ruchy:
        if ruch["player"] == gracz:
            czasy.append(ruch["time"])

    if len(czasy) == 0:
        return 0

    return sum(czasy) / len(czasy)
# Zliczanie błędów strategicznych gracza
def liczba_bledow(ruchy, gracz):
    licznik = 0

    for ruch in ruchy:
        if ruch["player"] == gracz and ruch["error"]:
            licznik += 1

    return licznik
# Klasyfikacja poziomu gracza
def poziom_gracza(ruchy, gracz):
    liczba_ruchow = 0

    for ruch in ruchy:
        if ruch["player"] == gracz:
            liczba_ruchow += 1

    if liczba_ruchow == 0:
        return "Brak danych"

    procent_bledow = liczba_bledow(ruchy, gracz) / liczba_ruchow * 100

    if procent_bledow <= 10:
        return "Zaawansowany"
    elif procent_bledow <= 30:
        return "Średniozaawansowany"
    else:
        return "Początkujący"
# Kompleksowa analiza stylu gry
def analiza_stylu(ruchy, gracz):
    return {
        "srednia_dlugosc_ruchu": srednia_dlugosc_ruchu(ruchy, gracz),
        "liczba_bic": liczba_bic(ruchy, gracz),
        "liczba_damek": liczba_damek(ruchy, gracz),
        "sredni_czas_ruchu": sredni_czas_ruchu(ruchy, gracz),
        "liczba_bledow": liczba_bledow(ruchy, gracz),
        "poziom_gracza": poziom_gracza(ruchy, gracz)
    }
# Testowanie funkcji
if __name__ == "__main__":
    sciezka = Path(__file__).parent / "test_data.json"

    with open(sciezka, encoding="utf-8") as plik:
        ruchy = json.load(plik)

    print("Średnia długość ruchu:")
    print("Białe:", srednia_dlugosc_ruchu(ruchy, "white"))
    print("Czarne:", srednia_dlugosc_ruchu(ruchy, "black"))
    print("\nLiczba bić:")
    print("Białe:", liczba_bic(ruchy, "white"))
    print("Czarne:", liczba_bic(ruchy, "black"))
    print("\nLiczba promocji na damkę:")
    print("Białe:", liczba_damek(ruchy, "white"))
    print("Czarne:", liczba_damek(ruchy, "black"))
    print("\nŚredni czas ruchu:")
    print("Białe:", sredni_czas_ruchu(ruchy, "white"))
    print("Czarne:", sredni_czas_ruchu(ruchy, "black"))
    print("\nLiczba błędów strategicznych:")
    print("Białe:", liczba_bledow(ruchy, "white"))
    print("Czarne:", liczba_bledow(ruchy, "black"))
    print("\nPoziom gracza:")
    print("Białe:", poziom_gracza(ruchy, "white"))
    print("Czarne:", poziom_gracza(ruchy, "black"))
    print("\nKompleksowa analiza stylu gry:")
    print("Białe:", analiza_stylu(ruchy, "white"))
    print("Czarne:", analiza_stylu(ruchy, "black"))
