# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Manuel Rosa <manuelsilvarosa@gmail.com>
"""Aurora UI — Python API, Qt Quick rendering, no Tkinter dependency."""

from .core import App, Component
from .composition import View
from .navigation import Router
from .models import TableModel
from .paging import PagedTableModel, PageRequest, PageResult
from .data import DataTable
from .cells import Cell
from .charts import Chart
from .docking import DockArea, DockPanel
from .history import UndoStack
from .tree import Tree, TreeModel
from .windows import Window
from .closing import CloseRequest
from .settings import Settings, SettingsError
from .icons import available_icons
from .motion import Tween, Sequence, Parallel, Animation
from .commands import CommandPalette
from .menus import ContextMenu, ContextArea, MenuButton, MenuContext
from .components import (
    Action,
    Alert,
    Badge,
    Busy,
    Button,
    Card,
    CheckBox,
    Collapsible,
    ColorDialog,
    Column,
    Dialog,
    FileDialog,
    FolderDialog,
    Form,
    Grid,
    Icon,
    IconButton,
    Image,
    Input,
    ListBox,
    Menu,
    MenuBar,
    MenuSeparator,
    Page,
    Progress,
    RadioGroup,
    Row,
    Scroll,
    Select,
    Separator,
    Slider,
    Spacer,
    SpinBox,
    Split,
    Switch,
    Table,
    Tabs,
    Text,
    TextArea,
    ToolBar,
)

__all__ = [
    "DockArea",
    "DockPanel",
    "Cell",
    "Chart",
    "UndoStack",
    "App",
    "Component",
    "ContextMenu",
    "ContextArea",
    "MenuButton",
    "MenuContext",
    "PagedTableModel",
    "PageRequest",
    "PageResult",
    "CommandPalette",
    "Tween",
    "Sequence",
    "Parallel",
    "Animation",
    "View",
    "Router",
    "TableModel",
    "DataTable",
    "Tree",
    "TreeModel",
    "Window",
    "CloseRequest",
    "Settings",
    "SettingsError",
    "available_icons",
    "Icon",
    "IconButton",
    "ToolBar",
    "Action",
    "Alert",
    "Badge",
    "Busy",
    "Button",
    "Card",
    "CheckBox",
    "ColorDialog",
    "Column",
    "Collapsible",
    "Dialog",
    "FileDialog",
    "FolderDialog",
    "Form",
    "Grid",
    "Image",
    "Input",
    "ListBox",
    "Menu",
    "MenuBar",
    "MenuSeparator",
    "Page",
    "Progress",
    "RadioGroup",
    "Row",
    "Scroll",
    "Select",
    "Separator",
    "Slider",
    "Spacer",
    "SpinBox",
    "Split",
    "Switch",
    "Table",
    "Tabs",
    "Text",
    "TextArea",
]

__version__ = "1.0.0rc2"
