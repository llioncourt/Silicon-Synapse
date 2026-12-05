import hashlib, struct, tempfile, unittest
from pathlib import Path
from driver import LAYOUT, partition_entries, audit

def fixture():
    rows=b''.join(struct.pack('<HBBII16sI',0x50aa,t,s,o,n,name.encode(),0) for name,t,s,o,n in LAYOUT)
    return rows+b'\xeb\xeb'+b'\xff'*14+hashlib.md5(rows).digest()+b'\xff'*32

class AuditTests(unittest.TestCase):
    def test_original_layout(self): self.assertEqual(partition_entries(fixture()),LAYOUT)
    def test_corruption(self):
        x=bytearray(fixture());x[4]^=1
        with self.assertRaises(ValueError):partition_entries(x)
    def test_missing_md5(self):
        with self.assertRaises(ValueError):partition_entries(fixture()[:224])
    def test_wrong_layout_with_valid_md5(self):
        x=bytearray(fixture());x[4]^=1;x[240:256]=hashlib.md5(x[:224]).digest()
        with self.assertRaises(ValueError):partition_entries(x)
    def test_size(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);(p/'partition_table').mkdir();(p/'partition_table/partition-table.bin').write_bytes(fixture());(p/'BlueRetro.elf').touch()
            app=p/'BlueRetro.bin';app.write_bytes(b'\xe9'+bytes(1048575));self.assertEqual(audit(p)[0],app)
            app.write_bytes(b'\xe9'+bytes(1048576))
            with self.assertRaises(RuntimeError):audit(p)
            app.write_bytes(bytes(24))
            with self.assertRaises(ValueError):audit(p)
if __name__=='__main__':unittest.main()
