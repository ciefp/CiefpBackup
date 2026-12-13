# -*- coding: utf-8 -*-
"""High-level backup helpers (used by UI)."""
import os
import time
import tarfile
import shutil
from .manifest import (
    BASE, BACKUPS_DIR, SAVED_DIR, SAVED_JSON, 
    get_external_backup_path, get_external_mount
)
from . import discovery


def backup_all_to_tar():
    """Tar the whole CiefpBackup folder (except backups/ itself)."""
    ts = time.strftime("%Y%m%d_%H%M%S")
    archive = os.path.join(BACKUPS_DIR, "ciefpbackup_%s.tar.gz" % ts)
    try:
        with tarfile.open(archive, "w:gz") as tar:
            for root, dirs, files in os.walk(BASE):
                if os.path.abspath(root).startswith(os.path.abspath(BACKUPS_DIR)):
                    continue
                for f in files:
                    full = os.path.join(root, f)
                    arc = os.path.relpath(full, BASE)
                    tar.add(full, arcname=arc)
        return archive
    except Exception:
        return None


def save_selected(matches):
    """Save a list of match dicts. Returns count saved."""
    n = 0
    for m in matches:
        if discovery.backup_file(m["path"]):
            n += 1
    return n


def delete_selected(matches):
    paths = [m["path"] for m in matches]
    return discovery.delete_files(paths)


def export_to_external():
    """Pravimo arhivu i prebacujemo je na USB/HDD."""
    ext_path = get_external_backup_path()
    if not ext_path:
        return False, "No USB or HDD found or writable."
        
    ts = time.strftime("%Y%m%d_%H%M%S")
    temp_archive = os.path.join(BACKUPS_DIR, "export_%s.tar.gz" % ts)
    
    try:
        # Pravimo arhivu samo od saved/ i saved.json
        with tarfile.open(temp_archive, "w:gz") as tar:
            tar.add(SAVED_DIR, arcname="saved")
            if os.path.isfile(SAVED_JSON):
                tar.add(SAVED_JSON, arcname="saved.json")
                
        # Kopiramo na spoljni uređaj
        shutil.copy2(temp_archive, ext_path)
        
        # Brišemo privremenu arhivu
        os.remove(temp_archive)
        
        return True, ext_path
    except Exception as e:
        return False, str(e)


def import_from_external():
    """Uvozimo arhivu sa USB/HDD i zamenjujemo trenutne podatke."""
    ext_path = get_external_backup_path()
    if not ext_path or not os.path.isfile(ext_path):
        return False, "Backup file not found on USB/HDD."
        
    try:
        # Pravimo sigurnosnu kopiju trenutnog stanja pre uvoza
        ts = time.strftime("%Y%m%d_%H%M%S")
        local_backup = os.path.join(BACKUPS_DIR, "preimport_%s.tar.gz" % ts)
        with tarfile.open(local_backup, "w:gz") as tar:
            tar.add(SAVED_DIR, arcname="saved")
            if os.path.isfile(SAVED_JSON):
                tar.add(SAVED_JSON, arcname="saved.json")
                
        # Raspakujemo arhivu sa USB-a preko trenutnih fajlova
        with tarfile.open(ext_path, "r:gz") as tar:
            tar.extractall(path=BASE)
            
        return True, "Imported successfully."
    except Exception as e:
        return False, str(e)