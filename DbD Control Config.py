import sys
import os
import stat
import time
import configparser
import math
import tempfile
import platform
import importlib.util

import PySide6

from PySide6.QtWidgets import (
    QApplication, QDialog, QVBoxLayout, QLabel,
    QPushButton, QHBoxLayout, QScrollArea, QWidget,
    QMainWindow, QStackedWidget, QTableWidget,
    QHeaderView, QFileDialog, QLineEdit, QFrame, QButtonGroup,
    QMessageBox, QSlider, QComboBox, QPlainTextEdit,
    QCheckBox,
)
from PySide6.QtCore import QEvent, QTimer, Qt, Signal, QUrl
from PySide6.QtGui import QIcon, QKeySequence, QPalette, QColor, QShortcut, QPainter, QPainterPath, QPixmap, QDesktopServices
from PySide6.QtNetwork import QNetworkAccessManager, QNetworkReply, QNetworkRequest

from fog_theme import STYLE, FogArtwork, icon, update_style

try:
    from PySide6.QtMultimedia import QMediaPlayer, QAudioOutput
    from PySide6.QtMultimediaWidgets import QVideoWidget
    MULTIMEDIA_OK = True
except ImportError:
    MULTIMEDIA_OK = False

WARNING_TEXT = f"""<h2 align="center">Предупреждение</h2>

<hr>

<p align="center">Нажимая кнопку «Подтвердить согласие», вы соглашаетесь с тем, что эта<br>
программа может <b>изменять файлы сохранения игры Dead by Daylight</b>.</p>

<hr>

<p align="center"><b>Dead by Daylight не запрещает менять файлы графики и управление,</b><br>
однако неизвестно, не выйдет ли обновление, которое запретит это.<br>
<b>Решение об использовании программы остаётся за вами.</b></p>

<p align="center"><b>Автор программы не несёт ответственности за ваш аккаунт.</b><br>
Все действия вы выполняете на свой страх и риск.</p>

<hr>

<p align="center">Программа распространяется <b>только на официальной странице <a href="https://github.com/DrollSi/DbD-Control-Config">GitHub</a></b> и является<br>
полностью открытой, <b>исходный код доступен каждому.</b></p>

<hr>

<p align="center"><b>Проверяйте, что запускаете файл с официальной страницы:</b><br>
<a href="https://github.com/DrollSi/DbD-Control-Config">https://github.com/DrollSi/DbD-Control-Config</a></p>"""

def app_dir():
    """Папка, где лежит программа: у exe или у исходника."""
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


CONFIG_FILE = os.path.join(app_dir(), "config.cfg")

# Название программы (используется во всех окнах и заголовках)
APP_NAME = "DbD Control Config"
APP_VERSION = "1.5.0"

# Раздел конфига с общими настройками программы (согласие, путь к игре)
GENERAL_SECTION = "General"

LOCKED_MODE = "Неизменяемые привязки"


# Вкладки программы
MODES = [
    "Убийца",
    "Выживший",
    "Режим зрителя",
]

# Список доступных действий по режимам
ACTIONS = {
    "Убийца": [
        "Вперёд",
        "Назад",
        "Влево",
        "Вправо",
        "Атаковать",
        "Использовать силу",
        "Вторичная сила",
        "Активировать способность 1",
        "Активировать способность 2",
        "Активировать способность события",
        "Бросить выжившего",
        "Взаимодействие / Поднять выжившего",
        "Повернуть направо",
        "Повернуть налево",
        "Посмотреть вверх",
        "Посмотреть вниз",
    ],
    "Выживший": [
        "Вперёд",
        "Назад",
        "Влево",
        "Вправо",
        "Бежать",
        "Пригнуться",
        "Использовать предмет",
        "Бросить предмет",
        "Поднять предмет / Взаимодействие",
        "Действие",
        "Вспомогательные действие / Проверки реакции",
        "Активировать способность 1",
        "Активировать способность 2",
        "Активировать способность события",
        "Дернуться вправо",
        "Дернуться влево",
        "Повернуть направо",
        "Повернуть налево",
        "Посмотреть вверх",
        "Посмотреть вниз",
        "Указать на что-либо",
        "За мной / Иди сюда",
        "Открыть круг намерений",
    ],
    "Режим зрителя": [
        "Выживший 1",
        "Выживший 2",
        "Выживший 3",
        "Выживший 4",
        "Выживший 5",
        "Выживший 6",
        "Выживший 7",
        "Выживший 8",
        "Убийца 1",
        "Убийца 2",
        "Выбор влево",
        "Выбор вправо",
        "Верхняя панель наблюдателя",
    ],
}

# Как наше действие превращается в бинды игры.
# ("тип строки", "имя маппинга", "Scale")
# type = "axis"   -> AxisMappings, Scale из слайдера (со знаком)
# type = "action" -> ActionMappings, Scale нет - слайдер не показываем
ACTION_BINDS = {
    "Убийца": {
        "Вперёд": ("axis",   "MoveForwardKiller",   1.0),
        "Назад":  ("axis",   "MoveForwardKiller",  -1.0),
        "Влево":  ("axis",   "MoveRightKiller",    -1.0),
        "Вправо": ("axis",   "MoveRightKiller",     1.0),
        "Атаковать": ("action", "Attack_Slasher",      None),
        "Использовать силу": ("action", "ItemUse_Slasher", None),
        "Вторичная сила": ("action", "Action_Slasher",  None),
        "Активировать способность 1": ("action", "AbilityOne_Killer", None),
        "Активировать способность 2": ("action", "AbilityTwo_Killer", None),
        "Активировать способность события": ("action", "EventAbility_Killer", None),
        "Бросить выжившего": ("action", "ItemDrop_Slasher", None),
        "Взаимодействие / Поднять выжившего": ("action", "Interact_Slasher", None),
        "Повернуть направо": ("axis", "TurnConstantKiller",   1.0),
        "Повернуть налево": ("axis",  "TurnConstantKiller",  -1.0),
        "Посмотреть вверх": ("axis",  "LookUpConstantKiller", 1.0),
        "Посмотреть вниз": ("axis",   "LookUpConstantKiller",-1.0),
    },
    "Выживший": {
        "Вперёд": ("axis",   "MoveForwardSurvivor",          1.0),
        "Назад":  ("axis",   "MoveForwardSurvivor",         -1.0),
        "Влево":  ("axis",   "MoveRightSurvivor",           -1.0),
        "Вправо": ("axis",   "MoveRightSurvivor",            1.0),
        "Бежать": ("action", "Run_Camper",                   None),
        "Пригнуться": ("action", "Crouch",                   None),
        "Использовать предмет": ("action", "ItemUse_Camper", None),
        "Бросить предмет": ("action", "ItemDrop_Camper",     None),
        "Поднять предмет / Взаимодействие": ("action", "Interact_Camper", None),
        "Действие": ("action", "FastInteract_Camper",        None),
        "Вспомогательные действие / Проверки реакции": ("action", "SecondaryAction_Camper", None),
        "Активировать способность 1": ("action", "Action_Camper", None),
        "Активировать способность 2": ("action", "AbilityTwo_Camper", None),
        "Активировать способность события": ("action", "EventAbility_Survivor", None),
        "Дернуться вправо": ("action", "WiggleRight_Camper", None),
        "Дернуться влево": ("action", "WiggleLeft_Camper",   None),
        "Повернуть направо": ("axis", "TurnConstantSurvivor",   1.0),
        "Повернуть налево": ("axis",  "TurnConstantSurvivor",  -1.0),
        "Посмотреть вверх": ("axis",  "LookUpConstantSurvivor", 1.0),
        "Посмотреть вниз": ("axis",   "LookUpConstantSurvivor",-1.0),
        "Указать на что-либо": ("action", "Gesture01",       None),
        "За мной / Иди сюда": ("action", "Gesture02",        None),
        "Открыть круг намерений": ("action", "QuickCommsWheelOpen", None),
    },
    "Режим зрителя": {
        "Выживший 1": ("action", "Spectate_Survivor1", None),
        "Выживший 2": ("action", "Spectate_Survivor2", None),
        "Выживший 3": ("action", "Spectate_Survivor3", None),
        "Выживший 4": ("action", "Spectate_Survivor4", None),
        "Выживший 5": ("action", "Spectate_Survivor5", None),
        "Выживший 6": ("action", "Spectate_Survivor6", None),
        "Выживший 7": ("action", "Spectate_Survivor7", None),
        "Выживший 8": ("action", "Spectate_Survivor8", None),
        "Убийца 1": ("action", "Spectate_Killer1", None),
        "Убийца 2": ("action", "Spectate_Killer2", None),
        "Выбор влево": ("action", "Spectate_Previous", None),
        "Выбор вправо": ("action", "Spectate_Next", None),
        "Верхняя панель наблюдателя": ("action", "Spectate_TopBar", None),
    },
}

# Неизменяемые привязки. Пишутся в Input.ini всегда.
# Формат: (тип, имя маппинга, базовый Scale, клавиша движка, отображаемое действие)
# тип = "axis"   -> AxisMappings, Scale = базовый знак * сила со слайдера
# тип = "action" -> ActionMappings, Scale нет, слайдера тоже нет
LOCKED_BINDS = [
    ("axis",   "Turn",                  1.0,  "MouseX",           "Навести / Смотреть"),
    ("axis",   "LookUp",                1.0,  "MouseY",           "Навести / Смотреть"),
    ("action", "SecondaryAction_Slasher", None, "RightMouseButton", "Неизвестно"),
    ("action", "Cheat",                 None, "Q",                "Неизвестно"),
    ("action", "DirectionalInputLeft",  None, "A",                "Неизвестно"),
    ("action", "DirectionalInputRight", None, "D",                "Неизвестно"),
    ("action", "Gesture03",             None, "Three",            "Неизвестно"),
    ("action", "Gesture04",             None, "Four",             "Неизвестно"),
    ("action", "Mash_Camper",           None, "SpaceBar",         "Неизвестно"),
    ("action", "PushToTalk",            None, "Q",                "Неизвестно"),
]

# Игровые стандартные назначения, восстанавливаемые по запросу пользователя.
STANDARD_BINDINGS = {
    "Убийца": [
        ("Вперёд", "W", 1.0), ("Влево", "A", 1.0),
        ("Назад", "S", 1.0), ("Вправо", "D", 1.0),
        ("Атаковать", "ЛКМ", None), ("Использовать силу", "ПКМ", None),
        ("Вторичная сила", "Ctrl", None),
        ("Активировать способность 1", "E", None),
        ("Активировать способность 2", "F", None),
        ("Активировать способность события", "Q", None),
        ("Бросить выжившего", "R", None),
        ("Взаимодействие / Поднять выжившего", "Space", None),
        ("Повернуть направо", "Right", 1.0),
        ("Повернуть налево", "Left", 1.0),
        ("Посмотреть вверх", "Up", 1.0), ("Посмотреть вниз", "Down", 1.0),
    ],
    "Выживший": [
        ("Вперёд", "W", 1.0), ("Влево", "A", 1.0),
        ("Назад", "S", 1.0), ("Вправо", "D", 1.0),
        ("Бежать", "Shift", None), ("Пригнуться", "Ctrl", None),
        ("Использовать предмет", "ПКМ", None), ("Бросить предмет", "R", None),
        ("Поднять предмет / Взаимодействие", "ЛКМ", None),
        ("Действие", "Space", None),
        ("Вспомогательные действие / Проверки реакции", "Space", None),
        ("Активировать способность 1", "E", None),
        ("Активировать способность 2", "F", None),
        ("Активировать способность события", "Q", None),
        ("Дернуться вправо", "Space", None), ("Дернуться влево", "Space", None),
        ("Повернуть направо", "Right", 1.0),
        ("Повернуть налево", "Left", 1.0),
        ("Посмотреть вверх", "Up", 1.0), ("Посмотреть вниз", "Down", 1.0),
        ("Указать на что-либо", "1", None), ("За мной / Иди сюда", "2", None),
        ("Открыть круг намерений", "СКМ", None),
    ],
    "Режим зрителя": [
        ("Выживший 1", "1", None), ("Выживший 2", "2", None),
        ("Выживший 3", "3", None), ("Выживший 4", "4", None),
        ("Выживший 5", "5", None), ("Выживший 6", "6", None),
        ("Выживший 7", "7", None), ("Выживший 8", "8", None),
        ("Убийца 1", "Q", None), ("Убийца 2", "E", None),
        ("Выбор влево", "A", None), ("Выбор вправо", "D", None),
        ("Верхняя панель наблюдателя", "Shift", None),
    ],
}

# Сканкоды -> английские имена клавиш (независимо от раскладки)
SCANCODE_MAP = {
    0x02: "1", 0x03: "2", 0x04: "3", 0x05: "4", 0x06: "5",
    0x07: "6", 0x08: "7", 0x09: "8", 0x0A: "9", 0x0B: "0",
    0x10: "Q", 0x11: "W", 0x12: "E", 0x13: "R", 0x14: "T",
    0x15: "Y", 0x16: "U", 0x17: "I", 0x18: "O", 0x19: "P",
    0x1E: "A", 0x1F: "S", 0x20: "D", 0x21: "F", 0x22: "G",
    0x23: "H", 0x24: "J", 0x25: "K", 0x26: "L",
    0x2C: "Z", 0x2D: "X", 0x2E: "C", 0x2F: "V", 0x30: "B",
    0x31: "N", 0x32: "M",
    0x39: "Space",
    0x0C: "-", 0x0D: "=", 0x2B: "\\", 0x29: "~",
    0x0E: "Backspace", 0x0F: "Tab", 0x1C: "Enter", 0x2A: "Shift",
    0x36: "RShift", 0x1D: "Ctrl", 0x38: "Alt", 0x3A: "CapsLock",
    0xC7: "Home", 0xC8: "PageUp", 0xC9: "PageDown", 0xCF: "End",
    0xD1: "Pause", 0xD2: "Insert", 0xD3: "Delete",
    0x1A: "[", 0x1B: "]", 0x27: ";", 0x28: "'",
    0x33: ",", 0x34: ".", 0x35: "/",
    # Расширенные сканкоды (с префиксом 0xE0) на случай, если система отдаёт их так
    0x1CD: "Enter", 0x11D: "Ctrl", 0x138: "Alt",
    0x14B: "Left", 0x147: "Home", 0x152: "Insert", 0x153: "Delete",
    0x148: "Up", 0x150: "Down", 0x149: "PageUp", 0x151: "PageDown",
    0x14D: "Right", 0x14F: "End",   
}

# Кнопки мыши (как отображаем в интерфейсе)
MOUSE_BUTTONS = {
    Qt.LeftButton: "ЛКМ",
    Qt.RightButton: "ПКМ",
    Qt.MiddleButton: "СКМ",
    Qt.XButton1: "M4",
    Qt.XButton2: "M5",
}

# Запрещённые клавиши: нельзя назначать, захват просто игнорирует их
BLOCKED_KEYS = {
    Qt.Key_Meta: "клавиша Windows",
    Qt.Key_Print: "PrintScreen",
    Qt.Key_ScrollLock: "ScrollLock",
}

# Нормализация имён клавиш: Qt отдаёт некоторые имена в сокращённом виде,
# приводим их к полным (движок ожидает именно их).
NAME_NORMALIZE = {
    "Del": "Delete",
    "Ins": "Insert",
    "PgUp": "PageUp",
    "PgDown": "PageDown",
    "PgDn": "PageDown",
    "Esc": "Escape",
    "Ret": "Enter",
    "Ё": "~",
    "ё": "~",
    "`": "~",
}

# Перевод наших названий клавиш в те, что понимает движок игры
KEY_TO_UE = {
    "1": "One", "2": "Two", "3": "Three", "4": "Four",
    "5": "Five", "6": "Six", "7": "Seven", "8": "Eight",
    "9": "Nine", "0": "Zero",
    "-": "Hyphen",
    "=": "Equals",
    "~": "Tilde",
    "\\": "Backslash",
    "ЛКМ": "LeftMouseButton",
    "ПКМ": "RightMouseButton",
    "СКМ": "MiddleMouseButton",
    "Колесо вверх": "MouseScrollUp",
    "Колесо вниз": "MouseScrollDown",
    "M4": "ThumbMouseButton",
    "M5": "ThumbMouseButton2",
    "Space": "SpaceBar",
    "Shift": "LeftShift",
    "RShift": "RightShift",
    "Ctrl": "LeftControl",
    "Alt": "LeftAlt",
    "Enter": "Enter",
    "Tab": "Tab",
    "Backspace": "BackSpace",
    "CapsLock": "CapsLock",
    "[": "LeftBracket",
    "]": "RightBracket",
    ";": "Semicolon",
    "'": "Apostrophe",
    ",": "Comma",
    ".": "Period",
    "/": "Slash",
}

# Обратный перевод: имя движка -> как показываем в программе.
# Нужен при загрузке config.cfg, где клавиши хранятся в движковых именах.
UE_TO_DISPLAY = {}
for _disp, _ue in KEY_TO_UE.items():
    UE_TO_DISPLAY.setdefault(_ue, _disp)

DEFAULT_FORCE = 1.0
MIN_FORCE = 0.1   # ниже 0.1 нельзя
FORCE_STEP = 0.1  # шаг слайдера 0.1

# Подписи для интерфейса. Внутренние ключи действий и имена маппингов не меняются.
ACTION_LABELS = {
    "Использовать силу": "Применить силу",
    "Повернуть направо": "Посмотреть вправо",
    "Повернуть налево": "Посмотреть влево",
    "Бросить предмет": "Уронить предмет",
    "Указать на что-либо": "Указать",
}

# Шапка, которая всегда пишется в начало Input.ini
INI_HEADER = (
    ";METADATA=(Diff=true, UseCommands=true)\n"
    "[/Script/EnhancedInput.EnhancedPlayerInput]\n"
)


def normalize_key_name(name):
    """Приводит имя клавиши к полному виду (Del -> Delete и т.д.)."""
    return NAME_NORMALIZE.get(name, name)


def make_config_parser():
    """ConfigParser без интерполяции: процент и слэш в путях не ломают чтение."""
    return configparser.ConfigParser(interpolation=None)


def load_general_settings():
    """Читает из config.cfg согласие пользователя и путь к папке игры."""
    config = make_config_parser()
    if not config.read(CONFIG_FILE, encoding="utf-8"):
        return False, ""
    agreed = config.get(GENERAL_SECTION, "agreed", fallback="false").lower() == "true"
    game_path = config.get(GENERAL_SECTION, "game_path", fallback="")
    return agreed, game_path


def save_general_settings(agreed, game_path):
    """Сохраняет согласие и путь, не трогая остальной конфиг."""
    config = make_config_parser()
    config.read(CONFIG_FILE, encoding="utf-8")
    if GENERAL_SECTION not in config:
        config.add_section(GENERAL_SECTION)
    config[GENERAL_SECTION]["agreed"] = "true" if agreed else "false"
    config[GENERAL_SECTION]["game_path"] = game_path
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        config.write(f)


def load_tutorial_seen():
    """Читает из конфига флаг «туториал уже показан»."""
    config = make_config_parser()
    if not config.read(CONFIG_FILE, encoding="utf-8"):
        return False
    return config.get(GENERAL_SECTION, "tutorial_seen", fallback="false").lower() == "true"


def save_tutorial_seen():
    """Помечает в конфиге, что туториал уже показан."""
    config = make_config_parser()
    config.read(CONFIG_FILE, encoding="utf-8")
    if GENERAL_SECTION not in config:
        config[GENERAL_SECTION] = {}
    config[GENERAL_SECTION]["tutorial_seen"] = "true"
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        config.write(f)


class WarningDialog(QDialog):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(f"{APP_NAME} - Предупреждение")
        self.setFixedSize(520, 500)

        root = QVBoxLayout(self)

        # ---------- Текст предупреждения ----------
        text = QLabel(WARNING_TEXT)
        text.setWordWrap(True)
        text.setTextFormat(Qt.RichText)
        text.setOpenExternalLinks(True)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        scroll.setWidget(QWidget())
        scroll.widget().setLayout(QVBoxLayout())
        scroll.widget().layout().addWidget(text)
        scroll.widget().layout().addStretch()

        root.addWidget(scroll, 1)

        # ---------- Кнопка ----------
        btn_row = QHBoxLayout()
        self.btn_agree = make_button("Подтвердить согласие", "primary")
        btn_row.addWidget(self.btn_agree)
        root.addLayout(btn_row)

        self.btn_agree.clicked.connect(self.accept)


class DeveloperDialog(QDialog):
    """Диагностический отчёт; чувствительные пути скрыты по умолчанию."""

    def __init__(self, main_window):
        super().__init__(main_window)
        self.main_window = main_window
        self.setWindowTitle(f"{APP_NAME} — меню разработчика")
        self.resize(780, 680)
        self.setMinimumSize(620, 480)

        layout = QVBoxLayout(self)
        layout.addWidget(text_label("Диагностика приложения", "pageTitle"))
        layout.addWidget(text_label(
            "Отчёт не содержит назначенных клавиш. Путь к папке пользователя скрыт по умолчанию.",
            "muted",
        ))

        self.report = QPlainTextEdit()
        self.report.setReadOnly(True)
        self.report.setLineWrapMode(QPlainTextEdit.NoWrap)
        layout.addWidget(self.report, 1)

        self.show_paths = QCheckBox("Показывать полные пути (включая имя пользователя)")
        self.show_paths.toggled.connect(self.refresh_report)
        layout.addWidget(self.show_paths)

        buttons = QHBoxLayout()
        self.copy_button = make_button("Скопировать отчёт", "primary")
        self.copy_button.clicked.connect(self.copy_report)
        buttons.addWidget(self.copy_button)
        refresh_button = make_button("Проверить ещё раз", "secondary")
        refresh_button.clicked.connect(self.refresh_report)
        buttons.addWidget(refresh_button)
        open_button = make_button("Открыть папку игры", "secondary")
        open_button.clicked.connect(self.open_game_folder)
        buttons.addWidget(open_button)
        test_button = make_button("Проверить запись…", "secondary")
        test_button.clicked.connect(self.test_write_access)
        buttons.addWidget(test_button)
        close_button = make_button("Закрыть")
        close_button.clicked.connect(self.accept)
        buttons.addWidget(close_button)
        layout.addLayout(buttons)
        self.refresh_report()

    def display_path(self, path):
        if not path:
            return "не задан"
        path = os.path.abspath(path)
        if self.show_paths.isChecked():
            return path
        user_profile = os.environ.get("USERPROFILE", "")
        if user_profile:
            try:
                relative = os.path.relpath(path, user_profile)
                if relative == os.curdir:
                    return "%USERPROFILE%"
                if not relative.startswith(".." + os.sep) and relative != "..":
                    return os.path.join("%USERPROFILE%", relative)
            except (ValueError, OSError):
                pass
        return "[путь скрыт]"

    def sanitize_text(self, text):
        if self.show_paths.isChecked():
            return text
        replacements = (
            (os.environ.get("USERPROFILE", ""), "%USERPROFILE%"),
            (os.environ.get("LOCALAPPDATA", ""), "%LOCALAPPDATA%"),
            (self.main_window.game_folder, "[папка игры]"),
            (CONFIG_FILE, "%APP_FOLDER%\\config.cfg"),
            (sys.executable if not getattr(sys, "frozen", False) else "", "[Python]"),
        )
        for source, replacement in replacements:
            if source:
                text = text.replace(source, replacement)
        return text

    @staticmethod
    def access_status(path, write=False):
        if not os.path.exists(path):
            return "не найден"
        if not os.path.isfile(path) and not os.path.isdir(path):
            return "объект неподходящего типа"
        if not os.access(path, os.W_OK if write else os.R_OK):
            return "нет доступа на запись" if write else "нет доступа на чтение"
        try:
            mode = os.stat(path).st_mode
        except OSError as error:
            return f"ошибка проверки: {error}"
        if write and not mode & stat.S_IWRITE:
            return "атрибут «Только чтение» / нет флага записи"
        return "доступно для записи" if write else "доступно для чтения"

    @staticmethod
    def module_status(name):
        try:
            return "установлен" if importlib.util.find_spec(name) else "не найден"
        except (ImportError, ModuleNotFoundError, ValueError):
            return "не найден"

    @classmethod
    def safe_access_status(cls, path, write=False):
        try:
            return cls.access_status(path, write)
        except OSError as error:
            return f"ошибка проверки: {type(error).__name__}: {error}"

    def refresh_report(self):
        window = self.main_window
        frozen = bool(getattr(sys, "frozen", False))
        game_folder = window.game_folder
        game_ini = os.path.join(game_folder, "Input.ini") if game_folder else ""
        config_exists = os.path.isfile(CONFIG_FILE)
        try:
            config = make_config_parser()
            loaded_config_files = config.read(CONFIG_FILE, encoding="utf-8")
            config_readable = bool(loaded_config_files)
            consent = config.get(GENERAL_SECTION, "agreed", fallback="false").lower() == "true"
            saved_game_path = config.get(GENERAL_SECTION, "game_path", fallback="")
            config_error = "" if config_readable else "файл отсутствует или не удалось прочитать"
        except (OSError, configparser.Error, UnicodeError) as error:
            config_readable = False
            consent = False
            saved_game_path = ""
            config_error = str(error)

        lines = [
            f"{APP_NAME} — диагностический отчёт",
            f"Время проверки: {time.strftime('%Y-%m-%d %H:%M:%S')}",
            "",
            "[Программа]",
            f"Версия: {APP_VERSION}",
            f"Тип запуска: {'готовый EXE' if frozen else 'исходный код'}",
            f"Путь к программе: {self.display_path(app_dir())}",
            f"Архитектура процесса: {platform.architecture()[0]}",
            "",
            "[Среда]",
            f"Windows: {platform.platform()}",
            f"Python: {'встроен в приложение / наличие подтверждено' if frozen else platform.python_version()}",
            f"Путь Python: {'внутри EXE' if frozen else self.display_path(sys.executable)}",
            f"PySide6: {getattr(PySide6, '__version__', 'версия неизвестна')} (установлен)",
            f"PySide6.QtWidgets: {'встроен и загружен' if frozen else self.module_status('PySide6.QtWidgets')}",
            f"PySide6.QtCore: {'встроен и загружен' if frozen else self.module_status('PySide6.QtCore')}",
            f"PySide6.QtGui: {'встроен и загружен' if frozen else self.module_status('PySide6.QtGui')}",
            f"PySide6.QtNetwork: {'встроен и загружен' if frozen else self.module_status('PySide6.QtNetwork')}",
            f"Мультимедиа PySide6: {'доступно' if MULTIMEDIA_OK else 'не установлено'}",
            f"Папка tutorial.mp4: {'найден' if os.path.isfile(self.tutorial_path()) else 'не найден'}",
            "",
            "[Dead by Daylight]",
            f"Папка WindowsClient: {self.display_path(game_folder)}",
            f"Папка доступна: {'да' if game_folder and os.path.isdir(game_folder) else 'нет'}",
            f"Input.ini: {self.display_path(game_ini)}",
            f"Input.ini: {self.safe_access_status(game_ini) if game_ini else 'путь к игре не задан'}",
            f"Input.ini для записи: {self.safe_access_status(game_ini, write=True) if game_ini and os.path.isfile(game_ini) else 'файл отсутствует; проверка возможна только через пробную запись'}",
            f"Папка игры доступна для записи: {self.safe_access_status(game_folder, write=True) if game_folder and os.path.isdir(game_folder) else 'нет'}",
            f"Input.ini только для чтения: {self.readonly_status(game_ini)}",
            "",
            "[config.cfg]",
            f"Путь: {self.display_path(CONFIG_FILE)}",
            f"Найден: {'да' if config_exists else 'нет'}",
            f"Читается: {'да' if config_readable else 'нет'}",
            f"Согласие сохранено: {'да' if consent else 'нет'}",
            f"Путь к игре сохранён: {'да' if saved_game_path else 'нет'}",
            f"Путь к игре: {self.display_path(saved_game_path)}",
            f"Ошибка config.cfg: {self.sanitize_text(config_error) if config_error else 'нет'}",
            "",
            "[Привязки (клавиши не включены в отчёт)]",
        ]

        for mode, tab in window.mode_tabs.items():
            entries = tab.rows_data()
            unassigned = sum(not key for _, key, _ in entries)
            assigned = [key for _, key, _ in entries if key]
            duplicates = len(assigned) - len(set(assigned))
            lines.append(
                f"{mode}: {len(entries)} привязок; пустых: {unassigned}; повторов клавиш: {duplicates}"
            )
        page_index = window.pages.currentIndex()
        selected_mode = MODES[page_index] if page_index < len(MODES) else (
            "Системные привязки" if page_index == len(MODES) else "Настройки"
        )
        lines.append(f"Открытая вкладка: {selected_mode}")
        lines.extend(["", "[Последняя ошибка]"])
        if window.last_error:
            lines.append(self.sanitize_text(window.last_error))
        else:
            lines.append("ошибок не зарегистрировано")
        lines.extend(["", "[Последние события журнала]"])
        log_lines = window.log_text.toPlainText().splitlines()
        lines.extend(self.sanitize_text(line) for line in log_lines[-25:])
        if not log_lines:
            lines.append("журнал пуст")
        self.report.setPlainText("\n".join(lines))

    @staticmethod
    def tutorial_path():
        candidates = []
        if getattr(sys, "frozen", False):
            candidates.extend((
                os.path.join(os.path.dirname(sys.executable), "tutorial.mp4"),
                os.path.join(getattr(sys, "_MEIPASS", ""), "tutorial.mp4"),
            ))
        candidates.extend((
            os.path.join(os.path.dirname(os.path.abspath(__file__)), "tutorial.mp4"),
            os.path.abspath("tutorial.mp4"),
        ))
        return next((path for path in candidates if os.path.isfile(path)), candidates[0])

    @staticmethod
    def readonly_status(path):
        if not path or not os.path.isfile(path):
            return "файл отсутствует"
        try:
            return "да" if not os.stat(path).st_mode & stat.S_IWRITE else "нет"
        except OSError as error:
            return f"не удалось определить ({error})"

    def copy_report(self):
        QApplication.clipboard().setText(self.report.toPlainText())
        self.copy_button.setText("Отчёт скопирован")
        QTimer.singleShot(1800, lambda: self.copy_button.setText("Скопировать отчёт"))

    def open_game_folder(self):
        folder = self.main_window.game_folder
        if not folder or not os.path.isdir(folder):
            QMessageBox.information(self, APP_NAME, "Папка игры не найдена. Выберите её в настройках программы.")
            return
        QDesktopServices.openUrl(QUrl.fromLocalFile(folder))

    def test_write_access(self):
        folder = self.main_window.game_folder
        if not folder or not os.path.isdir(folder):
            QMessageBox.warning(self, APP_NAME, "Папка игры не найдена — проверять запись негде.")
            return
        answer = QMessageBox.warning(
            self, "Пробная проверка записи",
            "Программа создаст в папке игры временный пустой файл, затем удалит его. "
            "Input.ini изменён не будет. Продолжить?",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No,
        )
        if answer != QMessageBox.Yes:
            return
        test_path = None
        try:
            with tempfile.NamedTemporaryFile(
                mode="w", encoding="utf-8", dir=folder,
                prefix=".dbd-debug-test-", suffix=".tmp", delete=False,
            ) as test_file:
                test_path = test_file.name
                test_file.write("diagnostic write test")
            os.unlink(test_path)
            self.main_window.log("Проверка записи в папку игры прошла успешно.")
            QMessageBox.information(self, APP_NAME, "Запись и удаление временного файла прошли успешно.")
        except OSError as error:
            if test_path and os.path.exists(test_path):
                try:
                    os.unlink(test_path)
                except OSError as cleanup_error:
                    error = OSError(f"{error}; временный файл не удалён ({test_path}): {cleanup_error}")
            self.main_window.record_error("Пробная проверка записи", error)
            QMessageBox.warning(self, APP_NAME, f"Проверка записи не прошла:\n{error}")
        self.refresh_report()


if MULTIMEDIA_OK:
    class VideoWidget(QVideoWidget):
        """QVideoWidget, который ловит Esc и передаёт его туториалу."""
        tutorial = None

        def keyPressEvent(self, event):
            if event.key() == Qt.Key_Escape and self.tutorial is not None:
                self.tutorial.exit_fullscreen()
                event.accept()
                return
            super().keyPressEvent(event)
else:
    VideoWidget = None


class TutorialDialog(QDialog):
    """Окно туториала: заголовок, чёрный плеер, кнопки управления."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle(f"{APP_NAME} - Обучающий видеоурок")
        self.resize(860, 560)
        self.setMinimumSize(640, 420)

        self.player = None
        root = QVBoxLayout(self)
        root.setContentsMargins(20, 16, 20, 16)
        root.setSpacing(10)
        root.addWidget(text_label("Видеоурок", "pageTitle"))

        self.source_path = self.video_path()
        available = MULTIMEDIA_OK and os.path.isfile(self.source_path)
        if available:
            self.video_page = VideoWidget()
            self.video_page.tutorial = self
            self.video_page.setFocusPolicy(Qt.StrongFocus)
            self.video_page.setStyleSheet("background-color: black;")
            self.video_page.setMinimumSize(620, 340)
            root.addWidget(self.video_page, 1)
        else:
            self.video_page = None
            warn = QLabel(
                "Плеер\n\nМодуль PySide6-Multimedia не установлен - видео недоступно.\n"
            )
            warn.setAlignment(Qt.AlignCenter)
            warn.setStyleSheet(
                "background-color: black; color: gray;"
                "font-size: 14px; min-height: 340px;"
            )
            root.addWidget(warn, 1)

        # ---------- Кнопки управления видео ----------
        controls_row = QHBoxLayout()
        controls_row.addStretch(1)

        self.btn_pause = QPushButton("Пауза")
        self.btn_pause.setFixedWidth(120)
        self.btn_pause.clicked.connect(self.on_pause)
        controls_row.addWidget(self.btn_pause)

        self.btn_replay = QPushButton("Повторить")
        self.btn_replay.setFixedWidth(120)
        self.btn_replay.clicked.connect(self.on_replay)
        controls_row.addWidget(self.btn_replay)

        self.btn_fullscreen = QPushButton("Полный экран")
        self.btn_fullscreen.setFixedWidth(140)
        self.btn_fullscreen.clicked.connect(self.on_fullscreen)
        controls_row.addWidget(self.btn_fullscreen)

        controls_row.addStretch(1)
        root.addLayout(controls_row)

        # Кнопки управления показываем только когда видео играет
        self.btn_pause.hide()
        self.btn_replay.hide()
        self.btn_fullscreen.hide()

        # ---------- Кнопки выбора ----------
        choice_row = QHBoxLayout()
        choice_row.addStretch(1)
        self.btn_watch = QPushButton("Да, я готов посмотреть")
        self.btn_skip = QPushButton("Нет, я уже знаю")
        choice_row.addWidget(self.btn_watch)
        choice_row.addWidget(self.btn_skip)
        choice_row.addStretch(1)
        root.addLayout(choice_row)

        self.btn_watch.clicked.connect(self.on_watch)
        self.btn_skip.clicked.connect(self.accept)

        if MULTIMEDIA_OK:
            # Без QAudioOutput Qt6-плеер может не начать проигрывание
            self.audio_output = QAudioOutput()
            self.audio_output.setVolume(1.0)

            self.player = QMediaPlayer()
            self.player.setAudioOutput(self.audio_output)
            self.player.mediaStatusChanged.connect(self.on_media_status)
            self.player.errorOccurred.connect(self.on_error)
            # Источник задаём только когда файл реально найден,
            # иначе FFmpeg ругается "Could not open media"
            if available:
                self.player.setVideoOutput(self.video_page)
                self.player.setSource(QUrl.fromLocalFile(self.source_path))

    def video_path(self):
        """Ищет tutorial.mp4: рядом с exe, во временной папке onefile,
        рядом с исходником и в текущей папке."""
        candidates = []
        if getattr(sys, "frozen", False):
            candidates.append(os.path.join(os.path.dirname(sys.executable), "tutorial.mp4"))
            candidates.append(os.path.join(getattr(sys, "_MEIPASS", ""), "tutorial.mp4"))
        candidates.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "tutorial.mp4"))
        candidates.append("tutorial.mp4")
        for c in candidates:
            if c and os.path.exists(c):
                return c
        return candidates[0]

    # ---------- Кнопки выбора ----------
    def on_watch(self):
        if not MULTIMEDIA_OK:
            QMessageBox.warning(
                self,
                "Видео недоступно",
                "Не установлен модуль PySide6-Multimedia."
            )
            self.accept()
            return

        if not os.path.exists(self.video_path()):
            QMessageBox.warning(
                self,
                "Файл не найден",
                f"Рядом с программой нет файла tutorial.mp4.\n"
                f"Искал тут: {self.video_path()}\n"
                f"Папка программы: {app_dir()}\n\n"
                "Положите ролик в одну папку с программой под именем tutorial.mp4."
            )
            self.accept()
            return

        # Прячем выбор, показываем управление и запускаем ролик
        self.btn_watch.hide()
        self.btn_skip.hide()
        self.btn_pause.show()
        self.btn_replay.show()
        self.btn_fullscreen.show()
        self.video_started = True

        # Ролик всегда начинается с нуля - важно для повторного просмотра
        self.player.setPosition(0)
        self.player.play()

    # ---------- Кнопки управления ----------
    def on_pause(self):
        if self.player is None:
            return
        if self.player.playbackState() == QMediaPlayer.PlayingState:
            self.player.pause()
            self.btn_pause.setText("Продолжить")
        else:
            self.player.play()
            self.btn_pause.setText("Пауза")

    def on_replay(self):
        if self.player is None:
            return
        self.player.setPosition(0)
        self.player.play()
        self.btn_pause.setText("Пауза")

    def on_fullscreen(self):
        """Полный экран у всего окна туториала: видео растягивается,
        кнопки остаются доступны."""
        if self.video_page is None:
            return
        if self.isFullScreen():
            self.exit_fullscreen()
        else:
            self.showFullScreen()
            self.btn_fullscreen.setText("Выйти")
            self.video_page.setFocus()

    def exit_fullscreen(self):
        """Возврат из полного экрана в обычное окно."""
        if self.isFullScreen():
            self.showNormal()
        if self.video_page is not None and self.video_page.isFullScreen():
            self.video_page.setFullScreen(False)
        self.btn_fullscreen.setText("Полный экран")
        self.setFocus()

    def keyPressEvent(self, event):
        # Esc в полном экране возвращает обычный режим, а не закрывает окно
        if event.key() == Qt.Key_Escape and self.isFullScreen():
            self.exit_fullscreen()
            event.accept()
            return
        super().keyPressEvent(event)

    # ---------- Состояние плеера ----------
    def on_media_status(self, status):
        # Ролик доиграл до конца - выходим из полного экрана, прячем
        # управление и показываем «Посмотреть ещё раз» и «Продолжить»
        if self.player is not None and status == QMediaPlayer.EndOfMedia:
            self.exit_fullscreen()

            self.btn_pause.hide()
            self.btn_replay.hide()
            self.btn_fullscreen.hide()

            self.btn_watch.setText("Посмотреть ещё раз")
            self.btn_watch.show()

            self.btn_skip.setText("Продолжить")
            self.btn_skip.show()

    def on_error(self, error, error_string):
        path = self.video_path()
        if self.parent() is not None and hasattr(self.parent(), "record_error"):
            self.parent().record_error("Воспроизведение видео", f"{error}: {error_string}")
        QMessageBox.critical(
            self,
            "Ошибка воспроизведения",
            f"Не удалось проиграть видео: {error_string}\n\n"
            f"Путь: {path}\n"
            f"Файл существует: {os.path.exists(path)}\n\n"
            "Можно открыть tutorial.mp4 любым видеоплеером вручную."
        )
        self.accept()


class KeyCaptureButton(QPushButton):
    changed = Signal()
    EMPTY_TEXT = "Не назначена"
    MODIFIERS = {Qt.Key_Shift, Qt.Key_Control, Qt.Key_Alt}
    # Атрибут уровня класса: события стиля приходят ещё до конца __init__,
    # и event() не должен падать, обращаясь к capturing.
    capturing = False

    def __init__(self, key_text=""):
        super().__init__()
        self.key_value = key_text
        # setProperty запускает полировку стиля, поэтому сначала все атрибуты
        self.setProperty("role", "key")
        self.setToolTip("Нажмите, чтобы назначить клавишу, кнопку мыши или прокрутку."
                        " Esc — отмена, Backspace — очистка.")
        self.show_key()
        self.clicked.connect(self.start_capture)

    def show_key(self):
        self.setText(self.key_value or self.EMPTY_TEXT)
        update_style(self, "empty", not self.key_value)

    def start_capture(self):
        if self.capturing:
            return
        self.setFocus()
        self.capturing = True
        self.setText("Нажмите…")
        update_style(self, "capturing", True)
        self.grabKeyboard()
        self.grabMouse()

    def event(self, event):
        if self.capturing:
            if event.type() == QEvent.ShortcutOverride:
                event.accept()
                return True
            if event.type() == QEvent.KeyPress:
                # QWidget обрабатывает Tab до keyPressEvent.
                self.keyPressEvent(event)
                return True
        return super().event(event)

    def keyPressEvent(self, event):
        if not self.capturing:
            return super().keyPressEvent(event)
        if event.isAutoRepeat():
            return
        key = event.key()
        if key == Qt.Key_Escape or key in BLOCKED_KEYS:
            self.stop_capture()
        elif key == Qt.Key_Backspace:
            self.set_key("")
        elif key not in self.MODIFIERS:
            self.set_key(self.event_key_name(event))

    def keyReleaseEvent(self, event):
        if not self.capturing:
            return super().keyReleaseEvent(event)
        # Удержание Ctrl до нажатия S остаётся частью захвата.
        if event.key() in self.MODIFIERS and not event.isAutoRepeat():
            self.set_key(self.event_key_name(event))

    @staticmethod
    def event_key_name(event):
        name = SCANCODE_MAP.get(event.nativeScanCode())
        if name is None:
            name = {Qt.Key_Control: "Ctrl", Qt.Key_Shift: "Shift", Qt.Key_Alt: "Alt"}.get(event.key())
        return normalize_key_name(name or QKeySequence(event.key()).toString() or f"Key {event.key()}")

    def mousePressEvent(self, event):
        if not self.capturing:
            return super().mousePressEvent(event)
        name = MOUSE_BUTTONS.get(event.button())
        if name:
            self.set_key(name)
        event.accept()

    def wheelEvent(self, event):
        if not self.capturing:
            return super().wheelEvent(event)
        delta = event.angleDelta().y()
        if delta:
            self.set_key("Колесо вверх" if delta > 0 else "Колесо вниз")
        event.accept()

    def focusOutEvent(self, event):
        self.stop_capture()
        super().focusOutEvent(event)

    def hideEvent(self, event):
        self.stop_capture()
        super().hideEvent(event)

    def stop_capture(self):
        if not self.capturing:
            return
        self.capturing = False
        self.releaseKeyboard()
        self.releaseMouse()
        update_style(self, "capturing", False)
        self.show_key()

    def set_key(self, key):
        previous = self.key_value
        self.key_value = key
        if self.capturing:
            self.stop_capture()
        else:
            self.show_key()
        if key != previous:
            self.changed.emit()

    def key_text(self):
        return self.key_value


class NoWheelComboBox(QComboBox):
    def wheelEvent(self, event):
        event.ignore()


class NoWheelSlider(QSlider):
    def wheelEvent(self, event):
        event.ignore()


def force_steps(value):
    try:
        force = float(value)
    except (TypeError, ValueError):
        force = DEFAULT_FORCE
    if not math.isfinite(force):
        force = DEFAULT_FORCE
    return round(min(DEFAULT_FORCE, max(MIN_FORCE, force)) / FORCE_STEP)


class ForceWidget(QWidget):
    changed = Signal()

    def __init__(self, initial=DEFAULT_FORCE):
        super().__init__()
        layout = QHBoxLayout(self)
        layout.setContentsMargins(3, 0, 3, 0)
        layout.setSpacing(8)
        self.slider = NoWheelSlider(Qt.Horizontal)
        self.slider.setAccessibleName("Сила нажатия")
        self.slider.setRange(force_steps(MIN_FORCE), force_steps(DEFAULT_FORCE))
        self.slider.setPageStep(1)
        self.slider.setValue(force_steps(initial))
        self.label = text_label("", "forceValue")
        self.label.setFixedWidth(28)
        self.label.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        self.slider.valueChanged.connect(self._update)
        layout.addWidget(self.slider, 1)
        layout.addWidget(self.label)
        self._update()

    def _update(self):
        self.label.setText(f"{self.value():.1f}")
        self.changed.emit()

    def value(self):
        return self.slider.value() / round(1 / FORCE_STEP)


def text_label(text, style_name):
    label = QLabel(text)
    label.setObjectName(style_name)
    return label


def make_button(text, role=None, symbol=None):
    button = QPushButton(text)
    if role:
        button.setProperty("role", role)
    if symbol:
        button.setIcon(icon(symbol))
    return button


class BindingsPage(QWidget):
    changed = Signal()

    def __init__(self, editable):
        super().__init__()
        self.editable = editable
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(10)

        toolbar = QHBoxLayout()
        toolbar.setSpacing(8)
        self.search = QLineEdit()
        self.search.setPlaceholderText("Поиск по действию или клавише")
        self.search.setAccessibleName("Поиск по действию или клавише")
        self.search.setClearButtonEnabled(True)
        self.search.setMaximumWidth(340)
        self.search.textChanged.connect(self.update_filter)
        toolbar.addWidget(self.search, 1)
        toolbar.addStretch()
        self.count = text_label("", "count")
        toolbar.addWidget(self.count)
        if editable:
            self.btn_add = make_button("Добавить действие", "secondary", "plus")
            self.btn_add.clicked.connect(self.on_add)
            toolbar.addWidget(self.btn_add)
        root.addLayout(toolbar)

        card = QWidget()
        card.setObjectName("tableCard")
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(1, 1, 1, 1)
        self.views = QStackedWidget()
        card_layout.addWidget(self.views)
        headers = ["Действие", "Клавиша", "Сила"]
        if editable:
            headers.append("")
        self.table = QTableWidget(0, len(headers))
        self.table.setHorizontalHeaderLabels(headers)
        self.table.verticalHeader().hide()
        self.table.verticalHeader().setDefaultSectionSize(49)
        self.table.setShowGrid(False)
        self.table.setSelectionMode(QTableWidget.NoSelection)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.setFocusPolicy(Qt.NoFocus)
        header = self.table.horizontalHeader()
        header.setSectionsClickable(False)
        header.setSectionResizeMode(0, QHeaderView.Stretch)
        header.setSectionResizeMode(1, QHeaderView.Fixed)
        header.setSectionResizeMode(2, QHeaderView.Fixed)
        self.table.setColumnWidth(1, 156)
        self.table.setColumnWidth(2, 132)
        if editable:
            header.setSectionResizeMode(3, QHeaderView.Fixed)
            self.table.setColumnWidth(3, 42)
        self.views.addWidget(self.table)

        empty = QWidget()
        empty_layout = QVBoxLayout(empty)
        empty_layout.setContentsMargins(18, 18, 18, 18)
        empty_layout.addStretch()
        self.empty_title = text_label("", "emptyTitle")
        self.empty_title.setAlignment(Qt.AlignCenter)
        self.empty_hint = text_label("", "muted")
        self.empty_hint.setWordWrap(True)
        self.empty_hint.setAlignment(Qt.AlignCenter)
        self.btn_empty = make_button("", "secondary")
        self.btn_empty.clicked.connect(self.on_empty_action)
        empty_layout.addWidget(self.empty_title)
        empty_layout.addWidget(self.empty_hint)
        empty_layout.addSpacing(7)
        empty_layout.addWidget(self.btn_empty, alignment=Qt.AlignHCenter)
        empty_layout.addStretch()
        self.views.addWidget(empty)
        root.addWidget(card, 1)
        root.addWidget(text_label(
            "Esc — отменить захват  ·  Backspace — очистить привязку" if editable
            else "В системных привязках можно изменить силу двух осей мыши.", "muted"
        ))
        self.update_filter()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        compact = self.width() < 610
        self.table.setColumnWidth(1, 126 if compact else 156)
        self.table.setColumnWidth(2, 95 if compact else 132)

    def add_empty_row(self):
        row = self.table.rowCount()
        self.table.insertRow(row)
        return row

    def set_cell(self, row, column, widget):
        cell = QWidget()
        cell.setObjectName("tableCell")
        cell.setProperty("alternate", bool(row % 2))
        layout = QHBoxLayout(cell)
        layout.setContentsMargins(8, 5, 5, 5)
        layout.addWidget(widget)
        self.table.setCellWidget(row, column, cell)

    def cell(self, row, column):
        return self.table.cellWidget(row, column).layout().itemAt(0).widget()

    def set_force(self, row, force):
        if force is None:
            widget = text_label("—", "dash")
            widget.setAlignment(Qt.AlignCenter)
        else:
            widget = ForceWidget(force)
            widget.changed.connect(self.changed)
        self.set_cell(row, 2, widget)

    def read_force(self, row):
        widget = self.cell(row, 2)
        return widget.value() if isinstance(widget, ForceWidget) else None

    def update_filter(self):
        query = self.search.text().strip().casefold().split()
        total = self.table.rowCount()
        shown = 0
        binding_total = total - sum(
            self.is_group_row(row) for row in range(total)
        ) if self.editable else total
        visible_rows = {}
        for row in range(total):
            if self.editable and self.is_group_row(row):
                continue
            action = self.cell(row, 0)
            key = self.cell(row, 1)
            if self.editable:
                name, value = action.currentText(), key.key_text() or key.EMPTY_TEXT
            else:
                name, value = action.text(), key.text()
            haystack = f"{name} {value} {KEY_TO_UE.get(value, value)}".casefold()
            visible = all(term in haystack for term in query)
            visible_rows[row] = visible
            shown += visible
        for row in range(total):
            if self.editable and self.is_group_row(row):
                next_header = next((index for index in range(row + 1, total)
                                    if self.is_group_row(index)), total)
                group_has_visible_rows = any(visible_rows.get(index, False)
                                             for index in range(row + 1, next_header))
                self.table.setRowHidden(row, not group_has_visible_rows)
            else:
                self.table.setRowHidden(row, not visible_rows.get(row, False))
        self.count.setText(f"{shown} из {binding_total}" if query else f"Строк: {binding_total}")
        self.views.setCurrentIndex(0 if shown else 1)
        self.empty_title.setText("Ничего не найдено" if query else "Привязок пока нет")
        self.empty_hint.setText("Попробуйте другое название действия или клавиши." if query
                                else "Выберите действие и назначьте ему клавишу или кнопку мыши.")
        self.btn_empty.setText("Очистить поиск" if query else "Добавить действие")

    def on_empty_action(self):
        if self.search.text().strip():
            self.search.clear()
            self.search.setFocus()
        elif self.editable:
            self.on_add()


class ModeTab(BindingsPage):
    GROUPS = {
        "Убийца": (
            ("ДВИЖЕНИЕ", ("Вперёд", "Назад", "Влево", "Вправо", "Атаковать")),
            ("ВЗАИМОДЕЙСТВИЕ", (
                "Использовать силу", "Вторичная сила", "Активировать способность 1",
                "Активировать способность 2", "Активировать способность события",
                "Бросить выжившего", "Взаимодействие / Поднять выжившего",
            )),
            ("КАМЕРА", ("Повернуть направо", "Повернуть налево", "Посмотреть вверх", "Посмотреть вниз")),
        ),
        "Выживший": (
            ("ДВИЖЕНИЕ", ("Вперёд", "Назад", "Влево", "Вправо", "Бежать", "Пригнуться")),
            ("ВЗАИМОДЕЙСТВИЕ", (
                "Использовать предмет", "Бросить предмет", "Поднять предмет / Взаимодействие",
                "Действие", "Вспомогательные действие / Проверки реакции",
                "Активировать способность 1", "Активировать способность 2",
                "Активировать способность события", "Дернуться вправо", "Дернуться влево",
            )),
            ("КАМЕРА", ("Повернуть направо", "Повернуть налево", "Посмотреть вверх", "Посмотреть вниз")),
            ("ОБЩЕНИЕ", ("Указать на что-либо", "За мной / Иди сюда", "Открыть круг намерений")),
        ),
    }

    def __init__(self, mode):
        self.mode = mode
        super().__init__(editable=True)

    def is_group_row(self, row):
        cell = self.table.cellWidget(row, 0)
        if not cell or not cell.layout() or not cell.layout().count():
            return False
        widget = cell.layout().itemAt(0).widget()
        return bool(widget and widget.property("groupHeader"))

    def add_group_header(self, title):
        row = self.add_empty_row()
        header = text_label(title, "groupHeader")
        header.setProperty("groupHeader", True)
        self.set_cell(row, 0, header)
        self.table.setSpan(row, 0, 1, self.table.columnCount())
        self.table.setRowHeight(row, 31)
        return row

    def rebuild_grouped_rows(self, rows):
        groups = self.GROUPS.get(self.mode)
        if not groups:
            self.table.setRowCount(0)
            for action, key, force in rows:
                if action in ACTIONS[self.mode]:
                    self.add_row(action, key, force)
            self.update_filter()
            return

        rows_by_action = {}
        for action, key, force in rows:
            rows_by_action.setdefault(action, []).append((action, key, force))

        self.table.setRowCount(0)
        grouped_actions = set()
        for title, actions in groups:
            group_rows = [entry for action in actions for entry in rows_by_action.get(action, ())]
            if not group_rows:
                continue
            self.add_group_header(title)
            for action, key, force in group_rows:
                self.add_row(action, key, force)
                grouped_actions.add(action)

        other_rows = [entry for action, entries in rows_by_action.items()
                      if action not in grouped_actions for entry in entries]
        if other_rows:
            self.add_group_header("ДРУГОЕ")
            for action, key, force in other_rows:
                self.add_row(action, key, force)
        self.update_filter()

    def has_scale(self, action):
        return ACTION_BINDS[self.mode][action][2] is not None

    def add_row(self, action=None, key_text="", force=DEFAULT_FORCE):
        row = self.add_empty_row()
        combo = NoWheelComboBox()
        combo.setAccessibleName("Действие")
        for action_name in ACTIONS[self.mode]:
            combo.addItem(ACTION_LABELS.get(action_name, action_name), action_name)
        if action is not None:
            action_index = combo.findData(action)
            if action_index >= 0:
                combo.setCurrentIndex(action_index)
        self.set_cell(row, 0, combo)
        key = KeyCaptureButton(key_text)
        self.set_cell(row, 1, key)
        self.set_force(row, force if self.has_scale(combo.currentData()) else None)
        remove = make_button("", "remove", "remove")
        remove.setToolTip("Удалить привязку")
        self.set_cell(row, 3, remove)
        self.update_row_labels(combo.currentText(), key, remove)
        combo.currentIndexChanged.connect(lambda _index: self.on_action_changed(
            combo, key, remove, combo.currentData()
        ))
        key.changed.connect(self.on_row_changed)
        remove.clicked.connect(lambda: self.remove_binding(combo))
        return combo

    @staticmethod
    def update_row_labels(action, key, remove):
        key.setAccessibleName(f"Клавиша: {action}")
        remove.setAccessibleName(f"Удалить: {action}")

    def row_for(self, combo):
        for row in range(self.table.rowCount()):
            if self.is_group_row(row):
                continue
            if self.cell(row, 0) is combo:
                return row
        return -1

    def on_action_changed(self, combo, key, remove, action):
        row = self.row_for(combo)
        if row < 0:
            return
        force = self.read_force(row)
        if self.has_scale(action) and force is None:
            self.set_force(row, DEFAULT_FORCE)
        elif not self.has_scale(action) and force is not None:
            self.set_force(row, None)
        self.update_row_labels(combo.currentText(), key, remove)
        if self.mode in self.GROUPS:
            self.rebuild_grouped_rows(self.rows_data())
        self.on_row_changed()

    def on_row_changed(self):
        self.update_filter()
        self.changed.emit()

    def on_add(self):
        self.search.clear()
        if self.mode in self.GROUPS:
            rows = self.rows_data()
            first_action = next((action for action in ACTIONS[self.mode]
                                 if any(action in actions for _, actions in self.GROUPS[self.mode])),
                                ACTIONS[self.mode][0])
            rows.append((first_action, "", DEFAULT_FORCE))
            self.rebuild_grouped_rows(rows)
            combo = next(self.cell(row, 0) for row in reversed(range(self.table.rowCount()))
                         if not self.is_group_row(row) and self.cell(row, 0).currentData() == first_action
                         and not self.cell(row, 1).key_text())
        else:
            combo = self.add_row()
        self.on_row_changed()
        self.table.scrollToBottom()
        combo.setFocus()

    def remove_binding(self, combo):
        row = self.row_for(combo)
        if row < 0:
            return
        self.cell(row, 1).stop_capture()
        binding_index = sum(not self.is_group_row(position) for position in range(row))
        remaining = [entry for index, entry in enumerate(self.rows_data()) if index != binding_index]
        if self.mode in self.GROUPS:
            self.rebuild_grouped_rows(remaining)
        else:
            self.table.removeRow(row)
            for index in range(row, self.table.rowCount()):
                for column in range(self.table.columnCount()):
                    update_style(self.table.cellWidget(index, column), "alternate", bool(index % 2))
        self.on_row_changed()
        visible = [index for index in range(self.table.rowCount())
                   if not self.table.isRowHidden(index)
                   and not (self.mode in self.GROUPS and self.is_group_row(index))]
        if visible:
            next_row = next((index for index in visible if index >= row), visible[-1])
            self.cell(next_row, 3).setFocus()
        else:
            self.btn_empty.setFocus()

    def rows_data(self):
        rows = []
        for row in range(self.table.rowCount()):
            if self.is_group_row(row):
                continue
            rows.append((self.cell(row, 0).currentData(), self.cell(row, 1).key_text(), self.read_force(row)))
        return rows

    def set_rows(self, rows):
        if self.mode in self.GROUPS:
            self.rebuild_grouped_rows(rows)
            return
        self.table.setRowCount(0)
        for action, key, force in rows:
            if action in ACTIONS[self.mode]:
                self.add_row(action, key, force)
        self.update_filter()


class LockedTab(BindingsPage):
    def __init__(self):
        super().__init__(editable=False)
        for btype, mapping, _, ue_key, action_name in LOCKED_BINDS:
            row = self.add_empty_row()
            name = QLabel(mapping if action_name == "Неизвестно" else action_name)
            name.setToolTip(mapping)
            self.set_cell(row, 0, name)
            key = text_label(UE_TO_DISPLAY.get(ue_key, ue_key), "lockedKey")
            key.setAlignment(Qt.AlignCenter)
            key.setToolTip(ue_key)
            self.set_cell(row, 1, key)
            self.set_force(row, DEFAULT_FORCE if btype == "axis" else None)
        self.update_filter()

    def rows_data(self):
        return [(btype, mapping, key, self.read_force(row))
                for row, (btype, mapping, _, key, _) in enumerate(LOCKED_BINDS)]

    def set_forces(self, forces):
        for row, (btype, mapping, _, key, _) in enumerate(LOCKED_BINDS):
            if btype == "axis" and (btype, mapping, key) in forces:
                self.cell(row, 2).slider.setValue(force_steps(forces[btype, mapping, key]))


def default_game_folder():
    local = os.environ.get("LOCALAPPDATA") or os.path.expanduser("~/AppData/Local")
    return os.path.join(local, "DeadByDaylight", "Saved", "Config", "WindowsClient")


def game_folder_problem(folder):
    if not folder:
        return "Выберите папку WindowsClient"
    if os.path.basename(os.path.normpath(folder)).lower() != "windowsclient":
        return "Путь должен вести в папку WindowsClient"
    if not os.path.isdir(folder):
        return "Папка WindowsClient недоступна"
    ini_path = os.path.join(folder, "Input.ini")
    if os.path.exists(ini_path) and not os.path.isfile(ini_path):
        return "Input.ini должен быть файлом"
    return ""


def write_game_ini(path, content):
    """Replace Input.ini only after the complete new file is ready."""
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=os.path.dirname(path),
            prefix=".dbd-input-", suffix=".tmp", delete=False,
        ) as file:
            temporary = file.name
            file.write(content)
        original_mode = os.stat(path).st_mode if os.path.exists(path) else None
        original_readonly = original_mode is not None and not original_mode & stat.S_IWRITE
        if original_readonly:
            os.chmod(path, original_mode | stat.S_IWRITE)
        try:
            os.replace(temporary, path)
        except OSError:
            if original_readonly:
                os.chmod(path, original_mode)
            raise
        temporary = None
    finally:
        if temporary is not None:
            os.unlink(temporary)


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(APP_NAME)
        self.resize(1040, 740)
        self.setMinimumSize(720, 500)
        self.game_folder = ""
        self.applying = False
        self.last_error = ""
        self.mode_tabs = {}
        self.network_manager = QNetworkAccessManager(self)
        self.nav_group = QButtonGroup(self)
        self.status_timer = QTimer(self)
        self.status_timer.setSingleShot(True)
        self.status_timer.setInterval(100)
        self.status_timer.timeout.connect(self.refresh_apply_status)

        shell = QWidget()
        shell.setObjectName("shell")
        shell_layout = QHBoxLayout(shell)
        shell_layout.setContentsMargins(0, 0, 0, 0)
        shell_layout.setSpacing(0)
        self.setCentralWidget(shell)

        sidebar = QWidget()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(196)
        sidebar_layout = QVBoxLayout(sidebar)
        sidebar_layout.setContentsMargins(14, 20, 14, 0)
        sidebar_layout.setSpacing(5)
        brand = text_label("DbD Control Config", "brand")
        sidebar_layout.addWidget(brand)
        sidebar_layout.addWidget(text_label(f"Версия {APP_VERSION}", "brandCaption"))
        sidebar_layout.addSpacing(29)
        shell_layout.addWidget(sidebar)

        workspace = QWidget()
        workspace_layout = QVBoxLayout(workspace)
        workspace_layout.setContentsMargins(0, 0, 0, 0)
        workspace_layout.setSpacing(0)
        panel = QWidget()
        panel_layout = QVBoxLayout(panel)
        panel_layout.setContentsMargins(22, 18, 22, 12)
        panel_layout.setSpacing(10)
        self.page_category = text_label("", "eyebrow")
        self.page_title = text_label("", "pageTitle")
        self.page_hint = text_label("", "muted")
        self.page_hint.setWordWrap(True)
        heading = QVBoxLayout()
        heading.setSpacing(3)
        heading.addWidget(self.page_category)
        heading.addWidget(self.page_title)
        heading.addWidget(self.page_hint)
        panel_layout.addLayout(heading)
        panel_layout.addSpacing(3)
        self.pages = QStackedWidget()
        panel_layout.addWidget(self.pages, 1)
        workspace_layout.addWidget(panel, 1)
        workspace_layout.addWidget(self.make_footer())
        shell_layout.addWidget(workspace, 1)

        pages = []
        for mode, symbol in zip(MODES, ("killer", "survivor", "spectator")):
            tab = ModeTab(mode)
            tab.changed.connect(self.status_timer.start)
            self.mode_tabs[mode] = tab
            pages.append((mode, "КЛАВИАТУРА И МЫШЬ", "Назначайте клавиши, кнопки и прокрутку мыши.", symbol, tab))
        self.locked_tab = LockedTab()
        self.locked_tab.changed.connect(self.status_timer.start)
        pages.extend([
            ("Системные привязки", "КЛАВИАТУРА И МЫШЬ", "Фиксированные действия и настройка осей мыши.",
             "locked", self.locked_tab),
            ("Настройки", "ПРОГРАММА", "Конфигурация игры, видеоурок и журнал.", "settings", self.make_settings_page()),
        ])
        self.page_headers = []
        for index, (title, category, hint, symbol, page) in enumerate(pages):
            self.page_headers.append((title, category, hint))
            self.pages.addWidget(page)
            button = make_button(title, "nav", symbol)
            button.setCheckable(True)
            self.nav_group.addButton(button, index)
            sidebar_layout.addWidget(button)
        sidebar_layout.addWidget(FogArtwork(), 1)
        self.nav_group.idClicked.connect(self.show_page)
        self.show_page(0)

        self.apply_shortcut = QShortcut(QKeySequence.StandardKey.Save, self)
        self.apply_shortcut.setAutoRepeat(False)
        self.apply_shortcut.activated.connect(self.save_to_input_ini)
        self.developer_shortcut = QShortcut(QKeySequence("Ctrl+Shift+F12"), self)
        self.developer_shortcut.setAutoRepeat(False)
        self.developer_shortcut.activated.connect(self.show_developer_menu)
        self.load_config()
        if not self.game_folder and os.path.isdir(default_game_folder()):
            self.game_folder = default_game_folder()
        self.refresh_game_folder()
        self.log(f"{APP_NAME} запущена.")

    def show_page(self, index):
        self.nav_group.button(index).setChecked(True)
        self.pages.setCurrentIndex(index)
        title, category, hint = self.page_headers[index]
        self.page_title.setText(title)
        self.page_category.setText(category)
        self.page_hint.setText(hint)

    def make_footer(self):
        footer = QWidget()
        footer.setObjectName("footer")
        layout = QVBoxLayout(footer)
        layout.setContentsMargins(22, 9, 22, 12)
        layout.setSpacing(7)
        path_row = QHBoxLayout()
        path_row.setSpacing(8)
        path_row.addWidget(text_label("Input.ini", "muted"))
        self.path_view = QLineEdit()
        self.path_view.setObjectName("filePath")
        self.path_view.setAccessibleName("Путь к Input.ini")
        self.path_view.setPlaceholderText("Папка игры не выбрана")
        self.path_view.setReadOnly(True)
        self.path_view.setMinimumWidth(0)
        path_row.addWidget(self.path_view, 1)
        browse = make_button("Выбрать папку…")
        browse.clicked.connect(self.on_browse)
        path_row.addWidget(browse)
        layout.addLayout(path_row)

        apply_row = QHBoxLayout()
        apply_row.setSpacing(10)
        self.status = text_label("", "status")
        self.status.setWordWrap(True)
        apply_row.addWidget(self.status, 1)
        self.btn_apply = make_button("Применить к игре", "primary")
        self.btn_apply.clicked.connect(self.save_to_input_ini)
        apply_row.addWidget(self.btn_apply)
        layout.addLayout(apply_row)
        return footer

    def make_settings_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 2, 0)
        layout.setSpacing(9)
        settings = (
            ("Стандартное управление", "Вернуть игровые клавиши по умолчанию и записать их в Input.ini.",
             "Стандартное управление", self.restore_standard_controls),
            ("Файл Input.ini", "Разрешить игре изменять Input.ini, сняв атрибут «Только чтение».",
             "Снять «Только чтение»", self.on_remove_readonly),
            ("Видеоурок", "Показывает, как назначить клавиши и применить привязки.",
             "Открыть видеоурок", self.show_tutorial),
            ("Сброс программы", "Удаляет локальные привязки, путь к игре и настройки первого запуска.",
             "Очистить config.cfg", self.on_clear_config),
        )
        for title, hint, caption, callback in settings:
            card = QFrame()
            card.setObjectName("settingsCard")
            card_layout = QHBoxLayout(card)
            card_layout.setContentsMargins(12, 9, 12, 9)
            details = QVBoxLayout()
            details.setSpacing(3)
            details.addWidget(text_label(title, "settingsTitle"))
            explanation = text_label(hint, "muted")
            explanation.setWordWrap(True)
            details.addWidget(explanation)
            card_layout.addLayout(details, 1)
            button = make_button(caption)
            button.setFixedWidth(204)
            button.clicked.connect(callback)
            card_layout.addWidget(button)
            layout.addWidget(card)
            if title == "Стандартное управление":
                folder_card = QFrame()
                folder_card.setObjectName("settingsCard")
                folder_layout = QHBoxLayout(folder_card)
                folder_layout.setContentsMargins(12, 9, 12, 9)
                folder_details = QVBoxLayout()
                folder_details.setSpacing(3)
                folder_details.addWidget(text_label("Папка с Input.ini", "settingsTitle"))
                folder_hint = text_label(
                    "Откройте папку с настройками игры, чтобы найти или проверить Input.ini.",
                    "muted",
                )
                folder_hint.setWordWrap(True)
                folder_details.addWidget(folder_hint)
                folder_layout.addLayout(folder_details, 1)
                open_folder_button = make_button("Открыть папку Input.ini")
                open_folder_button.setFixedWidth(204)
                open_folder_button.clicked.connect(self.on_open_ini_folder)
                folder_layout.addWidget(open_folder_button)
                layout.addWidget(folder_card)

        layout.addWidget(text_label("Журнал", "settingsTitle"))
        self.log_text = QPlainTextEdit()
        self.log_text.setReadOnly(True)
        self.log_text.setMaximumHeight(140)
        self.log_text.setMaximumBlockCount(300)
        layout.addWidget(self.log_text)

        layout.addSpacing(8)
        layout.addWidget(text_label("О программе", "settingsTitle"))
        about_card = QFrame()
        about_card.setObjectName("settingsCard")
        about_layout = QHBoxLayout(about_card)
        about_layout.setContentsMargins(18, 16, 18, 16)
        about_layout.setSpacing(16)

        avatar = QLabel("DS")
        avatar.setObjectName("aboutAvatar")
        avatar.setAlignment(Qt.AlignCenter)
        avatar.setFixedSize(76, 76)
        avatar.setStyleSheet("background: transparent; border: none; border-radius: 38px;")
        self.about_avatar = avatar
        avatar_request = QNetworkRequest(
            QUrl("https://avatars.githubusercontent.com/u/356906453?v=4")
        )
        avatar_reply = self.network_manager.get(avatar_request)
        avatar_reply.finished.connect(
            lambda reply=avatar_reply: self.set_about_avatar(reply)
        )
        about_layout.addWidget(avatar, 0, Qt.AlignTop)

        about_details = QVBoxLayout()
        about_details.setSpacing(5)
        about_details.addWidget(text_label(APP_NAME, "settingsTitle"))
        about_details.addWidget(text_label(f"Версия {APP_VERSION}", "brandCaption"))
        description = text_label(
            "Настройка клавиатуры и мыши для Dead by Daylight. "
            "Изменяйте привязки и применяйте их к файлу Input.ini.",
            "muted",
        )
        description.setWordWrap(True)
        about_details.addWidget(description)
        links = QLabel(
            '<a href="https://github.com/DrollSi/DbD-Control-Config">Страница проекта на GitHub</a>'
            ' &nbsp;·&nbsp; '
            '<a href="https://github.com/DrollSi">Профиль автора</a>'
        )
        links.setOpenExternalLinks(True)
        about_details.addWidget(links)
        about_layout.addLayout(about_details, 1)
        layout.addWidget(about_card)
        layout.addStretch()
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.viewport().setAutoFillBackground(False)
        scroll.setWidget(page)
        return scroll

    def set_about_avatar(self, reply):
        """Загружает аватар GitHub в память и показывает его круглым."""
        try:
            if reply.error() != QNetworkReply.NetworkError.NoError:
                return
            source_avatar = QPixmap()
            if not source_avatar.loadFromData(bytes(reply.readAll())):
                return
            diameter = self.about_avatar.width()
            zoom = 1.18
            scaled_avatar = source_avatar.scaled(
                round(diameter * zoom), round(diameter * zoom),
                Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation,
            )
            circular_avatar = QPixmap(diameter, diameter)
            circular_avatar.fill(Qt.transparent)
            painter = QPainter(circular_avatar)
            painter.setRenderHint(QPainter.Antialiasing)
            clip = QPainterPath()
            clip.addEllipse(0, 0, diameter, diameter)
            painter.setClipPath(clip)
            x = (scaled_avatar.width() - diameter) // 2
            y = (scaled_avatar.height() - diameter) // 2
            painter.drawPixmap(0, 0, scaled_avatar, x, y, diameter, diameter)
            painter.end()
            self.about_avatar.setText("")
            self.about_avatar.setPixmap(circular_avatar)
        finally:
            reply.deleteLater()

    def show_tutorial(self):
        TutorialDialog(self).exec()

    def show_developer_menu(self):
        DeveloperDialog(self).exec()

    def record_error(self, stage, error):
        self.last_error = f"Этап: {stage}\nТип: {type(error).__name__}\nТекст: {error}"
        self.log(f"Ошибка на этапе «{stage}»: {type(error).__name__}: {error}")

    def log(self, message):
        self.log_text.appendPlainText(f"[{time.strftime('%H:%M:%S')}] {message}")

    def on_browse(self):
        start_dir = default_game_folder()
        if os.path.isdir(self.game_folder):
            start_dir = self.game_folder
        while not os.path.isdir(start_dir):
            parent = os.path.dirname(start_dir)
            if parent == start_dir:
                start_dir = os.path.expanduser("~")
                break
            start_dir = parent
        folder = QFileDialog.getExistingDirectory(self, "Выберите папку WindowsClient", start_dir)
        if not folder:
            return
        folder = os.path.normpath(folder)
        reason = game_folder_problem(folder)
        if reason:
            QMessageBox.warning(self, APP_NAME, f"{reason}.\n\nОбычный путь:\n{default_game_folder()}")
            return
        try:
            save_general_settings(True, folder)
        except OSError as error:
            self.record_error("Сохранение пути к игре в config.cfg", error)
            QMessageBox.warning(self, APP_NAME, f"Не удалось запомнить путь в config.cfg:\n{error}")
        self.game_folder = folder
        self.log(f"Выбран путь: {folder}")
        self.refresh_game_folder()

    def ini_path(self):
        return os.path.join(self.game_folder, "Input.ini")

    def on_open_ini_folder(self):
        reason = game_folder_problem(self.game_folder)
        if reason:
            QMessageBox.information(
                self, APP_NAME,
                f"Сначала выберите папку игры внизу окна.\n\n{reason}.",
            )
            return
        if not QDesktopServices.openUrl(QUrl.fromLocalFile(self.game_folder)):
            QMessageBox.warning(
                self, APP_NAME,
                f"Не удалось открыть папку с Input.ini:\n{self.game_folder}",
            )

    def refresh_game_folder(self):
        path = self.ini_path() if self.game_folder else ""
        self.path_view.setText(path)
        self.path_view.setCursorPosition(0)
        self.path_view.setToolTip(path)
        self.refresh_apply_status()

    def refresh_apply_status(self):
        reason = game_folder_problem(self.game_folder)
        if reason:
            state, message = "blocked", reason
        else:
            path = self.ini_path()
            try:
                with open(path, encoding="utf-8-sig") as file:
                    # Ограничиваем чтение ожидаемым размером с одним лишним символом.
                    expected = self.ini_content()
                    matches = file.read(len(expected) + 1) == expected
                readonly = not os.stat(path).st_mode & stat.S_IWRITE
            except FileNotFoundError:
                state, message = "ready", "Input.ini будет создан при применении"
            except UnicodeError:
                state, message = "ready", "Привязки отличаются от содержимого Input.ini"
            except OSError as error:
                self.record_error("Чтение Input.ini для проверки", error)
                state, message = "ready", "Не удалось прочитать Input.ini"
            else:
                if matches and readonly:
                    state, message = "applied", "Привязки применены"
                elif matches:
                    state, message = "ready", "Привязки совпадают · файл доступен для записи"
                else:
                    state, message = "ready", "Есть привязки, которые можно применить"
        self.status.setText(message)
        update_style(self.status, "state", state)
        self.btn_apply.setEnabled(not reason and not self.applying)
        self.btn_apply.setToolTip(reason or "Записать привязки всех режимов в Input.ini (Ctrl+S)")

    def showEvent(self, event):
        super().showEvent(event)
        self.refresh_apply_status()

    def changeEvent(self, event):
        super().changeEvent(event)
        if event.type() == QEvent.ActivationChange and self.isActiveWindow():
            self.status_timer.start()

    def on_remove_readonly(self):
        reason = game_folder_problem(self.game_folder)
        if reason:
            QMessageBox.warning(self, APP_NAME, reason)
            return
        path = self.ini_path()
        try:
            mode = os.stat(path).st_mode
            if mode & stat.S_IWRITE:
                QMessageBox.information(self, APP_NAME, "Input.ini уже доступен для записи.")
                return
            os.chmod(path, mode | stat.S_IWRITE)
        except FileNotFoundError:
            QMessageBox.information(self, APP_NAME, "Input.ini ещё не создан.")
            return
        except OSError as error:
            self.record_error("Снятие атрибута «Только чтение» у Input.ini", error)
            QMessageBox.critical(self, APP_NAME, f"Не удалось изменить атрибут Input.ini:\n{error}")
            return
        self.log(f"Снят атрибут «Только чтение»: {path}")
        self.refresh_apply_status()
        QMessageBox.information(self, APP_NAME, "Теперь игра сможет обновить Input.ini.")

    def restore_standard_controls(self):
        """Восстанавливает стандартные назначения и записывает их в Input.ini."""
        capture = QWidget.keyboardGrabber()
        if self.applying or isinstance(capture, KeyCaptureButton) and capture.capturing:
            return
        reason = game_folder_problem(self.game_folder)
        if reason:
            QMessageBox.warning(
                self, APP_NAME,
                f"Чтобы восстановить стандартное управление и записать Input.ini, "
                f"сначала выберите папку игры.\n\n{reason}.",
            )
            return

        path = self.ini_path()
        answer = QMessageBox.question(
            self, "Стандартное управление",
            "Вернуть стандартные клавиши игры? Текущие назначения будут заменены, "
            "а Input.ini будет записан и установлен атрибут «Только чтение».\n\n"
            f"{path}",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No,
        )
        if answer != QMessageBox.Yes:
            return

        old_rows = {mode: tab.rows_data() for mode, tab in self.mode_tabs.items()}
        old_forces = {
            (btype, mapping, key): force
            for btype, mapping, key, force in self.locked_tab.rows_data()
            if btype == "axis"
        }
        self.applying = True
        try:
            try:
                for mode, rows in STANDARD_BINDINGS.items():
                    self.mode_tabs[mode].set_rows(rows)
                for row, (btype, mapping, _, key, _) in enumerate(LOCKED_BINDS):
                    if btype == "axis":
                        self.locked_tab.cell(row, 2).slider.setValue(force_steps(DEFAULT_FORCE))

                write_game_ini(path, self.ini_content())
            except (OSError, ValueError) as error:
                self.record_error("Восстановление стандартных привязок", error)
                for mode, rows in old_rows.items():
                    self.mode_tabs[mode].set_rows(rows)
                self.locked_tab.set_forces(old_forces)
                self.log(f"Восстановление стандартных привязок не удалось: {error}")
                QMessageBox.critical(
                    self, APP_NAME,
                    f"Не удалось записать стандартные привязки в Input.ini. "
                    f"Назначения в программе восстановлены к прежним.\n\n{error}",
                )
                return

            try:
                os.chmod(path, stat.S_IREAD)
            except OSError as error:
                self.log(f"Стандартные привязки записаны. Не удалось включить «Только чтение»: {error}")
                QMessageBox.warning(
                    self, APP_NAME,
                    f"Стандартные привязки записаны, но не удалось включить «Только чтение»:\n{error}",
                )
            else:
                self.log(f"Стандартные привязки восстановлены: {path}")

            try:
                self.save_config()
            except OSError as error:
                self.log(f"Не удалось сохранить стандартные привязки в настройках программы: {error}")
                QMessageBox.warning(
                    self, APP_NAME,
                    f"Input.ini записан, но не удалось сохранить назначения в программе:\n{error}",
                )
        finally:
            self.applying = False
            self.refresh_apply_status()

    def on_clear_config(self):
        answer = QMessageBox.question(
            self, APP_NAME,
            "Удалить локальные привязки и настройки? Программа перезапустится.",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No,
        )
        if answer != QMessageBox.Yes:
            return
        try:
            with open(CONFIG_FILE, "w", encoding="utf-8"):
                pass
            args = [sys.executable]
            args.extend(sys.argv[1:] if getattr(sys, "frozen", False) else sys.argv)
            os.execl(sys.executable, *args)
        except OSError as error:
            QMessageBox.critical(self, APP_NAME, f"Не удалось завершить сброс:\n{error}")

    def ini_content(self):
        return (
            INI_HEADER + f"; ===== {LOCKED_MODE} =====\n"
            + "\n".join(self.build_locked_lines()) + "\n\n"
            + "\n".join(self.build_ini_lines())
        )

    def save_to_input_ini(self):
        capture = QWidget.keyboardGrabber()
        if self.applying or isinstance(capture, KeyCaptureButton) and capture.capturing:
            return
        self.refresh_apply_status()
        if not self.btn_apply.isEnabled():
            return
        path = self.ini_path()
        self.applying = True
        self.btn_apply.setEnabled(False)
        try:
            answer = QMessageBox.question(
                self, "Применить привязки",
                f"Записать привязки всех режимов в файл?\n\n{path}",
                QMessageBox.Yes | QMessageBox.No, QMessageBox.No,
            )
            if answer != QMessageBox.Yes:
                return
            try:
                write_game_ini(path, self.ini_content())
            except OSError as error:
                self.record_error("Запись Input.ini", error)
                self.log(f"Запись Input.ini не удалась: {error}")
                QMessageBox.critical(self, APP_NAME, f"Не удалось записать Input.ini:\n{error}")
                return
            try:
                os.chmod(path, stat.S_IREAD)
            except OSError as error:
                self.record_error("Установка атрибута «Только чтение» у Input.ini", error)
                self.log(f"Input.ini записан. Ошибка установки «Только чтение»: {error}")
                QMessageBox.warning(self, APP_NAME, f"Input.ini записан. Не удалось включить «Только чтение»:\n{error}")
            else:
                self.log(f"Привязки применены: {path}")
        finally:
            self.applying = False
            self.refresh_apply_status()

    def build_locked_lines(self):
        """Строки неизменяемых привязок. Пишутся всегда."""
        lines = []
        for (btype, mapping, ue_key, force) in self.locked_tab.rows_data():
            base = next(b for b in LOCKED_BINDS if b[1] == mapping)
            base_scale = base[2]

            if btype == "axis":
                scale = base_scale * (force if force is not None else DEFAULT_FORCE)
                lines.append(
                    f'AxisMappings=(AxisName="{mapping}",Scale={scale:.6f},Key={ue_key})'
                )
            else:
                lines.append(
                    f'ActionMappings=(ActionName="{mapping}",bShift=False,bCtrl=False,'
                    f'bAlt=False,bCmd=False,Key={ue_key})'
                )
        return lines

    def build_ini_lines(self):
        """Собирает строки биндов по всем режимам."""
        lines = []
        for mode in MODES:
            binds = ACTION_BINDS.get(mode, {})
            rows = self.mode_tabs[mode].rows_data()

            mode_lines = []
            for action, key, force in rows:
                bind = binds.get(action)
                if bind is None:
                    continue
                btype, name, base_scale = bind
                ue_key = KEY_TO_UE.get(key, key)  # наши M5/ЛКМ/Space -> имена движка

                if btype == "axis":
                    scale = base_scale * (force if force is not None else DEFAULT_FORCE)
                    mode_lines.append(
                        f'AxisMappings=(AxisName="{name}",Scale={scale:.6f},Key={ue_key})'
                    )
                else:
                    mode_lines.append(
                        f'ActionMappings=(ActionName="{name}",bShift=False,bCtrl=False,'
                        f'bAlt=False,bCmd=False,Key={ue_key})'
                    )

            lines.append(f"; ===== {mode} =====")
            if mode_lines:
                lines.extend(mode_lines)
            else:
                lines.append("; (нет назначенных клавиш)")
            lines.append("")

        return lines

    # ---------- Сохранение / загрузка конфига ----------
    def save_config(self):
        config = make_config_parser()

        # Общие настройки: согласие и путь
        config[GENERAL_SECTION] = {
            "agreed": "true",
            "game_path": self.game_folder,
            "tutorial_seen": "true" if load_tutorial_seen() else "false",
        }

        # Неизменяемые привязки: силы строк axis (у action силы нет)
        config[LOCKED_MODE] = {}
        for i, (btype, mapping, ue_key, force) in enumerate(self.locked_tab.rows_data()):
            force_str = "" if force is None else f"{force:.1f}"
            config[LOCKED_MODE][f"row_{i}"] = f"{btype}|{mapping}|{ue_key}|{force_str}"

        # Обычные режимы
        for mode, tab in self.mode_tabs.items():
            config[mode] = {}
            for i, (action, key, force) in enumerate(tab.rows_data()):
                # В конфиг клавиша пишется движковым именем (M5 -> ThumbMouseButton2)
                key_ue = KEY_TO_UE.get(key, key)
                force_str = "" if force is None else f"{force:.1f}"
                config[mode][f"row_{i}"] = f"{action}|{key_ue}|{force_str}"

        with open(CONFIG_FILE, "w", encoding="utf-8") as f:
            config.write(f)

    def load_config(self):
        config = make_config_parser()
        if not config.read(CONFIG_FILE, encoding="utf-8"):
            return

        # Путь к папке игры из прошлого запуска
        if GENERAL_SECTION in config:
            game_path = config.get(GENERAL_SECTION, "game_path", fallback="")
            if game_path:
                self.game_folder = game_path
                self.log(f"Загружен сохранённый путь: {game_path}")

        # Неизменяемые привязки: восстанавливаем силы строк axis
        if LOCKED_MODE in config:
            forces = {}
            for entry in config[LOCKED_MODE].values():
                try:
                    btype, mapping, key_ue, force = entry.split("|", 3)
                except ValueError:
                    continue
                forces[btype, mapping, key_ue] = force
            self.locked_tab.set_forces(forces)

        # Обычные режимы
        for mode, tab in self.mode_tabs.items():
            rows = []
            if mode in config:
                for name in config[mode]:
                    try:
                        action, key_ue, force = config[mode][name].split("|", 2)
                    except ValueError:
                        continue
                    # Движковое имя обратно в то, что показываем в программе
                    key = UE_TO_DISPLAY.get(key_ue, key_ue)
                    rows.append((action, key, force if force else None))
            tab.set_rows(rows)

    def closeEvent(self, event):
        self.save_config()
        event.accept()


def configure_app(app):
    app.setApplicationName(APP_NAME)
    app.setStyle("Fusion")
    palette = app.palette()
    for role, color in (
        (QPalette.Window, "#131519"), (QPalette.Base, "#191b20"),
        (QPalette.WindowText, "#ece9e7"), (QPalette.Text, "#ece9e7"),
        (QPalette.Button, "#22242b"), (QPalette.ButtonText, "#ece9e7"),
        (QPalette.Highlight, "#852e41"), (QPalette.HighlightedText, "#fff5f6"),
        (QPalette.Link, "#f1aeb9"), (QPalette.ToolTipBase, "#25262d"),
        (QPalette.ToolTipText, "#ece9e7"),
    ):
        palette.setColor(role, QColor(color))
    app.setPalette(palette)
    app.setStyleSheet(STYLE)
    asset_folder = getattr(sys, "_MEIPASS", app_dir())
    app.setWindowIcon(QIcon(os.path.join(asset_folder, "ico.ico")))


def main():
    app = QApplication(sys.argv)
    configure_app(app)
    agreed, game_path = load_general_settings()
    if not agreed:
        if WarningDialog().exec() != QDialog.Accepted:
            return 0
        save_general_settings(True, game_path)
    if not load_tutorial_seen():
        TutorialDialog().exec()
        save_tutorial_seen()
    window = MainWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
