"""One observation per call. Telegram is opt-in. Run one instance per market."""
import argparse
import json
import os
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen
import pandas as pd
from bot import evaluate, STEP


def request(url, data=None):
    try:
        with urlopen(url,data,timeout=20) as response:
            return json.load(response)
    except Exception:
        raise RuntimeError("API request failed; check connectivity and credentials") from None


def observe(market,cost,telegram=False):
    symbol=market[:3]+"/USD"
    params=dict(symbol=symbol,interval="15min",timezone="UTC",outputsize=5000,
                apikey=os.environ["TWELVE_DATA_API_KEY"])
    payload=request("https://api.twelvedata.com/time_series?"+urlencode(params))
    meta=payload.get("meta",{})
    if meta.get("symbol")!=symbol or meta.get("interval")!="15min":
        raise ValueError("Unexpected feed or missing subscription")
    data=pd.DataFrame(payload["values"]).rename(columns={"datetime":"timestamp"})
    data.timestamp=pd.to_datetime(data.timestamp,utc=True)
    now=pd.Timestamp.now(tz="UTC")
    if data.timestamp.max()>now:
        raise ValueError("Feed clock ahead")
    data=data[data.timestamp+STEP<=now].sort_values("timestamp")
    signal=evaluate(data,market,cost,True,now)
    state=Path(market+".last")
    if signal["status"]=="PAPER":
        if state.exists() and pd.Timestamp(signal["utc"])-pd.Timestamp(state.read_text())<4*STEP:
            return {"status":"WAIT","reason":"COOLDOWN"}
        if telegram:
            body=urlencode(dict(chat_id=os.environ["TELEGRAM_CHAT_ID"],
                text=("PAPIERTEST {market} {side} {utc}\nReferenz {entry:.2f} | SL {stop:.2f} | TP {target:.2f}"
                      "\nHorizont 60 min. Kein Auftrag.").format(**signal))).encode()
            if not request("https://api.telegram.org/bot"+os.environ["TELEGRAM_BOT_TOKEN"]+"/sendMessage",body).get("ok"):
                raise RuntimeError("Telegram rejected")
        state.write_text(signal["utc"])
    with open(market+".jsonl","a") as log:
        log.write(json.dumps(dict(observed=str(now),**signal))+"\n")
    return signal


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("market",choices=["XAUUSD","BTCUSD"])
    parser.add_argument("--cost",type=float,required=True)
    parser.add_argument("--telegram",action="store_true")
    print(observe(**vars(parser.parse_args())))
