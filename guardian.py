import json, time, csv, math
from pathlib import Path
from datetime import datetime, timezone, timedelta
ROOT=Path(__file__).resolve().parent
ASSETS=['EURUSD','GBPUSD','USDJPY','XAUUSD']
CAP=100000.0
OFFSET=7200  # observado no servidor; nao recalibrar com ticks antigos

def fresh(t, now):
    return t is not None and t.bid>0 and t.ask>=t.bid and -2 <= now-t.time+OFFSET <= 120


def budget(pnl,peak,losses):
    if pnl>=CAP*.005 or pnl<=-CAP*.01 or losses>=3: return 0
    floor=max(-CAP*.01,peak*.7 if peak>=CAP*.004 else -CAP*.01)
    return max(0,min(CAP*.0025,pnl-floor))

def signal(rows):
    if len(rows)<22:return 0,0
    last=rows[-1]; prev=rows[-21:-1]
    atr=sum(max(float(rows[i]['high']-rows[i]['low']),abs(float(rows[i]['high']-rows[i-1]['close'])),abs(float(rows[i]['low']-rows[i-1]['close']))) for i in range(len(rows)-14,len(rows)))/14
    side=1 if last['close']>max(r['high'] for r in prev) else -1 if last['close']<min(r['low'] for r in prev) else 0
    return side,atr

def main():
    import MetaTrader5 as mt
    if not mt.initialize(): raise RuntimeError(str(mt.last_error()))
    try:
        account=mt.account_info()
        if account is None or account.trade_mode!=mt.ACCOUNT_TRADE_MODE_DEMO: raise RuntimeError('Abra uma conta demo.')
        for a in ASSETS: mt.symbol_select(a,True)
        statefile=ROOT/'estado.json'; log=ROOT/'operacoes.csv'
        s=json.loads(statefile.read_text()) if statefile.exists() else dict(day='',pnl=0,peak=0,losses=0,position=None,seen={},halt=False)
        def save():
            tmp=statefile.with_suffix('.tmp'); tmp.write_text(json.dumps(s)); tmp.replace(statefile)
        print('GUARDIAN 3.6.1 | SIMULACAO LOCAL | Ctrl+C para parar',flush=True)
        while True:
            now=datetime.now(timezone.utc); day=now.date().isoformat()
            if s['day']!=day and not s['position']: s.update(day=day,pnl=0,peak=0,losses=0,halt=False); save()
            if not mt.terminal_info() or not mt.terminal_info().connected:
                print('MT5 desconectado',flush=True);time.sleep(10);continue
            p=s['position']
            if p:
                t=mt.symbol_info_tick(p['asset'])
                if fresh(t,now.timestamp()) and t.time_msc>p['tick']:
                    px=t.bid if p['side']==1 else t.ask
                    result=(px-p['entry'])*p['side']*p['scale']
                    if result<=-p['risk'] or result>=2*p['risk'] or now.timestamp()-p['start']>=3600 or day!=s['day'] or s['pnl']+result>=CAP*.005:
                        s['pnl']+=result; s['peak']=max(s['peak'],s['pnl']); s['losses']=s['losses']+1 if result<0 else 0; s['position']=None
                        if budget(s['pnl'],s['peak'],s['losses'])<=1e-8:s['halt']=True
                        save()
                        with log.open('a',newline='') as f: csv.writer(f).writerow([now.isoformat(),p['asset'],p['side'],p['entry'],px,result,s['pnl']])
                        print('SAIDA VIRTUAL',p['asset'],round(result,2),'Dia',round(s['pnl'],2),flush=True)
            if not s['position'] and not s['halt'] and s['day']==day:
                risk=budget(s['pnl'],s['peak'],s['losses'])
                if risk<=1e-8:s['halt']=True;save()
                else:
                    for a in ASSETS:
                        rows=mt.copy_rates_from_pos(a,mt.TIMEFRAME_M15,1,60); t=mt.symbol_info_tick(a)
                        if not fresh(t,now.timestamp()):
                            print(a,'COTACAO INVALIDA | idade corrigida:',round(now.timestamp()-t.time+OFFSET,1) if t else 'sem tick',flush=True);continue
                        print(a,'COTACAO OK | spread em preco:',round(t.ask-t.bid,6),flush=True)
                        if rows is None or len(rows)<22:
                            print(a,'historico insuficiente',flush=True);continue
                        bar=int(rows[-1]['time'])
                        if bar+900>t.time or t.time-bar>1800:
                            print(a,'horario da vela invalido',flush=True);continue
                        if s['seen'].get(a)==bar:
                            print(a,'aguardando nova vela M15',flush=True);continue
                        s['seen'][a]=bar;save(); side,atr=signal(rows)
                        if not side or atr<=0:
                            print(a,'sem rompimento valido',flush=True);continue
                        if t.ask-t.bid>atr*.1:
                            print(a,'spread acima do limite',flush=True);continue
                        entry=t.ask if side==1 else t.bid
                        s['position']=dict(asset=a,side=side,entry=entry,scale=risk/atr,risk=risk,start=now.timestamp(),tick=t.time_msc);save()
                        print('ENTRADA VIRTUAL',a,side,'risco nominal',round(risk,2),flush=True);break
            print(now.strftime('%H:%M:%S UTC'),'PnL virtual',round(s['pnl'],2),'BLOQUEADO' if s['halt'] else ('POSICAO' if s['position'] else 'AGUARDANDO sinal/cotacao valida'),flush=True)
            time.sleep(10)
    finally:mt.shutdown()
if __name__=='__main__':main()
