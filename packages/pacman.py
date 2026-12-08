hardware: list[str] = [
    "ananicy-cpp",
    # "bees",
    "bluetui",
    "bluez-utils",  # for loggy
    # "bolt",
    "brightnessctl",
    "dmidecode",
    "dosfstools",
    "exfatprogs",
    # "fwupd",
    "ntfs-3g",
    "smartmontools",
    "udisks2-btrfs",
    "usb_modeswitch",
]
network: list[str] = [
    "aria2",
    "bandwhich",
    "bind",
    "deluge-gtk",
    "impala",
    "iw",
    "openresolv",
    # "profile-cleaner",
    "profile-sync-daemon",
    "wireguard-tools",
    "networkmanager",
]
monitoring: list[str] = [
    "btop",
    "rocm-smi-lib",  # btop dependency for amd gpu
    "gnome-logs",
    "jolt",
    "keyd",
    "nvtop",
    "logrotate",
    "powertop",
    "systemctl-tui",
]
language: list[str] = [
    "hunspell-en_us",
    "hyphen-en",
    "tesseract-data-eng",
    "tesseract-data-rus",
    "tesseract-data-ukr",
]
hyprland: list[str] = [
    "capitaine-cursors",
    "cliphist",
    "fuzzel",
    "gnome-keyring",
    "hypridle",
    "hyprland",
    "hyprlock",
    "hyprpicker",
    "hyprshot",
    "hyprsunset",
    "kvantum",
    "kvantum-qt5",
    "otf-firamono-nerd",
    "polkit-gnome",
    "qt5-wayland",
    "qt6-wayland",
    "qt5ct",
    "qt6ct",
    "satty",
    "seahorse",
    "snixembed",
    "swappy",
    "swaync",
    "swayosd",
    "awww",
    "uwsm",
    "waybar",
    "xdg-desktop-portal-gnome",
    "xdg-desktop-portal-hyprland",
    "xdg-user-dirs",
    "wl-clip-persist",
]
base: list[str] = [
    "base-devel",
    "bat-extras",
    "dust",
    "eza",
    "gocryptfs",
    "keepassxc",
    "kitty",
    "less",
    "man-pages",
    "mcfly",
    # "nwg-look",
    "partitionmanager",
    "rebuild-detector",
    "reflector",
    "ripgrep-all",
    "starship",
    "taskwarrior-tui",
    "trash-cli",
    "zsh-autocomplete",
    "zsh-completions",
    "zsh-syntax-highlighting",
    "yazi",
    "gnome-epub-thumbnailer",  # yazi
    "ouch",  # yazi
    "fzf",  # yazi
    "mpc",  # yazi
    "fd",  # yazi
    "jq",  # yazi
    "zoxide",  # yazi
]
media: list[str] = [
    # "ardour",
    # "blender",
    "cava",
    # "easyeffects",
    "gimp",
    "guvcview",
    "handbrake-cli",
    # "inkscape",
    "imv",
    "mpd",
    "mpd-mpris",
    "mpv-mpris",
    # "obs-studio",
    # "pastel",
    "playerctl",
    "realtime-privileges",
    "rmpc",
    # "showmethekey",
    "songrec",
    "wiremix",
    "yt-dlp",  # for mpv youtube playback
]
coding: list[str] = [
    # ----General----
    "git-zsh-completion",
    "github-cli",
    "git-delta",
    "inotify-tools",  # nvim
    "lazygit",
    "npm",
    "neovim-lspconfig",
    "rust",
    "uv",
    # ----Language Servers----
    "bash-language-server",
    "lua-language-server",
    "rust-analyzer",
    "tombi",
    "ty",
    "vscode-css-languageserver",
    "vscode-json-languageserver",
    "yaml-language-server",
    # ----Formatters----
    "ruff",
    "shfmt",
    "stylua",
    "yamlfmt",
    # ----Lint----
    "biome",
    "luacheck",
    "shellcheck",
    "yamllint",
    # ----Tree sitter----
    "tree-sitter-bash",
    "tree-sitter-cli",
    "tree-sitter-python",
    "tree-sitter-rust",
]
personal: list[str] = [
    "archinstall",  # noah
    "python-tomlkit",  # tuned
    "python-dbus-fast",  # loggy
    "python-gnupg",  # noah
    "python-pandas",  # weather
    "python-pydantic",  # noah
    "python-pyperclip",  # noah
    "python-systemd",  # loggy
    "python-wand",  # wallpaper script
    "translate-shell",  # GUI translator
    "qrencode",  # qr codes
    "zbar",  # qr codes
]
office: list[str] = [
    "anki",
    "python-truststore",  # Anki error message without
    "csvkit",
    "csvlens",
    "elinks",
    "isync",
    "khal",
    "khard",
    "ledger",
    "libreoffice-fresh",
    # "coin-or-mp",  # LibreOffice Calc Solver
    "msmtp",
    "neomutt",
    "notmuch",
    "pdfgrep",
    "protonmail-bridge-core",
    "python-matplotlib",
    "qalculate-qt",
    "zathura-pdf-mupdf",
    # "python-plotly",
    # "python-scipy",
    # "python-statsmodels",
]
gaming: list[str] = [
    "desmume",  # DS emulator
    # "dolphin-emu",  # Gamecube emulator
    "gnome-chess",
    "gnuchess",
    "lutris",
    "mangohud",
    "lib32-mangohud",
    "mgba-qt",  # GBA emulator
    # "mupen64plus",  # N64 emulator
    # "performous",
    # "plastic",  # NES emulator
    # "ppsspp",  # PSP emulator
    "steam",
    # "snes9x",  # SNES emulator
    "umu-launcher",
    "wine-mono",
    "wine-staging",
    "winetricks",
]
android: list[str] = [
    "kdeconnect",
    "gvfs-mtp",
    "sshfs",
    "scrcpy",
    "android-udev",
]
ios: list[str] = [
    "usbmuxd",
    "ifuse",
    "gvfs-afc",
    "gvfs-gphoto2",
]
earth: list[str] = [
    "python-gpxpy",
    "python-piexif",
    "qgis",
    "stellarium",
]
basic_server: list[str] = [
    "dbeaver",
    "jdk-openjdk",
    "mariadb",
    "python-pymysql",
]
server: list[str] = [
    "radicale",
    "termscp",
    "apache",
    "php-apcu",
    "php-gd",
    "php-imagick",
    "gvfs-nfs",
    "samba",
    "duplicity",
    "grafana",
    "netdata",
    "caddy",
    "traefik",
    "fail2ban",
    "docker",
    "tailscale",
    # "nextcloud",
    # "jellyfin-server",
    # "seerr",
    # "radarr",
    # "sonarr",
]
