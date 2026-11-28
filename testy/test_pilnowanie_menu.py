# SPDX-License-Identifier: GPL-3.0-or-later
"""Menu zwijane przez program: utrata fokusu, Esc, kliknięcie obok (Wayland)."""
import time
import tkinter as tk
from unittest import mock

from gui import pilnowanie_menu
from testy import test_gui


class TestPilnowaniaMenu(test_gui.TestPrzebudowy):
    def rozwin(self):
        menu = tk.Menu(self.okno, tearoff=False)
        menu.add_command(label="Pozycja")
        menu.post(self.okno.winfo_rootx() + 40, self.okno.winfo_rooty() + 40)
        self.okno.update()
        self.menu = menu                      # niszczone razem z oknem w tearDown
        self.assertTrue(menu.winfo_ismapped())
        self.assertIn(str(menu), pilnowanie_menu.otwarte(self.okno))
        return menu

    def czekaj(self, ms=500):
        koniec = time.monotonic() + ms / 1000
        while time.monotonic() < koniec:
            self.okno.update()
            time.sleep(0.02)

    def test_utrata_fokusu_zwija_menu(self):
        menu = self.rozwin()
        self.czekaj(300)
        self.assertTrue(menu.winfo_ismapped())              # z fokusem — menu zostaje
        with mock.patch.object(type(self.okno), "focus_displayof", return_value=None):
            self.czekaj()
        self.assertFalse(menu.winfo_ismapped())
        self.assertEqual([], pilnowanie_menu.otwarte(self.okno))

    def test_esc_i_klik_obok(self):
        menu = self.rozwin()
        pilnowanie_menu.zamknij_wszystkie(self.okno)          # to robi powiązanie Esc
        self.okno.update()
        self.assertFalse(menu.winfo_ismapped())
        menu = self.rozwin()
        drzewo = self.drzewo()
        drzewo.event_generate("<ButtonPress-1>", x=5, y=5)  # klik w oknie, poza menu
        self.okno.update()
        self.assertFalse(menu.winfo_ismapped())

    def test_klik_w_menu_nie_zwija(self):
        menu = self.rozwin()
        menu.event_generate("<ButtonPress-1>", x=5, y=5)
        self.okno.update()
        self.assertTrue(menu.winfo_ismapped())
        menu.unpost()

    def test_esc_jako_klawisz(self):
        menu = self.rozwin()
        drzewo = self.drzewo()
        drzewo.focus_force()
        self.okno.update()
        drzewo.event_generate("<Escape>")
        self.okno.update()
        self.assertFalse(menu.winfo_ismapped())

    def test_menu_z_paska_zwija_sie_a_pasek_zostaje(self):
        """Przypadek ze zgłoszenia: Plik rozwinięte z paska (klon menu na X11)."""
        okno = self.okno
        okno.geometry("+0+0")
        self.czekaj(300)
        pasek = [d for d in okno.tk.eval("winfo children .").split()
                 if "#" in d and str(okno.tk.call("winfo", "class", d)) == "Menu"
                 and str(okno.tk.call(d, "cget", "-type")) == "menubar"]
        if not pasek:
            self.skipTest("pasek menu bez klonu (inny system okien)")
        pasek = pasek[0]
        for zdarzenie, opcje in (("<Enter>", ()), ("<Motion>", ("-x", 12, "-y", 8, "-warp", 1)),
                                 ("<ButtonPress-1>", ("-x", 12, "-y", 8)), ("<ButtonRelease-1>", ("-x", 12, "-y", 8))):
            okno.tk.call("event", "generate", pasek, zdarzenie, *opcje)
            self.czekaj(100)
        rozwiniete = pilnowanie_menu.otwarte(okno)
        if not rozwiniete:
            self.skipTest("tk nie rozwinął menu z paska na tym ekranie")
        self.assertNotIn(pasek, rozwiniete)                  # pasek nie jest „otwartym menu”
        with mock.patch.object(type(okno), "focus_displayof", return_value=None):
            self.czekaj()
        self.assertEqual([], pilnowanie_menu.otwarte(okno))
        self.assertTrue(int(okno.tk.call("winfo", "ismapped", pasek)))   # pasek widoczny dalej
