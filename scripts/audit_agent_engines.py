"""Inventory actual model coverage and name mapping before engine parity checks."""
from pathlib import Path
import csv,json,sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from agent.tools.normalizer import to_cost_crop, CROP_CATALOG
from agent.farmer_knowledge import context_from
ROOT=Path(__file__).resolve().parents[1]
rows=list(csv.DictReader((ROOT/'COC folder/data/processed/coc_model_ready.csv').open(encoding='utf-8-sig')))
combos=sorted({(r['Crop'],r['District'],r['Season'],r['Irrigation_Type']) for r in rows})
print('Observed combinations',len(combos),'rows',len(rows))
print('Irrigation',sorted({r['Irrigation_Type'] for r in rows}))
print('Crops',sorted({r['Crop'] for r in rows}))
print('Mapping gaps',[(c,to_cost_crop(c)) for c in sorted({r['Crop'] for r in rows}) if to_cost_crop(c)!=c])
print('Unspecified examples',[c for c in combos if c[3] not in ['Rainfed','Irrigated']][:12])
gaps=[]
for crop,district,season,irrigation in combos:
    ctx=context_from([f'Cultivation cost for {crop} in {district} {season} {irrigation} 1 acre'])
    for key,value in [('crop',crop),('district',district),('season',season),('irrigation',irrigation)]:
        if ctx.get(key)!=value: gaps.append((crop,district,season,irrigation,key,ctx.get(key)))
print('Conversation mapping gaps',gaps)
