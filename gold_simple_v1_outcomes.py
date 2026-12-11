"""Independent PAPER outcome journal for confirmed Telegram signals.

Only evaluates OHLC candles from the exact Twelve Data feed used for entry alerts.
No broker trades. No assumptions about missing bars or the order of both levels
within the same 15-minute candle. Never changes the EMA entry strategy.
"""
import json
from datetime import datetime, timedelta
from pathlib import Path

STEP = timedelta(minutes=15)
JOURNAL = Path("gold_simple_v1_trades.json")

def read_journal(path=JOURNAL):
    if not path.exists():
        return {"version": 1, "trades": []}
    data=json.loads(path.read_text(encoding="utf-8"))
    if data.get("version") != 1 or not isinstance(data.get("trades"), list):
        raise ValueError("Unsupported/invalid trade journal")
    return data

def add_delivered_trade(journal, state):
    """Add only signals already accepted by Telegram, once per timestamp."""
    close=state.get("last_sent_signal_close")
    if not close or not all(key in state for key in ("entry","stop","target","side")):
        return False
    if any(t["signal_close"]==close for t in journal["trades"]):
        return False
    journal["trades"].append({
        "signal_close":close, "side":state["side"],
        "entry":state["entry"],"stop":state["stop"],"target":state["target"],
        "source":"delivered_paper_signal", "status":"OPEN"
    })
    return True

def settle(trade,bars):
    """Returns (status, exit_candle_utc) for one previously sent signal."""
    if trade.get("status")!="OPEN":
        return trade.get("status"),None
    start=datetime.fromisoformat(trade["signal_close"])
    if not bars or bars[-1]["time"]<start:
        return "OPEN",None
    eligible=[b for b in bars if b["time"]>=start]
    if not eligible:
        return "OPEN",None
    # At least the first candle AFTER the signal must be present.
    if eligible[0]["time"]!=start:
        return "UNVERIFIABLE_GAP",None
    last=start-STEP
    is_long="LONG" in trade["side"]
    for b in eligible:
        if b["time"]-last!=STEP:
            return "UNVERIFIABLE_GAP",None
        last=b["time"]
        stop_hit = b["low"]<=trade["stop"] if is_long else b["high"]>=trade["stop"]
        target_hit = b["high"]>=trade["target"] if is_long else b["low"]<=trade["target"]
        close_time=(b["time"]+STEP).isoformat()
        if stop_hit and target_hit:
            return "AMBIGUOUS_SAME_CANDLE",close_time
        if stop_hit:
            return "STOP_LOSS",close_time
        if target_hit:
            return "TAKE_PROFIT",close_time
    return "OPEN",None

def update_outcomes(journal,bars,send_callback):
    changed=False
    for trade in journal["trades"]:
        if trade.get("status")!="OPEN":
            continue
        status,close_time=settle(trade,bars)
        if status=="OPEN":
            continue
        trade["status"]=status
        trade["exit_candle_close"]=close_time
        if status=="STOP_LOSS":
            trade["result_r"]=-1.0
        elif status=="TAKE_PROFIT":
            trade["result_r"]=2.0
        else:
            trade["result_r"]=None
        changed=True
        if status in ("STOP_LOSS","TAKE_PROFIT"):
            send_callback(
                f"GOLD SIMPLE V1 | PAPER-ERGEBNIS (KEINE ORDER)\n"
                f"{trade['side']} | Einstieg {trade['entry']:.2f}\n"
                f"SL {trade['stop']:.2f} | TP {trade['target']:.2f}\n"
                f"Ergebnis: {status} ({trade['result_r']:+.1f} R)\n"
                f"Signal UTC: {trade['signal_close']}\n"
                f"Auswertung anhand Twelve-Data-15m-Kerzen; keine reale Ausfuehrung."
            )
        else:
            send_callback(
                f"GOLD SIMPLE V1 | PAPER-AUSWERTUNG UNKLAR\n"
                f"Signal UTC: {trade['signal_close']}\n"
                f"Grund: {status}. Kein Gewinn/Verlust angenommen."
            )
    return changed

def stats(journal):
    done=[t for t in journal["trades"] if t.get("status") in ("STOP_LOSS","TAKE_PROFIT")]
    wins=sum(t["status"]=="TAKE_PROFIT" for t in done)
    losses=len(done)-wins
    return {"total_signals":len(journal["trades"]),
            "closed":len(done),"wins":wins,"losses":losses,
            "open":sum(t.get("status")=="OPEN" for t in journal["trades"]),
            "unverified":sum(t.get("status") in ("UNVERIFIABLE_GAP","AMBIGUOUS_SAME_CANDLE") for t in journal["trades"]),
            "sum_r":sum(t.get("result_r") or 0 for t in done)}
