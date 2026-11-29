/* EightyOne Linux port - the main window's menu bar, from upstream's menus.
 * GPL v2 or later. */
#ifndef EO_GUI_MENUBAR_H
#define EO_GUI_MENUBAR_H

#include <wx/menu.h>
#include <functional>
#include <map>
#include <vector>

class TMenuItem;
class TControl;

// The menus of upstream's main window (main_.dfm, created as TMenuItems by
// generated code) shown as a wx menu bar.  Choosing an item runs its
// upstream handler (or NotPorted); Sync() refreshes captions, check marks
// and enabled states from the model.
class ModelMenuBar
{
public:
        explicit ModelMenuBar(wxFrame* frame);

        // Refresh from the model.  Menus whose structure changed (an item
        // shown/hidden or becoming checkable) are rebuilt, unless open.
        void Sync();

        // Called after an item's handler ran.
        std::function<void()> OnItemChosen;

        // The main window's state as upstream's handlers set it.
        struct WindowState
        {
                int zoom;               // 1, 2, 3, 4; 0 = user defined (free size)
                bool fullScreen;
                bool statusBar;
                bool closeRequested;
                bool paused;
        };
        static WindowState State();     // read from upstream's main form
        static void ClearCloseRequest();        // the close request was handled
        static void ToggleFullScreen();     // View > Zoom > Full Screen

private:
        // A top-level menu and the structure it was built with.
        struct TopMenu
        {
                TMenuItem* item;
                wxString signature;
        };

        // A wx menu of 'parent''s visible items (submenus recursively).
        wxMenu* BuildMenu(TControl* parent);
        // A string describing 'parent''s visible items and which are
        // checkable: a change means the menu must be rebuilt.
        wxString Signature(TControl* parent) const;
        // Shown with a check mark: radio/grouped/AutoCheck items, and any
        // item that has ever been checked (upstream checks items in code).
        bool Checkable(TMenuItem* item);
        // Captions, check marks, enabled states and shortcuts of the built items.
        void SyncItems();
        void OnMenu(wxCommandEvent& event);     // an item chosen: its Click()

        wxFrame* frame_;
        wxMenuBar* bar_;
        std::vector<TopMenu> top_;
        std::map<int, TMenuItem*> ids_;         // wx id -> item
        std::map<TMenuItem*, int> idOf_;        // item -> wx id (kept across rebuilds)
        std::map<TMenuItem*, bool> everChecked_;        // see Checkable
        int openMenus_;                         // menus open now (no rebuild meanwhile)
};

#endif
