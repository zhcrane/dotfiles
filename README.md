# **🚀 Повний посібник із встановлення та налаштування Arch Linux (ThinkPad T14 Gen 1 AMD)**

# **📌 0\. Характеристики заліза та цілі системи**

**Специфікація ноутбука ThinkPad T14 Gen 1 AMD:**

* **Процесор:** AMD Ryzen 5 PRO 4650U (6 ядер / 12 потоків, архітектура Zen 2, підтримка AES-NI).  
* **Графіка:** Integrated AMD Radeon Graphics (Renoir).  
* **Оперативна пам'ять:** 32 GB DDR4 3200MHz.  
* **Накопичувач:** 512 GB NVMe SSD.  
* **Користувач:** `maks`, **Назва хоста (Hostname):** `maks-thinkpad`.

# **🔐 Розділ 1\. Точна схема паролів: де, коли і які паролі вводяться**

Для повної безпеки системи використовуються 4 різні паролі. Запам'ятайте порядок їх введення під час налаштування:

1. **Пароль супервізора BIOS (Supervisor Password):**  
   * **Коли вводиться/задається:** У налаштуваннях BIOS (F1 при завантаженні) перед початком встановлення.  
   * **Призначення:** Захист налаштувань BIOS та режимів Secure Boot від несанкціонованої зміни.  
   * ⚠️ **ВАЖЛИВО:** Запишіть його на папері\! На ThinkPad втрата цього пароля не дозволить відновити плату.  
2. **Парольна фраза дискового шифрування LUKS:**  
   * **Коли задається:** На Кроці 4.2 під час виконання команды `cryptsetup luksFormat`.  
   * **Коли вводиться:** Щоразу під час увімкнення ноутбука одразу після POST-екрану ThinkPad (до завантаження ОС).  
   * **Вимоги:** Використовуйте метод Diceware (5–6 випадкових слів, наприклад: `correct-horse-battery-staple-flight`).  
3. **Пароль користувача maks (User / Sudo / LightDM):**  
   * **Коли задається:** На Кроці 5.1 у середовищі chroot під час виконання команди `passwd maks`.  
   * **Коли вводиться:** Для входу в графічне середовище (LightDM) та виконання привілейованих команд через `sudo`.  
4. **Майстер-пароль менеджера паролів (Vaultwarden):**  
   * **Коли задається:** У веб\-інтерфейсі менеджера паролів після першого запуску системи.  
   * **Призначення:** Шифрування та розблокування вашого особистого сховища даних.

# **🗂️ Розділ 2\. Структура розділів диска (ESP та LUKS)**

На накопичувачі (`/dev/nvme0n1`) створюються рівно 2 фізичні розділи:

* **ESP (EFI System Partition, \~1 GB):** Незашифрований розділ у форматі FAT32. На ньому зберігаються файли завантажувача та підписані образи ядра (UKI). Монтується в `/boot`.  
* **LUKS (Encryption Partition, решта диска):** Зашифрований контейнер, поверх якого розгортається файлова система Btrfs із субтомами (`@`, `@home`, `@swap`, `@snapshots`, `@var_log`).

# **⚡ Розділ 3\. За рахунок чого досягнуто старт «менше 5 секунд»?**

* **Unified Kernel Image (UKI):** Замість класичного розбору конфігурацій завантажувача ядро, initramfs та параметри командного рядка об'єднані в один `.efi` файл (`/boot/EFI/Linux/`), який UEFI завантажує миттєво.  
* **systemd у initramfs:** Заміна застарілих послідовних скриптів udev на швидкі паралельні демони ініціалізації systemd з підтримкою хука `sd-resume`.  
* **Відсутність зайвих перевірок (fsck):** Для файлової системи Btrfs перевірки послідовності відключені, оскільки цілісність даних гарантується внутрішніми контрольними сумами Btree.  
* **Оптимізація NVMe-контролера та CPU:** Встановлення розміру сектора диска 4096 байт, вимкнення зайвих черг введення-виведення (`no_read/write_workqueue`) та активація `amd_pstate=guided` (або `passive` для запобігання Kernel Panic та чорного екрана при виході з S3) із чорним списком `acpi_cpufreq_init`.

# **📋 Розділ 4\. Покроковий процес встановлення**

## **Крок 4.1. Налаштування BIOS**

1. Увімкніть ноутбук, натисніть F1 для входу в BIOS.  
2. Встановіть Supervisor Password та збережіть його.  
3. У розділі Security → Config → Power встановіть Sleep State \= Linux (режим S3).  
4. У розділі Security → Secure Boot увімкніть функцію та переведіть її в режим Reset to Setup Mode (для подальшого налаштування власних ключів через `sbctl`).

## **Крок 4.2. Підготовка Live-USB та розмітка диска (2 фізичні розділи)**

Завантажтеся з установочної флешки Arch Linux.h

# **Підключення до мережі Wi-Fi**

iwctl station wlan0 connect "ВАША\_МЕРЕЖА"  
systemctl start systemd-timesyncd

# **Створення таблиці розділів GPT та 2 розділів: ESP (1) та LUKS (2)**

parted /dev/nvme0n1 \--script mklabel gpt  
parted /dev/nvme0n1 \--script mkpart ESP fat32 1MiB 1025MiB  
parted /dev/nvme0n1 \--script set 1 boot on  
parted /dev/nvme0n1 \--script mkpart primary btrfs 1025MiB 100%

# **Форматування ESP розділу (з суворими правами umask 0077\)**

mkfs.vfat \-F 32 \-n "EFI" /dev/nvme0n1p1

# **Створення шифрованого контейнера LUKS2 (ТУТ ЗАДАЄТЬСЯ ПАРОЛЬ LUKS №2)**

cryptsetup luksFormat \--type luks2 \--cipher aes-xts-plain64 \--key-size 512   
\--hash sha256 \--pbkdf argon2id \--iter-time 1000 \--sector-size 4096 /dev/nvme0n1p2

# **Відкриття зашифрованого розділу**

cryptsetup open \--perf-no\_read\_workqueue \--perf-no\_write\_workqueue /dev/nvme0n1p2 cryptroot

# **Створення файлової системи Btrfs та субтомів**

mkfs.btrfs \-L "ARCH" \-m dup /dev/mapper/cryptroot  
mount /dev/mapper/cryptroot /mnt  
btrfs subvolume create /mnt/@  
btrfs subvolume create /mnt/@home  
btrfs subvolume create /mnt/@swap  
btrfs subvolume create /mnt/@snapshots  
btrfs subvolume create /mnt/@var\_log  
umount /mnt

# **Монтування субтомів із прапорами zstd та relatime**

mount \-o subvol=@,compress=zstd:1,relatime,ssd /dev/mapper/cryptroot /mnt  
mkdir \-p /mnt/{boot,home,swap,.snapshots,var/log}  
mount \-o subvol=@home,compress=zstd:1,relatime,ssd /dev/mapper/cryptroot /mnt/home  
mount \-o subvol=@swap,relatime,ssd /dev/mapper/cryptroot /mnt/swap  
mount \-o subvol=@snapshots,compress=zstd:1,relatime,ssd /dev/mapper/cryptroot /mnt/.snapshots  
mount \-o subvol=@var\_log,compress=zstd:1,relatime,ssd /dev/mapper/cryptroot /mnt/var/log  
mkdir \-p /mnt/boot  
mount \-o fmask=0077,dmask=0077 /dev/nvme0n1p1 /mnt/boot

````

### Крок 4.3. Створення Swap-файлу (24 GB) для гібернації
```bash
btrfs filesystem mkswapfile --size 24g --uuid clear /mnt/swap/swapfile
swapon /mnt/swap/swapfile
````

## **Крок 4.4. Встановлення пакетів (pacstrap)**

```
pacstrap -K /mnt base base-devel linux-lts linux-lts-headers linux linux-headers linux-firmware amd-ucode \
  btrfs-progs cryptsetup dosfstools compsize snapper snap-pac smartmontools nvme-cli fwupd \
  systemd sbctl networkmanager network-manager-applet systemd-resolved usbguard lynis arch-audit audit earlyoom \
  xorg-server xorg-xrandr xf86-video-amdgpu qtile lightdm lightdm-gtk-greeter picom rofi dunst flameshot feh xss-lock xsecurelock \
  pipewire pipewire-pulse wireplumber pavucontrol mpv libva-mesa-driver docker docker-compose \
  firefox telegram-desktop obsidian mousepad code libreoffice-fresh nemo gvfs ttf-dejavu noto-fonts-emoji alacritty
```

## **Крок 4.5. Генерація fstab та вхід у chroot**

```
# Генерація fstab та перехід у нову систему
genfstab -U /mnt >> /mnt/etc/fstab
arch-chroot /mnt
```

# **⚙️ Розділ 5\. Налаштування системи всередині chroot**

## **Крок 5.1. Регіон, локаль та користувач**

```
# Коректний часовий пояс для України
ln -sf /usr/share/zoneinfo/Europe/Kyiv /etc/localtime
hwclock --systohc
echo "en_US.UTF-8 UTF-8" >> /etc/locale.gen
echo "uk_UA.UTF-8 UTF-8" >> /etc/locale.gen
locale-gen
echo "LANG=en_US.UTF-8" > /etc/locale.conf
echo "maks-thinkpad" > /etc/hostname

# Створення користувача maks з правильними групами
useradd -m -G wheel,storage,audio,video,input -s /bin/bash maks
passwd maks
passwd -l root
echo "%wheel ALL=(ALL:ALL) ALL" > /etc/sudoers.d/wheel
```

## **Крок 5.2. Безпека паролів (faillock на 10 спроб)**

⚠️ **КРИТИЧНО:** Переконайтеся, що користувача додано до групи wheel і файл `/etc/sudoers.d/wheel` створено на Кроці 5.1 ДО виходу з chroot\! Оскільки обліковий запис root заблоковано (passwd \-l root), некоректне налаштування sudo призведе до повної втрати прав адміністратора в системі.

Для захисту від підбору паролів у файл /etc/security/faillock.conf додайте:i  
deny \= 10  
unlock\_time \= 600

````
### Крок 5.3. Створення конфігу laptop.toml, systemd-logind та сервісу лімітів батареї
Створіть файл конфігурації `/etc/laptop/laptop.toml` (використовується виключно як єдине джерело параметрів для власних скриптів моніторингу та перевірок, без прямого керування драйверами ядра):

```bash
mkdir -p /etc/laptop
cat << 'EOF' > /etc/laptop/laptop.toml
[power]
charge_start_threshold = 75
charge_end_threshold = 80
suspend_timeout_min = 3
hibernate_timeout_min = 15

[network]
mac_randomization = "random"
dns_over_tls = "strict"
dns_servers = ["8.8.8.8#dns.google", "1.1.1.1#cloudflare-dns.com"]

[security]
earlyoom_enable = true
luks_discard = true

[health]
check_interval_days = 5
reports_dir = "/var/log/laptop-health"
EOF
````

Налаштуйте автоматичний перехід у гібернацію через 12 хвилин після засинання в `/etc/systemd/logind.conf`:i  
\[Login\]  
IdleAction=ignore  
IdleActionSec=30min  
HandleSuspendKey=suspend  
HandleHibernateKey=hibernate  
HandleLidSwitch=suspend  
HandleLidSwitchExternalPower=suspend  
HibernateDelaySec=12min

````

Створіть systemd сервіс для застосування лімітів акумулятора ThinkPad із використанням правильних назв файлів (`/etc/systemd/system/thinkpad-battery.service`):

```ini
[Unit]
Description=Set ThinkPad Battery Charge Thresholds
After=multi-user.target

[Service]
Type=oneshot
ExecStart=/bin/sh -c 'if [ -d /sys/class/power_supply/BAT0 ]; then echo 75 > /sys/class/power_supply/BAT0/charge_control_start_threshold && echo 80 > /sys/class/power_supply/BAT0/charge_control_end_threshold; fi'

[Install]
WantedBy=multi-user.target
````

Увімкніть його та сервіс захисту від нестачі пам'яті:

```
systemctl enable --now thinkpad-battery.service earlyoom
```

## **Крок 5.4. Монтування субтому .snapshots у fstab**

```
# Додавання монтування субтому @snapshots у /etc/fstab
BTRFS_UUID=$(blkid -s UUID -o value /dev/mapper/cryptroot)
mkdir -p /.snapshots
echo "UUID=${BTRFS_UUID} /.snapshots btrfs subvol=@snapshots,compress=zstd:1,relatime,ssd 0 0" >> /etc/fstab
mount /.snapshots

# Увімкнення базових системних служб та таймерів
systemctl enable NetworkManager lightdm btrfs-scrub@-.timer
```

## **Крок 5.5. Налаштування mkinitcpio (з хуком sd-resume), UKI та Secure Boot (sbctl)**

Переконайтеся, що у файлі `/etc/mkinitcpio.conf` масив HOOKS містить хуки для systemd, sd-encrypt та sd-resume (елемент microcode видалено з масиву HOOKS):

```
HOOKS=(base systemd autodetect modconf kms keyboard sd-vconsole block sd-encrypt filesystems sd-resume)
```

Отримайте UUID зашифрованого тому:

```
blkid -s UUID -o value /dev/nvme0n1p2
```

Обчисліть зсув swap-файлу всередині середовища chroot за шляхом `/swap/swapfile`:

```
btrfs inspect-internal map-swapfile -r /swap/swapfile
```

Створіть файл `/etc/kernel/cmdline` з параметрами ядра (включно з чистим UUID для sd-encrypt, sd-resume на Btrfs, розрахованим resume\_offset, а також стабільними параметрами `amd_pstate=guided` (або `passive`) та `initcall_blacklist=acpi_cpufreq_init` для запобігання збоям при виході з S3):

```
rd.luks.name=UUID_NVME0N1P2=cryptroot root=/dev/mapper/cryptroot rootflags=subvol=@ resume=/dev/mapper/cryptroot resume_offset=РОЗРАХОВАНИЙ_ЗСУВ amd_pstate=guided initcall_blacklist=acpi_cpufreq_init rw quiet loglevel=3
```

Налаштуйте пресети mkinitcpio у файлах `/etc/mkinitcpio.d/linux-lts.preset` та /etc/mkinitcpio.d/linux.preset, закоментувавши звичайні initramfs та вказавши роздільні назви UKI:

```
# Оновіть файл /etc/mkinitcpio.d/linux-lts.preset:
cat << 'EOF' > /etc/mkinitcpio.d/linux-lts.preset
ALL_kver="/boot/vmlinuz-linux-lts"
ALL_config="/etc/mkinitcpio.conf"
PRESETS=('default')
default_uki="/boot/EFI/Linux/arch-linux-lts.efi"
default_options="--splash /usr/share/systemd/bootctl/splash-arch.bmp"
EOF

# Оновіть файл /etc/mkinitcpio.d/linux.preset:
cat << 'EOF' > /etc/mkinitcpio.d/linux.preset
ALL_kver="/boot/vmlinuz-linux"
ALL_config="/etc/mkinitcpio.conf"
PRESETS=('default')
default_uki="/boot/EFI/Linux/arch-linux.efi"
default_options="--splash /usr/share/systemd/bootctl/splash-arch.bmp"
EOF
```

Правильний порядок встановлення завантажувача та підписання бінарників (`bootctl` \+ `sbctl`):

```
# 1. Створюємо необхідну структуру папок для UKI у примоційованому /boot
mkdir -p /boot/EFI/Linux

# 2. Інсталяція завантажувача systemd-boot
bootctl install --esp-path=/boot

# 3. Створення та реєстрація ключів Secure Boot
sbctl create-keys
sbctl enroll-keys -m

# 4. Генерація образів UKI (тепер папка точно існує, а пресети налаштовані)
mkinitcpio -p linux-lts
mkinitcpio -p linux

# 5. Підписання створених бінарників та завантажувача через sbctl
sbctl sign -s /boot/EFI/Linux/arch-linux-lts.efi
sbctl sign -s /boot/EFI/Linux/arch-linux.efi
sbctl sign -s /usr/lib/systemd/boot/efi/linuxx64.efi.stub --output /boot/EFI/systemd/systemd-bootx64.efi
sbctl sign -s /boot/EFI/BOOT/BOOTX64.EFI

# 6. Вихід з середовища та перезавантаження
exit
umount -R /mnt
reboot
```

# **🔧 Розділ 6\. Пост-інсталяційне доналаштування**

Після перезавантаження увійдіть в систему під вашим користувачем.

## **Крок 6.1. Налаштування Snapper, USBGuard та UFW Firewall**

Налаштуйте знімки Snapper для розділів root і home, підключіть необхідну периферію для політики USBGuard та активуйте мережевий екран:

```
# 1. Налаштування Snapper (root та home)

sudo umount /.snapshots 2>/dev/null || true
sudo snapper -c root create-config /
sudo btrfs subvolume delete /.snapshots
sudo mkdir /.snapshots
sudo mount -a
sudo chmod 750 /.snapshots
sudo snapper -c home create-config /home

# 2. Налаштування лімітів збереження знімків
for cfg in root home; do
  sudo sed -i 's/TIMELINE_LIMIT_HOURLY=".*"/TIMELINE_LIMIT_HOURLY="0"/' /etc/snapper/configs/$cfg
  sudo sed -i 's/TIMELINE_LIMIT_DAILY=".*"/TIMELINE_LIMIT_DAILY="42"/' /etc/snapper/configs/$cfg
  sudo sed -i 's/TIMELINE_LIMIT_WEEKLY=".*"/TIMELINE_LIMIT_WEEKLY="12"/' /etc/snapper/configs/$cfg
  sudo sed -i 's/TIMELINE_LIMIT_MONTHLY=".*"/TIMELINE_LIMIT_MONTHLY="6"/' /etc/snapper/configs/$cfg
  sudo sed -i 's/TIMELINE_LIMIT_YEARLY=".*"/TIMELINE_LIMIT_YEARLY="0"/' /etc/snapper/configs/$cfg
done
sudo systemctl enable --now snapper-timeline.timer snapper-cleanup.timer

# 3. Налаштування USBGuard та UFW Firewall
sudo usbguard generate-policy | sudo tee /etc/usbguard/rules.conf > /dev/null
sudo systemctl enable --now usbguard

```

## **Крок 6.2. Налаштування користувацьких конфігурацій (mpv, Rofi, Qtile)**

### **1\. Гарячі клавіші програвача MPV (`~/.config/mpv/input.conf`)**

```
# Встановити швидкість 1x

# Встановити швидкість 2.6x
2 set speed 2.6 ; show-text "Швидкість: 2.6x"

# Встановити швидкість 100.0x
3 set speed 100.0 ; show-text "Швидкість: 100.0x"

# Стандартні кнопки для збільшення/зменшення швидкості
[ add speed -0.5
] add speed 0.5
{ add speed -0.05
} add speed 0.05
BACKSPACE set speed 1.0
```

### **2\. Мінімалістична тема Rofi (`~/.config/rofi/minimal-drun.rasi`)**

```
configuration {
    modi: "drun";
    show-icons: false;
    drun-display-format: "{name}";
    disable-history: true;
    sidebar-mode: false;
}

* {
    /* Колірна палітра */
    bg-window:   #1a1b26; /* Глибокий темний */
    bg-element:  #24283b; /* Трохи світліший для виділення */
    fg-normal:   #c0caf5; /* Головний текст */
    fg-selected: #7aa2f7; /* Колір тексту при виборі (акцент) */
    fg-dim:      #565f89; /* Текст підказки (placeholder) */

    background-color: transparent;
    text-color: @fg-normal;
    font: "JetBrains Mono 11";
}

window {
    location: center;
    anchor: center;
    width: 400px;
    border: 0px;
    border-radius: 8px;
    background-color: @bg-window;
    padding: 20px;
}

mainbox {
    children: [ inputbar, listview ];
    spacing: 12px;
}

inputbar {
    background-color: @bg-element;
    border-radius: 6px;
    padding: 10px 14px;
    children: [ entry ]; 
}

entry {
    placeholder: "Search applications...";
    placeholder-color: @fg-dim;
    text-color: @fg-normal;
}

listview {
    lines: 6;
    columns: 1;
    fixed-height: true;
    cycle: true;
    scrollbar: false;
}

element {
    padding: 8px 12px;
    border-radius: 6px;
}

element selected {
    background-color: @bg-element;
    text-color: @fg-selected;
}
```

### **3\. Конфігурація віконного менеджера Qtile (`~/.config/qtile/config.py`)**

```py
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

    # Програми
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
                widget.Spacer(),                                # Розтягується на весь вільний простір
                widget.Systray(),                               # Системний трей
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
        wallpaper="/home/maks/wallpaper.jpg", # Шпалери робочого столу
        wallpaper_mode='fill',                # Режим фону: пропорційне заповнення всього екрана
    ),
]

fake_screens: list[Screen] | None = None
generate_screens: Callable[[list[Output]], list[Screen]] | None = None

mouse = [
    Drag([mod], "Button1", lazy.window.set_position_floating(), start=lazy.window.get_position()),
    Drag([mod], "Button3", lazy.window.set_size_floating(), start=lazy.window.get_size()),
    Click([mod], "Button2", lazy.window.bring_to_front()),
]

dgroups_key_binder = None
dgroups_app_rules = []

follow_mouse_focus = False
bring_front_click = False
floats_kept_above = True
cursor_warp = True

floating_layout = layout.Floating(
    float_rules=[
        Match(wm_type="utility"),
        Match(wm_type="notification"),
        Match(wm_type="toolbar"),
        Match(wm_type="splash"),
        Match(wm_type="dialog"),
        Match(wm_class="confirmreset"),
        Match(wm_class="makebranch"),
        Match(wm_class="maketag"),
        Match(wm_class="ssh-askpass"),
        Match(title="branchdialog"),
        Match(title="pinentry"),
    ]
)

auto_fullscreen = True
focus_on_window_activation = "smart"
focus_previous_on_window_remove = False
reconfigure_screens = True
screen_change_debounce_timeout = 1
auto_minimize = True
wl_input_rules = None

wl_xcursor_theme = None
wl_xcursor_size = 24

idle_timers = []
idle_inhibitors = []

wmname = "LG3D"
```

# **🩺 Розділ 7\. Система автоматичного моніторингу (laptop-health)**

Створіть системний скрипт моніторингу в `/usr/local/bin/laptop-health` (він виконуватиметься від імені суперкористувача кожні 5 днів, із чистою перевіркою сирітських пакетів безпосередньо у Python):

```py
#!/usr/bin/env python3
import os, subprocess, datetime
CONFIG_FILE = "/etc/laptop/laptop.toml"
LOG_DIR = "/var/log/laptop-health"
if os.path.exists(CONFIG_FILE):
    try:
        with open(CONFIG_FILE, "r") as cf:
            for line in cf:
                if line.strip().startswith("reports_dir"):
                    LOG_DIR = line.split("=")[1].strip().strip('"').strip("'")
    except Exception:
        pass
os.makedirs(LOG_DIR, exist_ok=True)
timestamp = datetime.datetime.now().strftime("%Y-%m-%d_%H-%M")
log_file = os.path.join(LOG_DIR, f"health-{timestamp}.log")
def run_cmd(cmd):
    try:
        res = subprocess.run(cmd, shell=True, capture_output=True, text=True)
        return res.stdout + res.stderr
    except Exception as e:
        return str(e)
with open(log_file, "w") as f:
    f.write(f"=== LAPTOP HEALTH & SECURITY REPORT: {timestamp} ===\n\n")
    
    f.write("--- 1. BTRFS SCRUB STATUS ---\n")
    f.write(run_cmd("btrfs scrub status /") + "\n")
    
    f.write("--- 2. NVME SMART STATUS ---\n")
    f.write(run_cmd("nvme smart-log /dev/nvme0n1") + "\n")
    
    f.write("--- 3. FWUPD FIRMWARE UPDATES (NON-INTERACTIVE) ---\n")
    f.write(run_cmd("fwupdmgr refresh --non-interactive && fwupdmgr get-updates --non-interactive") + "\n")
    
    f.write("--- 4. LYNIS SYSTEM AUDIT ---\n")
    f.write(run_cmd("lynis audit system --quick") + "\n")
    
    f.write("--- 5. UNUSED / ORPHAN PACKAGES AUDIT ---\n")
    orphan_res = subprocess.run("pacman -Qtdq", shell=True, capture_output=True, text=True)
    f.write(orphan_res.stdout if orphan_res.returncode == 0 and orphan_res.stdout.strip() else "No orphan packages found\n")

# Оновлення символічного посилання
latest_link = os.path.join(LOG_DIR, "latest.log")
if os.path.exists(latest_link):
    os.remove(latest_link)
os.symlink(log_file, latest_link)
```

Встановлення прав та системного systemd-таймера на кожні 5 днів (`OnUnitActiveSec=5d`):

```
sudo chmod +x /usr/local/bin/laptop-health
sudo tee /etc/systemd/system/laptop-health.service > /dev/null << 'EOF'
[Unit]
Description=Laptop Health, Firmware and Package Audit (System-wide)

[Service]
Type=oneshot
ExecStart=/usr/local/bin/laptop-health
EOF

sudo tee /etc/systemd/system/laptop-health.timer > /dev/null << 'EOF'
[Unit]
Description=Run Laptop Health Check Every 5 Days

[Timer]
OnUnitActiveSec=5d
Persistent=true

[Install]
WantedBy=timers.target
EOF

sudo systemctl daemon-reload
sudo systemctl enable --now laptop-health.timer
```

# **🔍 Розділ 8\. Детальна перевірка успішності встановлення системи**

Після завершення всіх етапів виконайте такі перевірки для впевненості у стабільності:

1. **Перевірка режиму завантаження та Secure Boot:**

```
bootctl status
sbctl status
```

   *Очікуваний результат:* Завантажувач працює через UEFI, Secure Boot активний, усі бінарники підписані.

   

2. **Перевірка шифрування диска та TRIM:**

```
lsblk -f
sudo cryptsetup status cryptroot
```

   *Очікуваний результат:* Корінь змонтовано поверх `/dev/mapper/cryptroot`, активний алгоритм `aes-xts-plain64`.

   

3. **Перевірка субтомів Btrfs та стиснення:**

```
df -Th /
sudo compsize -x /
```

   *Очікуваний результат:* Файлова система `btrfs`, активоване стиснення `zstd`.

   

4. **Перевірка драйверів енергозбереження AMD:**

```
cat /sys/devices/system/cpu/amd_pstate/status
```

   *Очікуваний результат:* Вивід `guided` (або `passive`).

   

5. **Перевірка роботи системних таймерів моніторингу:**

```
systemctl list-timers laptop-health.timer
```

   *Очікуваний результат:* Таймер активний та очікує наступного запуску.

# **🆘 Розділ 9\. Повна інструкція з аварійного відновлення**

Якщо з якоїсь причини система перестала завантажуватися:

1. Завантажтеся з офіційної Live-флешки Arch Linux.  
2. Підключіть інтернет та розшифруйте зашифрований розділ диска:

```
cryptsetup open /dev/nvme0n1p2 cryptroot
mount -o subvol=@ /dev/mapper/cryptroot /mnt
mkdir -p /mnt/boot
mount /dev/nvme0n1p1 /mnt/boot
arch-chroot /mnt
```

* **Сценарій А: Відновлення зі знімка Snapper**  
  Перегляньте доступні знімки: `snapper -c root list`  
  Виконайте відкат системи до стабільного знімка (наприклад, ID № 12):

```
snapper -c root undochange 12..0
```

* **Сценарій Б: Перепідпис ядра після ручного оновлення**

```
mkinitcpio -p linux-lts
sbctl sign -s /boot/EFI/Linux/arch-linux-lts.efi
sbctl sign -s /boot/EFI/systemd/systemd-bootx64.efi
sbctl sign -s /boot/EFI/BOOT/BOOTX64.EFI
```

Вийдіть із середовища `exit`, розмонтуйте диски `umount -R /mnt` та перезавантажтеся reboot.