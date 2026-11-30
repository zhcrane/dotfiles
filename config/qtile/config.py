import os
import subprocess
from collections.abc import Callable
import libqtile.resources
from libqtile import bar, layout, qtile, widget, hook
from libqtile.config import Click, Drag, Group, Key, Match, Output, Screen
from libqtile.lazy import lazy
from libqtile.utils import guess_terminal

mod = "mod4"                    # Головна клавіша-модифікатор (Super / Windows)
terminal = guess_terminal()     # Автоматичне визначення термінала за замовчуванням у системі
wallpaper = os.path.expanduser("~/wallpaper.jpg")  # Шпалери робочого столу (шлях через домашній каталог користувача)

keys = [
    # Перемикання фокуса між вікнами стрілками h, j, k, l
    Key([mod], "h", lazy.layout.left(), desc="Move focus to left"),
    Key([mod], "l", lazy.layout.right(), desc="Move focus to right"),
    Key([mod], "j", lazy.layout.down(), desc="Move focus down"),
    Key([mod], "k", lazy.layout.up(), desc="Move focus up"),
    Key([mod, "shift"], "space", lazy.layout.next(), desc="Move window focus to other window"),

    # Переміщення самих вікон (з затиснутим Shift)
    Key([mod, "shift"], "h", lazy.layout.shuffle_left(), desc="Move window to the left"),
    Key([mod, "shift"], "l", lazy.layout.shuffle_right(), desc="Move window to the right"),
    Key([mod, "shift"], "j", lazy.layout.shuffle_down(), desc="Move window down"),
    Key([mod, "shift"], "k", lazy.layout.shuffle_up(), desc="Move window up"),

    # Зміна розміру вікон (з затиснутими Control)
    Key([mod, "control"], "h", lazy.layout.grow_left(), desc="Grow window to the left"),
    Key([mod, "control"], "l", lazy.layout.grow_right(), desc="Grow window to the right"),
    Key([mod, "control"], "j", lazy.layout.grow_down(), desc="Grow window down"),
    Key([mod, "control"], "k", lazy.layout.grow_up(), desc="Grow window up"),
    Key([mod], "n", lazy.layout.normalize(), desc="Reset all window sizes"),

    Key([mod], "Tab", lazy.next_layout(), desc="Toggle between layouts"),         # Циклічне перемикання макетів вікон
    Key([mod], "f", lazy.window.toggle_fullscreen(), desc="Toggle fullscreen on the focused window"),   # Розгортання вікна на весь екран
    Key([mod], "w", lazy.window.kill(), desc="Kill focused window"),              # Закриття (знищення) активного вікна
    Key([mod, "control"], "r", lazy.reload_config(), desc="Reload the config"),   # Перезавантаження конфігурації Qtile «на льоту»
    Key([mod, "control"], "q", lazy.shutdown(), desc="Shutdown Qtile"),           # Повний вихід із сеансу Qtile
    Key([mod], "space", lazy.widget["keyboardlayout"].next_keyboard(), desc="Next keyboard layout"),    # Перемикання розкладки клавіатури

    # Программ
    Key([mod], "Return", lazy.spawn(terminal), desc="Launch terminal"),
    Key([mod], "b", lazy.spawn("/usr/bin/firefox"), desc="Launch firefox"),
    Key([mod], "t", lazy.spawn("/usr/bin/Telegram"), desc="Launch telegram"),
    Key([mod], "n", lazy.spawn("/usr/bin/nemo"), desc="Launch nemo"),
    Key([mod], "m", lazy.spawn("rofi -no-lazy-grab -show drun -theme ~/.config/rofi/minimal-drun.rasi"), desc="Launch Minimal Application Launcher"),
    Key([], "Print", lazy.spawn("/usr/bin/flameshot gui"), desc="Launch Flameshot screen selection"),
    Key([mod], "Print", lazy.spawn("/usr/bin/flameshot full -c"), desc="Launch Flameshot full screen"),
]

groups = [Group(i) for i in "123456789"]
for i in groups:
    keys.extend(
        [
            # Super + цифра = перейти на цей робочий стіл
            Key([mod], i.name, lazy.group[i.name].toscreen(), desc=f"Switch to group {i.name}"),
            # Super + Shift + цифра = перенести активне вікно на цей робочий стіл і перейти туди ж
            Key([mod, "shift"], i.name, lazy.window.togroup(i.name, switch_group=True), desc=f"Switch to & move focused window to group {i.name}"),
        ]
    )

layouts = [
    layout.Columns(border_focus_stack=["#d75f5f", "#8f3d3d"], border_width=4), # Макет колонок із кольоровою рамкою
    layout.Max(),   # Макет, де кожне вікно розгортається на весь екран
]

widget_defaults = dict(
    font="sans",      # Базовий шрифт для всіх віджетів на панелі
    fontsize=14,      # Розмір шрифту віджетів
    padding=4,        # Внутрішні відступи між елементами віджетів
)
extension_defaults = widget_defaults.copy() # Копіює ці ж стилі за замовчуванням для розширень

screens = [
    Screen(
        top=bar.Bar(
            [
                widget.GroupBox(),                              # Список робочих столів (1-9)
                widget.Spacer(),                                # Розтягується на весь вільний простір (розділяє ліву і праву частини панелі)
                widget.Systray(),                               # Системний трей (значки годинника, мережі тощо вгорі/внизу)
                widget.Clock(format="%d-%m-%Y %H:%M %p"),    # Поточний годинник і дата
                widget.Battery(                                 # Віджет заряду батареї (у відсотках)
                    format='{percent:2.0%}',
                ),
		        widget.KeyboardLayout(                          # Віджет мови розкладки клавіатури
                    configured_keyboards=['us', 'ua'],          # Доступні мови: англійська, українська
                    display_map={'us': 'EN', 'ua': 'UA'},       # Як вони відображаються на панелі
                    update_interval=1, 
                    foreground="ffffff",                        # Білий колір тексту
               ),
            ],
            32, # Висота панелі у пікселях
        ),
        wallpaper=wallpaper, # Шпалери робочого столу
        wallpaper_mode='fill',                # Режим фону: пропорційне заповнення всього екрана зображенням
    ),
]

fake_screens: list[Screen] | None = None                                # Віртуальні екрани (розбиття монітора на зони), вимкнено за замовчуванням
generate_screens: Callable[[list[Output]], list[Screen]] | None = None  # Функція динамічного створення екранів, вимкнено

mouse = [
    Drag([mod], "Button1", lazy.window.set_position_floating(), start=lazy.window.get_position()),  # Super + ЛКМ перетягує вікно
    Drag([mod], "Button3", lazy.window.set_size_floating(), start=lazy.window.get_size()),          # Super + ПКМ змінює розмір вікна
    Click([mod], "Button2", lazy.window.bring_to_front()),                                          # Super + Середня кнопка миші виводить вікно на передній план
]

dgroups_key_binder = None
dgroups_app_rules = []  # Список автоматичних правил для прив'язки певних програм до конкретних груп (робочих столів)

follow_mouse_focus = False   # Фокус активного вікна автоматично слідує за курсором миші
bring_front_click = False   # Не виводити вікно автоматично на передній план при кліку мишею
floats_kept_above = True    # Плаваючі вікна завжди знаходяться поверх звичайних (tiled) вікон
cursor_warp = True         # Не переміщувати курсор миші автоматично на новоактивоване вікно

# Налаштування поведінки плаваючих вікон (floating layout) за замовчуванням
floating_layout = layout.Floating(
    float_rules=[
        Match(wm_type="utility"),       # Допоміжні вікна (наприклад, палітри інструментів у графічних редакторах)
        Match(wm_type="notification"),  # Спливаючі системні сповіщення та повідомлення
        Match(wm_type="toolbar"),       # Окремі панелі інструментів додатків
        Match(wm_type="splash"),        # Заставки програм при їхньому завантаженні (splash screens)
        Match(wm_type="dialog"),        # Стандартні діалогові вікна (наприклад, «Зберегти як», «Відкрити файл»)
        Match(wm_class="confirmreset"), # Вікно підтвердження скидання змін утиліти gitk
        Match(wm_class="makebranch"),   # Вікно створення нової гілки утиліти gitk
        Match(wm_class="maketag"),      # Вікно створення тегу (мітки) у gitk
        Match(wm_class="ssh-askpass"),  # Графічне вікно запиту пароля для SSH-ключів
        Match(title="branchdialog"),    # Діалогове вікно керування гілками у Git-утилітах
        Match(title="pinentry"),        # Вікно безпечного введення паролів та GPG-ключів
    ]
)

auto_fullscreen = True                  # Дозволити вікнам автоматично розгортатися на весь екран за запитом програми
focus_on_window_activation = "smart"    # Розумна стратегія фокусування при програмній активації вікна
focus_previous_on_window_remove = False # Не перемикати фокус автоматично на попереднє вікно при закритті поточного
reconfigure_screens = True              # Автоматично переналаштовувати екрани при зміні конфігурації дисплеїв (підключення/відключення моніторів)
screen_change_debounce_timeout = 1      # Час очікування (у секундах) перед обробкою події зміни екрана (запобігає спаму подій)
auto_minimize = True                    # Чи дозволяти іграм (наприклад, у Steam) або програмам автоматично мінімізуватися при втраті фокуса
wl_input_rules = None                   # Налаштування пристроїв введення для Wayland-бекенда (за замовчуванням не задані)

# Налаштування теми та розміру курсора (Xcursor) для Wayland-бекенда
wl_xcursor_theme = None
wl_xcursor_size = 24

idle_timers = []      # Список таймерів бездіяльності (idle) системи
idle_inhibitors = []  # Список блокувальників режиму бездіяльності

# Історичний «хитрий» рядок (trick). Більшість сучасних віконних менеджерів не турбуються про це,
# але деякі старі програми або Java UI-тулкіти суворо перевіряють назву WM. Якщо вони не впізнають його, 
# інтерфейс Java-програм може відображатися сірим, порожнім або повністю зависати.
# Ми навмисне «обманюємо» їх, називаючись "LG3D" (колишній 3D віконний менеджер від Sun Microsystems, 
# написаний на Java), оскільки він за замовчуванням занесений до білих списків Java-додатків.
wmname = "LG3D"