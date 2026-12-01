"""Compare real chat results with the public cost and retail forecast engines."""
from pathlib import Path
import csv,json,time,sys
import requests

ROOT=Path(__file__).resolve().parents[1]
BASE='http://127.0.0.1:8000'


def post(path, payload):
    response=requests.post(BASE+path,json=payload,timeout=120)
    response.raise_for_status()
    return response.json()


def run():
    rows=list(csv.DictReader((ROOT/'COC folder/data/processed/coc_model_ready.csv').open(encoding='utf-8-sig')))
    combos=sorted({(r['Crop'],r['District'],r['Season'],r['Irrigation_Type']) for r in rows})
    report_path=ROOT/'.runtime/engine-alignment.json'
    price_only='--prices-only' in sys.argv
    results=[r for r in json.loads(report_path.read_text(encoding='utf-8'))['results'] if r['kind']=='cost'] if price_only and report_path.exists() else []
    if price_only: combos=[]
    for i,(crop,district,season,irrigation) in enumerate(combos):
        try:
            area=2 if i%2 else .5
            direct=post('/api/cost/predict',dict(crop=crop,district=district,season=season,irrigation_type=irrigation,acreage=area))
            chat=post('/api/agent/chat',dict(message=f'Cultivation cost for {crop} in {district} {season} {irrigation} {area} acres',mode='templates'))
            fact=chat['facts'][0]
            assert fact['engine']=='cost_estimator'
            assert fact['predicted_cost']['economic_cost_lkr']==direct['total_cost_incl_imputed']
            assert fact['predicted_cost']['cash_cost_lkr']==direct['total_cost_excl_cash']
            assert fact['interval_low']==direct['total_cost_interval_80']['low']
            assert fact['interval_high']==direct['total_cost_interval_80']['high']
            assert fact['irrigation_type']==irrigation
            assert fact['engine_inputs']==direct['engine_inputs']
            results.append(dict(kind='cost',crop=crop,district=district,season=season,irrigation=irrigation,area=area,passed=True,total=direct['total_cost_incl_imputed']))
        except Exception as error:
            results.append(dict(kind='cost',crop=crop,district=district,season=season,irrigation=irrigation,passed=False,error=str(error)))
        if (i+1)%20==0: print('Cost',i+1,'/',len(combos),flush=True)
    catalog=requests.get(BASE+'/api/price/vegetables',timeout=30).json()
    for product in catalog:
        crop=product['name']
        for horizon in [1,4,8,12]:
            try:
                direct=requests.get(BASE+'/api/price/forecast',params={'vegetable':crop,'horizon':horizon},timeout=30).json()
                chat=post('/api/agent/chat',dict(message=f'Retail price forecast for {crop} in {horizon} weeks',mode='templates'))
                fact=chat['facts'][0]
                # The endpoint wraps forecasts with display metadata; retain
                # the actual forecast object when comparing.
                reference=direct.get('forecast',direct)
                assert fact['point_forecast']==reference['point_forecast'], (fact,reference)
                assert fact['interval_80']==reference['interval_80']
                assert fact['origin_date']==reference['origin_date']
                assert fact['target_date']==reference['target_date']
                results.append(dict(kind='price',crop=crop,horizon=horizon,passed=True))
            except Exception as error:
                results.append(dict(kind='price',crop=crop,horizon=horizon,passed=False,error=str(error)))
        print('Price',crop,flush=True)
    # User-reported wording and its season follow-up.
    (ROOT/'.runtime/engine-alignment.json').write_text(json.dumps({'results':results},ensure_ascii=False,indent=2),encoding='utf-8')
    query='what is the cost to plant potato in badualla irrigated 1 acres'
    try:
        first=post('/api/agent/chat',{'message':query})
        second=post('/api/agent/chat',{'message':'Maha','history':[query]})
        results.append(dict(kind='reported_question',passed=first['answer_status']=='needs_details' and 'season' in first['answer'] and 'zone' not in first['answer'] and second['facts'][0].get('engine')=='cost_estimator',first=first,second=second))
    except Exception as error:
        results.append(dict(kind='reported_question',passed=False,error=str(error)))
    report={'scope':'Engine parity and integration, not prediction-accuracy evaluation','results':results}
    path=ROOT/'.runtime/engine-alignment.json'
    path.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    for kind in ['cost','price','reported_question']:
        group=[r for r in results if r['kind']==kind]
        print(kind,sum(r['passed'] for r in group),'/',len(group),flush=True)
    failures=[r for r in results if not r['passed']]
    for failure in failures[:10]: print(json.dumps(failure,ensure_ascii=True),flush=True)
    return not failures


if __name__=='__main__': raise SystemExit(0 if run() else 1)
