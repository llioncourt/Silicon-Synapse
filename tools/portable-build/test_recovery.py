import contextlib, io, json, pathlib, subprocess, tempfile, unittest
import build_local as b
P=pathlib.Path
class Recovery(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.base=P(self.tmp.name); b.LOG=self.base/'log'; b.LOG.touch()
        self.src=self.base/'ares';self.src.mkdir(); self.sf=self.base/'ares_sf'; (self.sf/'patches').mkdir(parents=True)
        self.git('init','-q');self.git('config','user.email','test@example.invalid');self.git('config','user.name','Test');self.git('config','core.autocrlf','false')
        (self.src/'file.txt').write_text('old\n');self.git('add','file.txt');self.git('commit','-qm','base');b.UP=self.git('rev-parse','HEAD').strip();self.git('remote','add','origin','https://github.com/ares-emulator/ares.git')
        self.patch=self.sf/'patches'/'0015-md-synapse-db9-rumble.patch';self.patch.write_text('--- a/file.txt\n+++ b/file.txt\n@@ -1 +1 @@\n-old\n+new\n')
        self.marker=self.base/'patch-state.json'
    def git(self,*args):return subprocess.check_output(['git','-C',str(self.src),*args],text=True)
    def recover(self):
        with contextlib.redirect_stdout(io.StringIO()): return b.recover_sources(self.src,self.sf,False)
    def prepare(self):
        with contextlib.redirect_stdout(io.StringIO()): b.patch_sources(self.src,self.sf,False)
    def test_fresh(self):
        self.assertEqual(self.recover(),self.src);self.assertEqual((self.src/'file.txt').read_text(),'new\n');self.assertEqual(self.recover(),self.src)
    def test_legacy_windows_separator(self):
        self.prepare();s=json.loads(self.marker.read_text());s['patches']={k.replace('/','\\'):v for k,v in s['patches'].items()};self.marker.write_text(json.dumps(s));self.assertEqual(self.recover(),self.src)
    def test_hash_mismatch(self):
        self.prepare();s=json.loads(self.marker.read_text());s['patches']={'patches/0015-md-synapse-db9-rumble.patch':'oldhash'};self.marker.write_text(json.dumps(s));before=self.marker.read_bytes();r=self.recover();self.assertNotEqual(r,self.src);self.assertEqual((r/'file.txt').read_text(),'new\n');self.assertEqual(self.marker.read_bytes(),before);self.assertEqual(self.recover(),r)
    def test_dirty_original_preserved(self):
        self.prepare();(self.src/'file.txt').write_text('user edit\n');r=self.recover();self.assertEqual((self.src/'file.txt').read_text(),'user edit\n');self.assertEqual((r/'file.txt').read_text(),'new\n')
    def test_partial_and_corrupt(self):
        self.marker.write_text('{invalid');r=self.recover();self.assertNotEqual(r,self.src);self.assertEqual((self.src/'file.txt').read_text(),'old\n')
    def test_second_recovery(self):
        self.prepare();self.marker.write_text('{}');r=self.recover();(r/'file.txt').write_text('other edit\n');r2=self.recover();self.assertNotEqual(r,r2);self.assertEqual((r/'file.txt').read_text(),'other edit\n');self.assertEqual((r2/'file.txt').read_text(),'new\n')
if __name__=='__main__':unittest.main(verbosity=2)
