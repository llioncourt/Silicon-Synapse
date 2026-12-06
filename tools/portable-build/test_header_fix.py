import contextlib, io, json, pathlib, subprocess, tempfile, unittest
import build_local as b
P=pathlib.Path
class HeaderFix(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=P(self.tmp.name);self.src=self.root/'ares';self.src.mkdir();self.sf=self.root/'ares_sf';(self.sf/'patches').mkdir(parents=True)
        b.LOG=self.root/'log';b.LOG.touch()
        self.git('init','-q');self.git('config','user.email','test@example.invalid');self.git('config','user.name','Test');self.git('config','core.autocrlf','false')
        self.controller=self.src/b.HEADER_PATH;self.controller.parent.mkdir(parents=True)
        self.controller.write_text('#include <md/md.hpp>\n\nnamespace ares::MegaDrive {\n\n#include "port.cpp"\n}\n')
        self.git('add','.');self.git('commit','-qm','base')
        self.patch=self.sf/'patches'/'0015-md-synapse-db9-rumble.patch'
        self.patch.write_text('--- a/ares/md/controller/controller.cpp\n+++ b/ares/md/controller/controller.cpp\n@@ -1,5 +1,6 @@\n #include <md/md.hpp>\n+#include "sf-synapse/host.hpp"\n \n namespace ares::MegaDrive {\n \n #include "port.cpp"\n')
        self.marker=self.root/'patch-state.json'
    def git(self,*args):return subprocess.check_output(['git','-C',str(self.src),*args],text=True).strip()
    def patch_sources(self,linux=False):
        with contextlib.redirect_stdout(io.StringIO()):b.patch_sources(self.src,self.sf,linux)
    def old_state(self):
        self.git('apply','--index',str(self.patch));self.marker.write_text(json.dumps({'tree':self.git('write-tree'),'patches':{'patches/'+self.patch.name:b.sha(self.patch)}}))
    def assert_fixed(self):
        t=self.controller.read_text();self.assertLess(t.index('windows.hpp'),t.index('host.hpp'));self.assertLess(t.index('host.hpp'),t.index('md.hpp'))
        state=json.loads(self.marker.read_text());self.assertEqual(state['tree'],self.git('write-tree'));self.assertEqual(state['header_fix'],b.sha(b.HEADER_PATCH));self.assertEqual(self.git('diff','--name-only'),'')
    def test_existing_fix5(self):
        self.old_state();cache=self.root/'cmake-portable';cache.mkdir();obj=cache/'old.obj';obj.write_bytes(b'preserve');self.patch_sources();self.assert_fixed();self.assertEqual(obj.read_bytes(),b'preserve')
    def test_fresh(self):self.patch_sources();self.assert_fixed()
    def test_repeat(self):
        self.patch_sources();before=self.marker.read_bytes();tree=self.git('write-tree');self.patch_sources();self.assertEqual(before,self.marker.read_bytes());self.assertEqual(tree,self.git('write-tree'))
    def test_linux_unchanged(self):
        self.patch_sources(True);self.assertNotIn('header_fix',json.loads(self.marker.read_text()));self.assertTrue(self.controller.read_text().startswith('#include <md/md.hpp>'))
    def test_dirty_refused(self):
        self.old_state();self.controller.write_text('user changes');before=self.marker.read_bytes();
        with self.assertRaises(b.PatchStateError):self.patch_sources()
        self.assertEqual(before,self.marker.read_bytes());self.assertEqual(self.controller.read_text(),'user changes')
    def test_wrong_fix_digest_refused(self):
        self.patch_sources();s=json.loads(self.marker.read_text());s['header_fix']='bad';self.marker.write_text(json.dumps(s))
        with self.assertRaises(b.PatchStateError):self.patch_sources()
if __name__=='__main__':unittest.main(verbosity=2)
