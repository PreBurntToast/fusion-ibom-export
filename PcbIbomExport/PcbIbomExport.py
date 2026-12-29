"""
PcbIbomExport -- Fusion 360 Add-In
===================================

WHAT THIS DOES, IN PLAIN TERMS:
This add-in puts a button called "Interactive PCB BOM" in the ADD-INS
panel of the Utilities tab in Fusion's PCB (Board Layout) editor. Click the button, and
it will:
  1. Show a small dialog with checkboxes for a few commonly wanted BOM
     options (include copper tracks, include nets, dark mode) and a text
     field for extra fields.
  2. Export the PCB you currently have open to an EAGLE-format ".brd" file
     (a file format, not related to the word "board" as in lumber -- it's
     just the standard file extension for this kind of PCB data).
  3. Hand that file to a free tool called "InteractiveHtmlBom" (ibom for
     short), which reads it and produces a single self-contained HTML web
     page -- a Bill of Materials you can open in any browser, where
     clicking a part in the list highlights it on a picture of the board,
     and vice versa.

  A copy of ibom ships inside this add-in, in the lib/ folder next to this
  file, and runs inside Fusion's own built-in Python. You don't need to
  install Python, pip, or anything else. (Idea and initial research by a
  user named Bavo, filed as issue #3 on this project's GitHub.)

WHY THE CODE LOOKS THE WAY IT DOES:
Fusion's automation interface ("API") is written for software engineers,
and it uses a programming pattern called "event-driven programming" that
doesn't have a direct equivalent in mechanical CAD parametrics. Instead of
your code running top-to-bottom once, you write small functions and *tell
Fusion to call them later* when something happens (a button is clicked, a
workspace is switched, etc). This file is mostly that kind of setup code:
"when X happens, call function Y." The actual useful work (exporting the
board and running the BOM tool) is a normal top-to-bottom function near
the bottom, called export_and_generate_bom().

FILE STRUCTURE, TOP TO BOTTOM:
  1. Imports -- pulling in code other people/Autodesk already wrote.
  2. Module-level variables and constants -- values used throughout the
     file, kept in one place so they're easy to find and change.
  3. _attempt_placement() -- builds the toolbar button, if it isn't there
     already.
  4. "Command wiring" classes -- the event-driven plumbing mentioned
     above.
  5. run() / stop() -- the two functions Fusion itself calls directly:
     run() when the add-in is loaded/turned on, stop() when it's
     unloaded/turned off.
  6. export_and_generate_bom() -- what actually happens when you click
     the button. This is the "real" logic; everything above it exists
     just to get this function connected to a clickable button.
  7. Two small helper functions used only by export_and_generate_bom().
"""

# ---------------------------------------------------------------------------
# 1. IMPORTS
# ---------------------------------------------------------------------------
# WHY THERE ARE SO FEW IMPORTS HERE: Fusion loads every add-in when it
# starts, so anything imported at the top of this file slows down Fusion's
# startup for everyone -- and Autodesk's App Store requires an add-in to
# load in under 0.005 seconds. Measured on Fusion's Python version, the
# imports this file used to have up here took about 30 ms in a fresh
# Python (logging and traceback alone were about 35 ms combined, counting
# what they pull in). Almost none of them are needed until you actually
# click the button. So the only things imported at the top are the two
# needed right away; everything else is imported inside the function that
# uses it, at the moment it's needed:
#   json            -- in the command handlers (section 4)
#   adsk.electron   -- Fusion's PCB/Electronics API, in export_and_generate_bom()
#   shutil, tempfile -- scratch-folder handling, in export_and_generate_bom()
#   sys, io, contextlib, logging -- running ibom, in section 7
#   traceback       -- only when something goes wrong, via _error_text()
# An "import" inside a function is normal Python: it runs when the
# function runs, and is near-instant after the first time.

import os            # Working with file paths and folders. Python has
                      # always already loaded this one, so it costs nothing.

# Fusion's general application/UI layer (windows, toolbars, dialogs,
# commands). Fusion has already loaded it too, before any add-in runs.
import adsk.core


def _error_text():
    """Return the current error as readable multi-line text, for showing in
    a message box instead of the add-in failing silently. traceback is
    imported here, not at the top, because it's only needed when something
    has already gone wrong -- no reason to make Fusion's startup pay for it."""
    import traceback
    return traceback.format_exc()


# ---------------------------------------------------------------------------
# 2. MODULE-LEVEL VARIABLES AND CONSTANTS
# ---------------------------------------------------------------------------
# In Python, variables written at the top level of a file (not inside any
# function) belong to the whole file/module and keep their value for as
# long as the add-in is loaded. We use a small number of these to remember
# state between one function call and the next -- similar in spirit to a
# global parameter in a CAM post-processor that multiple subroutines need
# to read.

_app = None       # Will hold the running Fusion Application object once
                   # run() has executed -- our "handle" to Fusion itself.
_ui = None         # Will hold Fusion's UserInterface object -- our handle
                   # to windows, toolbars, dialogs, etc.
_cmd_def = None    # Will hold the "Command Definition" object -- Fusion's
                   # internal representation of our button (its label,
                   # tooltip, icon, and what happens when it's clicked),
                   # as opposed to the *visible button itself*, which is a
                   # separate object (see _placement below and the panel/
                   # control code further down).

# IMPORTANT PYTHON-SPECIFIC GOTCHA, explained here because it trips up
# everyone the first time they write a Fusion add-in:
#   Fusion's API is written in C++ under the hood, and it only keeps a
#   "weak" reference to the little Python objects we create to catch its
#   events (see the classes in section 4 below). If our own Python code
#   doesn't *also* keep a normal reference to those objects somewhere,
#   Python's automatic memory cleanup ("garbage collection") will delete
#   them -- and then Fusion tries to call a function that no longer
#   exists, and things break in a very confusing way with no clear error.
#   The fix is simply to keep every event-handler object we create in a
#   list that stays alive for as long as the add-in is running:
_handlers = []

# Remembers whether we've already built the toolbar tab/panel/button this
# session, and if so, which workspace/tab/panel objects they live in. This
# starts out empty (None) and gets filled in by _attempt_placement() the
# first time it succeeds. We check this before doing the work again so
# that re-running things doesn't create duplicate buttons.
_placement = None   # Will become a 2-item tuple: (panel, our_tab_or_None)

# --- Identifiers for the button itself ---
# Every button/command in Fusion needs a unique internal ID string (never
# shown to the user -- think of it like a part number) plus a human-
# readable name and tooltip (what the user actually sees).
CMD_ID = 'pcbIbomExportCmd'
CMD_NAME = 'Interactive PCB BOM'
CMD_TOOLTIP = 'Make a clickable, browser-based BOM of the open board, for ordering and assembly'

# --- Extra, always-on customization for this add-in ---
# Clicking the button now shows a small dialog with checkboxes for the
# most commonly wanted InteractiveHtmlBom options (include tracks,
# include nets, dark mode) and a text field for extra fields -- see
# CommandCreatedHandler and CommandExecutedHandler further down for how
# that dialog gets built and read. This list is an escape hatch for
# anything the dialog *doesn't* cover: less common ibom flags you always
# want applied, regardless of what's checked in the dialog. Whatever's
# here gets combined with the dialog's selections every time.
# --dest-dir and --name-format are already handled separately, further
# down in run_ibom_pipeline() -- don't add those here.
#
# Full flag list: run `generate_interactive_bom --help` in a terminal, or
# see the project's wiki: https://github.com/openscopeproject/InteractiveHtmlBom/wiki/Usage
#
# WHY THE DIALOG DOESN'T JUST USE ibom's OWN --show-dialog OPTION, WHICH
# SHOWS A CHECKBOX WINDOW FOR EVERY SETTING ibom HAS: that comes with
# three real problems, discovered and reported by a user named
# Funkenjaeger while testing it as a possible fix for this exact request:
# in dialog mode ibom ignores our --dest-dir and --name-format entirely
# and picks its own default folder and filename instead; there's no way
# to tell whether the user clicked Cancel or actually finished, since
# both look the same to us; and it leaves an extra temporary copy of the
# .brd file sitting in the output folder afterward. Building our own
# small dialog with just the commonly wanted options, using Fusion's own
# CommandInputs instead of ibom's, avoids all three.
EXTRA_IBOM_ARGS: list = []

# Where to find the icon image files for the button. This is a RELATIVE
# path (relative to wherever this .py file itself lives), which Fusion
# requires -- it will not accept a full absolute path here, only a
# relative one, matching the folder structure:
#   PcbIbomExport/
#     PcbIbomExport.py        <- this file
#     Resources/
#       PcbIbomExport/
#         16x16.png, 32x32.png, 64x64.png   <- the icon, at three sizes
RESOURCE_FOLDER = './Resources/PcbIbomExport'

# --- Identifiers for WHERE the button lives in Fusion's ribbon ---
# Fusion's PCB editor is internally called "Board Layout" and, confusingly,
# Autodesk's own internal ID for it has a typo baked into it --
# "Environement" instead of "Environment". This isn't a mistake in this
# file; it's genuinely misspelled inside Fusion itself. We confirmed this
# exact string two independent ways: it showed up in a diagnostic log we
# wrote while debugging where the button should live, and it's also
# hardcoded (with the same typo) inside a different, already-published,
# open-source Fusion add-in (Fusion-EEToolBox) that works with this same
# PCB editor.
BOARD_WORKSPACE_ID = 'BoardLayoutEnvironement'

# Where the button goes: the PCB editor's Utilities tab, in Fusion's own
# built-in "ADD-INS" panel (next to the Scripts and Add-Ins button). Two
# reasons: that's where people look for add-ins, and Autodesk's App Store
# guidelines ask add-ins to use an existing panel or the Add-Ins panel
# instead of creating new toolbar panels.
#
# HISTORY, IN CASE THIS EVER BREAKS AGAIN: earlier versions (up to 1.1.0)
# gave the button its own "BOM Export" tab instead, because every attempt
# to use an existing panel during development failed to show up. Those
# attempts were all made while Fusion was mistakenly treating this add-in
# as a one-shot *script* (a missing .manifest file -- see the README),
# which turned out to break toolbar buttons in general. Once that was
# fixed, a button in this panel was seen rendering fine.
#
# ADDINS_PANEL_ID is Fusion's own internal ID for that panel in the PCB
# editor, read off a diagnostic listing of every panel in this workspace.
ADDINS_PANEL_ID = 'EaglePcbScriptsAddinsPanel'

# Fallback only: if a future Fusion update renames or removes that panel,
# the add-in creates its own tab and panel (the pre-1.2.0 layout) so the
# button never silently disappears. These are just internal ID strings
# and display names for that tab and panel.
FALLBACK_TAB_ID = 'pcbIbomExportTab'
FALLBACK_TAB_NAME = 'BOM Export'
FALLBACK_PANEL_ID = 'pcbIbomExportPanel'
FALLBACK_PANEL_NAME = 'BOM Export'


# ---------------------------------------------------------------------------
# 3. BUILDING THE TOOLBAR BUTTON
# ---------------------------------------------------------------------------

def _attempt_placement():
    """
    Put the button in the PCB editor's built-in ADD-INS panel (Utilities
    tab), or -- only if that panel can't be found -- in a tab and panel of
    our own. Remembers where it went so stop() can undo exactly that.

    Think of this like a one-time "setup" pass, similar to defining a new
    tool in a CAM tool library before you can use it in a toolpath -- this
    function defines the button and where it lives; it does NOT run the
    export itself (that's export_and_generate_bom(), much further down).
    """
    global _placement

    # If we've already placed the button once this session, there's
    # nothing more to do -- just exit the function immediately.
    # ("return" with nothing after it just means "stop here.")
    if _placement is not None:
        return

    # Ask Fusion for the PCB editor's Workspace object, by the ID string
    # we hardcoded above. A "Workspace" in Fusion's API is the object that
    # represents one whole editing environment -- e.g. "Design", "CAM",
    # "Drawing", or in this case, "Board Layout" (the PCB editor).
    workspace = _ui.workspaces.itemById(BOARD_WORKSPACE_ID)
    if workspace is None:
        # If Fusion doesn't recognize that ID at all (e.g. a future
        # Fusion update renames it internally), there's nothing more we
        # can safely do, so we quietly give up rather than crash.
        return

    # Normal case: Fusion's own ADD-INS panel. itemById() returns None if
    # no panel with that ID exists.
    panel = workspace.toolbarPanels.itemById(ADDINS_PANEL_ID)
    our_tab = None   # stays None unless we had to build our own tab

    if panel is None:
        # Fallback: build our own tab, then our own panel *inside that
        # tab*. (Adding a panel to the workspace without a tab doesn't
        # show up anywhere in this PCB editor -- learned the hard way.)
        our_tab = workspace.toolbarTabs.itemById(FALLBACK_TAB_ID)
        if our_tab is None:
            our_tab = workspace.toolbarTabs.add(FALLBACK_TAB_ID, FALLBACK_TAB_NAME)
        panel = our_tab.toolbarPanels.itemById(FALLBACK_PANEL_ID)
        if panel is None:
            panel = our_tab.toolbarPanels.add(FALLBACK_PANEL_ID, FALLBACK_PANEL_NAME)

    # Add our button (a "control" in Fusion's vocabulary) to that panel,
    # unless it's already there.
    if not panel.controls.itemById(CMD_ID):
        # _cmd_def is the button's "definition" (name/icon/tooltip),
        # created back in run() below. addCommand() takes that definition
        # and creates the actual visible, clickable button from it.
        control = panel.controls.addCommand(_cmd_def)
        # isPromoted = the button is shown directly in the ribbon, not
        # tucked away inside the panel's dropdown menu.
        control.isPromoted = True
        # isPromotedByDefault = keep it promoted even after Fusion resets
        # ribbon customizations back to defaults.
        control.isPromotedByDefault = True

    # Remember where the button went: the panel, plus our own tab if we
    # had to create one (None when we used Fusion's built-in panel).
    _placement = (panel, our_tab)


# ---------------------------------------------------------------------------
# 4. COMMAND WIRING (the event-driven plumbing mentioned in the file intro)
# ---------------------------------------------------------------------------
# In Python, a "class" is a blueprint for creating an object that bundles
# together some data and some functions ("methods") that act on it. Here,
# we're not using classes for their usual purpose (representing a "thing"
# with properties) -- we're using them purely because that's the shape
# Fusion's API requires for something called an "event handler": a small
# object with one required method, notify(), that Fusion will call
# automatically when a specific event occurs. You never call notify()
# yourself; Fusion calls it for you, at a time it decides.
#
# There are two separate events involved in "a button that does
# something when clicked," which is one more layer than you might expect:
#
#   CommandCreatedHandler: fires ONCE, the very first time Fusion is
#   about to actually run our command (i.e., right after the user clicks
#   the button for the first time in a session). Its job here is TWO
#   things: build the little checkbox dialog the user sees, and attach
#   the SECOND handler below so we find out what they chose.
#
#   CommandExecutedHandler: fires every time the button is actually
#   clicked, the dialog is filled in, and the user clicks OK. THIS is
#   where we read back what got checked, and call our real function,
#   export_and_generate_bom().
#
# Every notify() method below is wrapped in a try/except block. This is a
# safety net: if anything inside goes wrong, instead of Fusion silently
# swallowing the error (which is genuinely how it behaves by default,
# leaving you no idea why nothing happened), we catch the error ourselves
# and pop up a message box with the full details.
#
# WHY A DIALOG HERE, RATHER THAN JUST A PYTHON CONSTANT LIKE
# EXTRA_IBOM_ARGS ABOVE: this add-in's whole selling point is one-click
# convenience -- editing a Python file to change a checkbox-shaped
# setting defeats that. Since we already have a real Fusion "Command"
# wired up for the button, adding proper checkboxes to it costs very
# little extra code and matches what people actually expect from a GUI
# tool. EXTRA_IBOM_ARGS is still here as an escape hatch for anything the
# dialog doesn't cover (odd one-off flags, for instance), and gets
# combined with whatever the dialog collects.
#
# A UI-TIMING QUIRK, AND WHY WE USE A "CUSTOM EVENT" TO WORK AROUND IT:
# You might expect CommandExecutedHandler (fires when the user clicks OK)
# to be the natural place to just do the real work: read the checkboxes,
# export the board, run ibom, show a result. That's what an earlier
# version of this file did, and it caused the checkbox dialog to
# visually stay on screen the ENTIRE time all of that was happening,
# only disappearing once everything finally finished. Moving the work to
# the command's "destroy" event (which fires once the dialog is supposed
# to be done closing) didn't help either -- it turns out Fusion fires
# execute and destroy back-to-back, synchronously, as part of the same
# unbroken chain of code triggered by the user's click, so neither one
# actually gives Fusion's UI a chance to repaint before we pile on more
# work.
#
# The fix is Fusion's "Custom Event" mechanism: instead of calling our
# slow function directly, we ask Fusion to run it LATER, on a fresh pass
# through its own event loop, by "firing" a custom event and reacting to
# it in a separate handler (RunExportHandler, below). That gap -- however
# brief -- is enough for Fusion to actually finish closing the dialog
# before our slow work begins.

# A unique name for our custom event, registered once in run() (see
# below) and fired every time the user clicks OK on the dialog.
CUSTOM_EVENT_ID = 'pcbIbomExportRunEvent'

# Unique IDs for each input on the dialog -- same idea as CMD_ID above,
# an internal name Fusion uses to find each input again, never shown to
# the user.
INPUT_INCLUDE_TRACKS = 'includeTracks'
INPUT_INCLUDE_NETS = 'includeNets'
INPUT_DARK_MODE = 'darkMode'
INPUT_EXTRA_FIELDS = 'extraFields'
INPUT_PRIVACY_NOTE = 'privacyNote'
INPUT_PRIVACY_BUTTON = 'privacyButton'

# Autodesk's App Store requires the privacy policy to be linked from inside
# the add-in, and its full text to ship inside the add-in too. The release
# build copies PRIVACY.md into this folder as PRIVACY.txt. The options
# dialog ends with a link to the online version, and a button that opens
# the included copy (in Notepad or your text editor; works offline).
#
# Why a button rather than a second link: Fusion's dialogs don't pass
# "file:" links to Windows -- clicking one made Fusion load the file's
# text into the dialog line itself. So the add-in opens the file itself
# (see PrivacyButtonHandler below).
PRIVACY_URL = 'https://github.com/PreBurntToast/fusion-ibom-export/blob/main/PRIVACY.md'
PRIVACY_FILE = 'PRIVACY.txt'


class CommandExecutedHandler(adsk.core.CommandEventHandler):
    def notify(self, args):
        try:
            import json
            # args.command is the same Command object CommandCreatedHandler
            # built the dialog on; commandInputs.itemById() reads back
            # whichever input we're asking about, by the ID strings
            # defined above.
            inputs = args.command.commandInputs

            # .value on a checkbox input is a plain True/False. We build a
            # small list of command-line flags out of whichever boxes
            # ended up checked -- if a box isn't checked, its flag simply
            # never gets added to the list.
            dialog_args = []
            if inputs.itemById(INPUT_INCLUDE_TRACKS).value:
                dialog_args.append('--include-tracks')
            if inputs.itemById(INPUT_INCLUDE_NETS).value:
                dialog_args.append('--include-nets')
            if inputs.itemById(INPUT_DARK_MODE).value:
                dialog_args.append('--dark-mode')

            # .value on a text input is just a string. .strip() removes
            # any accidental leading/trailing spaces the user typed. We
            # only add the flag at all if they actually typed something.
            extra_fields = inputs.itemById(INPUT_EXTRA_FIELDS).value.strip()
            if extra_fields:
                dialog_args += ['--extra-fields', extra_fields]

            # Combine what the dialog collected with whatever's in the
            # EXTRA_IBOM_ARGS escape hatch near the top of this file.
            ibom_args = dialog_args + EXTRA_IBOM_ARGS

            # Fire the custom event instead of calling export_and_generate_bom()
            # directly -- see the big comment above this class for why.
            # fireCustomEvent()'s second argument must be a plain string,
            # so we JSON-encode our list of flags; RunExportHandler
            # decodes it back on the other end.
            _app.fireCustomEvent(CUSTOM_EVENT_ID, json.dumps(ibom_args))
        except Exception:
            if _ui:
                _ui.messageBox(f'Failed:\n{_error_text()}')


class RunExportHandler(adsk.core.CustomEventHandler):
    """
    Reacts to the custom event fired by CommandExecutedHandler, above.
    Because Fusion delivers custom events on a fresh pass through its own
    event loop rather than synchronously inside whatever code fired them,
    this is the one place in the whole add-in where it's actually safe to
    do slow, blocking work (folder picker, board export, launching ibom,
    result message box) without it visually fighting the checkbox dialog
    for screen time.
    """
    def notify(self, event_args):
        try:
            import json
            # event_args.additionalInfo is the exact string we passed to
            # fireCustomEvent() above; json.loads() turns it back into a
            # real Python list.
            ibom_args = json.loads(event_args.additionalInfo) if event_args.additionalInfo else []
            export_and_generate_bom(ibom_args)
        except Exception:
            if _ui:
                _ui.messageBox(f'Failed:\n{_error_text()}')


def _local_privacy_path():
    """Full path to the privacy policy copy shipped next to this file."""
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), PRIVACY_FILE)


class PrivacyButtonHandler(adsk.core.InputChangedEventHandler):
    """Opens the included PRIVACY.txt in the computer's default text editor
    when the "View included privacy policy" button is clicked."""
    def notify(self, args):
        try:
            if args.input.id != INPUT_PRIVACY_BUTTON:
                return
            path = _local_privacy_path()
            if os.name == 'nt':
                # Windows' own "open this file with its default program".
                os.startfile(path)
            else:
                # macOS equivalent. subprocess is imported here, not at the
                # top of the file -- see section 1.
                import subprocess
                subprocess.Popen(['open', path])
        except Exception:
            if _ui:
                _ui.messageBox(f'Failed:\n{_error_text()}')


class CommandCreatedHandler(adsk.core.CommandCreatedEventHandler):
    def notify(self, args):
        try:
            cmd = args.command
            inputs = cmd.commandInputs

            # addBoolValueInput(id, label, isCheckbox, iconFolder, default)
            # -- passing True for isCheckbox gives a checkbox rather than
            # a toggle button; an empty string for iconFolder means "use
            # the default look, no custom icon"; the last argument is
            # whether it starts checked or unchecked.
            inputs.addBoolValueInput(
                INPUT_INCLUDE_TRACKS, 'Include copper tracks', True, '', False
            )
            inputs.addBoolValueInput(
                INPUT_INCLUDE_NETS, 'Include nets', True, '', False
            )
            inputs.addBoolValueInput(
                INPUT_DARK_MODE, 'Dark mode', True, '', False
            )
            # addStringValueInput(id, label, default) -- a plain text box.
            inputs.addStringValueInput(
                INPUT_EXTRA_FIELDS, 'Extra fields (comma-separated)', ''
            )
            # addTextBoxCommandInput(id, label, text, rows, readOnly) -- a
            # read-only line of text. Fusion displays simple HTML in it, so
            # the link opens the online policy in your web browser.
            inputs.addTextBoxCommandInput(
                INPUT_PRIVACY_NOTE, '',
                f'Collects no data. <a href="{PRIVACY_URL}">Privacy policy</a>',
                1, True
            )
            # addBoolValueInput with isCheckbox=False makes a push button
            # instead of a checkbox. It's only shown if PRIVACY.txt is
            # actually there: the release build adds it, so a plain git
            # clone won't have it.
            if os.path.isfile(_local_privacy_path()):
                inputs.addBoolValueInput(
                    INPUT_PRIVACY_BUTTON, 'View included privacy policy',
                    False, '', False
                )
                # inputChanged fires whenever anything in the dialog
                # changes, including a button click; the handler only acts
                # on clicks of this button.
                on_input = PrivacyButtonHandler()
                cmd.inputChanged.add(on_input)
                _handlers.append(on_input)

            on_execute = CommandExecutedHandler()
            cmd.execute.add(on_execute)
            # Keep a reference alive -- see the big comment in section 2
            # about why this list exists.
            _handlers.append(on_execute)
        except Exception:
            if _ui:
                _ui.messageBox(f'Failed:\n{_error_text()}')


# ---------------------------------------------------------------------------
# 5. run() AND stop() -- Fusion calls these two functions directly
# ---------------------------------------------------------------------------
# Every Fusion add-in file must define a function literally named run(),
# which Fusion calls automatically the moment the add-in is loaded
# (whether that's because you clicked "Run" in the Scripts and Add-ins
# dialog, or because it's set to load automatically on Fusion startup).
# If the add-in also defines stop() (ours does), Fusion calls that when
# the add-in is turned off or Fusion is closing, so we get a chance to
# clean up anything we created.

def run(context):
    # "global" tells Python that when we assign to these variable names
    # inside this function, we mean the module-level ones from section 2,
    # not brand-new local variables that would disappear when the
    # function ends.
    global _app, _ui, _cmd_def, _placement
    try:
        # Get our handles to the running Fusion application and its UI.
        # Every other line in this add-in ultimately depends on these two
        # lines having run first.
        _app = adsk.core.Application.get()
        _ui = _app.userInterface
        _placement = None   # reset in case this is a reload, not a fresh start

        # If a command definition with our ID is already hanging around
        # from a previous load of this add-in (e.g. you clicked Stop then
        # Run again without fully restarting Fusion), delete it first.
        # Otherwise Fusion would refuse to create a second one with the
        # same ID and this whole function would fail partway through.
        cmd_defs = _ui.commandDefinitions
        existing = cmd_defs.itemById(CMD_ID)
        if existing:
            existing.deleteMe()

        # Sanity-check that the icon files actually exist on disk before
        # we try to use them. If someone copies just this .py file
        # without the Resources folder alongside it, this gives a clear,
        # actionable error message instead of a cryptic Fusion API crash.
        expected_resources = os.path.join(
            os.path.dirname(os.path.abspath(__file__)), 'Resources', 'PcbIbomExport'
        )
        if not os.path.isdir(expected_resources):
            _ui.messageBox(
                "Resource folder not found at:\n\n"
                f"{expected_resources}\n\n"
                "Create that folder and put 16x16.png, 32x32.png, and "
                "64x64.png in it, then reload the add-in."
            )
            return   # can't continue without icons, so stop here

        # Create the button's "definition": its internal ID, the text
        # label, the tooltip, and where to find its icon. This does NOT
        # make the button appear anywhere yet -- it just defines what the
        # button *would* look like and do, ready to be placed somewhere
        # by _attempt_placement().
        _cmd_def = cmd_defs.addButtonDefinition(
            CMD_ID, CMD_NAME, CMD_TOOLTIP, RESOURCE_FOLDER
        )

        # Connect the "created" event handler from section 4 to this
        # specific button definition, and keep a reference to the handler
        # object alive (again, see the big comment in section 2).
        on_created = CommandCreatedHandler()
        _cmd_def.commandCreated.add(on_created)
        _handlers.append(on_created)

        # Register our custom event (see the big comment in section 4 for
        # why this exists) and connect RunExportHandler to it -- this is
        # what actually does the export work, once CommandExecutedHandler
        # fires it. unregisterCustomEvent() first clears out a stale
        # leftover from a previous load of this add-in in the same
        # session; it's wrapped in try/except because it errors if
        # nothing was registered yet, which is the normal case on a
        # completely fresh Fusion session.
        try:
            _app.unregisterCustomEvent(CUSTOM_EVENT_ID)
        except Exception:
            pass
        custom_event = _app.registerCustomEvent(CUSTOM_EVENT_ID)
        on_run_export = RunExportHandler()
        custom_event.add(on_run_export)
        _handlers.append(on_run_export)

        # Now actually build the tab/panel/button and place it in the UI.
        _attempt_placement()

    except Exception:
        # Catch-all safety net for the whole run() function: if anything
        # above failed unexpectedly, show the details instead of failing
        # silently.
        if _ui:
            _ui.messageBox(f'Failed:\n{_error_text()}')


def stop(context):
    """
    Fusion calls this when the add-in is being unloaded (Stop button, or
    Fusion closing). We undo everything we created in run(): remove the
    button, remove our fallback tab and panel if we had to create them,
    then delete the button's definition. This keeps things tidy if you
    reload the add-in repeatedly during development -- without this,
    you'd accumulate duplicate buttons over time.
    """
    global _placement
    try:
        ui = adsk.core.Application.get().userInterface

        if _placement:
            # Unpack the 2-item tuple saved in _attempt_placement(): the
            # panel the button went into, and our own tab (None if we used
            # Fusion's built-in ADD-INS panel).
            panel, our_tab = _placement

            ctrl = panel.controls.itemById(CMD_ID)
            if ctrl:
                ctrl.deleteMe()

            # Only ever delete a panel and tab WE created (the fallback).
            # Fusion's own ADD-INS panel holds its Scripts and Add-Ins
            # button and other add-ins' buttons -- never delete that.
            if our_tab is not None:
                if panel.controls.count == 0:
                    panel.deleteMe()
                if our_tab.toolbarPanels.count == 0:
                    our_tab.deleteMe()

        _placement = None

        cmd_def = ui.commandDefinitions.itemById(CMD_ID)
        if cmd_def:
            cmd_def.deleteMe()

        # Clean up the custom event too, so a later Run in the same
        # Fusion session starts from a clean slate instead of piling up
        # duplicate registrations.
        try:
            adsk.core.Application.get().unregisterCustomEvent(CUSTOM_EVENT_ID)
        except Exception:
            pass
    except Exception:
        # Deliberately silent here (no message box): stop() often runs
        # while Fusion itself is in the middle of closing down, and
        # popping up a dialog at that moment can be more disruptive than
        # helpful. If cleanup fails, the worst outcome is a leftover empty
        # tab, not a broken add-in.
        pass


# ---------------------------------------------------------------------------
# 6. THE ACTUAL WORK -- what happens when you click the button
# ---------------------------------------------------------------------------
# Everything above this point exists purely to get this one function
# connected to a clickable toolbar button. This function itself is normal,
# top-to-bottom code -- no event-handler indirection here.

def export_and_generate_bom(ibom_args):
    """
    ibom_args: the list of extra generate_interactive_bom command-line
    flags collected from the dialog's checkboxes/text field (plus
    EXTRA_IBOM_ARGS), built by CommandExecutedHandler above and passed
    straight through to run_ibom_pipeline() near the bottom of this file.
    """
    # Imported here rather than at the top of the file -- see "WHY THERE ARE
    # SO FEW IMPORTS HERE" in section 1. adsk.electron is Fusion's
    # PCB/Electronics API; shutil and tempfile handle the scratch folder.
    import shutil
    import tempfile
    import adsk.electron

    ui = _ui
    temp_dir = None   # will hold the path to a scratch folder, created below

    try:
        # "Cast" the currently active document/product to a Board object.
        # In plain terms: ask Fusion "is the thing the user currently has
        # open actually a PCB board layout?" If the user has, say, a
        # regular 3D model open instead, this returns None (Python's way
        # of representing "nothing"/"no such value") rather than an error.
        board = adsk.electron.Board.cast(_app.activeProduct)
        if not board:
            ui.messageBox(
                "Please switch to the 2D PCB layout (Board) view in the "
                "Electronics workspace, then click this button again."
            )
            return

        # Ask the user, via a standard Windows/Mac folder-picker dialog,
        # where they want the finished BOM web page saved.
        folder_dlg = ui.createFolderDialog()
        folder_dlg.title = "Select Output Location to Save HTML BOM"
        if folder_dlg.showDialog() != adsk.core.DialogResults.DialogOK:
            # User clicked Cancel instead of choosing a folder -- stop
            # here without doing anything further or showing any error;
            # cancelling isn't a failure.
            return
        out_dir = folder_dlg.folder

        # Build a safe filename from the board's own name. os.path.splitext
        # splits "MyBoard.brd" into ("MyBoard", ".brd") and we keep only
        # the first part. The line after that replaces any character that
        # isn't a letter, digit, dash, or underscore with an underscore --
        # this avoids problems if the board's name contains spaces, slashes,
        # or other characters that aren't safe to use in a filename.
        raw_name = os.path.splitext(board.name)[0] if board.name else "board"
        design_name = "".join(c if c.isalnum() or c in "-_" else "_" for c in raw_name)

        # Create a temporary scratch folder (somewhere in the OS's usual
        # temp-file location) to hold the intermediate .brd file. We clean
        # this up automatically at the very end, in the "finally" block
        # below, regardless of whether everything else succeeded or failed.
        temp_dir = tempfile.mkdtemp(prefix="fs_ibom_")
        temp_brd = os.path.join(temp_dir, f"{design_name}.brd")

        # This is the key step that makes the whole add-in work: Fusion's
        # Electronics API can export the currently open board directly to
        # the industry-standard EAGLE ".brd" file format. We're not
        # reconstructing the board data ourselves -- we're asking Fusion
        # to do a real, accurate export, the same as if you'd used a
        # File > Export menu command by hand.
        export_options = board.exportManager.createEagleBrdExportOptions(temp_brd)
        if export_options is None:
            ui.messageBox("Could not create export options for this board.")
            return

        # .execute() actually performs the export and returns True/False
        # depending on whether it succeeded.
        export_ok = board.exportManager.execute(export_options)
        if not export_ok or not os.path.exists(temp_brd):
            ui.messageBox(
                "Fusion's Electronics API failed to export the board to "
                "EAGLE 9.6.2 .brd format. Check the Text Commands window for details."
            )
            return

        # Just for the final success message -- count how many components
        # (parts) are actually on the board, so the user gets a sanity-
        # check number along with the "success" message.
        element_count = board.elements.count if board.elements else 0

        # Load the copy of ibom bundled in this add-in's lib/ folder. See
        # _load_ibom() below for how and why. The only way this fails is
        # if the lib/ folder is missing or incomplete -- e.g. someone
        # copied just this .py file without the rest of the add-in folder.
        ibom_main = _load_ibom()
        if ibom_main is None:
            ui.messageBox(
                "This add-in's bundled copy of InteractiveHtmlBom is missing.\n\n"
                "Expected it at:\n\n"
                f"  {os.path.join(LIB_DIR, 'InteractiveHtmlBom')}\n\n"
                "Re-download the whole PcbIbomExport folder (including its "
                "lib/ subfolder) and reload the add-in."
            )
            return

        # Hand off to the helper function below, which runs ibom and
        # reports back whether it succeeded.
        run_ibom_pipeline(ibom_main, temp_brd, out_dir, design_name, element_count, ui, ibom_args)

    except Exception:
        # Catch-all safety net for this whole function.
        if ui:
            ui.messageBox(f"Failure:\n{_error_text()}")
    finally:
        # "finally" means this code runs no matter what happened above --
        # whether everything succeeded, an error was caught, or we
        # returned early. We use it here to guarantee the scratch temp
        # folder always gets deleted, so these don't pile up on disk over
        # repeated use.
        if temp_dir and os.path.exists(temp_dir):
            shutil.rmtree(temp_dir, ignore_errors=True)


# ---------------------------------------------------------------------------
# 7. HELPER FUNCTIONS for running the bundled InteractiveHtmlBom copy
# ---------------------------------------------------------------------------

# Where the bundled copy of ibom lives: a "lib" folder right next to this
# .py file. Unlike RESOURCE_FOLDER (section 2), this one has to be a full
# absolute path, because we hand it to Python's own import system rather
# than to Fusion.
LIB_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'lib')


def _load_ibom():
    """
    Import the copy of InteractiveHtmlBom bundled in this add-in's lib/
    folder, and return its main() function -- the same function that runs
    when you type "generate_interactive_bom" in a terminal. Returns None
    if the bundled copy is missing.

    HOW THIS WORKS, AND WHY IT REPLACED AN EARLIER APPROACH:
    Earlier versions of this add-in ran ibom as a separate program, which
    meant every user had to install their own standalone Python plus ibom
    with pip before the button would work. A user named Bavo (issue #3)
    pointed out that a Fusion add-in can simply carry Python packages
    inside its own folder, and import them into Fusion's built-in Python
    directly. No separate Python install needed at all.

    Normally that's risky: many Python packages contain compiled code that
    only works with one exact Python version, and Fusion updates its
    built-in Python every so often. But for reading .brd files, ibom only
    uses plain Python code and Python's standard library -- its other
    listed dependencies (wxPython for its settings window, jsonschema for
    a different file format) are never touched. So the bundled copy should
    keep working across Fusion's Python updates.

    Two environment variables tell ibom to run in that stripped-down way.
    These are switches ibom itself provides for exactly this situation,
    not hacks:
      INTERACTIVE_HTML_BOM_CLI_MODE    -- "you're being run as a command-
          line tool, not as a plugin inside KiCad" (KiCad is a different
          PCB program ibom was originally written for). Without it, ibom
          tries to load KiCad's own "pcbnew" module, which doesn't exist
          here.
      INTERACTIVE_HTML_BOM_NO_DISPLAY  -- "don't try to open any windows,"
          which is what lets ibom skip wxPython entirely.
    They must be set BEFORE the import below, since ibom checks the first
    one the moment it's imported.
    """
    import sys   # see "WHY THERE ARE SO FEW IMPORTS HERE" in section 1

    os.environ['INTERACTIVE_HTML_BOM_CLI_MODE'] = '1'
    os.environ['INTERACTIVE_HTML_BOM_NO_DISPLAY'] = '1'

    # sys.path is the list of folders Python searches when you write
    # "import something". Putting our lib/ folder at the FRONT (position
    # 0) makes sure our bundled copy wins, even if some other version of
    # ibom happens to be installed elsewhere on the computer.
    if LIB_DIR not in sys.path:
        sys.path.insert(0, LIB_DIR)

    try:
        from InteractiveHtmlBom import generate_interactive_bom
    except ImportError:
        return None
    return generate_interactive_bom.main


def run_ibom_pipeline(ibom_main, brd_path, out_dir, design_name, count, ui, ibom_args):
    """
    Run ibom on the exported .brd file and report the result to the user.

    ibom_main: the function returned by _load_ibom() above.
    brd_path:  full path to the .brd file we exported earlier.
    out_dir:   the folder the user chose for the finished HTML file.
    design_name: used as the output filename.
    count:     number of components, purely for the success message.
    ui:        Fusion's UserInterface object, so we can show message boxes.
    ibom_args: extra options -- whatever the dialog's checkboxes/text field
               collected, combined with EXTRA_IBOM_ARGS.

    WHY THIS FUNCTION IS MORE CAREFUL THAN JUST CALLING ibom_main():
    ibom was written to run as its own program, and a few of its habits
    are fine there but cause trouble when it runs inside Fusion instead,
    because Fusion's built-in Python is shared by Fusion itself and every
    add-in you have loaded:

      1. It reads its options from sys.argv (the "command line"). So we
         temporarily swap in our own command line, then always put the
         original back afterward.
      2. When something goes wrong, it calls sys.exit(), which is how a
         standalone program quits. Inside Fusion that would try to stop
         Python itself. sys.exit() works by raising a special error called
         SystemExit, so we catch that error instead and report it.
      3. It prints its progress and error messages rather than returning
         them. We capture that printed text into a buffer so we can show
         the user ibom's actual error message if something fails.
      4. Every time it runs, it adds another output channel (a "handler")
         to its logger and never removes it. Over a long Fusion session
         those would pile up, one more per click. We remove them after
         each run.
    """
    # Imported here rather than at the top of the file -- see "WHY THERE ARE
    # SO FEW IMPORTS HERE" in section 1. sys: the command line ibom reads;
    # io + contextlib: capturing what ibom prints; logging: cleaning up
    # ibom's logger afterward.
    import sys
    import io
    import contextlib
    import logging

    # The "command line" ibom will see. Equivalent to typing, in a
    # terminal:
    #   generate_interactive_bom <brd_path> --dest-dir <out_dir>
    #       --name-format <design_name> --no-browser <your extra flags>
    # The first entry is just the program's name -- ibom ignores it, but
    # the command-line convention requires something to be there.
    # "--no-browser" stops ibom from popping open a web browser itself.
    argv = [
        "generate_interactive_bom",
        brd_path,
        "--dest-dir", out_dir,
        "--name-format", design_name,
        "--no-browser",
    ] + ibom_args

    log = io.StringIO()      # collects everything ibom prints
    saved_argv = sys.argv    # the original command line, restored below
    exit_code = 0

    sys.argv = argv
    try:
        with contextlib.redirect_stdout(log), contextlib.redirect_stderr(log):
            ibom_main()
    except SystemExit as e:
        # e.code is what ibom passed to sys.exit(): None or 0 means it
        # finished normally, a number means a specific error, and anything
        # else (like a text message) we just treat as a general failure.
        if e.code is None:
            exit_code = 0
        elif isinstance(e.code, int):
            exit_code = e.code
        else:
            exit_code = 1
    finally:
        # "finally" runs no matter what happened above, even if ibom
        # raised some unexpected error -- so Fusion always gets its
        # original command line back, and ibom's logger never keeps a
        # leftover handler.
        sys.argv = saved_argv
        ibom_logger = logging.getLogger('InteractiveHtmlBom')
        for handler in list(ibom_logger.handlers):
            ibom_logger.removeHandler(handler)

    # Belt and braces: besides ibom saying it succeeded, also check that
    # the HTML file is actually there before telling the user it worked.
    html_path = os.path.join(out_dir, design_name + '.html')
    if exit_code == 0 and os.path.exists(html_path):
        ui.messageBox(
            f"BOM Generation Complete!\n\n"
            f"Extracted {count} component(s) from the real board data.\n\n"
            f"File Saved: {design_name}.html\n"
            f"Location: {out_dir}"
        )
    else:
        # Show the last few lines ibom printed -- that's where its actual
        # error message ends up -- rather than a vague "it failed".
        tail = "\n".join(log.getvalue().strip().splitlines()[-8:]) or "(no output)"
        ui.messageBox(
            f"InteractiveHtmlBom failed (code {exit_code}):\n\n{tail}"
        )
