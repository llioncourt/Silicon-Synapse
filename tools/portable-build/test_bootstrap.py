"""Host-side tests; no actual MSYS2 or package manager used."""
import os, pathlib, subprocess, tempfile, unittest
ROOT=pathlib.Path(__file__).resolve().parent
SCRIPT=ROOT/'bootstrap_windows.sh'
class BootstrapTests(unittest.TestCase):
    def run_case(self, mode='ok', stage='install', system='CLANG64'):
        with tempfile.TemporaryDirectory() as tmp:
            d=pathlib.Path(tmp); calls=d/'calls'; count=d/'count'; fake=d/'pacman'
            config=d/'original.conf'; config.write_text('[options]\nSigLevel = Required\nCacheDir = /var/cache/pacman/pkg/\n[clang64]\nInclude = /etc/pacman.d/mirrorlist.mingw\n[msys]\nInclude = /etc/pacman.d/mirrorlist.msys\n')
            fake.write_text('''#!/bin/bash
set -eu
printf '%s\\n' "$*" >> "$CALLS"
[[ $1 == --config ]]
[[ -f $2 ]]
grep -Fxq 'SigLevel = Required' "$2"
grep -Fxq 'CacheDir = /var/cache/pacman/pkg/' "$2"
shift 2
if [[ $1 == -Si ]]; then
  if [[ $MODE == missing && $2 == *sdl3 ]]; then exit 1; fi
  exit 0
fi
n=0; [[ ! -f $COUNT ]] || n=$(cat "$COUNT"); n=$((n+1)); echo "$n" > "$COUNT"
case "$MODE" in
  transient) if (( n < 3 )); then echo "error: failed retrieving file 'x.sig' from ca.mirrors.cicku.me : Operation too slow" >&2; exit 1; fi ;;
  exhausted) echo 'error: failed retrieving file x.sig' >&2; exit 7 ;;
  signature) echo 'error: invalid or corrupted package (PGP signature)' >&2; echo 'failed retrieving file x.sig' >&2; exit 6 ;;
  other) echo 'error: unrelated failure' >&2; exit 9 ;;
esac
'''); fake.chmod(0o755)
            # Use real config-generation function with fixture, and no sleeps.
            cmd='source "$SCRIPT"; eval "$(declare -f prepare_config | sed s/prepare_config/original_prepare_config/)"; prepare_config(){ original_prepare_config "$FIXTURE" "$2"; }; sleep(){ :; }; main "$STAGE"'
            env=dict(os.environ,PATH=str(d)+':/usr/bin:/bin',MSYSTEM=system,CALLS=str(calls),COUNT=str(count),MODE=mode,SCRIPT=str(SCRIPT),FIXTURE=str(config),STAGE=stage)
            p=subprocess.run(['/bin/bash','-c',cmd],env=env,text=True,capture_output=True)
            return p,calls.read_text().splitlines() if calls.exists() else [],int(count.read_text()) if count.exists() else 0
    def test_success(self):
        p,c,n=self.run_case();self.assertEqual(p.returncode,0,p.stderr);self.assertEqual(n,1);self.assertEqual(len(c),13);self.assertIn('sdl3',c[-1]);self.assertIn('llvm-tools',c[-1]);self.assertIn('repo.msys2.org/mingw/$repo/',p.stdout);self.assertNotIn('mirror.msys2.org/',p.stdout)
    def test_recovers(self):
        p,c,n=self.run_case('transient');self.assertEqual(p.returncode,0,p.stderr);self.assertEqual(n,3);self.assertEqual(p.stdout.count('Transient download failure'),2)
    def test_exhausted(self):
        p,c,n=self.run_case('exhausted');self.assertEqual(p.returncode,7,p.stderr);self.assertEqual(n,3)
    def test_signature(self):
        p,c,n=self.run_case('signature');self.assertEqual(p.returncode,6,p.stderr);self.assertEqual(n,1)
    def test_other(self):
        p,c,n=self.run_case('other');self.assertEqual(p.returncode,9,p.stderr);self.assertEqual(n,1)
    def test_missing(self):
        p,c,n=self.run_case('missing');self.assertEqual(p.returncode,4,p.stderr);self.assertEqual(n,0)
    def test_wrong_environment(self):
        p,c,n=self.run_case(system='MSYS');self.assertEqual(p.returncode,2);self.assertFalse(c)
    def test_upgrade_retry(self):
        p,c,n=self.run_case('transient','upgrade');self.assertEqual(p.returncode,0,p.stderr);self.assertEqual(n,3);self.assertTrue(all('-Syu --noconfirm' in x for x in c))
    def test_config_integrity(self):
        with tempfile.TemporaryDirectory() as t:
            d=pathlib.Path(t);o=d/'original';source='[options]\nSigLevel = Required\n[clang64]\nInclude = /etc/pacman.d/mirrorlist.mingw\n[msys]\nInclude = /etc/pacman.d/mirrorlist.msys\n';o.write_text(source)
            p=subprocess.run(['/bin/bash','-c','source "$1"; prepare_config "$2" "$3"','bash',str(SCRIPT),str(o),str(d)],check=True)
            self.assertEqual(o.read_text(),source);self.assertIn('SigLevel = Required',(d/'pacman.conf').read_text());self.assertEqual((d/'mingw').read_text().splitlines()[0],'Server = https://repo.msys2.org/mingw/$repo/');self.assertNotIn('ca.mirrors.cicku.me',(d/'mingw').read_text())
if __name__=='__main__': unittest.main(verbosity=2)
