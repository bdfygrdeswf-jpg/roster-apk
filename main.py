# main.py — Kivy-версия «Расход личного состава»
import os
import json

from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.spinner import Spinner
from kivy.uix.textinput import TextInput
from kivy.uix.popup import Popup
from kivy.core.window import Window
from kivy.graphics import Color, Rectangle
from kivy.metrics import dp

# --- Цвета (военная гамма) ---
BG_DARK   = (0.118, 0.165, 0.118, 1)   # #1e2a1e
BG_PANEL  = (0.169, 0.227, 0.169, 1)   # #2b3a2b
BG_FIELD  = (0.227, 0.290, 0.227, 1)   # #3a4a3a
FG_TEXT   = (0.831, 0.878, 0.784, 1)   # #d4e0c8
FG_HEAD   = (0.788, 0.690, 0.216, 1)   # #c9b037
ACCENT    = (0.353, 0.478, 0.290, 1)   # #5a7a4a

STATUSES = ["На лицо", "Отпуск", "Командировка", "Болен", "Наряд"]
RANKS = ["Подполковник", "Майор", "Капитан", "Ст. лейтенант", "Лейтенант",
         "Ст. прапорщик", "Прапорщик", "Старшина", "Ст. сержант", "Сержант",
         "Мл. сержант", "Ефрейтор", "Рядовой"]

DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data.json")


def colored(widget, color):
    """Заливка фона виджета."""
    with widget.canvas.before:
        Color(*color)
        widget._rect = Rectangle(pos=widget.pos, size=widget.size)
    widget.bind(pos=lambda w, v: setattr(w._rect, "pos", v),
                size=lambda w, v: setattr(w._rect, "size", v))


class MainScreen(BoxLayout):
    def __init__(self, **kwargs):
        super().__init__(orientation="vertical", padding=dp(6), spacing=dp(4), **kwargs)
        self.people = []
        self.counter = 0
        self.po_shtatu = 0
        self.sort_mode = "none"
        self.load_data()

        # --- Сводка ---
        self.summary_box = GridLayout(cols=4, size_hint_y=None, spacing=dp(4))
        self.summary_box.bind(minimum_height=self.summary_box.setter("height"))
        self.sum_labels = {}
        for name in ["ПО ШТАТУ", "ПО СПИСКУ", "ОТСУТСТВУЕТ", "КОМАНДИРОВКА",
                     "НА ЛИЦО", "НАРЯД", "БОЛЕН", "ОТПУСК"]:
            lbl = Label(text=f"{name}\n0", font_size=dp(13),
                        color=FG_TEXT, halign="center", valign="middle",
                        size_hint_y=None, height=dp(48))
            colored(lbl, BG_FIELD)
            self.sum_labels[name] = lbl
            self.summary_box.add_widget(lbl)
        self.add_widget(self.summary_box)

        # --- Ввод "По штату" ---
        shtat_row = BoxLayout(size_hint_y=None, height=dp(42), spacing=dp(4))
        lbl = Label(text="По штату:", size_hint_x=0.4, color=FG_HEAD, font_size=dp(14))
        self.shtat_input = TextInput(text=str(self.po_shtatu), input_type="number",
                                     multiline=False, size_hint_x=0.3,
                                     background_color=BG_FIELD, foreground_color=FG_TEXT,
                                     font_size=dp(14))
        btn = Button(text="OK", size_hint_x=0.3, background_color=ACCENT,
                     color=FG_TEXT, font_size=dp(14))
        btn.bind(on_press=self.set_shtat)
        shtat_row.add_widget(lbl)
        shtat_row.add_widget(self.shtat_input)
        shtat_row.add_widget(btn)
        self.add_widget(shtat_row)

        # --- Сортировка ---
        sort_row = BoxLayout(size_hint_y=None, height=dp(42), spacing=dp(4))
        for text, mode in [("По порядку", "none"), ("По званию", "rank"), ("По статусу", "status")]:
            b = Button(text=text, background_color=BG_FIELD, color=FG_TEXT,
                       font_size=dp(13), size_hint_x=0.33)
            b.bind(on_press=lambda inst, m=mode: self.set_sort(m))
            sort_row.add_widget(b)
        self.add_widget(sort_row)

        # --- Заголовок таблицы ---
        hdr = GridLayout(cols=6, size_hint_y=None, height=dp(34), spacing=dp(2))
        for text in ["№", "Должность", "Звание", "ФИО", "Статус", ""]:
            h = Label(text=text, color=FG_HEAD, font_size=dp(13),
                      bold=True, halign="center", valign="middle")
            colored(h, BG_PANEL)
            hdr.add_widget(h)
        self.add_widget(hdr)

        # --- Список ---
        self.scroll = ScrollView()
        self.list_box = GridLayout(cols=1, size_hint_y=None, spacing=dp(2))
        self.list_box.bind(minimum_height=self.list_box.setter("height"))
        self.scroll.add_widget(self.list_box)
        self.add_widget(self.scroll)

        # --- Кнопка "+" ---
        add_btn = Button(text="+ ДОБАВИТЬ", size_hint_y=None, height=dp(48),
                         background_color=ACCENT, color=FG_TEXT, font_size=dp(15), bold=True)
        add_btn.bind(on_press=self.open_add)
        self.add_widget(add_btn)

        self.rebuild_list()

    # --- Сохранение/загрузка ---
    def save_data(self):
        try:
            with open(DATA_FILE, "w", encoding="utf-8") as f:
                json.dump({"people": self.people,
                           "counter": self.counter,
                           "po_shtatu": self.po_shtatu}, f,
                          ensure_ascii=False, indent=2)
        except Exception as e:
            print("save error:", e)

    def load_data(self):
        if not os.path.exists(DATA_FILE):
            return
        try:
            with open(DATA_FILE, "r", encoding="utf-8") as f:
                d = json.load(f)
            self.people = d.get("people", [])
            self.counter = d.get("counter", 0)
            self.po_shtatu = d.get("po_shtatu", 0)
        except Exception as e:
            print("load error:", e)

    # --- Сводка ---
    def update_summary(self):
        counts = {s: 0 for s in STATUSES}
        for p in self.people:
            if p["status"] in counts:
                counts[p["status"]] += 1
        total = len(self.people)
        vals = {
            "ПО ШТАТУ": self.po_shtatu,
            "ПО СПИСКУ": total,
            "ОТСУТСТВУЕТ": total - counts["На лицо"],
            "КОМАНДИРОВКА": counts["Командировка"],
            "НА ЛИЦО": counts["На лицо"],
            "НАРЯД": counts["Наряд"],
            "БОЛЕН": counts["Болен"],
            "ОТПУСК": counts["Отпуск"],
        }
        for k, v in vals.items():
            self.sum_labels[k].text = f"{k}\n{v}"

    def set_shtat(self, instance):
        try:
            self.po_shtatu = int(self.shtat_input.text or 0)
        except ValueError:
            self.po_shtatu = 0
        self.save_data()
        self.update_summary()

    def set_sort(self, mode):
        self.sort_mode = mode
        self.rebuild_list()

    # --- Построение списка ---
    def rebuild_list(self):
        self.list_box.clear_widgets()
        people = list(self.people)
        if self.sort_mode == "rank":
            order = {r: i for i, r in enumerate(RANKS)}
            people.sort(key=lambda p: order.get(p["zvanie"], 999))
        elif self.sort_mode == "status":
            order = {s: i for i, s in enumerate(STATUSES)}
            people.sort(key=lambda p: order.get(p["status"], 999))

        for idx, p in enumerate(people, start=1):
            row = GridLayout(cols=6, size_hint_y=None, height=dp(44), spacing=dp(2))
            for text, w in [(str(idx), 0.07), (p["dolzhnost"], 0.22),
                            (p["zvanie"], 0.18), (p["fio"], 0.25)]:
                lbl = Label(text=text, color=FG_TEXT, font_size=dp(12),
                            halign="center", valign="middle",
                            size_hint_x=w, shorten=True, shorten_from="right")
                colored(lbl, BG_FIELD)
                row.add_widget(lbl)

            # Спиннер статуса
            sp = Spinner(text=p["status"], values=STATUSES,
                         size_hint_x=0.18, background_color=BG_FIELD,
                         color=FG_TEXT, font_size=dp(12))
            sp.bind(text=lambda inst, val, pid=p["id"]: self.change_status(pid, val))
            row.add_widget(sp)

            # Удаление
            del_btn = Button(text="✕", size_hint_x=0.10,
                             background_color=(0.42, 0.23, 0.23, 1),
                             color=FG_TEXT, font_size=dp(13))
            del_btn.bind(on_press=lambda inst, pid=p["id"]: self.delete_person(pid))
            row.add_widget(del_btn)

            self.list_box.add_widget(row)

        self.update_summary()

    def change_status(self, pid, status):
        for p in self.people:
            if p["id"] == pid:
                p["status"] = status
                break
        self.save_data()
        self.update_summary()

    def delete_person(self, pid):
        self.people = [p for p in self.people if p["id"] != pid]
        self.save_data()
        self.rebuild_list()

    # --- Добавление ---
    def open_add(self):
        content = BoxLayout(orientation="vertical", padding=dp(10), spacing=dp(8))
        dolzhnost = TextInput(hint_text="Должность", multiline=False,
                              background_color=BG_FIELD, foreground_color=FG_TEXT)
        zvanie = Spinner(text="Рядовой", values=RANKS, background_color=BG_FIELD,
                         color=FG_TEXT)
        fio = TextInput(hint_text="ФИО", multiline=False,
                        background_color=BG_FIELD, foreground_color=FG_TEXT)
        content.add_widget(dolzhnost)
        content.add_widget(zvanie)
        content.add_widget(fio)

        btns = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(8))
        ok = Button(text="ДОБАВИТЬ", background_color=ACCENT, color=FG_TEXT)
        cancel = Button(text="ОТМЕНА", background_color=(0.42, 0.23, 0.23, 1), color=FG_TEXT)
        btns.add_widget(ok)
        btns.add_widget(cancel)
        content.add_widget(btns)

        popup = Popup(title="Добавить военнослужащего", content=content,
                      size_hint=(0.9, 0.6), background_color=BG_PANEL)

        def do_add(inst):
            name = fio.text.strip()
            if not name:
                return
            self.counter += 1
            self.people.append({
                "id": self.counter,
                "dolzhnost": dolzhnost.text.strip(),
                "zvanie": zvanie.text,
                "fio": name,
                "status": "На лицо",
            })
            self.save_data()
            popup.dismiss()
            self.rebuild_list()

        ok.bind(on_press=do_add)
        cancel.bind(on_press=popup.dismiss)
        popup.open()


class RosterApp(App):
    def build(self):
        Window.clearcolor = BG_DARK
        return MainScreen()

    def on_stop(self):
        # Автосохранение при закрытии
        self.root.save_data()


if __name__ == "__main__":
    RosterApp().run()