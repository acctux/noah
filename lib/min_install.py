import shutil
import time
from pathlib import Path

from lib.datahandler import NoahConfig
from utils import copy_it, run_dmc, write_etc_file
from archinstall.lib.installer import Installer


def modify_pacman_conf(
    mnt_point: Path | None, no_extracts: list[str] | None = None, value: int = 10
) -> None:
    no_extracts_lines = ["#NoExtract"]
    if no_extracts:
        no_extracts_lines = [f"NoExtract = {item}" for item in no_extracts]
    pacman_conf = (
        (mnt_point / "etc/pacman.conf") if mnt_point else Path("/etc/pacman.conf")
    )
    with open(pacman_conf) as pacman:
        content = pacman.read().splitlines()
    i = 0
    while i < len(content):
        stripped = content[i].strip()
        if stripped.startswith("ParallelDownloads"):
            content[i] = f"ParallelDownloads = {value}"
        elif stripped in ("#Color", "Color"):
            content[i] = "Color"
            if content[i + 1] != "ILoveCandy":
                content.insert(i + 1, "ILoveCandy")
        elif stripped.startswith(("#NoExtract", "NoExtract")):
            content[i : i + 1] = no_extracts_lines
            i += len(no_extracts_lines) - 1
        elif stripped == "[chaotic-aur]":
            del content[i : i + 2]
            continue
        elif stripped == "#[multilib]":
            content[i] = "[multilib]"
            content[i + 1] = content[i + 1].strip("#")
        i += 1
    with open(pacman_conf, "w") as pacman:
        pacman.write("\n".join(content) + "\n")


def handle_reflector(mnt: Path | None, options: list[str] | None):
    if not options:
        options = [
            "--protocol https",
            "--latest 25",
            "--sort rate",
            "--number 3",
            "--save /etc/pacman.d/mirrorlist",
        ]
    if mnt:
        copy_it(Path("/etc/pacman.d/mirrorlist"), mnt / "etc/pacman.d/mirrorlist")
        write_etc_file(mnt, {"etc/xdg/reflector/reflector.conf": "\n".join(options)})
    else:
        cmd = []
        for opt in options:
            for part in opt.split():
                cmd.append(part.strip())
        run_dmc(["reflector"] + cmd)


def min_install_pre(nc: NoahConfig):
    handle_reflector(None, nc.reflector_options)
    modify_pacman_conf(None, nc.no_extracts)


def chaotic_repo(installation: Installer) -> None:
    web = "https://cdn-mirror.chaotic.cx/chaotic-aur/"
    key_id = "3056513887B78AEB"
    cmds = [
        ["pacman-key", "--init"],
        ["pacman-key", "--recv-key", key_id, "--keyserver", "keyserver.ubuntu.com"],
        ["pacman-key", "--lsign-key", key_id],
        ["pacman", "-U", "--noconfirm", f"{web}chaotic-keyring.pkg.tar.zst"],
        ["pacman", "-U", "--noconfirm", f"{web}chaotic-mirrorlist.pkg.tar.zst"],
    ]
    for cmd in cmds:
        run_dmc(cmd)
        installation.arch_chroot(" ".join(cmd))
        time.sleep(1)
    repo_config = "\n[chaotic-aur]\nInclude = /etc/pacman.d/chaotic-mirrorlist\n"
    for path in [Path("/etc/pacman.conf"), installation.target / "etc/pacman.conf"]:
        if path.exists():
            content = path.read_text()
            if "[chaotic-aur]" not in content:
                with path.open("a") as f:
                    f.write(repo_config)
    sync_cmd = ["pacman", "-Sy"]
    run_dmc(sync_cmd)
    installation.arch_chroot(" ".join(sync_cmd))


def copy_skel(mountpoint: Path, dots_git_user_repo: str):
    tmp = mountpoint / "tmp" / "tmp_skel"
    tmp.mkdir(exist_ok=True)
    git = f"https://github.com/{dots_git_user_repo}.git"
    run_dmc(["git", "clone", git, str(tmp)])
    shutil.rmtree(tmp / ".git")
    for p in tmp.iterdir():
        p.rename(p.parent / ("." + p.name))
    copy_it(tmp, mountpoint / "etc" / "skel")


def write_default_xdg_dirs(installation: Installer, xdg_dirs: dict[str, str]):
    lines = [f"{k}={v}" for k, v in xdg_dirs.items()]
    write_etc_file(
        installation.target, {"etc/xdg/user-dirs.defaults": "\n".join(lines)}
    )


def min_install_post(installation: Installer, nc: NoahConfig):
    handle_reflector(installation.target, nc.reflector_options)
    modify_pacman_conf(installation.target, nc.no_extracts)
    chaotic_repo(installation)
    if nc.dots_git_user_repo:
        copy_skel(installation.target, nc.dots_git_user_repo)
    if nc.xdg_dirs:
        write_default_xdg_dirs(installation, nc.xdg_dirs)
