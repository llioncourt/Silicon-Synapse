import pathlib, tempfile, unittest, subprocess, zipfile, json, contextlib, io, os, shutil
import build_local as b
P=pathlib.Path
FIX=b.ROOT
class Isolation(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=P(self.tmp.name);self.src=self.root/'ares';self.src.mkdir();self.sf=self.root/'sf';(self.sf/'patches').mkdir(parents=True)
  b.LOG=self.root/'log';b.LOG.touch();self.git('init','-q');self.git('config','user.name','Test');self.git('config','user.email','test@example.invalid');self.git('config','core.autocrlf','false')
  self.md=self.src/'ares/md';self.inc=self.md/'controller/sf-synapse';self.inc.mkdir(parents=True)
  self.controller=self.md/'controller/controller.cpp';self.controller.write_text('#include <md/md.hpp>\n#include "sf-synapse/host.hpp"\n\nnamespace ares::MegaDrive {\n\n}\n')
  self.cmake=self.md/'CMakeLists.txt';self.cmake.write_text('ares_components(\n  m68000\n  z80\n  sh2\n  ssp1601\n  sn76489\n  ym2612\n  m24c\n)\n\ntarget_link_libraries(ares PRIVATE qon)\n\nares_add_sources(\n  CORE #\n    md\n  UNITY #\n    md.cpp\n)\n')
  # Reconstruct exact original host.hpp from reverse of the patch against the fixed header fixture.
  shutil.copy2(FIX/'fixtures/host_before.hpp',self.inc/'host.hpp')
  with zipfile.ZipFile(FIX/'fixtures/core.zip') as z:z.extractall(self.inc)
  (self.inc/'bridge.hpp').write_text('#pragma once\n#include "transport/md_link.h"\nnamespace sf_synapse {struct Bridge {void reset() {}};}\n')
  self.git('add','.');self.git('commit','-qm','fixture prior to FIX6');self.marker=self.root/'patch-state.json';self.state={'tree':self.git('write-tree'),'patches':{}}
 def git(self,*args):return subprocess.check_output(['git','-C',str(self.src),*args],text=True).strip()
 def apply(self):
  with contextlib.redirect_stdout(io.StringIO()):b.fix_windows_header_order(self.src,self.marker,self.state)
 def test_upgrade_and_repeat(self):
  self.apply();tree=self.git('write-tree');before=self.marker.read_bytes();self.apply();self.assertEqual(before,self.marker.read_bytes());self.assertEqual(tree,self.git('write-tree'));self.assertNotIn('windows.hpp',self.controller.read_text());self.assertIn('SKIP_PRECOMPILE_HEADERS ON',self.cmake.read_text());self.assertNotIn('<windows.h>',(self.inc/'host.hpp').read_text());self.assertEqual(self.git('diff','--name-only'),'')
 def test_existing_fix6(self):
  self.git('apply','--index',str(b.HEADER_PATCH));self.state.update(header_fix=b.sha(b.HEADER_PATCH),tree=self.git('write-tree'));obj=self.root/'existing.obj';obj.write_bytes(b'preserve');self.apply();self.assertEqual(obj.read_bytes(),b'preserve');self.assertTrue((self.inc/'xinput.cpp').is_file())
 def test_digest_refused(self):
  self.state['header_fix']='bad';with_error=False
  try:self.apply()
  except b.PatchStateError:with_error=True
  self.assertTrue(with_error)
 def test_real_linux_trace(self):
  self.apply();p=self.root/'probe.cpp';p.write_text('''#include "host.hpp"
#include <cassert>
struct Z80 { auto IN(unsigned v) -> unsigned {return v;} };
int main(){using namespace sf_synapse;setenv("ARES_SYNAPSE_TRACE_ONLY","1",1);host.configure();assert(host.supported());auto be=host.backend();assert(be.rumble(be.ctx,64,200,20)==SN_OK);std::this_thread::sleep_for(std::chrono::milliseconds(200));{std::lock_guard<std::mutex> lock(host.mutex);assert(!host.active);}host.stop();unsetenv("ARES_SYNAPSE_TRACE_ONLY");host.configure();assert(!host.supported());assert(Z80{}.IN(42)==42);}
''');exe=self.root/'probe';subprocess.run(['clang++','-std=c++20','-Wall','-Wextra','-Werror','-pthread','-fsanitize=address,undefined','-I',str(self.inc),str(p),str(self.inc/'xinput.cpp'),'-o',str(exe)],check=True);subprocess.run([str(exe)],check=True)
 def test_cmake_separate_with_pch(self):
  self.apply();project=self.root/'cm';project.mkdir();(project/'CMakeLists.txt').write_text('cmake_minimum_required(VERSION 3.28)\nproject(test CXX)\nadd_library(ares STATIC dummy.cpp)\nadd_library(qon INTERFACE)\nfunction(ares_components)\nendfunction()\nfunction(ares_add_sources)\nendfunction()\nset(CMAKE_CXX_STANDARD 20)\ntarget_precompile_headers(ares PRIVATE pch.hpp)\nadd_subdirectory("'+str(self.md)+'" md)\n');(project/'dummy.cpp').write_text('int test(){return 0;}\n');(project/'pch.hpp').write_text('#define PCH_PRESENT 1\n');build=project/'build';subprocess.run(['cmake','-S',str(project),'-B',str(build),'-G','Ninja','-DCMAKE_EXPORT_COMPILE_COMMANDS=ON'],check=True,stdout=subprocess.DEVNULL);cmds=json.loads((build/'compile_commands.json').read_text());x=next(x for x in cmds if x['file'].endswith('xinput.cpp'));self.assertNotIn('cmake_pch',x['command']);subprocess.run(['cmake','--build',str(build)],check=True,stdout=subprocess.DEVNULL)
if __name__=='__main__':unittest.main(verbosity=2)
