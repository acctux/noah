import json
import re
import shutil
import tempfile
from pathlib import Path
from textwrap import dedent

from packages.aur import aur_pkgs

from lib.datahandler import UserService, NoahConfig, SnapperProfile
from archinstall.lib.models import Bootloader, User
from archinstall.lib.models.device import SnapshotType
from archinstall.default_profiles.profile import GreeterType
from archinstall.lib.models.application import PowerManagement, Firewall
from archinstall.lib.args import ArchConfig
from archinstall.lib.installer import Installer
from archinstall.lib.hardware import SysInfo, GfxDriver, CPUVendor
from archinstall.lib.profile.profiles_handler import profile_handler
from utils import write_etc_file, log, copy_it, modify_mkinit, run_dmc


###################################
# POST APPLICATIONS
###################################
def ufw_post(installation: Installer, ports_to_open: list[str]):
    installation.add_additional_packages("ufw-extras")
    for allowed_port in ports_to_open:
        installation.arch_chroot(f"ufw allow {allowed_port}")


def printer_post(installation: Installer):
    installation.add_additional_packages(
        [
            # "cups-browsed",
            "simple-scan",
            # "nss-mdns",
        ]
    )
    # installation.enable_service("avahi-daemon")


def tuned_post(installation: Installer):
    write_etc_file(
        mnt_point=installation.target,
        files_to_write={
            "etc/tuned/ppd.conf": dedent(
                """\
                [main]
                # The default PPD profile
                default=power-saver
                battery_detection=true
                sysfs_acpi_monitor=true

                [profiles]
                # PPD = TuneD
                power-saver=laptop-battery-powersave
                balanced=laptop-ac-powersave
                performance=balanced

                [battery]
                # PPD = TuneD
                balanced=balanced-battery
                """
            ),
        },
    )


def install_nvidia(installation: Installer, has_bat: bool):
    installation.add_additional_packages(
        ["libva-nvidia-driver", "nvidia-open", "nvidia-prime"]
    )
    nvidia_files: dict[str, str] = {
        "etc/modprobe.d/nvidia.conf": dedent(
            """\
            options nvidia NVreg_EnableS0ixPowerManagement=1 NVreg_DynamicPowerManagement=0x02
            """
        ),
        "etc/udev/rules.d/99-gpu-symlinks.rules": dedent(
            """\
            # NVIDIA GPU (01:00.0)
            KERNEL=="card*", KERNELS=="*:01:00.0", SUBSYSTEM=="drm", SUBSYSTEMS=="pci", SYMLINK+="dri/nvidia-dgpu"
            KERNEL=="renderD*", KERNELS=="*:01:00.0", SUBSYSTEM=="drm", SUBSYSTEMS=="pci", SYMLINK+="dri/nvidia-dgpu-render"
            # AMD GPU (64:00.0)
            KERNEL=="card*", KERNELS=="*:64:00.0", SUBSYSTEM=="drm", SUBSYSTEMS=="pci", SYMLINK+="dri/amd-igpu"
            KERNEL=="renderD*", KERNELS=="*:64:00.0", SUBSYSTEM=="drm", SUBSYSTEMS=="pci", SYMLINK+="dri/amd-igpu-render"
            """
        ),
    }
    write_etc_file(installation.target, nvidia_files)
    if has_bat:
        installation.enable_service("nvidia-persistenced")


def ly_post(installation: Installer) -> None:
    replacements = {
        "animation": "matrix",
        "bg": "0x00101013",
        "border_fg": "0x00D3DAE3",
        "cmatrix_fg": "0x000000FF",
        "colormix_col1": "0x0000FF00",
        "colormix_col2": "0x000000CC",
        "fg": "0x00D3DAE3",
        "numlock": "true",
        "session_log": ".cache/ly",
    }
    conf = installation.target / "etc" / "ly" / "config.ini"
    lines = conf.read_text().splitlines()
    for i, line in enumerate(lines):
        stripped = line.strip()
        for key, value in replacements.items():
            if stripped.startswith(f"{key}"):
                lines[i] = f"{key} = {value}"
                break
    conf.write_text("\n".join(lines) + "\n")


def install_logid(installation: Installer, script_d: Path):
    def k(keys):
        return f'type: "Keypress"; keys: [{", ".join(f'"{key}"' for key in keys)}];'

    def g(direction, keys):
        return (
            f'{{direction: "{direction}"; mode: "OnRelease"; action: {{{k(keys)}}};}}'
        )

    def button(cid, action):
        return f"{{cid: {hex(cid)}; action: {{{action}}};}}"

    def gest(actions_list):
        return f'type: "Gestures"; gestures: ({",".join(actions_list)});'

    buttons = [
        # Forward button
        button(0x56, k(["KEY_LEFTMETA"])),
        # Back button
        button(
            0x53,
            gest(
                [
                    g("None", ["KEY_C"]),
                    g("Right", ["KEY_G"]),
                    g("Left", ["KEY_D"]),
                    g("Up", ["KEY_F"]),
                    g("Down", ["KEY_ESC"]),
                ]
            ),
        ),
        # Gesture button
        button(0xC3, k(["KEY_LEFTMETA", "KEY_LEFTSHIFT"])),
        # Top button
        button(
            0xC4,
            gest(
                [
                    g("None", ["KEY_R"]),
                    g("Right", ["KEY_T"]),
                    g("Left", ["KEY_E"]),
                    g("Up", ["KEY_SPACE"]),
                    g("Down", ["KEY_B"]),
                ]
            ),
        ),
    ]
    installation.add_additional_packages("logiops")
    src_d = script_d / "files" / "logid"
    copy_it(src_d / "loggy.service", installation.target / "etc" / "systemd" / "system")
    copy_it(src_d / "loggy.py", installation.target / "usr" / "local" / "bin")
    write_etc_file(
        installation.target,
        {
            "etc/logid.cfg": dedent(
                f"""\
                devices: ({{
                    name: "MX Master 3S";
                    smartshift: {{on: true; threshold: 15;}};
                    hiresscroll: {{hires: true; invert: false; target: false;}};
                    dpi: 6000;
                    buttons: ({",".join(buttons)});
                }});
                """
            ),
        },
    )
    installation.enable_service("loggy")


def inst_systemd_oomd(installation: Installer):
    write_etc_file(
        mnt_point=installation.target,
        files_to_write={
            "usr/lib/systemd/oomd.conf.d/10-oomd-defaults.conf": dedent(
                """\
                [OOM]
                DefaultMemoryPressureDurationSec=20s
                """
            ),
            "usr/lib/systemd/system/system.slice.d/10-oomd-per-slice-defaults.conf": dedent(
                """\
                [Slice]
                ManagedOOMMemoryPressure=kill
                ManagedOOMMemoryPressureLimit=80%
                """
            ),
            "usr/lib/systemd/user/slice.d/10-oomd-per-slice-defaults.conf": dedent(
                """\
                [Slice]
                ManagedOOMMemoryPressure=kill
                ManagedOOMMemoryPressureLimit=80%
                """
            ),
        },
    )
    installation.enable_service("systemd-oomd")


def powertop_inst(installation: Installer):
    installation.add_additional_packages("powertop")
    write_etc_file(
        installation.target,
        {
            "etc/systemd/system/powertop.service": dedent(
                """\
                [Unit]
                Description=Powertop tunings

                [Service]
                Type=oneshot
                ExecStartPre=/usr/bin/sleep 2
                ExecStart=/usr/bin/powertop --auto-tune

                [Install]
                WantedBy=multi-user.target sleep.target
                """
            ),
        },
    )
    installation.enable_service("powertop")


def install_icons(installation: Installer):
    git = "https://github.com/vinceliuice/WhiteSur-icon-theme.git"
    installation.arch_chroot(f"git clone {git}")
    installation.arch_chroot("bash ./WhiteSur-icon-theme/install.sh")
    installation.arch_chroot("rm -rf ./WhiteSur-icon-theme")
    icon_path = installation.target / "usr/share/icons"
    white_sur_light = icon_path / "WhiteSur-light"
    if white_sur_light.exists():
        shutil.rmtree(white_sur_light)
        log.info(f"Removed {white_sur_light}")
    themes_to_modify = []
    for folder in icon_path.iterdir():
        if folder.is_dir() and ("-dark" in folder.name or "WhiteSur" in folder.name):
            themes_to_modify.append(folder)
    for theme_dir in themes_to_modify:
        for svg_file in theme_dir.rglob("*.svg"):
            if svg_file.is_file():
                text = svg_file.read_text()
                if "#ffffff" in text:
                    svg_file.write_text(text.replace("#ffffff", "#F4F5F6"))
                    log.info(f"Modified {svg_file}")


def install_sweet_theme(installation: Installer, users: list[User]) -> None:
    repo = "https://github.com/EliverLara/Sweet.git"
    branch = "Ambar-Blue-Dark"
    theme_name = "Sweet-Ambar-Blue-Dark"
    theme_dir = installation.target / "usr" / "share" / "themes" / theme_name
    system_gtk_dir = Path("/usr/share/themes") / theme_name / "gtk-4.0"

    items_to_copy = [
        ("assets", theme_dir / "assets"),
        ("gnome-shell", theme_dir / "gnome-shell"),
        ("gtk-2.0", theme_dir / "gtk-2.0"),
        ("gtk-3.0", theme_dir / "gtk-3.0"),
        ("gtk-4.0", theme_dir / "gtk-4.0"),
        ("kde", theme_dir / "kde"),
        ("index.theme", theme_dir / "index.theme"),
        (
            "kde/colorschemes/Sweet.colors",
            installation.target / "usr" / "share" / "color-schemes" / "Sweet.colors",
        ),
    ]

    with tempfile.TemporaryDirectory() as tmp:
        checkout = Path(tmp) / "Sweet"
        run_dmc(
            ["git", "clone", "--depth", "1", "--branch", branch, repo, str(checkout)],
            check=True,
        )
        shutil.rmtree(checkout / ".git", ignore_errors=True)

        for source_rel, dest in items_to_copy:
            copy_it(checkout / source_rel, dest)

    for user in users:
        config_dir = (
            installation.target / "home" / user.username / ".config" / "gtk-4.0"
        )
        config_dir.mkdir(parents=True, exist_ok=True)
        for filename in ("gtk.css", "gtk-dark.css"):
            link = config_dir / filename
            if link.is_symlink() or link.is_file():
                link.unlink()
            link.symlink_to(system_gtk_dir / filename)

    log.info(f"Installed Sweet theme at {theme_dir}")


def install_firedragon_psd(installation: Installer) -> None:
    psd_dir = installation.target / "usr" / "share" / "psd"
    source = psd_dir / "contrib" / "floorp"
    destination = psd_dir / "browsers" / "firedragon"

    if not source.is_file():
        log.warning(f"PSD Floorp definition not found: {source}")
        return

    content = source.read_text()
    destination.write_text(content.replace(".floorp", ".config/firedragon"))
    log.info(f"Installed FireDragon PSD definition at {destination}")


def set_extensions(mnt_point: Path, browser: str) -> None:
    """Set Firefox extensions from a list of extension IDs."""
    extension_ids: list[str] = [
        "return-youtube-dislikes",
        "leechblock-ng",
        "proton-pass",
        "firefox-color",
        "darkreader",
        "flagfox",
        "ublock-origin",
    ]
    new_install = [
        f"https://addons.mozilla.org/firefox/downloads/latest/{ext}/latest.xpi"
        for ext in extension_ids
    ]
    file_path = mnt_point / "usr" / "lib" / browser / "distribution" / "policies.json"
    data = {}
    if file_path.exists():
        try:
            data = json.loads(file_path.read_text())
        except json.JSONDecodeError:
            log.warning(f"Corrupt JSON in {file_path}, resetting.")
    policies = data.setdefault("policies", {})
    extensions = policies.setdefault("Extensions", {})
    extensions["Install"] = new_install
    file_path.parent.mkdir(parents=True, exist_ok=True)
    file_path.write_text(json.dumps(data, indent=2))
    log.info(f"'Extensions.Install' for {browser} has been overwritten.")


def sysinfo_file_copy(installation: Installer, script_dir: Path) -> None:
    for dir_name in ["etc", "usr"]:
        copy_it(script_dir / dir_name, installation.target / dir_name)
    installation.enable_service("sysinfo")


def kde_fuse_and_nss(mnt_point: Path) -> None:
    def update_config(file_path: Path, match: str, new_line: str) -> None:
        lines = file_path.read_text().splitlines()
        for i, line in enumerate(lines):
            if line.lstrip().startswith(match):
                lines[i] = new_line
                break
        file_path.write_text("\n".join(lines) + "\n")

    update_config(mnt_point / "etc/fuse.conf", "#user_allow_other", "user_allow_other")
    update_config(
        mnt_point / "etc/nsswitch.conf",
        "hosts:",
        "hosts: mymachines mdns_minimal [NOTFOUND=return] resolve [!UNAVAIL=return] files myhostname dns",
    )
    kde_autostart = (
        mnt_point / "etc" / "xdg" / "autostart" / "org.kde.kdeconnect.daemon.desktop"
    )
    kde_autostart.unlink()


###################################
# FILES
###################################
network_files: dict[str, str] = {
    "etc/iwd/main.conf": dedent(
        """\
        [Network]
        NameResolvingService=resolvconf
        """
    ),
    "etc/systemd/system/iwd.service.d/50-resolvconf.conf": dedent(
        """\
        [Service]
        RuntimeDirectory=resolvconf
        ReadWritePaths=/etc/resolv.conf
        """
    ),
    "etc/systemd/network/20-usb-tether.network": dedent(
        """\
        [Match]
        Name=enp*

        [Network]
        DHCP=yes

        [DHCPv4]
        RouteMetric=100
        """
    ),
    "etc/resolvconf.conf": dedent(
        """\
        resolv_conf=/etc/resolv.conf
        name_servers="::1 127.0.0.1"
        resolv_conf_options="edns0 trust-ad"
        """
    ),
    "etc/NetworkManager/conf.d/rc-manager.conf": dedent(
        """\
        [main]
        rc-manager=resolvconf
        """
    ),
    "etc/named.conf": dedent(
        """\
        tls cloudflare {
            remote-hostname "one.one.one.one";
        };
        options {
            directory "/var/named";
            listen-on { 127.0.0.1; };
            listen-on-v6 { ::1; };
            allow-recursion {
                127.0.0.1;
                ::1;
            };
            forward only;
            forwarders port 853 tls cloudflare {
                1.1.1.1;
                1.0.0.1;
                2606:4700:4700::1111;
                2606:4700:4700::1001;
            };
            dnssec-validation auto;
        };
        """
    ),
}
etc_files_to_write: dict[str, str] = {
    "etc/sysctl.d/99-sysctl.conf": dedent(
        """\
        vm.max_map_count = 2147483642
        # Disable NMI watchdog
        kernel.nmi_watchdog = 0
        # To hide any kernel messages from the console
        kernel.printk = 3 3 3 3
        # Restricting access to kernel pointers in the proc filesystem
        kernel.kptr_restrict = 2
        # May help prevent losing packets
        net.core.netdev_max_backlog = 4096
        """
    ),
    "etc/conf.d/pacman-contrib": 'PACCACHE_ARGS="-k2"\n',
    "etc/systemd/journald.conf.d/00-journal-size.conf": dedent(
        """\
        [Journal]
        SystemMaxUse=50M
        """
    ),
    "etc/udev/rules.d/99-thunderbolt.rules": dedent(
        """\
        ACTION=="add", SUBSYSTEM=="thunderbolt", ATTR{authorized}=="0", ATTR{authorized}="1"
        """
    ),
}


def cpu_blacklist(installation: Installer, sys_info: SysInfo):
    if sys_info.cpu_vendor() == CPUVendor.AMD:
        cpu_blacklist = {"etc/modprobe.d/blacklist.conf": "blacklist sp5100_tco"}
    else:
        cpu_blacklist = {"etc/modprobe.d/blacklist.conf": "blacklist iTCO_wdt"}
    write_etc_file(installation.target, cpu_blacklist)


###################################
# USR_SVC
###################################
def hide_apps(installation: Installer, user: str, apps_to_hide: list[str]):
    for app in apps_to_hide:
        file_p = f"home/{user}/.local/share/applications/{app}.desktop"
        (installation.target / file_p).write_text("[Desktop Entry]\nNoDisplay=true\n")


def create_automount(installation: Installer, users: list[User]):
    etc_file = {
        "etc/polkit-1/rules.d/49-rules.rules": dedent(
            """\
            polkit.addRule(function(action, subject) {
                if (
                    subject.isInGroup("storage") &&
                    (
                        action.id == "org.freedesktop.udisks2.filesystem-mount" ||
                        action.id == "org.freedesktop.udisks2.filesystem-mount-system" ||
                        action.id == "org.freedesktop.udisks2.encrypted-unlock" ||
                        action.id == "org.freedesktop.udisks2.encrypted-unlock-system"
                    )
                ) {
                    return polkit.Result.YES;
                }
                if (
                    action.id === "org.kde.kpmcore.externalcommand.init" &&
                    subject.isInGroup("wheel")
                ) {
                    return polkit.Result.YES;
                }
            });
            """
        )
    }
    write_etc_file(installation.target, etc_file)
    for user in users:
        installation.arch_chroot(f"usermod -aG storage {user.username}")


def enable_user_serv(installation: Installer, unit: UserService, username: str) -> None:
    sources = unit.get_source_paths(username)
    targets = unit.get_target_paths(username)
    for src, tgt in zip(sources, targets):
        installation.arch_chroot(f"mkdir -p {tgt.parent}", username)
        installation.arch_chroot(f"ln -sfn {src} {tgt}", username)
        log.info("Enabled service: %s -> %s", src, tgt)


def user_service(
    installation: Installer,
    user: str,
    terminal: str,
    current_script_dir: Path,
    user_script="user_setup.py",
) -> None:
    if terminal.strip().lower() == "kitty":
        terminal = "kitty --hold"
    if terminal.strip().lower() == "alacritty":
        terminal = "alacritty -e"
    user_script_dir = f"home/{user}/{current_script_dir.name}"
    run_script = f"/{user_script_dir}/{user_script}"
    content = dedent(
        f"""\
        [Unit]
        Description=Open {terminal} {run_script} on login
        After=graphical-session.target

        [Service]
        Type=oneshot
        ExecStartPre=/usr/bin/sleep 5
        ExecStart=/usr/bin/{terminal} python {run_script}
        Restart=no

        [Install]
        WantedBy=graphical-session.target
        """
    )
    dir_path = f"home/{user}/.config/systemd/user"
    name = f"{user_script.rsplit('.', 1)[0]}.service"
    copy_it(current_script_dir, (installation.target / user_script_dir))
    (installation.target / dir_path / name).write_text(content)
    installation.arch_chroot(f"chown {user}:{user} /{dir_path}/{name}")
    unit = UserService(
        source=f"/{dir_path}",
        target="graphical-session",
        services=[name],
    )
    enable_user_serv(installation, unit, user)


def mpd_tmpfiles(installation: Installer, user: str) -> None:
    cache = f"home/{user}/.cache/"
    dir_path = installation.target / cache / "mpd" / "playlists"
    dir_path.mkdir(parents=True, exist_ok=True)
    dir_path.chmod(0o755)


def aur_and_remove_root(
    installation: Installer,
    users: list[User],
    aur_install_pkgs: list[str],
    sudo_default: list[str] | None = None,
) -> None:
    def write_sudoers(user_name: str, no_pass: bool) -> None:
        pword_require = "ALL"
        if no_pass:
            pword_require = "NOPASSWD:ALL"
        write_data = [f"{user_name} ALL=(ALL:ALL) {pword_require}"]
        if sudo_default:
            for line in sudo_default:
                write_data.extend(f"Defaults    {line}")
        sudoers_file = installation.target / f"etc/sudoers.d/00_{user_name}"
        sudoers_file.write_text("\n".join(write_data))

    sudo_user = ""
    for user in users:
        if user.sudo:
            sudo_user = user.username
        else:
            for g in user.groups:
                if g == "wheel":
                    sudo_user = user.username
    if sudo_user:
        if aur_install_pkgs:
            write_sudoers(sudo_user, no_pass=True)
            log.info(f"Removed pass requirement for {sudo_user}")
            installation.arch_chroot(
                cmd=f"paru -S --noconfirm --needed {' '.join(aur_install_pkgs)}",
                run_as=sudo_user,
            )
        installation.arch_chroot("sudo passwd -dl root", run_as=sudo_user)
        write_etc_file(
            mnt_point=installation.target,
            files_to_write={
                "etc/ssh/sshd_config.d/20-deny_root.conf": "PermitRootLogin no\n"
            },
        )
        write_sudoers(sudo_user, no_pass=False)
        log.info(f"Created pass requirement for {sudo_user}")


def auto_add_user_groups(
    installation: Installer,
    username: str,
    base_pkgs: list[str],
) -> None:
    pkg_groups = {
        "realtime-privileges": "realtime",
        "android-udev": "adbusers",
        "scrcpy": "adbusers",
        "gnome-logs": "adm",
    }
    groups = []
    for pkg, group in pkg_groups.items():
        if pkg in base_pkgs and group not in groups:
            groups.append(group)
    if not groups:
        return
    group_str = groups[0] if len(groups) == 1 else ",".join(groups)
    installation.arch_chroot(f"usermod -aG {group_str} {username}")


###################################
# 1. LIMINE CONFIGURATION
###################################
def set_boot_default(mountpoint: Path) -> None:
    limine_conf = mountpoint / "boot" / "limine.conf"
    if not limine_conf.exists():
        log.warning(f"Limine configuration file not found at {limine_conf}")
        return
    new_lines = []
    for line in limine_conf.read_text().splitlines():
        if line.strip().startswith("timeout:"):
            new_lines.extend(["timeout: 1", "remember_last_entry: yes"])
            continue
        new_lines.append(line)
        if line.strip() == "### Theme":
            theme = [
                "interface_branding:",
                "term_palette: 21222c;ff5555;00ff99;f1fa8c;0072ff;ff79c6;33ccff;bfbfbf",
                "term_palette_bright: 4d4d4d;ff6e6e;10b981;ffffa5;a5b4fc;ff92df;a4ffff;ffffff",
                "term_background: 101013",
                "term_foreground: f4f5f6",
                "term_background_bright: 4d4d4d",
                "term_foreground_bright: white",
                "interface_branding_color: 0072ff",
                "interface_help_color: 0072ff",
                "interface_help_color_bright: a5b4fc",
            ]
            new_lines.extend(theme)
    limine_conf.write_text("\n".join(new_lines) + "\n", encoding="utf-8")
    log.info(f"Updated config parameters inside {limine_conf}")


def set_etc_default(mnt: Path) -> None:
    default_limine = mnt / "etc" / "default" / "limine"
    copy_it(mnt / "etc" / "limine-entry-tool.conf", default_limine)
    content = default_limine.read_text().splitlines()
    for i, line in enumerate(content):
        if line.strip().startswith("#TARGET_OS_NAME"):
            content[i] = "TARGET_OS_NAME='Arch Linux'"
            break
    default_limine.write_text("\n".join(content) + "\n")


def write_limine_opt(
    installation: Installer, filename: str, kernel_params: str, mkinit: bool = True
) -> None:
    """Writes a kernel command line option to limine-entry-tool configuration."""
    output_dir = installation.target / "etc" / "limine-entry-tool.d"
    output_dir.mkdir(parents=True, exist_ok=True)
    target_file = output_dir / f"{filename}.conf"
    target_file.write_text(f"KERNEL_CMDLINE[default]+={kernel_params}\n")
    log.info(f"Wrote extra option '{kernel_params}' to {target_file}")
    if mkinit:
        installation.arch_chroot("limine-mkinitcpio")


def set_default_cmdline(installation: Installer) -> None:
    limine_conf = installation.target / "boot" / "EFI" / "arch-limine" / "limine.conf"
    if not limine_conf.exists():
        log.warning(f"Limine configuration file not found at {limine_conf}")
        cmdline = ""
    for line in limine_conf.read_text().splitlines():
        line = line.strip()
        if line.startswith("cmdline:"):
            cmdline = line.split(":", 1)[1].strip()
            log.info(f"Retrieved cmdline: {cmdline}")
    write_limine_opt(installation, "original_flags", cmdline, mkinit=True)


def limine_post(installation: Installer) -> None:
    installation.add_additional_packages("limine-mkinitcpio-hook")
    set_boot_default(installation.target)
    set_etc_default(installation.target)
    set_default_cmdline(installation)


###################################
# SNAPPER
###################################
def update_existing_snapper_files(target_root: Path, profile: SnapperProfile) -> None:
    path = target_root / "etc" / "snapper" / "configs" / profile.name
    if not path.exists():
        return
    updates = profile.to_config_dict()
    keys_pattern = "|".join(map(re.escape, updates.keys()))
    pattern = re.compile(rf"^(\s*)({keys_pattern})=")
    lines = path.read_text(encoding="utf-8").splitlines()
    new_lines = []
    for line in lines:
        if match := pattern.match(line):
            leading_whitespace, key = match.groups()
            new_lines.append(f'{leading_whitespace}{key}="{updates[key]}"')
        else:
            new_lines.append(line)
    path.write_text("\n".join(new_lines) + "\n", encoding="utf-8")


###################################
# 2. SUBSYSTEM MODULES
###################################
def inst_apparmor(installation: Installer) -> None:
    installation.add_additional_packages(["apparmor", "apparmor.d-git"])
    write_limine_opt(
        installation,
        "apparmor",
        "lsm=landlock,lockdown,yama,integrity,apparmor,bpf",
        False,
    )
    write_etc_file(
        mnt_point=installation.target,
        files_to_write={
            "etc/apparmor/parser.conf": dedent(
                """\
                write-cache
                cache-loc /etc/apparmor/earlypolicy
                """
            )
        },
    )
    installation.enable_service("apparmor")


###################################
# MAIN NOAH
###################################
def noah_install(
    installation: Installer, config: ArchConfig, nc: NoahConfig, script_d: Path
) -> None:
    if config.profile_config and config.profile_config.greeter == GreeterType.Ly:
        ly_post(installation)
    sys_info = SysInfo()
    if sys_info.has_amd_graphics():
        if (
            config.profile_config
            and config.profile_config.gfx_driver == GfxDriver.AmdOpenSource
        ):
            return
        profile_handler.install_gfx_driver(installation, GfxDriver.AmdOpenSource)
    if sys_info.has_nvidia_graphics():
        install_nvidia(installation, sys_info.has_battery())
    cpu_blacklist(installation, sys_info)

    if config.swap and config.swap.enabled:
        write_etc_file(
            installation.target,
            files_to_write={
                "etc/systemd/zram-generator.conf": dedent(
                    """\
                    [zram0]
                    zram-size = min(ram / 2, 8192)
                    compression-algorithm = zstd
                    """
                ),
                "etc/sysctl.d/99-zram.conf": dedent(
                    """\
                    vm.swappiness = 180
                    vm.watermark_boost_factor = 0
                    vm.watermark_scale_factor = 125
                    vm.page-cluster = 0
                    vm.dirty_writeback_centisecs = 1500
                    """
                ),
            },
        )

    if app_conf := config.app_config:
        if (
            app_conf.power_management_config
            and app_conf.power_management_config.power_management
            == PowerManagement.TUNED
        ):
            tuned_post(installation)
        if (
            app_conf.firewall_config
            and app_conf.firewall_config.firewall == Firewall.UFW
        ):
            ufw_post(installation, ["KDEConnect", "Deluge", "51820/udp"])
        if app_conf.print_service_config and app_conf.print_service_config.enabled:
            printer_post(installation)

    snapper = False
    if disk_conf := config.disk_config:
        if disk_conf.has_default_btrfs_vols():
            installation.enable_service(
                ["btrfs-scrub@-.timer", "btrfs-scrub@home.timer"]
            )

        if (
            disk_conf.btrfs_options
            and disk_conf.btrfs_options.snapshot_config
            and disk_conf.btrfs_options.snapshot_config.snapshot_type
            == SnapshotType.Snapper
        ):
            snapper = True
            if nc.snapper_config:
                for snap_prof in nc.snapper_config.profiles:
                    update_existing_snapper_files(installation.target, snap_prof)
    if (
        config.bootloader_config
        and config.bootloader_config.bootloader == Bootloader.Limine
        and not config.bootloader_config.uki
    ):
        limine_post(installation)
        inst_apparmor(installation)
        if snapper:
            installation.add_additional_packages("limine-snapper-sync")
            modify_mkinit(
                installation.target, "btrfs-overlayfs", after_hook="filesystems"
            )
        log.info("Refreshing limine-mkinitcpio hooks.")
        installation.arch_chroot("limine-mkinitcpio")

    write_etc_file(installation.target, network_files)
    write_etc_file(installation.target, etc_files_to_write)
    kde_fuse_and_nss(installation.target)
    inst_systemd_oomd(installation)
    powertop_inst(installation)
    sysinfo_file_copy(installation, script_d)
    install_icons(installation)
    if nc.logitech_mouse:
        install_logid(installation, script_d)
    if nc.firefox_browser:
        set_extensions(installation.target, nc.firefox_browser)
        if nc.firefox_browser == "firedragon":
            install_firedragon_psd(installation)

    if config.auth_config and config.auth_config.users:
        users = config.auth_config.users
        aur_and_remove_root(installation, users, aur_pkgs, nc.sudo_defaults)
        create_automount(installation, users)
        install_sweet_theme(installation, users)
        for user in users:
            name = user.username
            if nc.copy_config:
                nc.copy_config.copy_root_to_mnt(installation.target, name)
            auto_add_user_groups(installation, name, config.packages)
            installation.arch_chroot("xdg-user-dirs-update", name)
            if nc.apps_to_hide:
                hide_apps(installation, name, nc.apps_to_hide)
            user_service(installation, name, nc.terminal, script_d)
            mpd_tmpfiles(installation, name)
            if nc.user_services_config and nc.user_services_config.services:
                for serv in nc.user_services_config.services:
                    enable_user_serv(installation, serv, name)
            installation.arch_chroot(f"chown -R {name}:{name} /home/{name}")
        installation.arch_chroot("chown -R root:root /usr/lib/systemd/user")

    if nc.disable_svcs:
        installation.disable_service(nc.disable_svcs)
    if nc.mask_svcs:
        for srv in nc.mask_svcs:
            installation.arch_chroot(f"systemctl mask {srv}")
