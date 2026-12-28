import tempfile,unittest,json,hashlib
from pathlib import Path
import update as u
H=lambda b:hashlib.sha256(b).hexdigest()
class SimulatedCrash(BaseException):pass
class Tests(unittest.TestCase):
 def setUp(self):
  self.t=tempfile.TemporaryDirectory();self.addCleanup(self.t.cleanup);self.p=Path(self.t.name);self.game=self.p/'game';self.backup=self.p/'backup';self.pkg=self.p/'package';self.game.mkdir();self.pkg.mkdir();self.guard=lambda:None
  exact=json.loads((u.ROOT/'Manifest.json').read_text());self.b={};self.a={}
  for k in exact['before']:
   data=k.encode();p=self.game/k;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data);self.b[k]=self.a[k]=H(data)
  for k,n in u.CHANGED.items():
   data=('RC6 '+k).encode();(self.pkg/n).write_bytes(data);self.a[k]=H(data)
  self.m={'version':'RC6','before':self.b,'after':self.a,'changed':u.CHANGED};(self.pkg/'Manifest.json').write_text(json.dumps(self.m))
  self.tx=lambda:u.Transaction(self.game,self.backup,self.pkg,self.guard)
 def test_install_restore_reinstall_idempotence(self):
  self.assertIn('RC6',self.tx().run('install'));u.verified(self.game,self.a);self.assertIn('already',self.tx().run('install'));self.tx().run('test');self.tx().run('restore');u.verified(self.game,self.b);self.tx().run('restore');self.tx().run('install');u.verified(self.game,self.a)
 def test_wrong_source(self):
  (self.game/'Yakuza3.exe').write_bytes(b'wrong');self.assertRaises(u.Blocked,self.tx().run,'install');self.assertFalse((self.backup/'journal.json').exists())
 def test_wrong_dll(self):
  (self.game/'dinput8.dll').write_bytes(b'wrong');self.assertRaises(u.Blocked,self.tx().run,'install');self.assertFalse((self.backup/'journal.json').exists())
 def test_wrong_payload(self):
  (self.pkg/'subtitle.par').write_bytes(b'wrong');self.assertRaises(u.Blocked,self.tx().run,'install');u.verified(self.game,self.b)
 def test_failed_commit(self):
  def inject(k):raise OSError('fixture failure after first commit')
  self.assertRaises(u.Blocked,self.tx().install,inject);u.verified(self.game,self.b);self.assertEqual(self.tx().readjournal(),'RESTORED')
 def test_crash_recovery(self):
  def inject(k):raise SimulatedCrash()
  self.assertRaises(SimulatedCrash,self.tx().install,inject);self.assertEqual(u.current(self.game,self.m,True),'MIXED');self.assertRaises(u.Blocked,self.tx().run,'install');self.tx().run('restore');u.verified(self.game,self.b)
 def test_game_open(self):
  def reject():raise u.Blocked('game')
  self.guard=reject;self.assertRaises(u.Blocked,self.tx().run,'install');u.verified(self.game,self.b)
 def test_ab_lock(self):
  (self.game/'Yui-AB-asset-switch.lock').touch();self.assertRaises(u.Blocked,self.tx().run,'install');u.verified(self.game,self.b)
 def test_invalid_backup(self):
  self.tx().run('install');(self.backup/'RC5/dinput8.dll').write_bytes(b'wrong');self.assertRaises(u.Blocked,self.tx().run,'restore');u.verified(self.game,self.a)
 def test_unknown_mod_after_crash(self):
  def inject(k):raise SimulatedCrash()
  self.assertRaises(SimulatedCrash,self.tx().install,inject);(self.game/'dinput8.dll').write_bytes(b'unknown');self.assertRaises(u.Blocked,self.tx().run,'restore');self.assertEqual((self.game/'dinput8.dll').read_bytes(),b'unknown')
 def test_wrong_journal(self):
  self.tx().run('install');j=self.backup/'journal.json';d=json.loads(j.read_text());d['game']='wrong';j.write_text(json.dumps(d));self.assertRaises(u.Blocked,self.tx().run,'restore');u.verified(self.game,self.a)
 def test_link(self):
  f=self.game/'dinput8.dll';o=self.p/'other';f.rename(o);f.symlink_to(o);self.assertRaises(u.Blocked,self.tx().run,'install')
 def test_wrong_target_test(self):self.assertRaises(u.Blocked,self.tx().run,'test')
if __name__=='__main__':unittest.main(verbosity=2)
