# 02-installation
## Крок 1. Налаштування BIOS

1. Увімкніть ноутбук і натисніть `F1` для входу в BIOS/UEFI.
2. Встановіть **Supervisor Password** та збережіть налаштування.
3. У розділі `Security → Config → Power` встановіть `Sleep State = Linux` (режим S3).
4. У розділі `Security → Secure Boot` увімкніть Secure Boot та переведіть його в режим **Setup Mode** (для подальшого запису власних ключів через `sbctl`).

---

## Крок 2. Підключення до мережі та розмітка диска

Завантажтеся з установочного носія Arch Linux та підключіться до мережі:

```bash
iwctl station wlan0 connect "<WIFI_SSID>"
systemctl start systemd-timesyncd
```

Створіть таблицю розділів GPT і два фізичні розділи на `/dev/nvme0n1`:


```bash
parted /dev/nvme0n1 --script mklabel gpt
parted /dev/nvme0n1 --script mkpart ESP fat32 1MiB 1025MiB
parted /dev/nvme0n1 --script set 1 boot on
parted /dev/nvme0n1 --script mkpart primary btrfs 1025MiB 100%
```

Відформатуйте ESP та створіть шифрований контейнер LUKS2 (тут задається парольна фраза LUKS):

```bash
mkfs.vfat -F 32 -n "EFI" /dev/nvme0n1p1
cryptsetup luksFormat --type luks2 --cipher aes-xts-plain64 --key-size 512 \
  --hash sha256 --pbkdf argon2id --iter-time 1000 --sector-size 4096 /dev/nvme0n1p2
cryptsetup open --perf-no_read_workqueue --perf-no_write_workqueue /dev/nvme0n1p2 cryptroot
```

Створіть файлову систему `Btrfs`, субтоми та змонтуйте їх:

```bash
mkfs.btrfs -L "ARCH" -m dup /dev/mapper/cryptroot
mount /dev/mapper/cryptroot /mnt
btrfs subvolume create /mnt/@
btrfs subvolume create /mnt/@home
btrfs subvolume create /mnt/@swap
btrfs subvolume create /mnt/@snapshots
btrfs subvolume create /mnt/@var_log
umount /mnt

mount -o subvol=@,compress=zstd:1,relatime,ssd /dev/mapper/cryptroot /mnt
mkdir -p /mnt/{boot,home,swap,.snapshots,var/log}
mount -o subvol=@home,compress=zstd:1,relatime,ssd /dev/mapper/cryptroot /mnt/home
mount -o subvol=@swap,relatime,ssd /dev/mapper/cryptroot /mnt/swap
mount -o subvol=@snapshots,compress=zstd:1,relatime,ssd /dev/mapper/cryptroot /mnt/.snapshots
mount -o subvol=@var_log,compress=zstd:1,relatime,ssd /dev/mapper/cryptroot /mnt/var/log
mount -o fmask=0077,dmask=0077 /dev/nvme0n1p1 /mnt/boot
```

## Крок 3. Swap-файл для гібернації

Створіть swap-файл у субтомі `@swap` (розмір 24 GiB — адаптуйте під потреби гібернації та вільного місця):

```bash
btrfs filesystem mkswapfile --size 24g --uuid clear /mnt/swap/swapfile
swapon /mnt/swap/swapfile
```

## Крок 4. Встановлення базових пакунків та вхід у `chroot`

```bash
pacstrap -K /mnt base base-devel linux-lts linux-lts-headers linux linux-headers linux-firmware amd-ucode \
  btrfs-progs cryptsetup dosfstools compsize snapper snap-pac smartmontools nvme-cli fwupd \
  systemd sbctl networkmanager network-manager-applet systemd-resolved usbguard lynis arch-audit audit earlyoom \
  xorg-server xorg-xrandr xf86-video-amdgpu qtile lightdm lightdm-gtk-greeter picom rofi dunst flameshot feh xss-lock xsecurelock \
  pipewire pipewire-pulse wireplumber pavucontrol mpv libva-mesa-driver docker docker-compose \
  firefox telegram-desktop obsidian mousepad code libreoffice-fresh nemo gvfs ttf-dejavu noto-fonts-emoji alacritty

genfstab -U /mnt >> /mnt/etc/fstab
arch-chroot /mnt
```

## Крок 5. Базове налаштування всередині `chroot`

### Часовий пояс, локалі, хост і користувач

```bash
ln -sf /usr/share/zoneinfo/Europe/Kyiv /etc/localtime
hwclock --systohc
echo "en_US.UTF-8 UTF-8" >> /etc/locale.gen
echo "uk_UA.UTF-8 UTF-8" >> /etc/locale.gen
locale-gen
echo "LANG=en_US.UTF-8" > /etc/locale.conf
echo "<HOSTNAME>" > /etc/hostname

useradd -m -G wheel,storage,audio,video,input -s /bin/bash <USER>
passwd <USER>
passwd -l root
echo "%wheel ALL=(ALL:ALL) ALL" > /etc/sudoers.d/wheel
```

> **Увага:** переконайтеся, що `<USER>` додано до групи `wheel` і правило в `/etc/sudoers.d/wheel` створено до виходу з `chroot`, оскільки обліковий запис `root` заблоковано.

### `faillock`, конфіг `laptop.toml`, `logind` і ліміти батареї

Додайте параметри блокування після невдалих спроб входу в `/etc/security/faillock.conf` (наприклад, `deny = 10` та `unlock_time = 600`) або скопіюйте шаблон із репозиторію.

Створіть конфігурацію `/etc/laptop/laptop.toml` (з `etc/laptop/laptop.toml.example`) та налаштуйте `/etc/systemd/logind.conf` (зокрема `HibernateDelaySec=12min` за потреби).

Розмістіть сервіс `/etc/systemd/system/thinkpad-battery.service` (з `etc/systemd/system/thinkpad-battery.service`) і увімкніть потрібні сервіси:


```bash
systemctl enable --now thinkpad-battery.service earlyoom
systemctl enable NetworkManager lightdm btrfs-scrub@-.timer
```

### `mkinitcpio` (`UKI`) та `sbctl` (Secure Boot)

1. У `/etc/mkinitcpio.conf` перевірте масив `HOOKS` (наприклад, `HOOKS=(base systemd autodetect modconf kms keyboard sd-vconsole block sd-encrypt filesystems sd-resume)`).
    
2. Отримайте `UUID` контейнера LUKS та зсув swap-файлу:
    
    ```bash
    blkid -s UUID -o value /dev/nvme0n1p2
    btrfs inspect-internal map-swapfile -r /swap/swapfile
    ```
    
3. Створіть `/etc/kernel/cmdline` на основі `etc/kernel/cmdline.example`, підставивши реальні `<LUKS_UUID>` та `<RESUME_OFFSET>`.
    
4. Перевірте пресети `/etc/mkinitcpio.d/linux-lts.preset` і `/etc/mkinitcpio.d/linux.preset` для генерації UKI у `/boot/EFI/Linux/`.
    
5. Встановіть `systemd-boot`, зареєструйте ключі `sbctl`, згенеруйте та підпишіть образи:
    
    ```bash
    mkdir -p /boot/EFI/Linux
    bootctl install --esp-path=/boot
    sbctl create-keys
    sbctl enroll-keys -m
    mkinitcpio -p linux-lts
    mkinitcpio -p linux
    sbctl sign -s /boot/EFI/Linux/arch-linux-lts.efi
    sbctl sign -s /boot/EFI/Linux/arch-linux.efi
    sbctl sign -s /usr/lib/systemd/boot/efi/linuxx64.efi.stub --output /boot/EFI/systemd/systemd-bootx64.efi
    sbctl sign -s /boot/EFI/BOOT/BOOTX64.EFI
    exit
    umount -R /mnt
    reboot
    ```