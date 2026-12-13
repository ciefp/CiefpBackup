# -*- coding: utf-8 -*-
import os
import json
import fnmatch
import hashlib
import tarfile
import time
import shutil
import re
from .manifest import (
    FOUND_FILE, SAVED_DIR, SAVED_JSON, BACKUPS_DIR,
    load_wanted, load_search_paths
)

SKIP_DIRS = {"__pycache__", ".git", "backups", "saved", ".cache"}
SKIP_EXT = (".pyc", ".pyo", ".log", ".bak", ".tmp", ".swp")
MAX_DEPTH = 4

# Regex koji prepoznaje linije sa ključevima u settings fajlu
API_KEY_PATTERN = re.compile(r'^(config\.[a-zA-Z0-9_.]+\.(api_key|apikey|groq_api_key|tmdb_api_key|omdb_api_key|subdl_api_key|key|token))=.*', re.IGNORECASE)

def _is_skipped(name):
    if name in SKIP_DIRS:
        return True
    return name.endswith(SKIP_EXT)

def _match(name, patterns):
    for p in patterns:
        if p.startswith("/"):
            continue
        if fnmatch.fnmatch(name, p):
            return True
    return False

def _is_settings_file(path):
    return os.path.basename(path) == "settings" and os.path.dirname(path) == "/etc/enigma2"

def _extract_api_keys_from_settings(path):
    """Izvlači samo linije sa API ključevima iz settings fajla."""
    keys = []
    if not os.path.isfile(path):
        return keys
    try:
        with open(path, "r") as f:
            for line in f:
                if API_KEY_PATTERN.match(line.strip()):
                    keys.append(line.strip())
    except Exception:
        pass
    return keys


def _clean_api_keys_from_settings(path):
    """Briše sve linije sa API ključevima iz settings fajla."""
    if not os.path.isfile(path):
        return False

    # Napravi backup celog fajla pre čišćenja
    shutil.copy2(path, path + ".bak_clean")

    temp_path = path + ".tmp_clean"

    # Reči koje ukazuju na to da je linija ključ
    key_words = ["api_key", "apikey", "token", "secret", "password"]

    try:
        with open(path, "r") as f_in, open(temp_path, "w") as f_out:
            for line in f_in:
                line_lower = line.lower()
                # Proveravamo da li linija sadrži neku od ključnih reči
                if any(word in line_lower for word in key_words):
                    # Ako sadrži, preskačemo je (ne upisujemo je u novi fajl)
                    continue
                f_out.write(line)

        os.remove(path)
        os.rename(temp_path, path)
        return True
    except Exception:
        if os.path.exists(temp_path):
            os.remove(temp_path)
        return False

def discover(progress_cb=None):
    """Walk search paths, match wanted names, return list of matches."""
    wanted = load_wanted()
    paths = load_search_paths()
    exact = [w for w in wanted if not w.startswith("/") and "*" not in w]
    globs = [w for w in wanted if "*" in w]
    absolutes = [w for w in wanted if w.startswith("/")]

    matches = []
    seen = set()

    def add(path):
        if path in seen:
            return
        if not os.path.isfile(path):
            return
        seen.add(path)
        try:
            st = os.stat(path)
            matches.append({
                "name": os.path.basename(path),
                "path": path,
                "size": st.st_size,
                "mtime": time.strftime("%Y-%m-%dT%H:%M:%S",
                                       time.localtime(st.st_mtime)),
            })
        except Exception:
            pass

    for p in absolutes:
        add(p)

    for root_path in paths:
        if not os.path.isdir(root_path):
            continue
        base_depth = root_path.rstrip("/").count("/")
        for root, dirs, files in os.walk(root_path):
            depth = root.count("/") - base_depth
            if depth > MAX_DEPTH:
                dirs[:] = []
                continue
            dirs[:] = [d for d in dirs if not _is_skipped(d)]
            for fname in files:
                if _is_skipped(fname):
                    continue
                if fname in exact or _match(fname, globs):
                    add(os.path.join(root, fname))
            if progress_cb:
                progress_cb(root)

    matches.sort(key=lambda m: (m["name"], m["path"]))
    save_found(matches)
    return matches

def save_found(matches):
    data = {
        "scanned_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "matches": matches,
    }
    try:
        with open(FOUND_FILE, "w") as f:
            json.dump(data, f, indent=2)
    except Exception:
        pass

def load_found():
    if not os.path.isfile(FOUND_FILE):
        return []
    try:
        with open(FOUND_FILE, "r") as f:
            data = json.load(f)
        return data.get("matches", [])
    except Exception:
        return []

def _hash_path(path):
    return hashlib.md5(path.encode("utf-8")).hexdigest()[:12]

def load_saved():
    if not os.path.isfile(SAVED_JSON):
        return []
    try:
        with open(SAVED_JSON, "r") as f:
            return json.load(f).get("items", [])
    except Exception:
        return []

def save_saved(items):
    try:
        with open(SAVED_JSON, "w") as f:
            json.dump({"items": items}, f, indent=2)
    except Exception:
        pass

def backup_file(path):
    """Copy a file into saved/ and register it in saved.json."""
    if not os.path.isfile(path):
        return None
        
    h = _hash_path(path)
    name = os.path.basename(path)
    target = os.path.join(SAVED_DIR, "%s__%s.bak" % (name, h))
    
    try:
        # Uvek čuvamo kompletan fajl, čak i ako je settings
        shutil.copy2(path, target)
    except Exception:
        return None
        
    items = load_saved()
    items = [i for i in items if i["original"] != path]
    items.append({
        "name": name,
        "original": path,
        "backup": target,
        "saved_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
    })
    save_saved(items)
    return target

def snapshot_predelete(paths):
    """Tar.gz archive of files about to be deleted."""
    if not paths:
        return None
    ts = time.strftime("%Y%m%d_%H%M%S")
    archive = os.path.join(BACKUPS_DIR, "predelete_%s.tar.gz" % ts)
    try:
        with tarfile.open(archive, "w:gz") as tar:
            for p in paths:
                if os.path.isfile(p):
                    tar.add(p, arcname=p.lstrip("/"))
        return archive
    except Exception:
        return None

def delete_files(paths):
    """Delete files (with pre-snapshot). Returns list of deleted paths."""
    if not paths:
        return []
    snapshot_predelete(paths)
    deleted = []
    for p in paths:
        if _is_settings_file(p):
            # Za settings fajl, brišemo samo ključeve
            if _clean_api_keys_from_settings(p):
                deleted.append(p)
        else:
            try:
                if os.path.isfile(p):
                    os.remove(p)
                    deleted.append(p)
            except Exception:
                pass
    return deleted

def restore_item(item):
    """Restore one saved item to its original path.
    Returns (ok, message)."""
    original = item.get("original", "")
    backup = item.get("backup", "")
    
    if not os.path.isfile(backup):
        return False, "backup missing"
        
    folder = os.path.dirname(original)
    if not os.path.isdir(folder):
        return False, "folder not found"
        
    # Za settings fajl, pravimo sigurnosnu kopiju trenutnog pre prepisivanja
    if _is_settings_file(original):
        try:
            if os.path.isfile(original):
                shutil.copy2(original, original + ".bak_restore")
            shutil.copy2(backup, original)
            return True, "ok (full overwrite)"
        except Exception as e:
            return False, str(e)
            
    # Standardno kopiranje za ostale fajlove
    try:
        shutil.copy2(backup, original)
        return True, "ok"
    except Exception as e:
        return False, str(e)

def remove_saved(item):
    """Remove a saved backup entry."""
    try:
        if os.path.isfile(item.get("backup", "")):
            os.remove(item["backup"])
    except Exception:
        pass
    items = [i for i in load_saved() if i["original"] != item.get("original")]
    save_saved(items)