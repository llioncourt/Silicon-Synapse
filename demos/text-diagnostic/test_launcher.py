import ctypes, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
import diagnostico as d
class Tests(unittest.TestCase):
    def test_layouts(self):
        with tempfile.TemporaryDirectory() as t:
            r=Path(t);(r/'tools-portable'/'venv-win').mkdir(parents=True);p=r/'ares_sf_windows';p.mkdir();(p/'ares.exe').touch()
            self.assertEqual(d.find_paths(r),(r,p));self.assertEqual(d.find_paths(p),(r,p))
    def test_missing(self):
        with tempfile.TemporaryDirectory() as t:
            with self.assertRaises(RuntimeError):d.find_paths(t)
    def test_abi(self):
        self.assertEqual(ctypes.sizeof(d.Gamepad),12);self.assertEqual(ctypes.sizeof(d.State),16);self.assertEqual(ctypes.sizeof(d.Motors),4)
    def test_scan(self):
        def get(slot,ptr):
            if slot!=2:return 1167
            ptr._obj.pad.buttons=0x0010;return 0
        s=d.scan(get);self.assertEqual(d.choose(s),2);self.assertTrue(s[2]['start_now']);self.assertFalse(s[0]['connected']);self.assertEqual(d.choose(s,3),3)
    def test_motor(self):
        calls=[]
        def put(slot,ptr):calls.append((slot,ptr._obj.left,ptr._obj.right));return 0
        with patch('diagnostico.time.sleep') as wait:
            self.assertEqual(d.direct_motor(put,2)['stop_rc'],0);wait.assert_called_once_with(.5)
        self.assertEqual(calls,[(2,51400,16448),(2,0,0)])
    def test_stop_on_failure(self):
        calls=[]
        def put(slot,ptr):calls.append(ptr._obj.left);return 1167
        with patch('diagnostico.time.sleep') as wait:
            self.assertEqual(d.direct_motor(put,0)['setstate_rc'],1167);wait.assert_not_called()
        self.assertEqual(calls,[51400,0])
    def test_hashes(self):
        self.assertEqual(d.sha(d.HERE/d.NEW),d.NEW_SHA);self.assertEqual(d.sha(d.HERE/d.OLD),d.OLD_SHA)
if __name__=='__main__':unittest.main(verbosity=2)
