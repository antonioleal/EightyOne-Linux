/* EightyOne Linux port - wxWidgets application.
 *
 *   eightyone [FILE...]     tapes, programs, listings or snapshots to load
 *
 * Data (ROMs/ ...): $EIGHTYONE_DATADIR, else the directory chosen at build
 * time (EO_DATADIR; in the macOS app, its Resources folder).  Settings:
 * $XDG_CONFIG_HOME/EightyOne/EightyOne.ini (default ~/.config/EightyOne;
 * on macOS ~/Library/Application Support/EightyOne).
 *
 * This program is free software; you can redistribute it and/or modify
 * it under the terms of the GNU General Public License as published by
 * the Free Software Foundation; either version 2 of the License, or
 * (at your option) any later version.
 */
#include <wx/app.h>
#include <wx/cmdline.h>
#include <wx/msgdlg.h>
#include <wx/filename.h>
#include <wx/image.h>
#include <wx/imagpng.h>

#include <stdlib.h>
#include <unistd.h>
#include <string>

#include "mainframe.h"
#include "crashhandler.h"
#include "emulator.h"

// The program: command line "eightyone [file ...]".
class EightyOneApp : public wxApp
{
public:
        bool OnInit() override;                 // checks the data, opens the main window
        void OnInitCmdLine(wxCmdLineParser& parser) override;  // adds the file arguments
        bool OnCmdLineParsed(wxCmdLineParser& parser) override; // keeps them (absolute)
        int OnExit() override;                  // restarts the program if asked
#ifdef __WXOSX__
        // Files opened from the Finder or dropped on the Dock icon.
        void MacOpenFiles(const wxArrayString& names) override;
#endif

private:
        wxArrayString files_;                   // files to open once started
        MainFrame* frame_ = nullptr;            // the main window, once started
};

wxIMPLEMENT_APP(EightyOneApp);

extern bool Restart;    // forms.cpp: Options > Configuration > Reset to Default Settings

// Upstream starts itself again after resetting its settings.
int EightyOneApp::OnExit()
{
        int code = wxApp::OnExit();
        if (Restart)
        {
                std::string self = eo::ProgramPath();
                if (!self.empty())
                {
                        char* args[] = { &self[0], NULL };
                        execv(self.c_str(), args);
                }
        }
        return code;
}

// Where ROMs/, Examples/ ... are: $EIGHTYONE_DATADIR, or the build's
// EO_DEFAULT_DATADIR (relative to the program's directory if relative).
static std::string DataDir()
{
        const char* env = getenv("EIGHTYONE_DATADIR");
        return env && *env ? std::string(env) : eo::FromProgramDir(EO_DEFAULT_DATADIR);
}

// The user's settings directory: $XDG_CONFIG_HOME/EightyOne, or
// ~/.config/EightyOne (macOS: ~/Library/Application Support/EightyOne).
static std::string ConfigDir()
{
        const char* xdg = getenv("XDG_CONFIG_HOME");
        const char* home = getenv("HOME");
        std::string base;
        if (xdg && *xdg) base = xdg;
#ifdef __APPLE__
        else base = std::string(home ? home : ".") + "/Library/Application Support";
#else
        else base = std::string(home ? home : ".") + "/.config";
#endif
        return base + "/EightyOne";
}

void EightyOneApp::OnInitCmdLine(wxCmdLineParser& parser)
{
        wxApp::OnInitCmdLine(parser);
        parser.AddParam("file to load (tape, program, BASIC listing or snapshot)",
                        wxCMD_LINE_VAL_STRING, wxCMD_LINE_PARAM_OPTIONAL | wxCMD_LINE_PARAM_MULTIPLE);
}

bool EightyOneApp::OnCmdLineParsed(wxCmdLineParser& parser)
{
        for (size_t i = 0; i < parser.GetParamCount(); i++)
                files_.Add(wxFileName(parser.GetParam(i)).GetAbsolutePath());
        return wxApp::OnCmdLineParsed(parser);
}

bool EightyOneApp::OnInit()
{
        if (!wxApp::OnInit()) return false;
        SetAppName("EightyOne");
        wxImage::AddHandler(new wxPNGHandler);  // the port's pictures (port/resources)
        wxFileName::Mkdir(wxString(ConfigDir()), wxS_DIR_DEFAULT, wxPATH_MKDIR_FULL);
        InstallCrashHandler(ConfigDir());       // <config>/crash.log

        std::string data = DataDir();
        if (!wxFileName::DirExists(wxString(data) + "/ROMs"))
        {
                wxMessageBox("The EightyOne ROM files were not found in\n" + wxString(data) +
                             "\n\nSet EIGHTYONE_DATADIR to the directory containing ROMs/.",
                             "EightyOne", wxOK | wxICON_ERROR);
                return false;
        }

        MainFrame* frame = new MainFrame(data, ConfigDir());
        if (!frame->Start())
        {
                frame->Destroy();
                return false;
        }
        frame->Show();
        frame_ = frame;

        for (const wxString& f : files_) frame->OpenFile(f);
        files_.clear();
        return true;
}

#ifdef __WXOSX__
void EightyOneApp::MacOpenFiles(const wxArrayString& names)
{
        if (!frame_)
        {
                // Before OnInit has finished: open them once started.
                for (const wxString& f : names) files_.Add(f);
                return;
        }
        for (const wxString& f : names) frame_->OpenFile(f);
}
#endif
