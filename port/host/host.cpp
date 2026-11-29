/* EightyOne Linux port - default host implementation: what a host that
 * does not override a method gets (see host.h; the headless programs use
 * these), and the current host.
 *
 * This program is free software; you can redistribute it and/or modify
 * it under the terms of the GNU General Public License as published by
 * the Free Software Foundation; either version 2 of the License, or
 * (at your option) any later version.
 */
#include "host.h"
#include <stdio.h>

void IHost::ShowMessage(const char* title, const char* text, HostMessageKind kind)
{
        static const char* const kinds[] = { "info", "warning", "error", "question" };
        fprintf(stderr, "[%s] %s: %s\n", kinds[kind], title ? title : "", text ? text : "");
}

HostAnswer IHost::AskQuestion(const char* title, const char* text, HostButtons buttons, HostMessageKind kind)
{
        ShowMessage(title, text, kind);
        return buttons == HostOkCancel ? HostOk : HostYes;
}

void IHost::FrameReady(const uint32_t*, int, int, int)
{
}

bool IHost::AudioOpen(int, int, int)
{
        return true;
}

void IHost::AudioFrame(const int16_t*, int, int)
{
}

void IHost::AudioClose()
{
}

bool IHost::FileDialog(bool, const char*, const char*, const char*, std::string&)
{
        return false;
}

void IHost::ShowForm(TForm*)
{
}

void IHost::HideForm(TForm*)
{
}

int IHost::ShowModalForm(TForm*)
{
        return 2;       // mrCancel
}

void IHost::SetClipboardText(const char*)
{
}

void IHost::UpdateForms()
{
}

static IHost defaultHost;                // used when no host is set
static IHost* currentHost = &defaultHost;

// The host the core reports to (never NULL).
IHost* GetHost()
{
        return currentHost;
}

// Installs 'host' (NULL: back to the default).
void SetHost(IHost* host)
{
        currentHost = host ? host : &defaultHost;
}
