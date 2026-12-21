"""V28 offline paper replay. Supply cumulative complete M15 UTC open-stamped
CSV timestamp,open,high,low,close from 2026-09-01 for EMA warmup.
Example: python forward28.py v28_seed.json gold.csv 2026-12-22
End date is exclusive. No broker, no notifications, no writes to the seed.
"""
import copy
import json
import sys
from v28 import run,module,pd

def replay(seed,df,end):
    start='2026-12-21'
    cut=pd.Timestamp(end,tz='UTC')
    if seed['through']!='2026-12-18' or end<=start or cut.strftime('%Y-%m-%d')!=end:
        raise ValueError('Check V28 seed and end date')
    df=df[df.timestamp<cut]
    if df.empty or df.timestamp.min()>pd.Timestamp('2026-09-01',tz='UTC') or df.timestamp.max()<cut-pd.Timedelta(hours=4):
        raise ValueError('Missing warmup or final day')
    for side in (-1,1):
        state=copy.deepcopy(seed['states'][str(side)])
        if state['last']>seed['through']: raise ValueError('Seed already advanced')
        x,days=run(df,side,begin=start,end=end)
        if x.net.isna().any(): raise ValueError('Unresolved outcome, check missing data')
        missing=set(pd.bdate_range(start,cut.tz_localize(None)-pd.Timedelta(days=1)).strftime('%Y-%m-%d'))-set(days)
        b=module(x,state)
        yield side,sorted(missing),b[b.B]

if __name__=='__main__':
    with open(sys.argv[1]) as f:
        seed=json.load(f)
    df=pd.read_csv(sys.argv[2])
    df.timestamp=pd.to_datetime(df.timestamp,utc=True)
    for side,missing,x in replay(seed,df,sys.argv[3]):
        print('Side',side,'missing or ineligible weekdays',missing)
        print(x[['stamp','entry','sl','tp','net','stress']].to_string(index=False))
