import packages.chaotic as pc
import packages.pacman as pp

# ==================================================
# Arch Install Config
# ==================================================
archinstall_json = {
    "app_config": {
        "audio_config": {
            "audio": "pipewire",
        },
        "bluetooth_config": {
            "enabled": True,
        },
        "firewall_config": {
            "firewall": "ufw",
        },
        "fonts_config": {
            "fonts": [
                "noto-fonts-emoji",
                "ttf-liberation",
            ]
        },
        # "power_management_config": {
        #     "power_management": "tuned",
        # },
        "print_service_config": {
            "enabled": True,
        },
    },
    "archinstall-language": "English",
    "bootloader_config": {
        "bootloader": "Limine",
        "removable": False,
        "uki": False,
        "plymouth": "bgrt",
    },
    "hostname": "yulia",
    "kernels": [
        "linux",
    ],
    "locale_config": {
        "kb_layout": "us",
        "sys_enc": "UTF-8",
        "sys_lang": "en_US.UTF-8",
    },
    "optional_repositories": [
        "multilib",
    ],
    "network_config": {
        "type": "iso",
    },
    "ntp": True,
    "packages": (
        pp.base
        + pp.coding
        + pp.hardware
        + pp.hyprland
        + pp.monitoring
        + pp.network
        + pp.office
        + pp.personal
        + pc.base_chaotic_pkgs
    ),
    "pacman_config": {
        "color": True,
        "parallel_downloads": 10,
    },
    "profile_config": {
        "gfx_driver": "AMD / ATI (open-source)",
        "greeter": "ly",
        "profile": {
            "main": [
                "Minimal",
            ]
        },
    },
    "services": [
        "iwd",
        "named",
        "systemd-networkd",
        "paccache.timer",
    ],
    "swap": {
        "algorithm": "zstd",
        "enabled": True,
    },
    "timezone": "US/Eastern",
    "version": "4.3",
}

# ==================================================
# Noah Config
# ==================================================
noah_json = {
    "parallel_downloads": 10,
    "logitech_mouse": True,
    "terminal": "kitty",
    "firefox_browser": "firedragon",
    "dots_git_user_repo": "acctux/polka",
    "reflector_options": [
        "--country US",
        "--protocol https",
        "--latest 15",
        "--sort rate",
        "--number 3",
        "--save /etc/pacman.d/mirrorlist",
    ],
    "disable_svcs": [
        "systemd-resolved",
        "systemd-networkd-wait-online",
    ],
    "mask_svcs": [
        "systemd-networkd-wait-online",
    ],
    "non_vm_pkgs": (
        pp.android
        + pp.basic_server
        + pp.earth
        + pp.gaming
        + pp.ios
        + pp.language
        + pp.media
        + pc.additional_chaotic_pkgs
        + pc.game_chaotic_pkgs
    ),
    "no_extracts": [
        "usr/share/icons/capitaine-cursors/*",
        "usr/lib/systemd/system/mpd.service",
        "etc/apparmor.d/mbsync",
        "etc/xdg/autostart/org.kde.kdeconnect.daemon.desktop",
        "etc/xdg/autostart/print-applet.desktop",
    ],
    "copy_config": [
        {
            "type": "gpg",
            "source": "noahinstall",
            "targets": [
                {
                    "dest": "~/.gnupg",
                    "names": ["my_sec_gpg.asc"],
                }
            ],
        },
        {
            "type": "auth_conf",
            "source": "noahinstall",
            "targets": [
                {
                    "dest": "~/",
                    "names": ["users.json"],
                }
            ],
        },
        {
            "type": "ssh",
            "source": "noahinstall",
            "targets": [
                {
                    "dest": "~/.ssh",
                    "names": ["id_ed25519"],
                }
            ],
        },
        {
            "type": "masterpass",
            "source": "noahinstall",
            "targets": [
                {
                    "dest": "~/",
                    "names": ["pass.txt"],
                }
            ],
        },
        {
            "type": "wireguard",
            "source": "noahinstall",
            "targets": [
                {
                    "dest": "/etc",
                    "names": ["wireguard"],
                }
            ],
        },
    ],
    "sudo_defaults": [
        "insults",
        "passwd_tries=10",
        "lecture=never",
        "passwd_timeout=0",
        "timestamp_timeout=20",
        "pwfeedback",
        "timestamp_type=global",
        "editor=/usr/sbin/nvim, !env_editor",
    ],
    "snapper_profiles": [
        {
            "name": "root",
            "mount": "/",
            "number_limit": 6,
            "limit_hourly": 3,
            "limit_daily": 1,
            "limit_weekly": 1,
            "limit_monthly": 1,
        },
    ],
    "git_repo_config": {
        "user_name": "acctux",
        "repos": {
            "noah": "Lit/noah",
            "polka": "Lit/polka",
            "docs": "Lit/Docs",
        },
    },
    "user_services": [
        {
            "source": "/usr/lib/systemd/user",
            "targets": {
                "default": [
                    "psd.service",
                ],
                "sockets": [
                    "gcr-ssh-agent.socket",
                    "mpd.socket",
                ],
                "graphical-session": [
                    "cliphist.service",
                    "hypridle.service",
                    "hyprsunset.service",
                    "swaync.service",
                    "waybar.service",
                ],
            },
        },
        {
            "source": ".config/systemd/user",
            "targets": {
                "graphical-session": [
                    "ayugram.service",
                    "clip-persist.service",
                    "kdeconnectd.service",
                    "polkit-gnome.service",
                    "snixembed.service",
                    "swayosd-server.service",
                    "swayosd-client.service",
                    "awww-daemon.service",
                ],
                "timers": [
                    "emailcheck.timer",
                    "taskwarrior-notify.timer",
                    "taskwarrior-schedule.timer",
                    "wall.timer",
                ],
            },
        },
    ],
    "apps_to_hide": [
        "assistant",
        "btop",
        "designer",
        "jshell-java-openjdk",
        "jconsole-java-openjdk",
        "libreoffice-base",
        "libreoffice-draw",
        "libreoffice-impress",
        "libreoffice-math",
        "khal",
        "kvantummanager",
        "linguist",
        "notmuch-emacs-mua",
        "nvtop",
        "octopi-cachecleaner",
        "octopi-notifier",
        "octopi-repoeditor",
        "org.kde.kdeconnect.nonplasma",
        "qdbusviewer",
        "qt5ct",
        "qt6ct",
        "qv4l2",
        "qvidcap",
        "scrcpy-console",
        "taskwarrior-tui",
        "tuned-gui",
        "uuctl",
        "xgps",
        "xgpsspeed",
    ],
    "dotdirs_to_link": [
        "Lit/polka",
        "Lit/Docs/secdots",
    ],
    "encrypted_dir": "Desktop/Private",
    "xdg_dirs": {
        "DOCUMENTS": "Desktop/Documents",
        "DESKTOP": "Desktop",
        "MUSIC": "Desktop/Music",
        "PICTURES": "Desktop/Pictures",
        "BOOKS": "Desktop/Books",
        "SCREENSHOTS": "Desktop/Pictures/Screenshots",
        "GAMES": "Desktop/Games",
        "WALLPAPERS": "Desktop/Pictures/Wallpapers",
        "VIDEOS": "Desktop/Videos",
        "DOWNLOAD": "Desktop/Downloads",
        "TEMPLATES": "Desktop/Templates",
        "PRIVATE": "Desktop/Private",
        "PUBLICSHARE": "Desktop/Public",
        "PROJECTS": "Lit",
    },
    "dirs_icons": {
        "Desktop/Games": "folder-games",
        "Desktop/Videos": "folder-videos",
        "Desktop/Pictures": "folder-pictures",
        "Desktop/Private": "folder-locked",
        "Desktop/Books": "folder-library",
        "Desktop/Contacts": "folder-comic",
        "Desktop/Calendar": "folder-book",
        "Lit": "folder-github",
        "Lit/noah": "folder-root",
        "Lit/Docs": "folder-bookmark",
        "Lit/polka": "folder-html",
    },
    "yazi_plugins": [
        "yazi-rs/plugins:full-border",
        "yazi-rs/plugins:jump-to-char",
        "uhs-robert/sshfs",
        "boydaihungst/gvfs",  # deprecated
        "goon/omni-trash",
        "ndtoan96/ouch",
        "AminurAlam/yazi-plugins:preview-sqlite",
        "AminurAlam/yazi-plugins:preview-epub",
        "Sonico98/exifaudio",
    ],
    "firefox_extensions": [
        "return-youtube-dislikes",
        "leechblock-ng",
        "proton-pass",
        "darkreader",
        "flagfox",
        "ublock-origin",
    ],
}
