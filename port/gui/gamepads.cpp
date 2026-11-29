/* EightyOne Linux port - game controllers through SDL3.
 *
 * Upstream reads controllers with the Windows multimedia joystick API
 * (joyGetPosEx): X/Y and Z/R axes, 0..65535 centred on 32767, and up to 10
 * buttons, any of which is fire.  This publishes SDL3's controllers in that
 * form: for a known gamepad, the left stick or the D-pad as X/Y, the right
 * stick as Z/R (upstream reads both as directions) and the face, shoulder
 * and trigger buttons plus Back and Start as the 10 buttons; for any other
 * joystick, its first four axes, its first hat (as X/Y) and buttons.
 *
 * This program is free software; you can redistribute it and/or modify
 * it under the terms of the GNU General Public License as published by
 * the Free Software Foundation; either version 2 of the License, or
 * (at your option) any later version.
 */
#include "gamepads.h"

#include <SDL3/SDL.h>
#include <stdio.h>

extern "C" void EO_SetJoystick(int id, int connected, const char* name,
                               unsigned x, unsigned y, unsigned z, unsigned r, unsigned buttons);

namespace {

const unsigned Centre = 32767;

// SDL axis (-32768..32767) -> winmm (0..65535)
unsigned Axis(int value)
{
        return (unsigned)(value + 32768);
}

} // namespace

Gamepads::Gamepads() : initialised_(false), countdown_(0)
{
        // No SDL window here: let controllers report while the emulator's
        // (wx) window has the focus.  Their state is polled every frame.
        SDL_SetHint(SDL_HINT_JOYSTICK_ALLOW_BACKGROUND_EVENTS, "1");
        // SDL's event subsystem (started with the gamepads) would otherwise
        // catch SIGINT/SIGTERM and turn them into a quit event nobody reads:
        // the program could not be killed or logged out of.
        SDL_SetHint(SDL_HINT_NO_SIGNAL_HANDLERS, "1");
        initialised_ = SDL_InitSubSystem(SDL_INIT_GAMEPAD);
        if (!initialised_)
                fprintf(stderr, "EightyOne: game controllers unavailable: %s\n", SDL_GetError());
}

Gamepads::~Gamepads()
{
        for (int i = 0; i < Slots; i++)
        {
                if (slots_[i].gamepad) SDL_CloseGamepad(slots_[i].gamepad);
                else if (slots_[i].joystick) SDL_CloseJoystick(slots_[i].joystick);
                if (slots_[i].id) EO_SetJoystick(i, 0, nullptr, Centre, Centre, Centre, Centre, 0);
        }
        if (initialised_) SDL_QuitSubSystem(SDL_INIT_GAMEPAD);
}

// Open new controllers, close removed ones.  True if anything changed.
bool Gamepads::Detect()
{
        int count = 0;
        SDL_JoystickID* ids = SDL_GetJoysticks(&count);
        bool changed = false;

        // Removed
        for (int i = 0; i < Slots; i++)
        {
                if (!slots_[i].id) continue;
                bool present = false;
                for (int j = 0; j < count && !present; j++) present = (ids[j] == slots_[i].id);
                if (present) continue;
                if (slots_[i].gamepad) SDL_CloseGamepad(slots_[i].gamepad);
                else if (slots_[i].joystick) SDL_CloseJoystick(slots_[i].joystick);
                slots_[i] = Slot();
                EO_SetJoystick(i, 0, nullptr, Centre, Centre, Centre, Centre, 0);
                changed = true;
        }

        // Added: the first free slot
        for (int j = 0; j < count; j++)
        {
                bool known = false;
                for (int i = 0; i < Slots && !known; i++) known = (slots_[i].id == ids[j]);
                if (known) continue;
                int slot = -1;
                for (int i = 0; i < Slots && slot < 0; i++) if (!slots_[i].id) slot = i;
                if (slot < 0) break;

                Slot s;
                if (SDL_IsGamepad(ids[j])) s.gamepad = SDL_OpenGamepad(ids[j]);
                if (!s.gamepad) s.joystick = SDL_OpenJoystick(ids[j]);
                if (!s.gamepad && !s.joystick) continue;
                s.id = ids[j];
                slots_[slot] = s;
                changed = true;
        }
        SDL_free(ids);
        return changed;
}

void Gamepads::Publish(int i)
{
        const Slot& s = slots_[i];
        unsigned x = Centre, y = Centre, z = Centre, r = Centre, buttons = 0;
        const char* name = nullptr;

        if (SDL_Gamepad* g = s.gamepad)
        {
                name = SDL_GetGamepadName(g);
                x = Axis(SDL_GetGamepadAxis(g, SDL_GAMEPAD_AXIS_LEFTX));
                y = Axis(SDL_GetGamepadAxis(g, SDL_GAMEPAD_AXIS_LEFTY));
                z = Axis(SDL_GetGamepadAxis(g, SDL_GAMEPAD_AXIS_RIGHTX));
                r = Axis(SDL_GetGamepadAxis(g, SDL_GAMEPAD_AXIS_RIGHTY));
                if (SDL_GetGamepadButton(g, SDL_GAMEPAD_BUTTON_DPAD_LEFT)) x = 0;
                if (SDL_GetGamepadButton(g, SDL_GAMEPAD_BUTTON_DPAD_RIGHT)) x = 65535;
                if (SDL_GetGamepadButton(g, SDL_GAMEPAD_BUTTON_DPAD_UP)) y = 0;
                if (SDL_GetGamepadButton(g, SDL_GAMEPAD_BUTTON_DPAD_DOWN)) y = 65535;
                static const SDL_GamepadButton fire[] = {
                        SDL_GAMEPAD_BUTTON_SOUTH, SDL_GAMEPAD_BUTTON_EAST, SDL_GAMEPAD_BUTTON_WEST,
                        SDL_GAMEPAD_BUTTON_NORTH, SDL_GAMEPAD_BUTTON_LEFT_SHOULDER,
                        SDL_GAMEPAD_BUTTON_RIGHT_SHOULDER, SDL_GAMEPAD_BUTTON_BACK, SDL_GAMEPAD_BUTTON_START };
                for (unsigned b = 0; b < sizeof(fire) / sizeof(fire[0]); b++)
                        if (SDL_GetGamepadButton(g, fire[b])) buttons |= 1u << b;
                // Triggers (analogue): pressed past half way
                if (SDL_GetGamepadAxis(g, SDL_GAMEPAD_AXIS_LEFT_TRIGGER) > 16384) buttons |= 1u << 8;
                if (SDL_GetGamepadAxis(g, SDL_GAMEPAD_AXIS_RIGHT_TRIGGER) > 16384) buttons |= 1u << 9;
        }
        else if (SDL_Joystick* j = s.joystick)
        {
                name = SDL_GetJoystickName(j);
                int axes = SDL_GetNumJoystickAxes(j);
                if (axes > 0) x = Axis(SDL_GetJoystickAxis(j, 0));
                if (axes > 1) y = Axis(SDL_GetJoystickAxis(j, 1));
                if (axes > 2) z = Axis(SDL_GetJoystickAxis(j, 2));
                if (axes > 3) r = Axis(SDL_GetJoystickAxis(j, 3));
                if (SDL_GetNumJoystickHats(j) > 0)
                {
                        Uint8 hat = SDL_GetJoystickHat(j, 0);
                        if (hat & SDL_HAT_LEFT) x = 0;
                        if (hat & SDL_HAT_RIGHT) x = 65535;
                        if (hat & SDL_HAT_UP) y = 0;
                        if (hat & SDL_HAT_DOWN) y = 65535;
                }
                int count = SDL_GetNumJoystickButtons(j);
                for (int b = 0; b < count && b < 10; b++)
                        if (SDL_GetJoystickButton(j, b)) buttons |= 1u << b;
        }
        EO_SetJoystick(i, 1, name ? name : "Game Controller", x, y, z, r, buttons);
}

bool Gamepads::Update()
{
        if (!initialised_) return false;
        SDL_UpdateJoysticks();
        bool changed = false;
        if (--countdown_ <= 0)          // new/removed controllers: twice a second
        {
                countdown_ = 25;
                changed = Detect();
        }
        for (int i = 0; i < Slots; i++)
                if (slots_[i].id) Publish(i);
        return changed;
}
