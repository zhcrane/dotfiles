# 05-verification-and-recovery
## 1. Чекліст перевірки після встановлення

### Завантаження та Secure Boot

```bash
bootctl status
sbctl status
```

_Очікуваний результат:_ завантаження через UEFI, Secure Boot увімкнено, ключі та цільові бінарники підписані.

### Шифрування LUKS2 та Btrfs

```bash
lsblk -f
sudo cryptsetup status cryptroot
df -Th /
sudo compsize -x /
```

_Очікуваний результат:_ кореневий субтом працює поверх `/dev/mapper/cryptroot`, активний шифр `aes-xts-plain64`, файлова система `btrfs` із компресією `zstd`.

### Живлення CPU та таймери моніторингу

```bash
cat /sys/devices/system/cpu/amd_pstate/status
systemctl list-timers laptop-health.timer
```

_Очікуваний результат:_ драйвер `amd_pstate` у стані `guided` (або `passive`), таймер `laptop-health.timer` активний і має запланований наступний запуск.

## 2. Аварійне відновлення з Live-USB

Якщо система не завантажується після оновлення ядра, завантажувача або конфігурацій:

1. Завантажтеся з Live-USB Arch Linux та розшифруйте розділ:
    
    ```bash
    cryptsetup open /dev/nvme0n1p2 cryptroot
    mount -o subvol=@ /dev/mapper/cryptroot /mnt
    mkdir -p /mnt/boot
    mount /dev/nvme0n1p1 /mnt/boot
    arch-chroot /mnt
    ```
    
2. Оберіть потрібний сценарій відновлення:
    
    - **Сценарій А — відкат через `Snapper`:**
        
        ```bash
        snapper -c root list
        snapper -c root undochange <SNAPSHOT_ID>..0
        ```
        
    - **Сценарій Б — перегенерація UKI та перепідпис через `sbctl`:**

        ```bash
        mkinitcpio -p linux-lts
        sbctl sign -s /boot/EFI/Linux/arch-linux-lts.efi
        sbctl sign -s /boot/EFI/systemd/systemd-bootx64.efi
        sbctl sign -s /boot/EFI/BOOT/BOOTX64.EFI
        ```
        
3. Завершіть роботу та перезавантажтеся:

    ```bash
    exit
    umount -R /mnt
    reboot
    ```