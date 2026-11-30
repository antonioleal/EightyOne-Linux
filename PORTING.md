# EightyOne-macOS – EightyOne 1.41 for macOS (from EightyOne-Linux)

Stack: **CMake + Clang, wxWidgets 3.2.12 (Cocoa, GUI), SDL3 3.4.20 (sound
and game controllers)**, both built by the project and linked statically
into a universal (arm64 + x86_64) `EightyOne.app` for macOS 11 or later.
EightyOne-macOS is a copy of
[EightyOne-Linux](https://github.com/antonioleal/EightyOne-Linux): the
section "macOS port" lists what changed; the rest of this document
describes the Linux port it comes from, which still holds unless that
section says otherwise.  The emulation core and almost all of the original's
forms are compiled from the Borland C++ Builder / VCL code base against a
headless VCL (`port/compat`), and shown by a wxWidgets front end.  Every
menu item of the Windows version is available.

## Status

| Part | State |
|---|---|
| Z80 core; ZX80, ZX81, TS1000/TS1500, Lambda, R470, TK85, ZX97 Lite, Spectrum 16/48/128/+2/+3/TC/TS, Jupiter Ace | working; ZX80, ZX81, Spectrum 48 and 128 covered by the tests |
| Video: scan lines → 32-bit frame buffer (`port/core/display.cpp`, port of `AccDraw_.cpp`) | working: zoom 100-400 %, full screen (Display Settings: stretch or letterbox), border sizes, TV emulation, display annotations |
| Sound (beeper, AY, SP0256, Digitalker, SpecDrum) | working: upstream `sound/SoundForm.cpp`, played through SDL3 (`port/gui/audio_sdl.cpp`), emulation paced by the sound card; MIDI output not implemented |
| Keyboard (`kbstatus.cpp`), keyboard maps (F1), 128 keypad | working, fed with Windows VK codes |
| Joysticks | winmm API emulated, fed by SDL3 game controllers (`port/gui/gamepads.cpp`) or the number pad |
| Tapes: TZX deck = upstream Tape Manager (.tzx .tap .p .o .81 .p81 .80 .t81 .a83), WAV deck and WAV loader (.wav .csw), BASIC listings (.b80 .b81 .b82 .bas .txt), tape block editors | working: flash and real-time loading, flash saving, auto-load, saving the deck in every format |
| Snapshots (.z81 .ace .z80 .sna), ZIP archives | working (snapshots tested: saved and reloaded unchanged) |
| Hardware dialog (`HW_.cpp`, compiled unchanged), keyboard, sound, speed, ZX97 options; configurations | working; settings kept in `EightyOne.ini`, named configurations saved, loaded, deleted, reset |
| Drives window: +3 / +D / DISCiPLE / Opus / Beta / ZX1541 / Larken floppies, Interface 1 microdrives, IDE .hdf/.vhd images, new images (MakeHDF), ZXpand SD | working (microdrive and new .hdf covered by the tests); physical drives not supported |
| Interface 1 RS232 (serial device or TCP), TS2050, Centronics port, ZX Printer | working: output to a file, TCP or a serial device (termios); ZX Printer paper on screen, saved as .bmp |
| Debugger: registers, breakpoints, step/run, history, symbols, profiler and plot, memory viewer, live memory overview | working |
| Tools: BASIC lister, sound output, WAV loader, screenshots, memory blocks | working |
| Upstream forms in the GUI (`port/gui/formview.cpp`) | generic: any headless form is shown as a wx dialog built from its .dfm (scaled to the GTK or Cocoa font); input drives the upstream event handlers and the widgets follow the model; menus, grids, list views, tool bars, glyphs, canvases (GDI emulation), question boxes |
| Help: documentation, examples, release history, About, splash screen | working |
| macOS app and disk image | `EightyOne.app` (universal), `packages/macOS/make-dmg.sh`; checked on an Intel iMac (macOS 14): ZX81 typing, menus, Hardware and debugger windows, Spectrum games; sound, game controllers and Apple Silicon not yet tried |

Tests: `ctest` in the build directory runs `eo-core-tests` (one test per
feature, 28: Z80 core, machines booting, tapes and listings,
snapshots, hardware and sound settings, Interface 1, ZX Printer, ports,
game controllers, debugger, memory viewer, menus, question boxes ...)
and `eo-gamepad-tests` (SDL3 virtual gamepads).

## macOS port

The Linux port built almost as it was: the emulation core needed four
small fixes, the front end a handful of `__APPLE__` / `__WXOSX__` branches,
and the build and packaging were redone for an app bundle.

### Case-insensitive file names

The Linux tree has two pairs of names that differ only in case, a real
header and a two-line alias for upstream's other spelling:
`windows.h` / `Windows.h` and `IniFiles.hpp` / `iniFiles.hpp`.  On macOS's
default (case-insensitive) file system each pair is one file, and a clone
or copy keeps whichever was written last: here `Windows.h`, the alias,
which then included itself and left every Win32 name undefined.  The
aliases are not needed on macOS (either spelling finds the file), so only
the real headers are kept, under their real names: `port/compat/windows.h`
(lower case, else Clang warns `-Wnonportable-include-path` at every
include) and `port/compat/IniFiles.hpp`.  Merging from the Linux tree must
not bring the aliases back.

### The emulation core

- `src/libdsk/config.h` chose its Linux configuration on `__linux__` only;
  any other system got its Windows one (`<windows.h>`, `winioctl.h`).
  Now `__linux__ || __APPLE__`.
- `src/SP0256/types.h` defined the `<stdint.h>` types itself for C
  (`uint64_t` as `unsigned long`), which matches glibc but clashes with
  macOS (`unsigned long long`).  C and macOS now include `<stdint.h>`.
- `port/compat/comms.cpp`: `<linux/serial.h>` and the line error counters
  (`TIOCGICOUNT`) only where they exist, so on macOS the RS232 frame,
  overrun, parity and break events are not reported (data and modem
  lines work); sockets are made non-blocking with `fcntl` (no
  `SOCK_NONBLOCK`) and ignore `SIGPIPE` with `SO_NOSIGPIPE` (no
  `MSG_NOSIGNAL`).  Serial ports are listed from `/dev/cu.*` (the
  call-out devices, which do not wait for a carrier), without
  `cu.Bluetooth-Incoming-Port` and `cu.debug-console`.
- `port/tests/core_tests.cpp`: `bind()` resolved to `std::bind` with
  libc++; now `::bind`.

### Host calls

- The program's own path: `GetModuleFileName` (`win32_compat.c`) uses
  `_NSGetExecutablePath` (resolved with `realpath`) instead of
  `/proc/self/exe`.  `eo::ProgramPath()` (emulator.h) wraps it for
  `FromProgramDir` and for the restart after "Reset to Default Settings"
  (`app.cpp`), which read `/proc/self/exe` themselves before.
- `ShellExecute` (documents, folders, web links) runs `/usr/bin/open`
  instead of `xdg-open`.
- Settings: `~/Library/Application Support/EightyOne/` instead of
  `~/.config/EightyOne/` (`$XDG_CONFIG_HOME` is still honoured when set).
  The headless runner keeps `~/.config/eightyone-headless`.
- Crash reports (`crashhandler.cpp`): there is no `/proc/self/maps`, so
  `crash.log` gives the program's load address instead; addresses turn
  into source lines with
  `atos -o EightyOne.app/Contents/MacOS/EightyOne -l LOADADDRESS ADDRESS`.

### The front end on Cocoa

- **Keys** (`keymap.cpp`): wxOSX reports macOS virtual key codes
  (`kVK_...`) as raw codes, not X11 keysyms, and calls the Command key
  `WXK_CONTROL` and the Control key `WXK_RAW_CONTROL`.  Control is the
  emulator's Ctrl (left/right told apart), Option its Alt, and Command is
  never passed to the emulated machine: `DisplayPanel::OnKey` leaves
  presses with Command to the menus.  Forms see Control as `ssCtrl`
  (`RawControlDown`, the same as `ControlDown` elsewhere).  Menu shortcuts
  written Ctrl+... are Command+... on a Mac (wx does this).  F1-F12 may
  need the fn key on Mac keyboards.
- **Menus** (`menubar.cpp`): File > Exit (`Exit1`) and Help > About
  EightyOne (`AboutEightyOne1`) get `wxID_EXIT` / `wxID_ABOUT`, so macOS
  shows them as Quit (Command-Q) and About in the application menu.
- **Files from the Finder** (`app.cpp`): `MacOpenFiles` loads files opened
  with EightyOne or dropped on its Dock icon (kept until the main window
  exists if they come during start-up).
- **Form controls** (`formview.cpp`, `CompactStyle`): Cocoa's small
  control variant (`wxWINDOW_VARIANT_SMALL`, the form's font kept) stands
  in for the GTK CSS that makes text boxes and buttons as compact as the
  Windows ones.
- **Tape deck icons**: the Breeze icons are loaded through GTK, so on
  macOS the Tape Manager and Wav Loader show upstream's bitmaps (the
  fallback).

### wxWidgets and SDL3

`tools/macos/build-deps.sh` downloads the release archives of
**wxWidgets 3.2.12** and **SDL3 3.4.20** (the SlackBuilds.org versions),
checks their SHA-256 (the digests GitHub publishes for the release
assets), and builds both with CMake as static universal libraries
(`CMAKE_OSX_ARCHITECTURES=arm64;x86_64`, deployment target 11.0) into
`deps/macos`.  wxWidgets uses the system zlib (shared with the core) and
its own copies of libpng, libjpeg, libtiff, expat and PCRE2; WebView, STC,
media, OpenGL, AUI, ribbon, property grid, rich text and XRC are left out.
`deps/macos/.stamp` records versions and architectures: the script does
nothing when they match, and rebuilds when a version changes.
`deps/downloads` keeps the archives (put them there to build offline);
`./build.sh -x` removes the rest of `deps/`.

CMake runs the script at configure time when the GUI is built, then finds
wxWidgets through `deps/macos/bin/wx-config --static=yes` and SDL3 through
its CMake package.  `build.sh` runs it first, so its progress shows (about
15 minutes on an Intel iMac, once).  The program links only to system
libraries and frameworks (`otool -L`).

### The app bundle

On macOS the `eightyone` target is `EightyOne.app` (`MACOSX_BUNDLE`,
`OUTPUT_NAME EightyOne`):

- `Info.plist` from `port/resources/macos/Info.plist.in`: bundle id
  `io.github.antonioleal.EightyOne` (`EO_BUNDLE_ID`), version from
  `project()`, minimum macOS, Retina capable, and document types for the
  tape, snapshot and listing extensions with `LSHandlerRank` Alternate (it
  offers to open them, never becomes their default application, e.g. for
  .zip, .wav or .txt).
- `EightyOne.icns`, made at build time with `sips` and `iconutil`, in all
  sizes up to 1024 pixels, from `port/resources/macos/EightyOne-1024.png`.
  That PNG is rendered from `EightyOne.svg`, a vector redrawing of the
  port's ZX81 picture (`zx81.png` is only 128 pixels; it stays the window
  and About box picture); the SVG says how to render it again.
- The data (`ROMs/`, `ROM Cartridges/`, `Documentation/`, `Examples/`,
  `NV_Memory/`, `ZXpand_SD_Card/`, `Release history.txt`) is kept up to
  date in `Contents/Resources` by the `eightyone-data` target at every
  build (`rsync --delete` per folder, without unpacked example disk
  images), and `EO_DEFAULT_DATADIR` is `../Resources/` (relative to
  `Contents/MacOS`).  The app is self-contained and can be moved anywhere.
- `cmake --install` puts the app in `<prefix>/Applications`; the Linux
  install rules (desktop entry, `/usr/share/eightyone`) are skipped.

`-DCMAKE_OSX_ARCHITECTURES=arm64` (or `x86_64`) builds for one kind of Mac;
`deps/` must then be built for it too (edit `ARCHS` in `build-deps.sh`).
The headless runner and the tests are universal too, and run from the
source tree as on Linux.

### Disk image

`packages/macOS/make-dmg.sh` replaces the Linux packages: it builds a
Release app in `build-release/`, runs the tests, checks that the program
is universal (`lipo -verify_arch`), adds `LICENSES.txt` and the GPL to the
app, signs it, and makes `EightyOne-macOS-1.41.dmg` (the app, a link to
/Applications and the licences).  Signing is ad hoc by default, so
Gatekeeper asks on the first launch (right-click > Open); with
`CODESIGN_IDENTITY` (a Developer ID) it signs with the hardened runtime,
and with `NOTARY_PROFILE` also notarises and staples the disk image.

## Building

```sh
./build.sh -t              # wxWidgets/SDL3 if needed, configure, compile, run the tests
open build/EightyOne.app   # the emulator
open -a EightyOne FILE     # with a tape, program, listing or snapshot
# or by hand:
cmake -S . -B build        # builds wxWidgets and SDL3 into deps/ the first time
cmake --build build -j"$(sysctl -n hw.ncpu)"
(cd build && ctest --output-on-failure)
build/eightyone-headless --machine zx81 --frames 250 --type "p2+2|" --ppm out.ppm
build/eightyone-headless --load game.p --frames 600 --ppm out.ppm   # auto-loads
```

Requirements: Xcode or its command line tools (`xcode-select --install`:
Clang, make, git, Python 3, the macOS SDK with zlib; Python generates the
form code at build time).  Nothing else: the scripts set up the rest in
`deps/`.  `tools/macos/get-cmake.sh` prints the cmake to use: the installed
one if it is 3.16 or later, else Kitware's universal CMake 4.4.5 (pinned
and SHA-256-checked like the libraries; a patch release over a month old
when pinned), downloaded once into `deps/cmake`.  `build.sh`,
`build-deps.sh` and `make-dmg.sh` use it (as `$CMAKE`; CMakeLists.txt
passes its own `CMAKE_COMMAND` to `build-deps.sh`).  wxWidgets and SDL3
come from `tools/macos/build-deps.sh` (see "macOS port").  `-DEO_BUILD_GUI=OFF` builds
without the GUI (and without wx/SDL3, so without building `deps/`).
`build.sh` uses `sysctl` for the number of CPUs and no `readlink -f`
(missing before macOS 12.3).

At run time the app finds its ROMs in its own `Contents/Resources`, or in
`$EIGHTYONE_DATADIR`, and keeps its settings in
`~/Library/Application Support/EightyOne/EightyOne.ini` (`$XDG_CONFIG_HOME`
if set).  The headless runner and the tests use `EO_DATADIR` (CMake cache
variable, the directory containing `ROMs/`), which defaults to the tree's
`src/`, compiled in *relative to the programs* (`build/` -> `../src/`,
resolved at run time from the program's path).

The tree is relocatable: it can be moved or copied anywhere, with or without
`build/`.  Already-built programs keep working (their data directory is
relative), and `./build.sh` notices that `build/` belongs to another location
(its CMake cache) and starts it afresh.  Nothing records the tree's absolute
path: generated form code includes headers relatively, and
`-ffile-prefix-map` keeps it out of the programs' debug information,
where sources appear relative to `build/` (`../src/...`, generated forms
`./forms/...`): run lldb from `build/`.

`./build.sh -x` (`--distclean`) removes everything generated (the build
directory, editor and Python caches, stray `.o`/`.ppm` files, the wxWidgets
and SDL3 builds but not their downloads) and stops, leaving only what is
needed to build from source; untracked files of your own (release archives,
`test/`) are kept and listed.

If the emulator crashes it writes
`~/Library/Application Support/EightyOne/crash.log` (signal, faulting
address, backtrace, the program's load address;
`port/gui/crashhandler.cpp`) and says so on stderr.  Addresses turn into
source lines with `atos` (see "macOS port").

## Layout

```
src/                 upstream sources (LF line endings, includes fixed, minimal patches)
port/compat/         VCL/Win32 stand-ins: vcl4.h (AnsiString, TIniFile, SysUtils),
                     vcl_model.h (headless VCL controls with VCL property semantics),
                     windows.h, io.h, dir.h, direct.h, mmsystem.h, winioctl.h
port/facade/         replacements for form headers (main_.h, TZXMan.h, Speed_.h ...)
port/forms/          forms.cpp      creates all forms in upstream order; facade
                                    methods ported from upstream; peripheral stubs
port/core/           emulator.cpp   start-up, machine selection, RunFrame, tape API
                     tape.cpp       TZX and WAV decks, auto-load (from TZXMan/wavload_/main_)
                     display.cpp    scanline renderer + TV palette
port/host/           IHost interface (messages, frames, audio), DirectSound and
                     ZXpand-directory replacements
port/gui/            wxWidgets front end: app.cpp, mainframe.cpp (menus, timing,
                     IHost), displaypanel.cpp, keymap.cpp (wx keys -> VK codes),
                     audio_sdl.cpp (SDL3 audio stream), formview.cpp (wx dialogs
                     for upstream forms)
port/resources/macos/ Info.plist.in, the app icon (EightyOne.svg, EightyOne-1024.png)
port/headless/       command-line runner
port/tests/          CTest regression tests
tools/fix-includes.py        include rewriter (case + '\' → '/')
tools/dfm2cpp.py             .dfm (text or binary) → C++ that creates a form's controls
tools/macos/build-deps.sh    downloads and builds wxWidgets and SDL3 into deps/
tools/macos/get-cmake.sh     the installed cmake, or downloads CMake into deps/
packages/macOS/              make-dmg.sh (disk image), LICENSES.txt, README
deps/                        wxWidgets and SDL3 (generated, not in git)
build/forms/                 generated form code and build copies of HW_.cpp, kb_.cpp
build/EightyOne.app          the emulator
```

## How the port works

1. **Include paths.** `tools/fix-includes.py` rewrote 82 files so that every
   `#include "x\Y.h"` matches the real file name on a case-sensitive file system,
   using the Borland `INCLUDEPATH` search order. The CMake include order puts
   `port/facade` and `port/compat` first.

2. **VCL without VCL.** The core uses only a small part of the VCL. `AnsiString`
   (1-based, writable `c_str()`), `TIniFile`, `StringReplace` and the SysUtils
   helpers are re-implemented in `port/compat`.

3. **Forms as data.** Upstream keeps configuration *inside* VCL controls, and
   the core reads them directly (`HW->RomBox->Text`, `Form1->Sound1->Checked`,
   `TZX->PlayBtn->Down`). The facade headers declare the same objects, built
   from plain-data controls (`vcl_model.h`), so the core compiles unchanged.
   The wx GUI will bind real widgets to these models.

4. **Upstream forms compiled unchanged.** `vcl_model.h` reproduces the VCL
   behaviour the form code relies on: setting `ItemIndex` updates `Text`,
   `Text` selects the matching item, changing a checkbox's `Checked` fires
   `OnClick`, `Text` is a `TControl` property (so `((TEdit*)combo)->Text`
   works), combo-box items read out of range return `''` like Win32. At
   build time `tools/dfm2cpp.py` turns each form's `.dfm` into code that
   creates its controls with their initial state and binds their events,
   called where the VCL would stream the `.dfm` (one guarded line in each
   constructor). `HW_.cpp` and `kb_.cpp` are compiled this way; CMake
   compiles copies from the build tree so their includes of other forms
   resolve to the facades.

5. **Win32 at the edges.** Keyboard state (`GetKeyState`), the winmm joystick
   API, Win32 file handles (IDE images), `LoadLibrary` (always "not found", so
   the built-in FDC emulation is used) and `_fullpath` are implemented on POSIX
   in `port/compat/win32_compat.c`.

6. **64-bit fixes.** `DWORD` is `uint32_t` (it was `unsigned long`, which is 64-bit
   on x86_64). `rzx_u32` is `uint32_t`. The ZXpand file descriptor ↔ pointer
   casts go through `intptr_t`.

7. **Paths.** Folder constants use `/` under `EO_LINUX_PORT`. The path-splitting
   helpers accept both separators (`IS_PATHSEP`), so old INI files and snapshots
   still work.

## Changes to upstream files (besides `#include` lines)

All changes are guarded by `EO_LINUX_PORT` or are harmless on Windows:
`configuration.h` (32-bit `DWORD`, path separators), `zx81config.cpp` (folder
constants, `PrependFolder`), `Utils.cpp` (path splitting), `libdsk/config.h`
and `lib765/config.h` (Linux configuration), `rzx/rzx.h`, `zxpand/ff.cpp`
(64-bit), `Utils.cpp` (`EnumeratePorts`: Linux serial ports),
`memoryWindow.h` (`__property BaseAddress`),
`Parallel.cpp`/`SerialPort.cpp` (fixes above),
`Interface1.cpp`/`MakeHDF.cpp` (fixes above), `tzx/tzxevent.cpp` (stop at the end of the tape when the
selected block is past the last one, instead of running off the block table),
`sound/SoundForm.cpp`, `tzx/TZXMan.cpp`, `BasicLoader/BasicLoaderOptions_.cpp`
(one guarded line creating the controls), `floppy.c`,
`wavtape/WavCInterface.cpp` (facade include), `BasicLoader/IBasicLoader.cpp`
(C++11 stream test), `sound/sound.cpp` (double `delete` on
re-initialisation), `tzx/tzxsave.cpp` (saving a `.p` from a deck without a
program read past the block table), `HW_.cpp` (computed the RAM size with the
*previous* machine's base RAM when switching machine type; `vector` iterators
used as pointers), `HW_.cpp`/`kb_.cpp`/`About_.cpp`/`Artifacts_.cpp`/`Speed_.cpp`/`zx97Config.cpp`/
`tzx/tzxEdit*.cpp`/`Interface1.cpp`/`Plus3Drives.cpp`/`MakeHDF.cpp`/
`zxprinter/zxprinter.cpp`/`memoryWindow.cpp`/`SoundOP.cpp`/`SplashScreen.cpp`/BasicLister forms (one guarded line creating the controls; `About_.cpp` also guards its Win32
version-resource code), the Z80 core including `configuration.h` instead of a stray
`config.h`, and fixes for compiler warnings that are real bugs:
`BasicLister/IBasicLister.cpp` (a line's length read with two `++` in one
expression: the byte order was up to the compiler), `Keypad/keypad.cpp`
(returned an uninitialised value when Right Ctrl was not held),
`BasicLoader/IBasicLoader.h` (virtual destructor: loaders are deleted through
the base class), `zxpand/zxpandcom.cpp` (`%ld` with a 32-bit `DWORD` on
64-bit Linux), `zx81/zx81.cpp`, `Spectrum/spec48.cpp` and
`lib765/765fdc.c` (`x = (++x) & n` and a double assignment, rewritten with
the same meaning), `1772/1770disk.c` (`return NULL` from an `int` function).

The remaining warnings are harmless and left in upstream's code:
`-Wmaybe-uninitialized` (switches covering every case), `-Wconversion-null`
(`NULL` passed as the integer 0), `-Wstringop-truncation` (4-byte WAV chunk
IDs and a zero-filled RZX name, deliberately unterminated),
`-Wint-in-bool-context` (`scale * single_step ? 1 : 500` in spec48.cpp:
`scale` is 1 or 2, so it means what it says) and `-Wtrigraphs` (a `???=` in a
ZX80 token table, meant literally).

The git history keeps these layers apart: the first commit is the pristine
import, the second the mechanical include rewrite, and later commits the port.
`git diff <import-commit> -- src` shows every upstream change.

## Help: documentation and examples

Help > Interface Manuals/Technical Details and the two Interface
Utilities/Examples submenus are built at start-up from the data directory's
`Documentation/` and `Examples/` folders, as upstream does
(`TForm1::BuildDocumentationMenu` etc., ported in forms.cpp; items open with
`xdg-open`: a document's `.txt`/`.pdf`, the URL in a `.web` file, the file
a `.ref` points to, or an example's folder).  The source release has neither
folder: `src/Documentation/` (2.2 MB of text) and `src/Release history.txt`
and `src/Examples/` (134 programs, tapes and disk images: 275 MB on disk,
mostly empty disk-image space, ~5 MB compressed) come from the Windows 1.41
binary release, `EightyOne V1.41.zip`, whose file names are in the DOS code
page (`unzip -O CP437` gives `µSpeech`/`µSource`).

## Screenshots and memory blocks

File > Save Screenshot is main_.cpp's handler: a 24-bit `.bmp` of the
visible picture (`SaveScreenShot` in `port/core/display.cpp`, as
AccDraw_.cpp wrote it) or, on the Spectrum, the 6912-byte `.scr`.  File >
Load/Save Memory Block is upstream's `MemSave_.cpp`, compiled unchanged
(addresses and sizes in decimal or `$hex`).  The main form's
Left/Top/Width/Height follow the main window (`eo::SetMainWindowGeometry`)
for dialogs that place themselves relative to it.

## Keyboard map and display settings

Help > Keyboard Map (F1) is upstream's `Keyboard_.cpp` with its companions
`KeyboardFunctions_.cpp` (the ZX80's integral functions) and `Keypad_.cpp`
(the Spectrum 128 keypad), compiled unchanged; the pictures come from the
.dfm (7 MB of bitmaps).  For them the headless VCL gained timers
(`TTimer`, fired from the GUI's clock through `eo::ServiceTimers`), forms
hidden until shown (as in the VCL) with the GUI showing or hiding a form's
window when its code sets `Visible`, form positions kept in step with the
windows (so the companions stay beside the keyboard), `AutoSize` forms,
the form's colour, double-click on pictures (double size) and key events
for forms that handle them (typing into the keyboard map reaches the
machine).

Options > Display Settings (F5) is upstream's `Fullscreen.cpp`: the
resolution list shows the current screen (`EnumDisplaySettings`; the
port does not switch modes) and Stretch / Letterbox / White Letterbox
decide how the picture fills the screen in full screen (Esc).  The
Windows renderer choice is hidden.

PC keys on the ZX80 (upstream's table in `kbstatus.cpp`): PC Shift is the
ZX80 SHIFT, PC symbol keys type the same ZX80 symbol (`;` = SHIFT+X, `[`
= `(`, Backspace = RUBOUT, Ctrl = EDIT, ...).  Upstream sent SHIFT+K
(`+`) for the PC `-` key; a guarded line sends SHIFT+J (`-`), as the
numeric pad's `-` already did.  Test: the key matrix after PC `-`.

## WAV loader

`wavtape/wavload_.cpp` (Tools > Wav Loader, Ctrl+F10) is upstream's,
compiled unchanged; it replaced the port's rewrite of the deck.  Its window
draws the waveform on the form, so the headless VCL has a form canvas
(`TCanvas`: pen, brush, `MoveTo`/`LineTo`/`FillRect`/`Clear` into a buffer
of `TColor`s) which FormView paints as the dialog's background, together
with the form's bevels.  As on Windows, showing or resizing a form erases
the canvas and runs `OnResize` then `OnPaint`; dragging on the form calls
`OnMouseMove` (the loading threshold).  FormView also shows scroll bars
(not on forms with a grid, which scrolls itself) and form status bars,
kept along the bottom by `TForm::AlignStatusBars`; `dfm2cpp.py` reads
collections such as the status bar's panels.  `AnsiString += number`
appends digits, as in the VCL.

## ZIP archives

`ZipFile_.cpp` is upstream's, compiled unchanged with the minizip copy in
`src/zlib/minizip` (`unzip.c`, `ioapi.c`) against the system zlib.  Opening
a `.zip` (File > Open Tape, Load Snapshot, the Tape Manager, drag-and-drop
and the command line through `eo::ExpandZip`) extracts the archive's program
to the temporary folder, or first asks which one when there are several
(the form's list box: `TListBox` in the headless VCL, a `wxListBox` in
FormView).  Disk and cartridge images in archives wait for their devices.

## TV emulation and speed

`Artifacts_.cpp` (TV Emulation, F10) and `Speed_.cpp` (Speed, F9) are
upstream's, compiled unchanged: the TV form computes the palette and the
sync tolerances (`TArtifacts::TrackBarChange`), which the port's display
code used to duplicate.  Their `[ARTIFACTS]`/`[SPEED]` settings and the open
state (`DisplayArt`, `Speed1`) persist as upstream.  Not ported: upstream's
automatic frame-skip adjustment (TForm1's fps timer), so "Enable Frame Skip"
just draws every frame (skip 0) as when it is off.

## Menus and About box

The main window's menu bar is upstream's: `tools/dfm2cpp.py` creates every
item of `main_.dfm` (TMainMenu, captions, shortcuts, check marks) and
`port/gui/menubar.cpp` shows them as a wx menu bar, rebuilding a menu when
items are shown/hidden and syncing checks and enabled states from the model.
Each item runs its upstream handler, ported in `port/forms/forms.cpp`; items
whose handler the facade (`port/facade/main_.h`) doesn't declare call
`TForm1::NotPorted`, which names the item in a message.  The handlers change
the model only (zoom checks, `FullScreen`, `StatusBar1->Visible`,
`emulation_stop`, `CloseRequested`) and the window follows
(`MainFrame::ApplyWindowState`).  The `[MAIN]` ini section is read and
written as upstream (`TForm1::LoadSettings/SaveSettings`, ported subset).
Checked against the Windows original under Wine.
Deliberate differences: Help > Check For Updates is hidden (the port is not
released through upstream's SourceForge page); the TV emulation form's slider
icons are shown at half size (`TImage::DisplayScale`, a port-only property
set in forms.cpp); the About box shows the port's ZX81 picture
(`port/resources/zx81.png`, 128x128, compiled into the program by
`tools/bin2c.py`) instead of upstream's drawing, and not the "info" icon by
the dedication.  The same picture is the program's icon (main window and
dialogs, `port/gui/appicon.cpp`); upstream's `icons/zx81.ico` was removed.
View > Zoom has a port-only **300%** item (`N3001`, Ctrl+F3 - the key left
free by upstream's Ctrl+F1/F2/F4), created in the `TForm1` constructor
between 200% and 400% and saved as `N3001` in `[MAIN]` (upstream ignores the
key).  The Tape Manager's and the Wav Loader's buttons show KDE Plasma (Breeze) icons instead of
upstream's small bitmaps, which looked distorted when scaled: a port-only
`TSpeedButton::IconName` (freedesktop icon name, set in forms.cpp) that
FormView loads through GTK from the `breeze` theme (`breeze-dark` on a dark
desktop, then the desktop's own theme), falling back to the bitmap if no
theme has it.  New/Open/Save: `document-new/open/save`; sound:
`audio-volume-high`; flash load: `quick`; auto start/stop:
`media-playlist-repeat`; auto LOAD: `media-playlist-play`; transport:
`media-skip/seek-backward`, `media-playback-stop/start`,
`media-seek/skip-forward`; the Wav Loader's also `media-record` and
`document-export` (convert the next block to TZX).

Tooltips: every form control with a `Hint` shows it on hover.  FormView
sets a widget's tooltip only when the text changes - setting it on each
sync (many times a second) restarted GTK's hover timer, so none appeared.

Note that desktops such as KDE Plasma and Fluxbox bind Ctrl+F1..F4 to
switching virtual desktops, so those shortcuts may not reach the program;
the menu always works.

The About box is upstream's `About_.cpp` (compiled with `GetVersionNumber`
from forms.cpp instead of Win32 version resources), with its pictures
(`TImage` `Picture.Data`), bold/underlined/coloured labels and the clickable
link, plus one line added by the port under the last copyright line:
"© 2026 Antonio Leal (macOS Port)" (`AddPortCredit` in forms.cpp).

## ZX97 options and the tape block editors

The ZX97 Lite options (Hardware > Advanced Settings > More..., upstream
`zx97Config.cpp`) and the Tape Manager's six block editors (`tzx/tzxEdit*.cpp`:
pause, text/group, archive info, hardware info, general data, standard/turbo
data; Edit... or a double-click on a block) are compiled from upstream.  The
model gained `TMemo` (with `TStrings::Text`, lines ending in CR LF as in the
VCL), `TShape` (painted under the form's group boxes, as the opaque VCL
windows hide them), `TScreen::Monitors`/`Forms::TMonitor` for
`TTZXFile::FindMonitor`, `TForm::ActiveControl` (focused on show) and
`Font.Name` (Fixedsys/Courier memos use a fixed-width font).

GTK's text and combo boxes are ~34 pixels high, but the forms were laid out
for Windows' 21; FormView gives them less padding through a CSS class
(`CompactStyle`, wxGTK only), so rows of them (the archive editor, the
hardware form's tabs) no longer overlap.

Fix found while testing: selecting the empty row after the last block while a
tape plays set `CurBlock == Blocks`, and the player then stepped through the
whole block table and beyond (SIGSEGV in `TTZXFile::StateChange`).  A guarded
check in `tzx/tzxevent.cpp` stops the tape instead.

## Interface 1 and the Drives window

Upstream's `Interface1.cpp` (microdrives and the RS232 port; Options >
Ports > ZX Interface 1 RS232), `Plus3Drives.cpp` (File > Drives...: floppy
disks, microdrive cartridges, IDE hard disk images) and `MakeHDF.cpp` (a
new .hdf image) are compiled from upstream.  Windows-only pieces:

- `port/compat/CPort.hpp`/`comms.cpp`: the ComPort library's `TComPort` on
  a POSIX serial device (termios; received bytes announced through
  `OnRxChar` by a 10 ms timer).  Upstream's `EnumeratePorts` (Utils.cpp,
  guarded) lists the serial ports present as `COMn (/dev/ttyS0)`,
  `/dev/ttyUSB*`, `/dev/ttyACM*` (so upstream's "COM" checks work); opening
  one needs membership of the `dialout` group, else upstream's "Could not
  open port" message appears.  Printer ports (LPT) are not listed.
- `port/compat/ScktComp.hpp`: the VCL's `TClientSocket`, a non-blocking
  TCP connection (the RS232 "TCP/IP..." choice).
- Physical drives (`DetectPhysDrives`) are Windows device paths and are not
  found; .hdf/.vhd image files work.

Model additions: `TUpDown` (its own class: Increment, Wrap, Orientation,
`OnClick(Sender, TUDBtnType)`; a GTK spin button), `TProgressBar` (a
gauge), zero-filled allocation of every `TObject` (`operator new`, as the
VCL's `InitInstance`: Interface1.cpp relies on its FILE* members starting
NULL), and form sizes that follow form code: `Width`/`Height` are always
the client size plus an 8x27 frame, and changing either the client or the
outer size (the Drives window fits its `Height` to the drive groups shown)
resizes the window and moves anchored controls.  Form buttons use GTK's
exact-fit size with compact padding, so the .dfm widths hold.

Upstream fixes: `MDVLoadFile` cleared a full cartridge's worth of memory in
a buffer the size of a shorter non-.mdr file (heap overflow);
`TCreateHDF::OKClick` carried on writing when the image could not be
created.  Tests: FORMAT, SAVE * and CAT 1 on a microdrive of a 48K Spectrum
(keys given to the ROM through LAST_K), the Drives window's microdrive
group, a TCP connection to a local server, and a new .hdf image.

## Large example disk images

Three example hard disk images in `src/Examples` are 16-134 MB (mostly
empty), too large for GitHub (100 MB per file).  They are kept in git, and
installed, as `<image>.tar.xz` (GNU tar `--sparse`, xz: 724 bytes to
265 KB); each user's copy of the examples (below) has them unpacked by
`tar`, sparse (about 1 MB on disk).  To add another large file:
`tar -C <dir> --sparse --owner=0 --group=0 -cJf <file>.tar.xz <file>`.
(Earlier builds unpacked them in the source tree; `build.sh -x` removes
those copies, and `.gitignore` lists them.)

## Installing and the user's folders

On macOS the app is installed by dragging it to Applications (from the
disk image, see "macOS port"); it carries its data:
`ROMs/`, `ROM Cartridges/`, `Documentation/`, `Examples/`,
`NV_Memory/`, `ZXpand_SD_Card/` and `Release history.txt`.  The emulator
writes to some of these, so on first run each user gets copies in
`~/Library/Application Support/EightyOne/` (`seedUserFolders`,
port/core/emulator.cpp): the
non-volatile memory images (divIDE, ZXCF, ZX1541, ZX97, ZXpand EEPROM:
guarded `emulator.configpath` instead of `emulator.cwd` in HW_.cpp,
zx97Config.cpp and zxpand/smbsd.cpp), the ZXpand's SD card
(`dirGetExeLocation`, port/host/zxpand_dirlib.cpp) and the examples (the
Help menus open them; their disk images can be written to; the large ones
are unpacked from `.tar.xz` with the system `tar`).  `NV_Memory/`
and `ZXpand_SD_Card/` come from the Windows release (`ZX1541.nv` renamed
`zx1541.nv`, the name the code uses).

The Linux packages (Slackware, Debian, Linux Mint, Arch) are not part of
EightyOne-macOS; they are in EightyOne-Linux.

## Game controllers

Upstream reads controllers through the Windows multimedia joystick API
(`Joystick/Joystick.cpp`: `joyGetPosEx`, X/Y and Z/R axes, 10 buttons any
of which is fire), emulated in `port/compat/win32_compat.c` with 16 slots.
`port/gui/gamepads.cpp` fills them from SDL3 every frame: a known gamepad
gives its left stick or D-pad as X/Y, its right stick as Z/R (upstream
reads both as directions), and A/B/X/Y, the shoulders, Back, Start and the
two triggers as the buttons; any other joystick its first four axes, its
first hat and its buttons.  Controllers keep their slot ("Game Controller
N") while plugged in; plugging one in or out calls `eo::JoysticksChanged`
(InitialiseJoysticks + the menus).  The GUI looks for controllers before
the machine starts, so a saved Joystick1Controller survives (upstream drops
a choice whose controller is missing at start-up).

Control > Select Joystick 1/2 Game Controller is upstream's
`BuildMenuJoystickSelection`, keeping a fixed set of items (the menu bar
holds on to them) instead of clearing and re-adding them, and naming the
controller: "Game Controller 1 (Xbox 360 Controller)".  The port's
`UpdateJoystickMenuOptions` had lost upstream's `SetJoystick1/2Controller`
calls, so a chosen controller was never read; restored.

Tests: `eo-core-tests` publishes a controller, selects it in the menu and
reads directions and fire through upstream's ReadJoystick1, then unplugs
it; `eo-gamepad-tests` drives an SDL virtual gamepad through
`gamepads.cpp` (`--list` prints the real controllers SDL finds).

## ZX Printer, Centronics and TS2050 ports

Upstream's `zxprinter/zxprinter.cpp` (View > ZX Printer: the paper with
Save, Clear, Feed and the carriage/feed speed options), `Parallel.cpp`
(Options > Ports > Centronics Printer Port: to a file, TCP/IP or a serial
device) and `SerialPort.cpp` (Options > Ports > Timex TS2050: the 8251
serial port, to a file, TCP/IP or a serial device) are compiled from
upstream; their stubs are gone.  Model additions: bitmaps with a canvas
(`Graphics::TBitmap`: `Width`/`Height` resize it keeping the drawing,
`Canvas->Pixels[x][y]`, `CopyRect`, `SaveToFile` as a 24-bit .bmp), a
`TImage`'s `Canvas` (its picture's bitmap, as in the VCL; FormView shows
it as it changes), `clLtGray`/`clDkGray`, and `OnMouseDown`/`OnMouseUp`
(the Feed button feeds while held).  `TComPort` gained what the 8251 uses:
`BeginUpdate`/`EndUpdate`, `StrToBaudRate`, DTR/RTS/break control, and
`OnCTSChange`/`OnDSRChange`/`OnBreak`/`OnError` from the modem lines and
the driver's error counters (polled with the received bytes).

Upstream fixes: `Parallel.cpp`'s `OKClick` named the chosen port `Port`,
hiding the member of that name, so a serial device was never selected as
the printer port's output; `SerialPort.cpp`'s default output file is
`~/rs232.txt` instead of `c:\rs232.txt` (guarded).  `floppy.c` includes
the real `Parallel.h` again (it is C-safe).  Tests: COPY on a ZX81 prints
the screen; the printer and TS2050 ports write to a file and, through a
pseudo-terminal, to and from a serial device.

## The debugger (phase A) and snapshot tests

Tools > Debug Window is upstream's `DebugWin/`: the debugger (registers,
stack, I/O ports, disassembly with symbols, execute/read/write/I/O
breakpoints with hit counts, Step/Over/Out/Run, continuous update, the
display generation state), its dialogs (edit value and flags, set
breakpoint, search sequence), the CPU history (`Hist.cpp`), the symbol
browser (`SymBrowse.cpp`) and the profiler with its sample editor and
plot.  The memory viewer (`memoryWindow.cpp`) and the live memory overview
(`LiveMemoryWindow_.cpp`) draw with GDI text and DIB sections; they were
ported later (see the memory viewer and live memory sections below).

Model additions: `TRichEdit` (a memo), `TToolBar`/`TToolButton` (laid out
left to right by `Arrange`; check buttons toggle `Down`), `TListView`
(report rows and columns, `OnSelectItem`), owner-drawn grids (`OnDrawCell`
picks a row's text colour: disabled breakpoints in grey), canvas `Font`,
`TextRect`/`TextOut`/`TextExtent` (text drawn later: see the memory viewer), grid
`Selection`/`MouseToCell`, `PopupMenu->Items->Items[i]`, menus of another
form (`Dbg.MemDumpPopup`, `FindFormComponent`), `ScreenToClient` on
controls, `OnKeyPress`, Delphi `Format`/`ARRAYOFCONST`, `CompareText`,
`AnsiCompareIC`, `Clipboard()` (through `IHost::SetClipboardText`).
FormView gives every control `OnMouseDown`/`OnMouseUp` and, on a right
click, `OnContextPopup` and its `PopupMenu` (the debugger's register
labels); grids without fixed rows have no header.

Forms are created as the VCL's `Application->CreateForm` does
(`CreateForm` in forms.cpp): the global pointer is set before the
constructor runs (TDbg's uses `Dbg`), on zero-filled memory.

Found on the way: SDL's event subsystem (started with the game
controllers) caught SIGINT/SIGTERM, so the program could not be killed or
logged out of (`SDL_HINT_NO_SIGNAL_HANDLERS` in gamepads.cpp, tested in
eo-gamepad-tests); changes made in a non-modal window gave the keyboard to
the emulator after each keystroke, so only the first character reached
its text box (`MainFrame::OnModelChanged(false)` for forms).

Tests: an execute breakpoint stops the ZX81 at the ROM's KEYBOARD
routine, Step runs one instruction, Run resumes; snapshots (.z81, 48K
.z80 and .sna, 128K .z80) restore RAM and the registers after the machine
is scrambled (a .sna loads the interrupt flip-flops as 4, which the Z80
core reads as on).

## The memory viewer and the GDI emulation

The debugger's Memory button (and the symbol browser's Show Memory) opens
upstream's `memoryWindow.cpp`: hex/word/binary/decimal views or hex with
the machine's characters, changed bytes in red with first/previous/next/
last change buttons in the status bar, the byte under the pointer
highlighted, a click edits it (when stopped), the right button's menu
(views, jump to the word under the pointer, find, clear highlights), the
mouse wheel and the address arrows scroll.

It draws with Win32 GDI, which `port/compat/gdi.cpp` emulates on the
model's canvases: device contexts (`Canvas->Handle`, `CreateCompatibleDC`),
`CreateCompatibleBitmap`/`CreateDIBSection`, `SelectObject`, `BitBlt`,
`StretchBlt`, `FillRect` (system colour brushes), `GetPixel`/`SetPixelV`,
`SetTextColor`/`SetBkColor`/`SetBkMode`, `TextOut`, `GetClientRect` (a
form's `Handle` is the form).  System colours stay symbolic (the GUI
resolves them from the theme).  Text, on GDI DCs and `TCanvas`
(`TextOut`/`TextRect`), uses a built-in 8x13 font, `port/compat/font8x13.inc`,
generated once by `tools/pcf2c.py` from X11's public-domain misc-fixed
`8x13` font, so the core needs no font renderer.  A `TBitmap` loaded from a
.bmp (the machine's character set, `machine.cset`) is decoded when its
`Handle` is used.

Also for it: `Invalidate`/`Repaint` make FormView run the form's `OnPaint`
again; forms get `OnClick`, `OnMouseDown`/`Up`, `OnMouseWheel` and their own
`PopupMenu`; `OnMouseMove` is reported on every move with the buttons held
(VCL); `TStatusBar::Perform(SB_GETRECT)`; message maps
(`BEGIN_MESSAGE_MAP`...) compile to nothing; `TUpDown::OnChangingEx`, and
up/down arrows drawn as two small buttons in the .dfm's size.  The
position of track bars, scroll bars and up/downs is now a property as in
the VCL: setting it keeps it within Min..Max and fires `OnChange` when it
changes (the viewer scrolls through its scroll bar's `OnChange`).  In
`memoryWindow.h` a guarded small class stands for C++Builder's
`__property int BaseAddress`.  Test: the viewer's canvas shows the address
column, unchanged bytes in the text colour, a changed one in red, and the
ZX81 characters.

Fix (my report: a crash scrolling the memory viewer on a Spectrum):
at the end of the scroll range the last rows run past $FFFF; upstream's
character column read those addresses before checking them, and the word
view read $10000 for the word at $FFFF.  The Spectrum's paging indexes
its banks with them and crashed.  Two guarded lines in `memoryWindow.cpp`
keep the reads within $0000-$FFFF.  Test: every view painted at the end
of a Spectrum's memory reads no address outside it.

## The live memory overview

Tools > Live Memory View is upstream's `LiveMemoryWindow_.cpp`: the whole
memory (or a range from its Range menu) as a picture, 256 addresses per
row, reads in red, writes in blue, executed code fading, the address under
the pointer in the status bar.  It draws into a DIB section stretched onto
the form, both from the GDI emulation.  Its menu bar (a VCL `TMainMenu`
on a non-main form) is shown by FormView as a strip of buttons above the
form, each opening its menu; controls, the canvas and mouse positions sit
below it.  dfm2cpp now also passes components' `Tag` (the Range items carry
their size in it; the debugger's Break On Read/Write items their
breakpoint type, which were silently adding execute breakpoints).  Tests:
the overview shows the ZX81 ROM's reads in red and RAM writes in blue;
Break On Write adds a write breakpoint.

## The last menu items

- **View > Annotations**: the ZX81 display's timing colours (sync pulses,
  NMI/INT routines, wait states...), which the core already drew
  (`emulator.Colourise*`).  Each item shows its colour as a menu picture
  with a tick when on, as upstream's image list does: the model's
  `TMenuItem::ImageIndex`, drawn by the form's `MenuImage` function and
  shown as a plain item with a bitmap (GTK 3 shows pictures only when
  told to, and not on check items).  Saved in the settings; off and
  disabled for machines without them (`EnableAnnotationOptions`).
- **View > Gather Windows / Bring Windows to Front**: the open windows
  20 pixels apart from the middle of the main window (which the port does
  not move), or raised (`TForm::BringToFront`, done by FormView).
- **Options > Configuration**: saved configurations are .ini files in the
  settings folder, listed to load and to delete (`BuildConfigMenu`);
  loading one applies every window's settings and hard-resets.  Reset To
  Default Settings deletes EightyOne.ini and starts the program again
  without saving (`Restart`, `execv` of /proc/self/exe after the wx main
  loop).
- **Tools > Sound Output**: upstream's `SoundOP.cpp`, the sound wave of
  each frame drawn on its canvas.
- **Tools > BASIC Listing**: upstream's `BasicLister_.cpp`,
  `BasicListerOptions_.cpp` and `BasicListingFormatInfo_.cpp`: the
  program in the machine's own font (GDI emulation), 100% or 200%, line
  ends, a click selects a line and shows its addresses, save as text or
  .bmp.

For these, the model and FormView gained `Align` (alTop/Bottom/Left/
Right/Client for a form's controls, VCL order; tool bars default to the
top, status bars to the bottom), tool buttons with `AutoSize` sized to
their captions, a check tool button whose handler toggles `Down` itself
(upstream does both), an editable combo box as wide as its widest item,
`TScreen::Cursor`, `TOpenDialog::Options`, `TBitmap::ReleaseHandle`
(saving a GDI bitmap), and dfm2cpp only expects a form's `__published`
members in its .dfm.

Not ported, as upstream hides them: Control > RZX (playback; `Visible =
false` in main_.dfm), Help > Help Topics (a .chm), and Check For Updates
(upstream's SourceForge page, hidden in the port).

## The splash screen

Upstream's `SplashScreen.cpp` (the keyboard picture, "Initialising ..."
and a progress bar) is shown while the windows are created, one step per
form with upstream's captions (`splashImpl.cpp`; in `CreateForms` a table
keyed by each form's global pointer), unless View > Show Splash Screen is
off (`ShowSplash` in the settings).  The GUI draws it in between through
`IHost::UpdateForms` (UI events only, so no input reaches the half-started
emulator).  A `bsNone` form is a borderless, stay-on-top window centred on
the screen.  The port creates its windows in a few milliseconds, so the
splash then stays up for 1.5 seconds over the running emulator (a click
closes it sooner) instead of vanishing at once.  It is shown at 75% of
its design size (my request; guarded lines in the constructor scale the
controls and the label font and stretch the picture; FormView now also
scales fonts smaller than the default -11 down).  Test: the progress
reaches the last step, the machine.

## Memory window font

The forms' canvases are drawn at .dfm size and scaled up by the GUI
(e.g. 1.23), which made the memory viewer's 8x13 bitmap text blocky and
uneven.  Opaque text (`TCanvas::TextOut`/`TextRect`, GDI `TextOut`) is now
also recorded on the canvas as a text run (cells, text, colours and a hash
of the pixels it covers); GDI `BitBlt` carries the runs along with the
pixels (the viewer draws offscreen first).  FormView paints the scaled
pixels, then draws every run whose pixels are unchanged again with a real
monospace font fitted to the scaled 8x13 cells, character by character on
its background.  The pixels keep the built-in font, so anything else that
reads them is unaffected; a run drawn over fails its hash and is left as
pixels.  Test: the address is an intact run; a pixel drawn over it
invalidates it.

The machine's characters (the memory viewer's character column, the BASIC
lister) are images copied from `machine.cset` with GDI `BitBlt`/
`StretchBlt`, which marks the destination canvas `PixelArt`.  FormView
scales such a canvas to a whole multiple with sharp pixels, then averages
it down to the window's scale (e.g. x2 then to x1.23), so every ZX pixel
ends up the same size instead of some rows and columns doubled.  Test: the
viewer's canvas is marked.

## Unneeded files removed

Files the Linux build, its tests and its installation do not use were
removed (the list came from the build's dependency files plus every
`${SRC}/...` path in CMakeLists.txt and the installed data directories):
C++ Builder project files (`*.bpr`/`*.bpg`/`*.bpf`), prebuilt `*.lib`,
Windows resources (`*.res`/`*.rc`/`*.manifest`), the artwork sources
(`*.psd`, `src/icons/`, `src/KBPics/`: the forms' pictures live in the
.dfm files), the bundled zlib except the minizip files used (the system
zlib is linked) and libdsk's DOS/Windows/JNI drivers.  Kept on purpose:
upstream sources the port does not compile (`main_.cpp`, the reference
for `port/forms/forms.cpp`, and the other Windows-only units), so `src/`
stays comparable with upstream releases, and the licence texts.  The
port stays in `port/`, separate from upstream's `src/` (the facade
headers `main_.h`, `AccDraw_.h`, `SoundDX.h` must not share a directory
with upstream's).

## Fixes from the first builds on other distributions

- Newer GCC (16) deleted the `memset` in `TObject::operator new` that gives
  upstream forms their zero-filled start (an object's storage is undefined
  until its constructor runs), so `TParallelPort::OKClick` `fclose()`d a
  garbage `OutFile` at start-up.  CMakeLists.txt adds
  `-fno-lifetime-dse` to the C++ flags when the compiler has it.
- Closing a modal form from its own handler (the About box's OK:
  `TForm::Close()`) hid the wx dialog, which in wxGTK already ends the
  modal loop, then `AfterUserAction` called `EndModal` again ("EndModal
  called twice" assertion).  `FormView::FormHidden()` now ends the loop
  once with the form's result; `AfterUserAction` checks `IsModal()`.
- `floppy.c` saved the Larken disk with `open(O_CREAT)` and no mode
  (random permissions; a compile error with `_FORTIFY_SOURCE`): now
  `O_CREAT | O_TRUNC`, mode 0644.

## Word-wrapped labels

`TLabel::WordWrap` (passed by dfm2cpp) wraps a label's caption to its
width, so the BASIC lister's Info window (long notes in fixed-width
labels) fits instead of running off the right edge.  Only labels laid
out for more than one line (taller than 19 .dfm pixels) wrap: a one-line
label keeps its line, as it fitted in the VCL (the About box's credits
would otherwise break, the toolkit's font being a little wider).
FormView's sync ignores `Wrap()`'s line breaks when comparing the shown
text with the caption.  Test: the Info notes are multi-line wrapped
labels.

## Compiler warnings (port)

The port's own code (`port/`, the generated `_dfm.cpp` files) compiles
without warnings, also with `-Wextra` and none of the build's `-Wno-...`
options.  The build's remaining warnings are upstream code in `src/`.
One came from the port's choice of the system zlib: minizip's decryption
keeps zlib's CRC table as `unsigned long`, the system zlib's is 32-bit
`z_crc_t`; `unzip.c` is now compiled with `NOUNCRYPT` (`ZipFile_.cpp`
never opens password-protected entries).

## Code comments

The port's code is commented (my request): each file says what it
replaces or does; each function its purpose, inputs and outputs where not
obvious (a function emulating a Win32/VCL call names it and notes only the
differences); non-obvious members and constants a short note.  Done:
all of `port/` (compat, gui, core, host, forms, facade, headless,
tests) and `tools/` (Python docstrings).

## Question boxes

Upstream's `MessageBox` questions (MB_OKCANCEL, MB_YESNO, MB_YESNOCANCEL)
used to be shown as plain messages and answered OK / Yes.  They now go to
`IHost::AskQuestion`, which the GUI shows as a modal dialog with those
buttons and the icon asked for (Esc or closing it: Cancel, or No without
a Cancel button); the answer returns to the caller as IDOK / IDCANCEL /
IDYES / IDNO.  The headless default still answers OK / Yes.  Affected: the
profiler's "delete this entry?", the hardware dialog's ZXpand+ facilities
question, and the hard disk picker's "create it?" (Plus3Drives.cpp).
Test: questions reach the host with their buttons and icon, and its
answer comes back.

The hard disk picker (`TP3Drive::SelectHardDiskImage`) returned NULL as
its file name when cancelled, which the port's AnsiString makes "0"
(g++'s NULL is an integer); its callers compared with NULL, so it worked
only because a chosen file always ends in .hdf/.vhd.  Guarded lines make
it return an empty name and the callers test IsEmpty().  Test: cancelling
the dialog, or the "create it?" question, attaches nothing.

## Next steps

macOS, still to try:

- Sound (SDL3 audio) and game controllers on a Mac with them; the gamepad
  tests pass with SDL's virtual gamepad.
- The arm64 half on an Apple Silicon Mac (built, not yet run).
- `packages/macOS/make-dmg.sh` end to end, and the disk image on a Mac
  that has never built the project (Gatekeeper, ad hoc signature).
- The forms with Cocoa's small controls, form by form, as was done for GTK.

Deferred (I said "forget it for now"):

- **External ROMs?** load the ROM files from
  outside the program's data directory instead of only `EO_DATADIR/ROMs`
  (e.g. a user folder such as `~/.config/EightyOne/ROMs` searched first, or
  a package that installs no ROMs), so ROM images can be added or replaced
  without touching the installation.
