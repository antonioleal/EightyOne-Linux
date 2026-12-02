/* EightyOne macOS port - the tick in a drop-down list's menu.
 * GPL v2 or later. */
#ifndef EO_GUI_MACCHOICE_H
#define EO_GUI_MACCHOICE_H

class wxChoice;

// A wxChoice is a Cocoa pop-up button, whose menu ticks the selected entry.
// When the dialogs rebuild a list or change its selection, Cocoa can leave
// the tick on an entry that was selected before, so the open menu shows two
// ticks.  This leaves the tick only on the selected entry.
void SyncChoiceTicks(wxChoice* choice);

#endif
