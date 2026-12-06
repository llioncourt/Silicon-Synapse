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

#include "motion.hpp"
#include <cstdlib>
#include <cstring>
#include <cstdio>
namespace sf_synapse {
bool motion_enabled() {
  static const bool enabled=[] {
    const char* v=std::getenv("ARES_SENSE_MOTION_MAP");
    const char* trace=std::getenv("ARES_SYNAPSE_TRACE_ONLY");
    return v&&*v&&!(trace&&std::strcmp(trace,"1")==0);
  }();
  return enabled;
}
int motion_sample() {
#if defined(_WIN32)
  // Read-only local session mapping from the actual Windows sensor provider.
  // The emulated CPU never waits on WinRT or on the provider process.
  struct Reader {
    HANDLE mapping=nullptr;
    volatile const LONG* view=nullptr;
    TiltFilter filter;
    unsigned requests=0,valid=0;
    int report(int sample){
      ++requests;if(sample!=motion_invalid)++valid;
      if(requests==1||requests%120==0)std::fprintf(stderr,"[Sense Native Motion] queries=%u valid=%u sample=%d\n",requests,valid,sample);
      return sample;
    }
    ~Reader(){if(view)UnmapViewOfFile(const_cast<const LONG*>(view));if(mapping)CloseHandle(mapping);}
  };
  static Reader r;
  if(!motion_enabled())return motion_invalid;
  if(!r.view){
    if(!r.mapping)r.mapping=OpenFileMappingA(FILE_MAP_READ,FALSE,std::getenv("ARES_SENSE_MOTION_MAP"));
    if(!r.mapping)return r.report(motion_invalid);
    r.view=static_cast<volatile const LONG*>(MapViewOfFile(r.mapping,FILE_MAP_READ,0,0,32));
    if(!r.view){CloseHandle(r.mapping);r.mapping=nullptr;return r.report(motion_invalid);}
  }
  LONG words[8]; LONG seq=r.view[0];if(!seq||(seq&1))return r.report(motion_invalid);
  MemoryBarrier();for(unsigned i=1;i<8;i++)words[i]=r.view[i];MemoryBarrier();
  if(seq!=r.view[0]||words[1]!=0x534e4d31||words[7]!=1)return r.report(motion_invalid);
  uint32_t tick=uint32_t(words[2]);
  if(uint32_t(GetTickCount())-tick>200){r.filter=TiltFilter{};return r.report(motion_invalid);}
  return r.report(r.filter.accept({tick,words[3]/1000.0,words[4]/1000.0,words[5]/1000.0,words[6]/1000.0}));
#else
  return motion_invalid;
#endif
}
}
