"""Encrypted XAU/USD M5 page store for fixed V34–38 replay. Never store raw responses."""
import os,base64,gzip,io,time,hashlib
from pathlib import Path
from cryptography.fernet import Fernet
from v30 import pd,np,STEP,fetch

END=pd.Timestamp('2026-12-19',tz='UTC')-STEP
BEGIN=pd.Timestamp('2023-12-10',tz='UTC')
COLS=['open','high','low','close']

def validate(data,end):
    d=data[['timestamp',*COLS]].copy()
    d.timestamp=pd.to_datetime(d.timestamp,utc=True)
    d=d.sort_values('timestamp').reset_index(drop=True)
    a=d[COLS].to_numpy(dtype=float)
    if len(d)!=5000 or d.timestamp.isna().any() or not d.timestamp.is_unique or d.timestamp.max()>end or not (d.timestamp.dt.floor('5min')==d.timestamp).all():
        raise ValueError('Incomplete or invalid page')
    if not np.isfinite(a).all() or (a<=0).any() or (a[:,1]!=a.max(axis=1)).any() or (a[:,2]!=a.min(axis=1)).any():
        raise ValueError('Invalid OHLC')
    return d

def load(folder,key,source=fetch,wait=time.sleep,end=END,begin=BEGIN):
    root=Path(folder)
    root.mkdir(exist_ok=True,parents=True,mode=0o700)
    salt=root/'salt'
    if not salt.exists():
        if any(root.glob('*.enc')): raise ValueError('Cache salt missing')
        salt.write_bytes(os.urandom(16))
    secret=hashlib.pbkdf2_hmac('sha256',key.encode(),salt.read_bytes(),600000,32)
    cipher=Fernet(base64.urlsafe_b64encode(secret))
    pages=[]
    calls=0
    while end>=begin:
        if len(pages)>=68: raise ValueError('Insufficient coverage')
        file=root/(end.strftime('%Y%m%d%H%M')+'.enc')
        if file.exists():
            buf=gzip.decompress(cipher.decrypt(file.read_bytes()))
            page=validate(pd.read_csv(io.BytesIO(buf),dtype=str),end)
        else:
            if calls and calls%8==0: wait(65)
            page=validate(source(end),end)
            calls+=1
            tmp=file.with_suffix('.tmp')
            tmp.write_bytes(cipher.encrypt(gzip.compress(page.to_csv(index=False).encode())))
            tmp.replace(file)
        if end-page.timestamp.max()>pd.Timedelta(days=5): raise ValueError('Missing date range')
        pages.append(page)
        end=page.timestamp.min()-STEP
    print('Q38 pages, provider calls',len(pages),calls)
    return pd.concat(pages[::-1],ignore_index=True)

if __name__=='__main__':
    from v38 import report
    folder=os.getenv('GOLD_CACHE',str(Path.home()/'.cache/gold-m5-v1'))
    data=load(folder,os.environ['TWELVE_DATA_API_KEY'])
    if len(data)!=260000: raise ValueError('Coverage differs from V34')
    print('Q38 snapshot',hashlib.sha256(data.to_csv(index=False).encode()).hexdigest())
    report(data)
