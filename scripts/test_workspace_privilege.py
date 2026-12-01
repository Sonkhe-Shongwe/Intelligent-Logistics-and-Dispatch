"""Offline privilege contract; never launch a browser or contact a provider."""
import unittest,sys
import workspace_privilege as p
class Tests(unittest.TestCase):
    def test_same_user_medium_only(self):
        parent={"sid":b"a","session":1,"elevated":1,"integrity":0x3000}
        child={"sid":b"a","session":1,"elevated":0,"integrity":0x2000}
        self.assertTrue(p.permitted(parent,child))
        for k,v in (("sid",b"b"),("session",2),("elevated",1),("integrity",0x3000),("integrity",0x1000)):
            with self.subTest(k=k):self.assertFalse(p.permitted(parent,{**child,k:v}))
    @unittest.skipUnless(sys.platform=="win32","Windows token API")
    def test_actual_current_token(self):
        f=p.current_facts()
        self.assertTrue(f["sid"]);self.assertIn(f["elevated"],(0,1))
        self.assertGreaterEqual(f["integrity"],0x1000)
        self.assertEqual(p.permitted(f,f),f["elevated"]==0 and 0x2000<=f["integrity"]<0x3000)
if __name__=="__main__":unittest.main(verbosity=2)
