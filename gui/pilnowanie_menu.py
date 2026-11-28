# SPDX-License-Identifier: GPL-3.0-or-later
"""Zamykanie rozwiniętych menu tam, gdzie tkinter sam tego nie robi.

Na X11 rozwinięte menu przechwytuje mysz (grab): kliknięcie gdziekolwiek
— także w innym programie — trafia do menu, a ono się zwija. Pod Waylandem
(KDE, GNOME; tkinter działa tam przez XWayland) przechwycenie się nie udaje:
kliknięcie idzie do innego okna, a menu zostaje na ekranie, dopóki nie
wybierze się z niego pozycji.

Program pilnuje więc menu sam:
  - utrata fokusu przez program (przejście do innego okna) — menu zwinięte,
  - kliknięcie w oknie Nornicy poza menu — menu zwinięte,
  - Esc — menu zwinięte.

Dotyczy wszystkich menu tk (pasek menu, menu kontekstowe). Menu z paska
na X11 są klonami (ścieżki z „#”), których tkinter nie zna jako obiektów —
dlatego wszystko działa na ścieżkach Tcl, nie na obiektach Pythona.
"""
from __future__ import annotations

import tkinter as tk

CO_ILE_MS = 150


def wlacz(korzen: tk.Tk) -> None:
    """Raz, przy tworzeniu okna głównego (powiązania klas przeżywają przebudowę)."""
    korzen._otwarte_menu = set()
    korzen.bind_class("Menu", "<Map>", lambda e: _pilnuj(korzen, str(e.widget)), add="+")
    korzen.bind_all("<Escape>", lambda _e: zamknij_wszystkie(korzen), add="+")
    korzen.bind_all("<ButtonPress>", lambda e: _klik(korzen, e), add="+")


def otwarte(korzen: tk.Tk) -> list[str]:
    """Ścieżki menu, które są teraz na ekranie."""
    return [s for s in sorted(getattr(korzen, "_otwarte_menu", ())) if _widoczne(korzen, s)]


def zamknij_wszystkie(korzen: tk.Tk) -> None:
    for sciezka in otwarte(korzen):
        _zwin(korzen, sciezka)


def _widoczne(korzen: tk.Tk, sciezka: str) -> bool:
    try:
        return bool(int(korzen.tk.call("winfo", "exists", sciezka))) and \
            bool(int(korzen.tk.call("winfo", "ismapped", sciezka)))
    except tk.TclError:
        return False


def _zwin(korzen: tk.Tk, sciezka: str) -> None:
    """Jak po kliknięciu obok menu na X11: tk::MenuUnpost zwalnia też pasek menu
    (podświetloną pozycję) i przechwycenie; gdyby go nie było — samo unpost."""
    try:
        korzen.tk.call("tk::MenuUnpost", sciezka)
    except tk.TclError:
        pass
    try:
        if _widoczne(korzen, sciezka):
            korzen.tk.call(sciezka, "unpost")
    except tk.TclError:
        pass
    korzen._otwarte_menu.discard(sciezka)


def _pasek(korzen: tk.Tk, sciezka: str) -> bool:
    """Pasek menu okna (i jego klon) jest widoczny zawsze — tego nie zwijamy."""
    try:
        return str(korzen.tk.call(sciezka, "cget", "-type")) == "menubar"   # Tcl_Obj, nie str
    except tk.TclError:
        return False


def _pilnuj(korzen: tk.Tk, sciezka: str) -> None:
    if _pasek(korzen, sciezka):
        return
    korzen._otwarte_menu.add(sciezka)

    def sprawdz():
        if not _widoczne(korzen, sciezka):
            korzen._otwarte_menu.discard(sciezka)
            return
        if _bez_fokusu(korzen):
            _zwin(korzen, sciezka)
            return
        korzen.after(CO_ILE_MS, sprawdz)

    korzen.after(CO_ILE_MS, sprawdz)


def _bez_fokusu(korzen: tk.Tk) -> bool:
    """Czy program stracił fokus (aktywne jest okno innego programu)."""
    try:
        return korzen.focus_displayof() is None
    except (tk.TclError, KeyError):         # KeyError: fokus na klonie menu, nieznanym tkinterowi
        return False


def _klik(korzen: tk.Tk, zdarzenie) -> None:
    widzet = zdarzenie.widget
    if isinstance(widzet, str) or getattr(widzet, "winfo_class", lambda: "")() == "Menu":
        return                               # klik w samo menu (także klon z paska) — obsługuje tk
    zamknij_wszystkie(korzen)
