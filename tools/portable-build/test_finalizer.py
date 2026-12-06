"""Host-independent tests, including actual linked Windows PE import tables.
Run in a lab with clang, lld-link and llvm-objdump. No tools installed on user PC.
"""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile
from unittest.mock import patch
import finalizar_windows as f
import runtime_windows as r

FIXTURE_LOG=Path('/mnt/data/ENVIAR_ARES_WINDOWS_ERRO_PARA_BRODINHA.zip')

def real(cmd, cwd=None):
    return subprocess.run([str(x) for x in cmd],cwd=cwd,check=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT).stdout.decode('utf-8','replace')

class FinalizerTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name)
    def log(self):
        p=self.root/'logs';p.mkdir(exist_ok=True)
        if FIXTURE_LOG.exists():
            with zipfile.ZipFile(FIXTURE_LOG) as z:return Path(z.extract(z.namelist()[0],p))
        log=p/'windows-20261206-001940-858654.log'
        log.write_text('SSYN-007B incremental XInput isolation FIX7\n> C:/project/tools/cmake.EXE --build C:/project/work/windows/cmake-portable --target desktop-ui --parallel 8\n[21/21] Linking CXX executable desktop-ui\\rundir\\ares.exe\n[exit 0]\n> git write-tree\n897eb65d59926b5bbb61495a1125df28484a9afd\n[exit 0]\n')
        return log
    def test_actual_log_parse(self):
        p=self.log();e=f.build_evidence(p)
        self.assertEqual(e['rundir'],Path('work/windows/cmake-portable/desktop-ui/rundir'))
        self.assertEqual(e['tree'],'897eb65d59926b5bbb61495a1125df28484a9afd')
    def test_failed_link_rejected(self):
        p=self.log();s=p.read_text(errors='replace').replace('Linking CXX executable desktop-ui','FAILED LINK desktop-ui');p.write_text(s);self.assertIsNone(f.build_evidence(p))
    def test_find_and_preserve_existing(self):
        p=self.log();e=f.build_evidence(p);rd=self.root/e['rundir'];rd.mkdir(parents=True);(rd/'ares.exe').write_bytes(b'linked fixture');os.utime(p,None)
        package=rd.parents[2]/('package-'+p.stem.removeprefix('windows-'));package.mkdir();(package/'ares.exe').write_bytes(b'linked fixture')
        result=f.find_build(self.root);self.assertEqual(result['rundir'],rd);self.assertEqual(result['prior_package'],str(package))
        (package/'ares.exe').write_bytes(b'not the same')
        with self.assertRaisesRegex(RuntimeError,'EXE mismatch'):f.find_build(self.root)
    def test_missing_exe_rejected(self):
        self.log()
        with self.assertRaisesRegex(RuntimeError,'No FIX7 successful'):f.find_build(self.root)
    def test_missing_systemroot_and_mixed_case(self):
        win=self.root/'Windows';sysdir=win/'System32'
        for source in ({'PATH':'installed-tools','SYSTEMROOT':'wrong','ARES_SYNAPSE':'1','PythonPath':'bad'},{'Path':'installed-tools'},{'SystemRoot':'wrong','systemroot':'wrong2'}):
            e=r.clean_env(win,sysdir,self.root/'home',source)
            self.assertEqual(e['SystemRoot'],str(win));self.assertNotIn('SYSTEMROOT',e);self.assertEqual(e['PATH'],str(sysdir)+';'+str(win));self.assertNotIn('ARES_SYNAPSE',e);self.assertNotIn('PYTHONPATH',e)
    def test_capture_actual_process_and_timeout(self):
        log=self.root/'test.log';rc,raw=r.run_capture([sys.executable,'-c','print("startup fixture")'],self.root,os.environ.copy(),log,timeout=10)
        self.assertEqual(rc,0);self.assertIn(b'startup fixture',raw);self.assertIn(b'[exit 0]',log.read_bytes())
        rc,_=r.run_capture([sys.executable,'-c','import time; time.sleep(5)'],self.root,os.environ.copy(),log,timeout=.1)
        self.assertEqual(rc,124);self.assertIn(b'[exit 124]',log.read_bytes())
    def test_zip_contents_and_hash(self):
        d=self.root/'payload';d.mkdir();(d/'ares.exe').write_bytes(b'fixture');shutil.copy2(Path(__file__).parent/'rom'/f.ROM,d/f.ROM)
        self.assertEqual(f.sha(d/f.ROM),f.ROM_SHA)
        archive=self.root/'package.zip';f.write_zip(d,archive,'ares_sf_windows')
        with zipfile.ZipFile(archive) as z:
            self.assertIsNone(z.testzip());self.assertEqual(z.read('ares_sf_windows/ares.exe'),b'fixture');self.assertEqual(z.read('ares_sf_windows/'+f.ROM),(d/f.ROM).read_bytes())
        self.assertFalse(archive.with_name(archive.name+'.partial').exists())
    @unittest.skipUnless(all(shutil.which(x) for x in ('clang','lld-link','llvm-objdump')),'PE toolchain unavailable')
    def test_real_pe_transitive_imports(self):
        work=self.root/'pe';work.mkdir();dest=self.root/'runtime';dest.mkdir();bin_dir=self.root/'toolchain';bin_dir.mkdir();system=self.root/'System32';system.mkdir()
        def compile_c(name,code):
            (work/(name+'.c')).write_text(code);real(['clang','--target=x86_64-pc-windows-msvc','-c',name+'.c','-o',name+'.obj'],work)
        compile_c('leaf','__declspec(dllexport) int leaf(void){return 7;}')
        real(['lld-link','/dll','/noentry','/nodefaultlib','/out:leaf.dll','/implib:leaf.lib','leaf.obj'],work)
        compile_c('middle','__declspec(dllimport) int leaf(void); __declspec(dllexport) int middle(void){return leaf();}')
        real(['lld-link','/dll','/noentry','/nodefaultlib','/out:middle.dll','/implib:middle.lib','middle.obj','leaf.lib'],work)
        compile_c('main','__declspec(dllimport) int middle(void); int entry(void){return middle();}')
        real(['lld-link','/entry:entry','/subsystem:console','/nodefaultlib','/out:ares.exe','main.obj','middle.lib'],work)
        shutil.copy2(work/'ares.exe',dest/'ares.exe');shutil.copy2(work/'middle.dll',bin_dir/'middle.dll');shutil.copy2(work/'leaf.dll',bin_dir/'leaf.dll')
        inspect=lambda p:real(['llvm-objdump','-p',p])
        self.assertEqual(r.imports(inspect(dest/'ares.exe')),['middle.dll'])
        report=r.collect_dlls(dest,bin_dir,system,inspect)
        self.assertEqual(set(report),{'ares.exe','middle.dll','leaf.dll'});self.assertEqual(f.sha(dest/'leaf.dll'),f.sha(bin_dir/'leaf.dll'))
        archive=self.root/'real-pe-package.zip';f.write_zip(dest,archive,'ares_sf_windows');self.assertTrue(archive.is_file())
        (dest/'leaf.dll').unlink();(bin_dir/'leaf.dll').unlink()
        with self.assertRaisesRegex(RuntimeError,'Unresolved DLL imports'):r.collect_dlls(dest,bin_dir,system,inspect)
    def test_actual_import_parser(self):
        if not FIXTURE_LOG.exists():self.skipTest('Original uploaded log not present')
        with zipfile.ZipFile(FIXTURE_LOG) as z:s=z.read(z.namelist()[0]).decode('utf-8','replace')
        names=r.imports(s);self.assertIn('SDL3.dll',[x for x in names if x.lower()=='sdl3.dll']);self.assertTrue(any(x.lower()=='kernel32.dll' for x in names))
    def test_trace_failure_not_pass(self):
        d=self.root/'smoke-payload';d.mkdir()
        def fixture_capture(cmd,cwd,env,log,timeout):
            self.assertEqual(env['ARES_SYNAPSE_TRACE_ONLY'],'1');Path(log).write_bytes(b'no trace');return 0,b''
        with patch.object(f,'run_capture',fixture_capture):report=f.smoke(d,{})
        self.assertFalse(report['trace_pass']);self.assertFalse(report['physical_rumble_tested'])

if __name__=='__main__':unittest.main(verbosity=2)
