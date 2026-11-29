/* EightyOne Linux port - creation of the (headless) upstream forms.
 * GPL v2 or later. */
#ifndef EO_FORMS_H
#define EO_FORMS_H

class TIniFile;

// Create all forms in upstream order.  Needs emulator.inipath and the
// other emulator paths: several forms load their settings on creation,
// and the hardware form configures and powers on the machine.
void CreateForms();

// Save the forms' settings (upstream does this in TForm1::FormClose), and
// load them again (a configuration chosen in Options > Configuration).
void SaveFormSettings(TIniFile* ini);
void LoadFormSettings(TIniFile* ini);
// The start-up splash screen (View > Show Splash Screen): whether it was
// shown, and closing it.
bool SplashShown();
void CloseSplash();
extern bool Restart;                    // start again after closing (Reset to Default Settings)

#endif
