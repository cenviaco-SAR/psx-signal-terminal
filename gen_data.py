"""Generate a realistic synthetic PSX-like CSV dataset for testing."""
import numpy as np, pandas as pd, os
np.random.seed(42)
root="sample_data"; os.makedirs(root,exist_ok=True)
dates=pd.date_range("2023-01-02",periods=420,freq="B")
syms={
 "OGDC":("Oil & Gas Dev",  "OIL & GAS EXPLORATION COMPANIES",0.0012,0.018,160),
 "LUCK":("Lucky Cement",   "CEMENT",                          0.0015,0.022,700),
 "ENGRO":("Engro Corp",    "FERTILIZER",                      0.0008,0.017,290),
 "HBL":("Habib Bank",      "COMMERCIAL BANKS",                0.0010,0.015,120),
 "SYS":("Systems Ltd",     "TECHNOLOGY & COMMUNICATION",      0.0020,0.028,400),
 "HUBC":("Hub Power",      "POWER GENERATION & DISTRIBUTION", 0.0004,0.014,95),
 "MEBL":("Meezan Bank",    "COMMERCIAL BANKS",                0.0016,0.016,210),
 "FFC":("Fauji Fert",      "FERTILIZER",                      0.0009,0.013,110),
 "PENNY":("Penny Co",      "MISCELLANEOUS",                  -0.0002,0.05, 3),
 "DEAD":("Illiquid Co",    "MISCELLANEOUS",                   0.0001,0.01, 40),
}
def make(drift,vol,p0,lowvol=False):
    rets=np.random.normal(drift,vol,len(dates))
    close=p0*np.cumprod(1+rets)
    high=close*(1+np.abs(np.random.normal(0,vol/2,len(dates))))
    low=close*(1-np.abs(np.random.normal(0,vol/2,len(dates))))
    openp=close*(1+np.random.normal(0,vol/3,len(dates)))
    base=2000 if lowvol else np.random.randint(2e5,2e6)
    vols=np.random.randint(base,base*3,len(dates)).astype(float)
    return pd.DataFrame({"date":dates,"open":openp,
        "high":np.maximum.reduce([openp,high,close]),
        "low":np.minimum.reduce([openp,low,close]),"close":close,"volume":vols})
meta=[]
for s,(name,sec,drift,vol,p0) in syms.items():
    make(drift,vol,p0,lowvol=(s=="DEAD")).to_csv(f"{root}/{s}.csv",index=False)
    meta.append({"symbol":s,"name":name,"sector":sec,"market_cap":p0*1e8})
make(0.0007,0.011,40000).to_csv(f"{root}/KSE100.csv",index=False)
pd.DataFrame(meta).to_csv(f"{root}/_meta.csv",index=False)
print("generated",len(syms),"symbols + benchmark")
