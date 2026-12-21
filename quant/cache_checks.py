from gold_cache import *
import tempfile,unittest
from cryptography.fernet import InvalidToken

def sample(end):
    return pd.DataFrame(dict(timestamp=pd.date_range(end=end,periods=5000,freq=STEP),open='10',high='11',low='9',close='10'))

class CacheTest(unittest.TestCase):
    def test_resume(self):
        calls=[]
        def source(end):
            calls.append(end)
            if len(calls)==2: raise RuntimeError('interrupted')
            return sample(end)
        with tempfile.TemporaryDirectory() as path:
            def read(key='mock'): return load(path,key,source,begin=END-5010*STEP)
            with self.assertRaises(RuntimeError): read()
            a=read()
            pd.testing.assert_frame_equal(a,read())
            self.assertEqual(len(calls),3)
            self.assertEqual(len(a),10000)
            self.assertEqual(calls[1],calls[2])
            with self.assertRaises(InvalidToken): read('wrong')
    def test_invalid(self):
        a=sample(END)
        with self.assertRaises(ValueError): validate(a.iloc[1:],END)
        a.loc[0,'high']='5'
        with self.assertRaises(ValueError): validate(a,END)
