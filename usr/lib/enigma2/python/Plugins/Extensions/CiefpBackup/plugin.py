# -*- coding: utf-8 -*-
from Plugins.Plugin import PluginDescriptor
from Screens.Screen import Screen
from Components.ActionMap import ActionMap
from Components.Label import Label
from Components.Button import Button
from Components.config import config, ConfigSubsection, ConfigYesNo
from Components.ConfigList import ConfigListScreen
from Components.config import getConfigListEntry
from Components.Sources.StaticText import StaticText
from enigma import getDesktop
from .ui import CiefpBackupMain

config.plugins.CiefpBackup = ConfigSubsection()
config.plugins.CiefpBackup.enabled = ConfigYesNo(default=True)
config.plugins.CiefpBackup.show_in_menu = ConfigYesNo(default=True)


def main(session, **kwargs):
    session.open(CiefpBackupMain)


def Plugins(**kwargs):
    result = []
    if config.plugins.CiefpBackup.show_in_menu.value:
        result.append(PluginDescriptor(
            name="CiefpBackup",
            description="Backup, restore and clean API keys / personal files",
            where=PluginDescriptor.WHERE_PLUGINMENU,
            icon="plugin.png",
            fnc=main
        ))
    result.append(PluginDescriptor(
        name="CiefpBackup",
        description="Backup, restore and clean API keys / personal files",
        where=PluginDescriptor.WHERE_EXTENSIONSMENU,
        fnc=main
    ))
    return result