/* EightyOne Linux port - wxWidgets application.
 *
 *   eightyone [FILE...]     tapes, programs, listings or snapshots to load
 *
 * Data (ROMs/ ...): $EIGHTYONE_DATADIR, else the directory chosen at build
 * time (EO_DATADIR).  Settings: $XDG_CONFIG_HOME/EightyOne/EightyOne.ini
 * (default ~/.config/EightyOne).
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

private:
        wxArrayString files_;                   // files to open once started
};

wxIMPLEMENT_APP(EightyOneApp);

extern bool Restart;    // forms.cpp: Options > Configuration > Reset to Default Settings

// Upstream starts itself again after resetting its settings.
int EightyOneApp::OnExit()
{
        int code = wxApp::OnExit();
        if (Restart)
        {
                char self[4096];
                ssize_t n = readlink("/proc/self/exe", self, sizeof self - 1);
                if (n > 0)
                {
                        self[n] = 0;
                        char* args[] = { self, NULL };
                        execv(self, args);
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
// ~/.config/EightyOne.
static std::string ConfigDir()
{
        const char* xdg = getenv("XDG_CONFIG_HOME");
        std::string base;
        if (xdg && *xdg) base = xdg;
        else
        {
                const char* home = getenv("HOME");
                base = std::string(home ? home : ".") + "/.config";
        }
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

        for (const wxString& f : files_) frame->OpenFile(f);
        return true;
}
