# -*- coding: utf-8 -*-
"""High-level restore helpers."""
import os
import traceback
from . import discovery

def restore_selected(items):
    """Restore a list of saved items.
    Returns (ok_count, skipped_list)."""
    ok = 0
    skipped = []
    
    log_path = "/tmp/ciefpbackup_restore.log"
    try:
        with open(log_path, "a") as f:
            f.write("\n--- RESTORE STARTED ---\n")
            f.write("Items to restore: %d\n" % len(items))
    except Exception:
        pass

    for it in items:
        try:
            success, msg = discovery.restore_item(it)
            if success:
                ok += 1
            else:
                skipped.append((it.get("name", "?"), msg))
                with open(log_path, "a") as f:
                    f.write("FAILED: %s -> %s\n" % (it.get("name", "?"), msg))
        except Exception as e:
            skipped.append((it.get("name", "?"), str(e)))
            with open(log_path, "a") as f:
                f.write("EXCEPTION: %s -> %s\n" % (it.get("name", "?"), str(e)))
                traceback.print_exc(file=f)
                
    with open(log_path, "a") as f:
        f.write("--- RESTORE FINISHED (OK: %d, SKIPPED: %d) ---\n" % (ok, len(skipped)))
        
    return ok, skipped