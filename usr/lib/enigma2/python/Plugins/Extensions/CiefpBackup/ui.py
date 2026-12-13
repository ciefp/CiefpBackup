# -*- coding: utf-8 -*-
import os
from Screens.Screen import Screen
from Screens.MessageBox import MessageBox
from Screens.ChoiceBox import ChoiceBox
from Screens.VirtualKeyBoard import VirtualKeyBoard
from Components.ActionMap import ActionMap
from Components.Label import Label
from Components.MenuList import MenuList
from Components.Pixmap import Pixmap
from enigma import eTimer, getDesktop
from . import discovery, backup, restore
from .manifest import (
    ensure_structure, load_wanted, WANTED_FILE, PATHS_FILE
)

BG = "#011a2e"
POSTER_PATH = "/usr/lib/enigma2/python/Plugins/Extensions/CiefpBackup/poster.png"

# ---------------------------------------------------------------- main
class CiefpBackupMain(Screen):
    skin = """
    <screen name="CiefpBackupMain" position="0,0" size="1920,1080"
            backgroundColor="#011a2e" flags="wfNoBorder" title="CiefpBackup">
        <widget name="title" position="80,40" size="1760,60"
                font="Regular;40" foregroundColor="#ffffff"
                backgroundColor="#011a2e" halign="left" text="CiefpBackup"/>
        <widget name="status" position="80,120" size="1760,40"
                font="Regular;24" foregroundColor="#88ccff"
                backgroundColor="#011a2e" halign="left"/>
        <widget name="hint" position="80,160" size="1760,40"
                font="Regular;22" foregroundColor="#88ccff"
                backgroundColor="#011a2e" halign="left"/>
        <widget name="menu" position="80,200" size="1200,760"
                font="Regular;26" itemHeight="35" scrollbarMode="showOnDemand"
                foregroundColor="#ffffff" backgroundColor="#011a2e"/>
        <ePixmap pixmap="/usr/lib/enigma2/python/Plugins/Extensions/CiefpBackup/poster.png" position="1350,180" size="500,850" alphatest="blend" zPosition="2"/>
        
        <ePixmap pixmap="buttons/red.png" position="0,1010" size="35,35" alphatest="blend"/>
        <eLabel text="Exit" position="50,1010" size="180,40" font="Regular;26"
                foregroundColor="white" backgroundColor="#800000" halign="center" valign="center"/>
        <ePixmap pixmap="buttons/green.png" position="240,1010" size="35,35" alphatest="blend"/>
        <eLabel text="Discover" position="290,1010" size="180,40" font="Regular;26"
                foregroundColor="white" backgroundColor="#008000" halign="center" valign="center"/>
        <ePixmap pixmap="buttons/yellow.png" position="480,1010" size="35,35" alphatest="blend"/>
        <eLabel text="Restore" position="530,1010" size="220,40" font="Regular;26"
                foregroundColor="white" backgroundColor="#808000" halign="center" valign="center"/>
        <ePixmap pixmap="buttons/blue.png" position="760,1010" size="35,35" alphatest="blend"/>
        <eLabel text="Backup all" position="810,1010" size="180,40" font="Regular;26"
                foregroundColor="white" backgroundColor="#000080" halign="center" valign="center"/>
    </screen>
    """

    def __init__(self, session):
        Screen.__init__(self, session)
        ensure_structure()
        self["title"] = Label("CiefpBackup")
        self["status"] = Label("")
        self["hint"] = Label("")
        # Dodato da ne bi bilo warninga za poster
        self["poster"] = Pixmap()
        self.menu_items = [
            ("Discover & Save/Delete", self.openDiscovery),
            ("Restore from saved", self.openRestore),
            ("Edit wanted.txt", self.editWanted),
            ("Edit search_paths.txt", self.editPaths),
            ("Backup all to tar.gz", self.backupAll),
            ("Rescan now", self.rescan),
            ("Export backup to USB/HDD", self.exportToUsb),
            ("Import backup from USB/HDD", self.importFromUsb),
        ]
        self["menu"] = MenuList([m[0] for m in self.menu_items])
        self["actions"] = ActionMap(["OkCancelActions", "ColorActions"], {
            "ok": self.okPressed,
            "cancel": self.close,
            "red": self.close,
            "green": self.openDiscovery,
            "yellow": self.openRestore,
            "blue": self.backupAll,
        }, -2)
        self.onLayoutFinish.append(self.refreshStatus)

    def refreshStatus(self):
        try:
            found = discovery.load_found()
            saved = discovery.load_saved()
            wanted = load_wanted()
            self["status"].setText(
                "Wanted: %d | Found: %d | Saved: %d" %
                (len(wanted), len(found), len(saved)))
        except Exception:
            pass

    def okPressed(self):
        try:
            idx = self["menu"].getSelectedIndex()
            if 0 <= idx < len(self.menu_items):
                self.menu_items[idx][1]()
        except Exception:
            pass

    def rescan(self):
        self["hint"].setText(_("Scanning..."))
        discovery.discover()
        self.refreshStatus()
        self["hint"].setText(_("Scan complete"))

    def openDiscovery(self):
        self.session.open(CiefpBackupDiscovery)

    def openRestore(self):
        self.session.open(CiefpBackupRestore)

    def editWanted(self):
        self.session.openWithCallback(
            self._afterEdit, CiefpBackupLineEditor,
            title="Edit wanted.txt", path=WANTED_FILE)

    def editPaths(self):
        self.session.openWithCallback(
            self._afterEdit, CiefpBackupLineEditor,
            title="Edit search_paths.txt", path=PATHS_FILE)

    def _afterEdit(self, *a):
        self.refreshStatus()

    def backupAll(self):
        self.session.openWithCallback(
            self._afterBackup, CiefpBackupConfirm,
            text="Create full backup archive of CiefpBackup folder?")

    def _afterBackup(self, ok):
        if not ok:
            return
        archive = backup.backup_all_to_tar()
        if archive:
            self.session.open(MessageBox, "Saved: %s" % archive,
                              MessageBox.TYPE_INFO, timeout=5)
        else:
            self.session.open(MessageBox, "Backup failed",
                              MessageBox.TYPE_ERROR, timeout=5)

    def exportToUsb(self):
        ok, msg = backup.export_to_external()
        if ok:
            self.session.open(MessageBox, "Exported to:\n%s" % msg,
                              MessageBox.TYPE_INFO, timeout=5)
        else:
            self.session.open(MessageBox, "Export failed:\n%s" % msg,
                              MessageBox.TYPE_ERROR, timeout=5)

    def importFromUsb(self):
        self.session.openWithCallback(
            self._doImport, CiefpBackupConfirm,
            text="Import backup from USB/HDD?\nThis will overwrite your current saved files!")

    def _doImport(self, ok):
        if not ok:
            return
        ok, msg = backup.import_from_external()
        if ok:
            self.session.open(MessageBox, "Import successful!\nYou can now use Restore.",
                              MessageBox.TYPE_INFO, timeout=5)
            self.refreshStatus()
        else:
            self.session.open(MessageBox, "Import failed:\n%s" % msg,
                              MessageBox.TYPE_ERROR, timeout=5)


# ------------------------------------------------------- line editor
class CiefpBackupLineEditor(Screen):
    skin = """
    <screen name="CiefpBackupLineEditor" position="0,0" size="1920,1080"
            backgroundColor="#011a2e" flags="wfNoBorder" title="Line editor">
        <widget name="title" position="80,40" size="1760,60"
                font="Regular;40" foregroundColor="#ffffff"
                backgroundColor="#011a2e" halign="left"/>
        <widget name="path" position="80,100" size="1200,40"
                font="Regular;22" foregroundColor="#88ccff"
                backgroundColor="#011a2e" halign="left"/>
        <widget name="list" position="80,180" size="1200,805"
                font="Regular;26" itemHeight="35" scrollbarMode="showOnDemand"
                foregroundColor="#ffffff" backgroundColor="#011a2e"/>
        <ePixmap pixmap="/usr/lib/enigma2/python/Plugins/Extensions/CiefpBackup/poster.png" position="1350,180" size="500,850" alphatest="blend" zPosition="2"/>
        
        <ePixmap pixmap="buttons/red.png" position="0,1010" size="35,35" alphatest="blend"/>
        <eLabel text="Close" position="50,1010" size="180,40" font="Regular;26"
                foregroundColor="white" backgroundColor="#800000" halign="center" valign="center"/>
        <ePixmap pixmap="buttons/green.png" position="240,1010" size="35,35" alphatest="blend"/>
        <eLabel text="Add Line" position="290,1010" size="180,40" font="Regular;26"
                foregroundColor="white" backgroundColor="#008000" halign="center" valign="center"/>
        <ePixmap pixmap="buttons/yellow.png" position="480,1010" size="35,35" alphatest="blend"/>
        <eLabel text="Edit Line" position="530,1010" size="220,40" font="Regular;26"
                foregroundColor="white" backgroundColor="#808000" halign="center" valign="center"/>
        <ePixmap pixmap="buttons/blue.png" position="760,1010" size="35,35" alphatest="blend"/>
        <eLabel text="Delete Line" position="810,1010" size="180,40" font="Regular;26"
                foregroundColor="white" backgroundColor="#000080" halign="center" valign="center"/>
    </screen>
    """

    def __init__(self, session, title="", path=""):
        Screen.__init__(self, session)
        self.path = path
        self["title"] = Label(title)
        self["path"] = Label(path)
        self["list"] = MenuList([])
        self.lines = []
        self["actions"] = ActionMap(["OkCancelActions", "ColorActions"], {
            "cancel": self.close,
            "red": self.close,
            "green": self.addLine,
            "yellow": self.editLine,
            "blue": self.deleteLine,
        }, -2)
        self.onLayoutFinish.append(self.load)

    def load(self):
        self.lines = []
        if os.path.isfile(self.path):
            try:
                with open(self.path, "r") as f:
                    self.lines = [l.rstrip("\n") for l in f]
            except:
                pass
        try:
            self["list"].setList(self.lines or ["(empty)"])
        except Exception:
            pass

    def save(self):
        try:
            with open(self.path, "w") as f:
                f.write("\n".join(self.lines) + ("\n" if self.lines else ""))
        except Exception:
            pass

    def addLine(self):
        self.session.openWithCallback(
            self._add, VirtualKeyBoard, title=_("New line"), text="")

    def _add(self, text):
        if text:
            self.lines.append(text)
            self.save()
            self.load()

    def editLine(self):
        try:
            idx = self["list"].getSelectedIndex()
            if idx < 0 or idx >= len(self.lines):
                return
            self.session.openWithCallback(
                lambda t: self._edit(idx, t),
                VirtualKeyBoard, title=_("Edit line"), text=self.lines[idx])
        except Exception:
            pass

    def _edit(self, idx, text):
        if text is not None and idx < len(self.lines):
            self.lines[idx] = text
            self.save()
            self.load()

    def deleteLine(self):
        try:
            idx = self["list"].getSelectedIndex()
            if idx < 0 or idx >= len(self.lines):
                return
            del self.lines[idx]
            self.save()
            self.load()
        except Exception:
            pass


# --------------------------------------------------- discovery screen
class CiefpBackupDiscovery(Screen):
    skin = """
    <screen name="CiefpBackupDiscovery" position="0,0" size="1920,1080"
            backgroundColor="#011a2e" flags="wfNoBorder" title="Discovery">
        <widget name="title" position="80,40" size="1760,60"
                font="Regular;40" foregroundColor="#ffffff"
                backgroundColor="#011a2e" halign="left"/>
        <widget name="status" position="80,100" size="1760,40"
                font="Regular;24" foregroundColor="#88ccff"
                backgroundColor="#011a2e" halign="left"/>
        <widget name="list" position="80,180" size="1200,805"
                font="Regular;26" itemHeight="35" scrollbarMode="showOnDemand"
                foregroundColor="#ffffff" backgroundColor="#011a2e"/>
        <ePixmap pixmap="/usr/lib/enigma2/python/Plugins/Extensions/CiefpBackup/poster.png" position="1350,180" size="500,850" alphatest="blend" zPosition="2"/>
        
        <ePixmap pixmap="buttons/red.png" position="0,1010" size="35,35" alphatest="blend"/>
        <eLabel text="Back" position="50,1010" size="180,40" font="Regular;26"
                foregroundColor="white" backgroundColor="#800000" halign="center" valign="center"/>
        <ePixmap pixmap="buttons/green.png" position="240,1010" size="35,35" alphatest="blend"/>
        <eLabel text="Rescan" position="290,1010" size="180,40" font="Regular;26"
                foregroundColor="white" backgroundColor="#008000" halign="center" valign="center"/>
        <ePixmap pixmap="buttons/yellow.png" position="480,1010" size="35,35" alphatest="blend"/>
        <eLabel text="Select all" position="530,1010" size="220,40" font="Regular;26"
                foregroundColor="white" backgroundColor="#808000" halign="center" valign="center"/>
        <ePixmap pixmap="buttons/blue.png" position="760,1010" size="35,35" alphatest="blend"/>
        <eLabel text="Deselect all" position="810,1010" size="180,40" font="Regular;26"
                foregroundColor="white" backgroundColor="#000080" halign="center" valign="center"/>
        <ePixmap pixmap="buttons/red.png" position="1000,1010" size="35,35" alphatest="blend"/>
        <eLabel text="Save/Delete" position="1050,1010" size="220,40" font="Regular;26"
                foregroundColor="white" backgroundColor="#960396" halign="center" valign="center"/>           
    </screen>
    """

    def __init__(self, session):
        Screen.__init__(self, session)
        self["title"] = Label("Discovery — found files")
        self["status"] = Label("")
        self["list"] = MenuList([])
        self.matches = []
        self.selected = set()
        self["actions"] = ActionMap(["OkCancelActions", "ColorActions", "InfoActions"], {
            "ok": self.okPressed,
            "cancel": self.close,
            "red": self.close,
            "green": self.rescan,
            "yellow": self.selectAll,
            "blue": self.deselectAll,
            "info": self.saveOrDelete,
        }, -2)
        self.onLayoutFinish.append(self.rescan)

    def rescan(self):
        self["status"].setText(_("Scanning..."))
        self.matches = discovery.discover()
        self.selected = set(range(len(self.matches)))
        self.render()
        self["status"].setText("Found: %d files" % len(self.matches))

    def render(self):
        lines = []
        for i, m in enumerate(self.matches):
            mark = "[x]" if i in self.selected else "[ ]"
            lines.append("%s %s" % (mark, m["name"]))
            lines.append("      %s" % m["path"])
        if not lines:
            lines = ["No matches. Edit wanted.txt and press green."]
        try:
            self["list"].setList(lines)
        except Exception:
            pass

    def okPressed(self):
        try:
            idx = self["list"].getSelectedIndex()
            mi = idx // 2
            if mi < 0 or mi >= len(self.matches):
                return
            if mi in self.selected:
                self.selected.discard(mi)
            else:
                self.selected.add(mi)
            self.render()
        except Exception:
            pass

    def selectAll(self):
        self.selected = set(range(len(self.matches)))
        self.render()

    def deselectAll(self):
        self.selected = set()
        self.render()

    def saveOrDelete(self):
        if not self.selected:
            return
        self.session.openWithCallback(
            self._choiceCb, ChoiceBox,
            title=_("Action for selected files"),
            list=[("Save to backup", "save"),
                  ("Delete from system", "delete")])

    def _choiceCb(self, choice):
        if not choice:
            return
        chosen = [self.matches[i] for i in self.selected]
        if choice[1] == "save":
            n = backup.save_selected(chosen)
            self.session.open(MessageBox, "Saved: %d" % n,
                              MessageBox.TYPE_INFO, timeout=4)
        elif choice[1] == "delete":
            self.session.openWithCallback(
                self._confirmDelete, CiefpBackupConfirm,
                text="Delete %d file(s) from system?" % len(chosen))

    def _confirmDelete(self, ok):
        if not ok:
            return
        chosen = [self.matches[i] for i in self.selected]
        deleted = backup.delete_selected(chosen)

        # Provera da li je settings fajl bio među obrisanima
        settings_touched = any(
            m.get("name") == "settings" and os.path.dirname(m.get("path", "")) == "/etc/enigma2" for m in chosen)

        if settings_touched:
            msg = "Deleted: %d\n\nYou modified the 'settings' file!\nA RESTART is required to apply changes.\nRestart Enigma2 now?" % len(
                deleted)
            self.session.openWithCallback(
                self._doRestart, MessageBox, msg, MessageBox.TYPE_INFO)
        else:
            self.session.open(MessageBox, "Deleted: %d" % len(deleted),
                              MessageBox.TYPE_INFO, timeout=4)

        self.rescan()

    def _doRestart(self, *args):
        import os
        os.system("killall -HUP enigma2")

# ------------------------------------------------------ restore screen
class CiefpBackupRestore(Screen):
    skin = """
    <screen name="CiefpBackupRestore" position="0,0" size="1920,1080"
            backgroundColor="#011a2e" flags="wfNoBorder" title="Restore">
        <widget name="title" position="80,40" size="1760,60"
                font="Regular;40" foregroundColor="#ffffff"
                backgroundColor="#011a2e" halign="left"/>
        <widget name="status" position="80,100" size="1760,40"
                font="Regular;24" foregroundColor="#88ccff"
                backgroundColor="#011a2e" halign="left"/>
        <widget name="list" position="80,180" size="1200,805"
                font="Regular;26" itemHeight="35" scrollbarMode="showOnDemand"
                foregroundColor="#ffffff" backgroundColor="#011a2e"/>
        <ePixmap pixmap="/usr/lib/enigma2/python/Plugins/Extensions/CiefpBackup/poster.png" position="1350,180" size="500,850" alphatest="blend" zPosition="2"/>

        <ePixmap pixmap="buttons/red.png" position="0,1010" size="35,35" alphatest="blend"/>
        <eLabel text="Back" position="50,1010" size="180,40" font="Regular;26"
                foregroundColor="white" backgroundColor="#800000" halign="center" valign="center"/>
        <ePixmap pixmap="buttons/green.png" position="240,1010" size="35,35" alphatest="blend"/>
        <eLabel text="Restore" position="290,1010" size="220,40" font="Regular;26"
                foregroundColor="white" backgroundColor="#008000" halign="center" valign="center"/>
        <ePixmap pixmap="buttons/yellow.png" position="480,1010" size="35,35" alphatest="blend"/>
        <eLabel text="Select all" position="530,1010" size="220,40" font="Regular;26"
                foregroundColor="white" backgroundColor="#808000" halign="center" valign="center"/>
        <ePixmap pixmap="buttons/blue.png" position="760,1010" size="35,35" alphatest="blend"/>
        <eLabel text="Deselect all" position="810,1010" size="180,40" font="Regular;26"
                foregroundColor="white" backgroundColor="#000080" halign="center" valign="center"/>
    </screen>
    """

    def __init__(self, session):
        Screen.__init__(self, session)
        self["title"] = Label("Restore — saved files")
        self["status"] = Label("")
        self["list"] = MenuList([])
        self.items = []
        self.selected = set()
        self["actions"] = ActionMap(["OkCancelActions", "ColorActions"], {
            "ok": self.toggle,
            "cancel": self.close,
            "red": self.close,
            "green": self.doRestore,
            "yellow": self.selectAll,
            "blue": self.deselectAll,
        }, -2)
        self.onLayoutFinish.append(self.reload)

    def reload(self):
        try:
            self.items = discovery.load_saved()
            self.selected = set(range(len(self.items)))
            self.render()
            self["status"].setText("Saved: %d" % len(self.items))
        except Exception:
            pass

    def render(self):
        lines = []
        for i, it in enumerate(self.items):
            mark = "[x]" if i in self.selected else "[ ]"
            lines.append("%s %s" % (mark, it.get("name", "Unknown")))
            lines.append("      -> %s" % it.get("original", "Unknown"))
        if not lines:
            lines = ["No saved files. Use Discovery -> Save first."]
        try:
            self["list"].setList(lines)
        except Exception:
            pass

    def toggle(self):
        try:
            idx = self["list"].getSelectedIndex()
            mi = idx // 2
            if mi < 0 or mi >= len(self.items):
                return
            if mi in self.selected:
                self.selected.discard(mi)
            else:
                self.selected.add(mi)
            self.render()
        except Exception:
            pass

    def selectAll(self):
        self.selected = set(range(len(self.items)))
        self.render()

    def deselectAll(self):
        self.selected = set()
        self.render()

    def doRestore(self):
        if not self.selected:
            return
        chosen = [self.items[i] for i in self.selected]

        try:
            ok, skipped = restore.restore_selected(chosen)
            msg = "Restored: %d" % ok
            if skipped:
                msg += "\n\nSkipped (folder not found): %d\n" % len(skipped)
                for name, reason in skipped:
                    msg += "- %s\n" % name

            # Provera da li je settings fajl bio među vraćenima
            settings_touched = any(
                it.get("name") == "settings" and os.path.dirname(it.get("original", "")) == "/etc/enigma2" for it in
                chosen)

            if settings_touched:
                msg += "\nYou restored the 'settings' file!\nA RESTART is required to apply changes."
            else:
                msg += "\nA RESTART is required to apply changes!"

            msg += "\nPress OK to restart Enigma2 now."

            self.session.openWithCallback(
                self._doRestart, MessageBox, msg, MessageBox.TYPE_INFO)

        except Exception as e:
            self.session.open(MessageBox, "Restore Error:\n%s" % str(e), MessageBox.TYPE_ERROR)

    def _doRestart(self, *args):
        import os
        os.system("killall -HUP enigma2")
# ------------------------------------------------------ confirm screen
class CiefpBackupConfirm(Screen):
    skin = """
    <screen name="CiefpBackupConfirm" position="center,center" size="900,300"
            backgroundColor="#011a2e" flags="wfNoBorder" title="Confirm">
        <widget name="text" position="30,30" size="840,140"
                font="Regular;28" foregroundColor="#ffffff"
                backgroundColor="#011a2e" halign="center" valign="center"/>
        <ePixmap pixmap="buttons/red.png" position="30,200" size="35,35" alphatest="blend"/>
        <eLabel text="Cancel" position="80,200" size="350,40" font="Regular;26"
                foregroundColor="white" backgroundColor="#800000" halign="center" valign="center"/>
        <ePixmap pixmap="buttons/green.png" position="470,200" size="35,35" alphatest="blend"/>
        <eLabel text="Confirm" position="520,200" size="350,40" font="Regular;26"
                foregroundColor="white" backgroundColor="#008000" halign="center" valign="center"/>
    </screen>
    """

    def __init__(self, session, text=""):
        Screen.__init__(self, session)
        self["text"] = Label(text)
        self["actions"] = ActionMap(["OkCancelActions", "ColorActions"], {
            "cancel": self.cancel,
            "red": self.cancel,
            "green": self.confirm,
            "ok": self.confirm,
        }, -2)

    def cancel(self):
        self.close(False)

    def confirm(self):
        self.close(True)