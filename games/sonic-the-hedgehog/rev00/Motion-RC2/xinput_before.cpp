// Standalone translation unit: do not include ares/nall or its PCH here.
#if defined(_WIN32)
#ifndef WIN32_LEAN_AND_MEAN
#define WIN32_LEAN_AND_MEAN
#endif
#ifndef NOMINMAX
#define NOMINMAX
#endif
#include <windows.h>
#include <xinput.h>
#include <initializer_list>
#endif

namespace sf_synapse {
#if defined(_WIN32)
namespace {
using SetState = DWORD (WINAPI*)(DWORD, XINPUT_VIBRATION*);
SetState loadXInput() {
  // Keep a successful module loaded for process lifetime (worker may stop at exit).
  for(const wchar_t* name : {L"xinput1_4.dll", L"xinput9_1_0.dll"}) {
    HMODULE dll = LoadLibraryExW(name, nullptr, LOAD_LIBRARY_SEARCH_SYSTEM32);
    if(!dll) continue;
    if(auto fn = GetProcAddress(dll, "XInputSetState")) return reinterpret_cast<SetState>(fn);
    FreeLibrary(dll);
  }
  return nullptr;
}
SetState api() { static const SetState fn = loadXInput(); return fn; }
}
#endif
bool xinput_open() {
#if defined(_WIN32)
  return api() != nullptr;
#else
  return false;
#endif
}
bool xinput_motor(unsigned slot, unsigned weak, unsigned strong) {
#if defined(_WIN32)
  if(slot >= 4 || weak > 255 || strong > 255 || !api()) return false;
  XINPUT_VIBRATION v{};
  v.wLeftMotorSpeed = static_cast<WORD>(strong * 257u);
  v.wRightMotorSpeed = static_cast<WORD>(weak * 257u);
  return api()(slot, &v) == ERROR_SUCCESS;
#else
  (void)slot; (void)weak; (void)strong;
  return false;
#endif
}
}
