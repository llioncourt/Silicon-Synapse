#pragma once
#include "bridge.hpp"
#include <chrono>
#include <condition_variable>
#include <cstdio>
#include <cstdlib>
#include <mutex>
#include <thread>
#if defined(_WIN32)
#include <windows.h>
#include <xinput.h>
#endif

namespace sf_synapse {
inline bool flag(const char* key) {
  const char* v = std::getenv(key); return v && v[0] == '1' && !v[1];
}
struct Host {
  std::mutex mutex;
  std::condition_variable cv;
  std::thread worker;
  bool quitting = false, active = false, trace = false;
  unsigned slot = 0;
  uint64_t generation = 0;
  std::chrono::steady_clock::time_point deadline;
#if defined(_WIN32)
  HMODULE dll = nullptr;
  using SetState = DWORD (WINAPI*)(DWORD, XINPUT_VIBRATION*);
  SetState setState = nullptr;
#endif
  ~Host() {
    { std::lock_guard<std::mutex> guard(mutex); stopLocked(); quitting = true; ++generation; }
    cv.notify_all();
    if(worker.joinable()) worker.join();
#if defined(_WIN32)
    if(dll) FreeLibrary(dll);
#endif
  }
  void configure() {
    stop();
    trace = flag("ARES_SYNAPSE_TRACE_ONLY");
    const char* p = std::getenv("ARES_SYNAPSE_XINPUT");
    slot = p && p[0] >= '0' && p[0] <= '3' && !p[1] ? unsigned(p[0]-'0') : 4;
#if defined(_WIN32)
    if(slot < 4 && !trace && !dll) {
      dll = LoadLibraryExW(L"xinput1_4.dll", nullptr, LOAD_LIBRARY_SEARCH_SYSTEM32);
      if(!dll) dll = LoadLibraryExW(L"xinput9_1_0.dll", nullptr, LOAD_LIBRARY_SEARCH_SYSTEM32);
      if(dll) setState = reinterpret_cast<SetState>(GetProcAddress(dll,"XInputSetState"));
    }
#endif
  }
  bool supported() const {
    if(trace) return true;
#if defined(_WIN32)
    return slot < 4 && setState;
#else
    return false;
#endif
  }
  bool motor(unsigned weak,unsigned strong) {
    if(trace) return true;
#if defined(_WIN32)
    if(slot >= 4 || !setState) return false;
    XINPUT_VIBRATION v{};
    v.wLeftMotorSpeed = static_cast<WORD>(strong * 257u);
    v.wRightMotorSpeed = static_cast<WORD>(weak * 257u);
    return setState(slot, &v) == ERROR_SUCCESS;
#else
    (void)weak; (void)strong; return false;
#endif
  }
  void stopLocked() {
    if(active) {
      bool ok = motor(0,0);
      std::fprintf(stderr,"[Synapse] %s STOP %s\n",trace?"TRACE_ONLY":"XINPUT",ok?"OK":"IO_ERROR");
    }
    active = false; ++generation;
  }
  void stop() {
    { std::lock_guard<std::mutex> guard(mutex); stopLocked(); }
    cv.notify_all();
  }
  void run() {
    std::unique_lock<std::mutex> guard(mutex);
    while(!quitting) {
      cv.wait(guard,[&]{return quitting || active;});
      if(quitting) break;
      auto g = generation;
      if(!cv.wait_until(guard,deadline,[&]{return quitting || generation != g;})) stopLocked();
    }
  }
  static uint8_t request(void* ctx,uint8_t weak,uint8_t strong,uint16_t ms) {
    auto& self = *static_cast<Host*>(ctx);
    std::lock_guard<std::mutex> guard(self.mutex);
    if(!self.supported()) return SN_UNSUPPORTED;
    if(!ms || (!weak && !strong)) { self.stopLocked(); self.cv.notify_all(); return SN_OK; }
    if(!self.worker.joinable()) self.worker = std::thread([&self]{self.run();});
    if(!self.motor(weak,strong)) { self.stopLocked(); self.cv.notify_all(); return SN_IO; }
    self.active = true; ++self.generation;
    self.deadline = std::chrono::steady_clock::now() + std::chrono::milliseconds(ms);
    self.cv.notify_all();
    std::fprintf(stderr,"[Synapse] %s RUMBLE weak=%u strong=%u ms=%u\n",self.trace?"TRACE_ONLY":"XINPUT",unsigned(weak),unsigned(strong),unsigned(ms));
    return SN_OK;
  }
  sn_backend backend() {
    return {this,nullptr,supported()?request:nullptr,static_cast<uint8_t>(supported()?SN_CAP_RUMBLE:0)};
  }
};
inline Host host;
inline Bridge bridge;
inline bool enabled = false;
inline uint64_t cycles = 0;
inline double hz = 7670454.0;
inline uint32_t now() { return static_cast<uint32_t>(static_cast<uint64_t>(double(cycles)*1000000.0/hz)); }
inline void reset() { bridge.reset(); host.stop(); cycles = 0; }
}
