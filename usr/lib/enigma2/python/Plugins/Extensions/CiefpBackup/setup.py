# -*- coding: utf-8 -*-
from Screens.Screen import Screen
from Components.ActionMap import ActionMap
from Components.Label import Label
from Components.config import config, getConfigListEntry
from Components.ConfigList import ConfigListScreen
from .plugin import config


class CiefpBackupSetup(ConfigListScreen, Screen):
    skin = """
    <screen name="CiefpBackupSetup" position="center,center" size="900,520"
            backgroundColor="#011a2e" title="CiefpBackup Setup">
        <widget name="config" position="30,30" size="840,360" scrollbarMode="showOnDemand"/>
        <widget name="key_red" position="30,430" size="200,40" font="Regular;24"
                halign="center" backgroundColor="#cc0000" foregroundColor="#ffffff"/>
        <widget name="key_green" position="250,430" size="200,40" font="Regular;24"
                halign="center" backgroundColor="#00aa00" foregroundColor="#ffffff"/>
    </screen>
    """

    def __init__(self, session):
        Screen.__init__(self, session)
        self["key_red"] = Label(_("Cancel"))
        self["key_green"] = Label(_("Save"))
        ConfigListScreen.__init__(self, self.getConfigList())
        self["actions"] = ActionMap(["SetupActions"], {
            "cancel": self.keyCancel,
            "save": self.keySave,
        }, -2)

    def getConfigList(self):
        return [
            getConfigListEntry(_("Show in plugin menu"), config.plugins.CiefpBackup.show_in_menu),
        ]

    def keySave(self):
        for x in self["config"].list:
            x[1].save()
        self.close()

    def keyCancel(self):
        for x in self["config"].list:
            x[1].cancel()
        self.close()