# EightyOne-Linux

A native Linux port of **EightyOne 1.41**, the Sinclair ZX80 / ZX81 / ZX
Spectrum emulator by Michael D Wynne, Charlie Robson and Paul Farrow.

The original is a Windows program written with Borland C++ Builder and the
VCL. This port builds the original emulator sources with GCC and CMake, and
runs them in a wxWidgets 3.2 window with SDL3 for sound and game
controllers. It is not a rewrite. The upstream code (the Z80 core, the
machines, the tape and disk systems, and the dialogs and tools) is compiled
nearly unchanged. A small compatibility layer stands in for the parts of
Windows and the VCL that it uses.

## Features

- **Machines:**
  - Sinclair ZX80, ZX81 and ZX Spectrum (16K, 48K, 128K, +2, +3 and others)
  - Timex TS1000, TS1500 and TS2068
  - Lambda 8300, TK85, ZX97 Lite, Jupiter Ace and more
- **Tapes:**
  - The TZX deck (Tape Manager) reads .tzx .tap .p .o .81 .p81 .80 .t81 .a83.
  - The WAV deck reads .wav and .csw.
  - BASIC listings (.b80 .b81 .b82 .bas .txt) are tokenised and loaded.
  - Loading can be instant (flash) or real-time, with auto-load.
  - Tapes can be saved as .tzx .tap .p .o .p81 .t81 .wav.
- **Snapshots:** .z81, .ace, .z80 and .sna. Programs can also be loaded
  straight from .zip archives.
- **Peripherals:**
  - Disk drives (+3, +D, DISCiPLE, Opus Discovery, Beta Disk 128, ZX1541, Larken), IDE / CF hard disk images and
    the ZXpand SD card
  - Interface 1 with microdrives, RS232 and network
  - ZX Printer, Centronics and TS2050 ports
  - Many sound, speech, colour and hi-res graphics interfaces
- **Input:**
  - The PC keyboard is mapped to each machine's keyboard, with a picture of
    the keyboard (F1).
  - Joysticks can be driven by any game controller SDL3 knows, or by the
    number pad.
- **Tools:**
  - The Z80 debugger, with breakpoints, history, symbols and a profiler
  - A memory viewer and a live memory overview
  - The BASIC lister, the WAV loader, sound output and TV emulation
    settings
- **Display:**
  - Zoom from 100 to 400 %, and full screen.
  - Border sizes from none to the full frame.
  - Display annotations (colourised sync and interrupt timing) on the ZX80
    and ZX81.
- **Settings:** kept per user in `~/.config/EightyOne`. Saved configurations
  can be loaded from the Options menu.

## Requirements

- GCC (C++14), CMake 3.16 or later, Python 3, zlib
- wxWidgets 3.2 (GTK 3)
- SDL3

**Slackware 15.0:** the compiler, CMake, Python and zlib are stock. wxWidgets
3.2 and SDL3 are available from SlackBuilds.org.

**Debian:** Debian 13 "trixie" or later, because SDL3 is needed:

```sh
sudo apt install build-essential cmake pkgconf python3 zlib1g-dev \
                 libwxgtk3.2-dev libgtk-3-dev libsdl3-dev
```

**Linux Mint 22** (Ubuntu 24.04 base): as Debian, but there is no SDL3
package. `packages/Mint/build-deb.sh` builds and installs one first
(`libsdl3-0`, `libsdl3-dev`, from the SDL release kept in
`packages/Mint/sdl3`).

**Arch Linux:**

```sh
sudo pacman -S --needed base-devel cmake python pkgconf wxwidgets-gtk3 sdl3
```

## Building

```sh
./build.sh          # configure and compile into build/
./build.sh -t       # ... and run the test suite
build/eightyone     # run the emulator from the source tree
```

`./build.sh -h` lists the options: clean, debug or release build, jobs, and
distclean.

By hand:

```sh
cmake -S . -B build
cmake --build build -j"$(nproc)"
(cd build && ctest --output-on-failure)
```

`-DEO_BUILD_GUI=OFF` builds only the emulation core, the headless runner
and the tests, without wxWidgets or SDL3.

The build tree is relocatable. A program built in `build/` finds its ROMs
and other data in the tree's `src/` folder, wherever the tree is moved to.

## Installing

Packages are the preferred way to install:

- **Slackware:** `packages/Slackware/EightyOne-Linux.SlackBuild` builds an
  `EightyOne-Linux` package (see `packages/Slackware/README`).
- **Debian:** `packages/Debian/build-deb.sh` builds an `eightyone-linux`
  .deb (see `packages/Debian/README`).
- **Linux Mint:** `packages/Mint/build-deb.sh` builds an `eightyone-linux`
  .deb, and the SDL3 packages Mint 22 lacks (see `packages/Mint/README`).
- **Arch Linux:** `packages/Arch/build-pkg.sh` builds and installs an
  `eightyone-linux` package with makepkg (see `packages/Arch/README`).

Each script builds the source tree it lives in, as it is on disk; no
source tarball is needed. All of them install the program as `/usr/bin/eightyone`. Its ROMs, documentation
and examples go to `/usr/share/eightyone`, and a desktop menu entry with an
icon is added.

To install without a package:

```sh
cmake -S . -B build -DCMAKE_INSTALL_PREFIX=/usr -DEO_DATADIR=/usr/share/eightyone
cmake --build build -j"$(nproc)"
sudo cmake --install build
```

## Running

```sh
eightyone [FILE ...]
```

`FILE` can be a tape, program, BASIC listing, snapshot or .zip archive. You
can also drop files on the window. The menus and keyboard shortcuts are
those of the Windows version. Esc toggles full screen.

- **Settings:** `~/.config/EightyOne/EightyOne.ini` (`$XDG_CONFIG_HOME` is
  honoured). The first run also puts writable copies of the example programs
  there, along with the non-volatile memory images and the ZXpand SD card.
- **Data directory:** set `$EIGHTYONE_DATADIR` to use ROMs from another
  directory (one containing `ROMs/`).
- **Serial ports** (Interface 1 or TS2050 RS232): your user must be in the
  `dialout` group.
- **Crashes:** if the emulator crashes, it writes a report to
  `~/.config/EightyOne/crash.log`.

There is also a GUI-less runner, used for testing:

```sh
build/eightyone-headless --machine zx81 --frames 250 --type "p2+2|" --ppm out.ppm
```

## Source layout

| Path | Contents |
|---|---|
| `src/` | The upstream EightyOne 1.41 sources, nearly unchanged. Port-only edits are marked `#ifdef EO_LINUX_PORT`. Also holds the ROMs, documentation and examples. |
| `port/compat/` | A minimal VCL and Win32 for the upstream code: controls as plain data, GDI drawing, INI files, serial ports and sockets |
| `port/gui/` | The wxWidgets front end: the main window, the display, menus, the window for each upstream form, SDL3 sound and game controllers |
| `port/core/` | Emulator start-up, the frame loop, display rendering and tape helpers |
| `port/forms/`, `port/facade/` | The ported main-window menu handlers, and headers that stand in for upstream ones |
| `port/host/` | The interface between the emulation core and its front end |
| `port/tests/` | The regression tests run by `ctest` |
| `tools/` | Build-time generators. `dfm2cpp.py` turns the forms' .dfm files into C++. `keyboards/` holds scans of real keyboards and the tracer that turns them into the keyboard map's SVGs (`port/resources/keyboards/`). |
| `packages/` | Slackware, Debian, Linux Mint and Arch Linux packaging |

[PORTING.md](PORTING.md) describes the port in detail, feature by feature,
with its design decisions and what is still missing.

## Status

Every menu item of the Windows version is available. Known gaps:

- No MIDI output.
- Physical drives can't be passed through to the IDE interfaces; image
  files work.
- Display modes are not switched for full screen; the picture is scaled
  instead.

## License

EightyOne is free software under the **GNU General Public License, version 2
or later** (see `src/gpl.txt`). The Linux port is under the same licence.

- EightyOne: © 2003-2008 Michael D Wynne, © 2011-2025 Charlie Robson and Paul
  Farrow. Upstream: <https://sourceforge.net/projects/eightyone-sinclair-emulator>
- Bundled third-party code keeps its own licence. This includes libdsk and
  lib765 by John Elliott, the Z80 core from Fuse by Philip Kendall, and the
  AY code from Z81 by Russell Marks.
- The ROM images are those distributed with EightyOne. Their copyright stays
  with their owners.
- The Linux port: © 2026 Antonio Leal.
