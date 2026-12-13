# -*- coding: utf-8 -*-
import os

BASE = "/etc/enigma2/CiefpBackup"
WANTED_FILE = os.path.join(BASE, "wanted.txt")
PATHS_FILE = os.path.join(BASE, "search_paths.txt")
FOUND_FILE = os.path.join(BASE, "found.json")
SAVED_DIR = os.path.join(BASE, "saved")
SAVED_JSON = os.path.join(BASE, "saved.json")
BACKUPS_DIR = os.path.join(BASE, "backups")

DEFAULT_SEARCH_PATHS = [
    "/etc/enigma2/",
    "/usr/lib/enigma2/python/Plugins/Extensions/",
    "/etc/tuxbox/config/",
    "/etc/tuxbox/config/oscam-emu/",
]

DEFAULT_WANTED = [
    # --- API keys ---
    "tmdbapikey.txt",
    "omdbapikey.txt",
    "groqapikey.txt",
    "groq.key",
    "subdlapikey.txt",
    "subdl_apikey.txt",
    "opensubtitles_apikey.txt",
    "tmdb_api_key",
    "omdb_api_key",
    "api_keys.conf",
    # --- personal lists / configs ---
    "playlist.txt",
    "playlists.txt",
    "e-portals.txt",
    "e-portals-data.json",
    "portals.txt",
    "x-playlists.json",
    "config.json",
    "settings.json",
    "x-playlists.json",
    # --- oscam ---
    "oscam.server",
    "softcam.key",
    # --- misc Ciefp ---
    "ciefp_translate.conf",
    "ciefp_language.conf",
    "ciefpvibes.cfg",
    "ciefpvibes_last.txt",
    "ciefpvibes_opendir_settings.json",
    "ciefpeasysetup_status.json",
]


def ensure_structure():
    """Create base folder structure and default files if missing."""
    for d in (BASE, SAVED_DIR, BACKUPS_DIR):
        if not os.path.isdir(d):
            os.makedirs(d)
    if not os.path.isfile(WANTED_FILE):
        with open(WANTED_FILE, "w") as f:
            f.write("\n".join(DEFAULT_WANTED) + "\n")
    if not os.path.isfile(PATHS_FILE):
        with open(PATHS_FILE, "w") as f:
            f.write("\n".join(DEFAULT_SEARCH_PATHS) + "\n")


def read_lines(path):
    """Read non-empty, non-comment lines from a text file."""
    result = []
    if not os.path.isfile(path):
        return result
    try:
        with open(path, "r") as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#"):
                    result.append(line)
    except Exception:
        pass
    return result


def load_wanted():
    return read_lines(WANTED_FILE)


def load_search_paths():
    return read_lines(PATHS_FILE) or list(DEFAULT_SEARCH_PATHS)


def get_external_mount():
    """Pronalazi prvi dostupan USB ili HDD mount."""
    media_dir = "/media/"
    if not os.path.isdir(media_dir):
        return None
    
    # Prioritet dajemo standardnim imenima
    for preferred in ["usb", "hdd", "usb1", "usb2"]:
        path = os.path.join(media_dir, preferred)
        if os.path.isdir(path) and os.access(path, os.W_OK):
            return path
            
    # Ako nema standardnih, uzmi bilo šta u /media/ što nije prazno
    for item in os.listdir(media_dir):
        path = os.path.join(media_dir, item)
        if os.path.isdir(path) and os.access(path, os.W_OK):
            return path
            
    return None


def get_external_backup_path():
    """Vraća punu putanju do arhive na spoljnom uređaju."""
    mount = get_external_mount()
    if mount:
        return os.path.join(mount, "CiefpBackup_export.tar.gz")
    return None