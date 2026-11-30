# Hardened Arch Linux Setup & Dotfiles (ThinkPad T14 Gen 1 AMD)

Практичний посібник і набір конфігурацій для розгортання зашифрованої, стабільної та керованої робочої станції на **Arch Linux** (`ThinkPad T14 Gen 1 AMD`, Ryzen 5 PRO 4650U, 32 GB RAM, 512 GB NVMe SSD).

Проєкт створено як відтворюваний інженерний сетап із фокусом на low-level безпеку, швидке завантаження, передбачуване відновлення після збоїв та автоматизацію рутинних перевірок стану системи.

---

## Ключові інженерні рішення

| Напрям                         | Рішення                                                                                 | Навіщо це використано                                                          |
| :----------------------------- | :-------------------------------------------------------------------------------------- | :----------------------------------------------------------------------------- |
| **Шифрування диска**           | `LUKS2` (`aes-xts-plain64`, `argon2id`)                                                 | Захист даних у стані спокою на рівні блочного пристрою                         |
| **Файлова система та відкат**  | `Btrfs` (субтоми `@`, `@home`, `@swap`, `@snapshots`, `@var_log`, `zstd`) + `Snapper`   | Ізоляція логів/свопу/знімків та швидкий відкат змін                            |
| **Завантаження та цілісність** | `Unified Kernel Image (UKI)` + `systemd-boot` + `sbctl` (Secure Boot)                   | Швидший старт і контроль цілісності завантажувального ланцюга                  |
| **Живлення та сон**            | `amd_pstate=guided`, `systemd-logind` (`HibernateDelaySec`), `thinkpad-battery.service` | Баланс автономності, профілактика деградації батареї та коректний вихід зі сну |
| **Безпека та аудит**           | `faillock`, `USBGuard`, `UFW`, `laptop-health` (`systemd` timer)                        | Обмеження спроб входу, контроль USB-пристроїв та регулярний health-check       |

---

## Структура репозиторію

```
├── config
│   ├── mpv
│   │   └── input.conf
│   ├── qtile
│   │   └── config.py
│   ├── rofi
│   │   └── minimal-drun.rasi
│   ├── user-dirs.conf
│   └── user-dirs.dirs
├── docs
│   ├── 01-architecture-and-security.md
│   ├── 02-installation.md
│   ├── 03-system-hardening-and-health.md
│   ├── 04-dotfiles-desktop.md
│   └── 05-verification-and-recovery.md
├── etc
│   ├── kernel
│   │   ├── cmdline
│   │   └── cmdline.example
│   ├── laptop
│   │   └── laptop.toml
│   ├── mkinitcpio.conf
│   ├── mkinitcpio.d
│   │   ├── linux-lts.preset
│   │   └── linux.preset
│   ├── security
│   │   └── faillock.conf
│   └── systemd
│       ├── logind.conf
│       └── system
│           └── thinkpad-battery.service
├── readme.md
└── usr
    └── local
        └── bin
            └── laptop-health
```
