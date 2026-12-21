"""Offline daily replay of completed days. No network, orders or alerts.
python forward27.py v27_seed.json bars.csv 2026-12-22
CSV timestamp,open,high,low,close UTC M15 open times from 2026-12-21.
Last argument is exclusive. Supply the cumulative CSV every run.
"""
import json
import sys
import copy
from v27 import pd,run,process,metrics,RULES

def forward(seed,df,end):
    if seed['through']!='2026-12-18' or seed['state']['last']>seed['through']:
        raise ValueError('Wrong seed')
    start='2026-12-21'
    cut=pd.Timestamp(end,tz='UTC')
    if cut.strftime('%Y-%m-%d')!=end or cut<=pd.Timestamp(start,tz='UTC'):
        raise ValueError('Expected exclusive UTC end YYYY-MM-DD')
    df=df[df.timestamp<cut]
    if df.empty or df.timestamp.min()>pd.Timestamp(start,tz='UTC'):
        raise ValueError('Require cumulative data including first day at 00:00 UTC')
    if df.timestamp.max()<cut-pd.Timedelta(hours=4):
        raise ValueError('Incomplete final day. Use the day after the last trading day.')
    z,days=run(df,start,end)
    if z.net.isna().any():
        raise ValueError('Unresolved outcome. Check missing candles.')
    skipped=sorted(set(pd.bdate_range(start,cut.tz_localize(None)-pd.Timedelta(days=1)).strftime('%Y-%m-%d'))-set(days))
    return process(z,copy.deepcopy(seed['state'])),skipped

if __name__=='__main__':
    with open(sys.argv[1]) as f:
        seed=json.load(f)
    d=pd.read_csv(sys.argv[2])
    d.timestamp=pd.to_datetime(d.timestamp,utc=True)
    b,skipped=forward(seed,d,sys.argv[3])
    print('Weekdays missing or ineligible',skipped)
    print(b.to_string(index=False))
    for name in RULES:
        print(name,metrics(b[b[name]]))
