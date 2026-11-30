# 03-system-hardening-and-health
## 1. Snapper (знімки Btrfs)

Налаштуйте конфігурації `Snapper` для кореневого розділу та домашнього каталогу після першого входу в систему:

```bash
sudo umount /.snapshots 2>/dev/null || true
sudo snapper -c root create-config /
sudo btrfs subvolume delete /.snapshots
sudo mkdir /.snapshots
sudo mount -a
sudo chmod 750 /.snapshots
sudo snapper -c home create-config /home

for cfg in root home; do
  sudo sed -i 's/TIMELINE_LIMIT_HOURLY=".*"/TIMELINE_LIMIT_HOURLY="0"/' /etc/snapper/configs/$cfg
  sudo sed -i 's/TIMELINE_LIMIT_DAILY=".*"/TIMELINE_LIMIT_DAILY="42"/' /etc/snapper/configs/$cfg
  sudo sed -i 's/TIMELINE_LIMIT_WEEKLY=".*"/TIMELINE_LIMIT_WEEKLY="12"/' /etc/snapper/configs/$cfg
  sudo sed -i 's/TIMELINE_LIMIT_MONTHLY=".*"/TIMELINE_LIMIT_MONTHLY="6"/' /etc/snapper/configs/$cfg
  sudo sed -i 's/TIMELINE_LIMIT_YEARLY=".*"/TIMELINE_LIMIT_YEARLY="0"/' /etc/snapper/configs/$cfg
done

sudo systemctl enable --now snapper-timeline.timer snapper-cleanup.timer
```

## 2. USBGuard та мережева безпека

Згенеруйте базову політику для підключених USB-пристроїв та увімкніть `usbguard` (попередньо перевіривши, що всі потрібні пристрої введення підключені):

```bash
sudo usbguard generate-policy | sudo tee /etc/usbguard/rules.conf > /dev/null
sudo systemctl enable --now usbguard
```

Для мережевого екрана `UFW` увімкніть сервіс і задайте правила під ваші сценарії (наприклад, заборону вхідних за замовчуванням і дозволи за потреби).

## 3. Автоматизований моніторинг `laptop-health`

Скрипт `usr/local/bin/laptop-health` зчитує директорію звітів із `/etc/laptop/laptop.toml`, запускає перевірки стану `Btrfs` (`btrfs scrub status /`), стану NVMe (`nvme smart-log`), оновлень прошивок (`fwupdmgr`), системного аудиту (`lynis`) та списку «сирітських» пакунків (`pacman -Qtdq`), після чого оновлює символічне посилання `latest.log`.

Розгортання скрипта та `systemd`-таймера кожні 5 днів:

```bash
sudo cp usr/local/bin/laptop-health /usr/local/bin/laptop-health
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