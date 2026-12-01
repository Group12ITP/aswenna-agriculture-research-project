"""Draft COC reports from prepared averages. Import profile: 2025 Yala."""
import argparse
import csv
import hashlib
import html
import json
import math
import re
from pathlib import Path

COMPONENTS = ('labour', 'machinery', 'material')
METRICS = {
 'yield': 'Average yield', 'price': 'Price of produce',
 'gross': 'Gross income', 'profit_incl': 'Profit incl.',
 'profit_excl': 'Profit excl.', 'unit_incl': 'Unit cost (incl.',
 'unit_excl': 'Unit cost (excl.'}


def number(value):
    """Parentheses represent a source annotation, not a negative amount."""
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return float(value) if math.isfinite(value) else None
    text = re.sub(r'^([+-])\s+', r'\1', str(value).strip().replace(',', ''))
    if text.startswith('(') and text.endswith(')'):
        text = text[1:-1].strip()
    try:
        parsed = float(text)
        return parsed if math.isfinite(parsed) else None
    except ValueError:
        return None


def text(value):
    return '' if value is None else str(value).strip()


def import_workbook(path, season):
    import openpyxl
    workbook = openpyxl.load_workbook(path, data_only=True)
    records = []
    skipped = []
    for sheet in workbook:
        title = text(sheet.cell(1, 1).value)
        match = re.match(r'Table\s+(\d+\.\d+)\s*:', title, re.I)
        if not match:
            skipped.append(sheet.title)
            continue
        rows = list(sheet.iter_rows())
        def find_label(prefix):
            return next((r[0].row for r in rows if text(r[0].value).lower().startswith(prefix)), None)
        incl = find_label('total including imputed')
        excl = find_label('total excluding imputed')
        related = next((r[0].row for r in rows if any('RELATED INFORMATION' in text(c.value) for c in r)), None)
        returns = find_label('yield and returns')
        if not all((incl, excl, related, returns)):
            raise ValueError(f'{sheet.title}: incomplete table blocks; manual mapping required')
        # Source layout has three component columns immediately before its total.
        total_col = max(c.column for c in sheet[incl] if number(c.value) is not None)
        cols = dict(zip(COMPONENTS, range(total_col - 3, total_col)))
        def components(row):
            return {k: number(sheet.cell(row, col).value) for k, col in cols.items()}
        percentage_col = next((c.column for r in rows[:6] for c in r if 'percentage' in text(c.value).lower()), 2)
        operations = []
        for row in range(2, incl):
            label = text(sheet.cell(row, 1).value)
            reported = number(sheet.cell(row, percentage_col).value)
            amounts = components(row)
            if not label or (reported is None and all(v is None for v in amounts.values())):
                continue
            alternative = text(sheet.cell(row, percentage_col).value).startswith('(')
            # There can be a shifted row-total cell in the imported export.
            total_cells = [c for c in sheet[row][total_col-1:] if number(c.value) is not None]
            operations.append({
                'id': f'{sheet.title}-r{row}', 'label': label,
                'reported_pct': reported, 'components': amounts,
                'included': not alternative,
                'inclusion_basis': 'provisional: exclude parenthesized alternatives' if alternative else 'provisional: main displayed practice',
                'source_total': number(total_cells[0].value) if total_cells else None,
                'source_row': row, 'source_cells': {k: sheet.cell(row,c).coordinate for k,c in cols.items()}})
        heading = sheet[returns]
        acre_col = next((c.column for c in heading if re.search(r'per\s*ac', text(c.value),re.I)), None)
        ha_col = next((c.column for c in heading if re.search(r'per\s*ha', text(c.value),re.I)), None)
        if not acre_col:
            raise ValueError(f'{sheet.title}: missing per-acre heading')
        published = {}
        for row in range(returns+1, sheet.max_row+1):
            label = text(sheet.cell(row, 1).value)
            for key, prefix in METRICS.items():
                if label.lower().startswith(prefix.lower()):
                    published[key] = {'acre': number(sheet.cell(row, acre_col).value),
                                      'hectare': number(sheet.cell(row, ha_col).value) if ha_col else None,
                                      'cell': sheet.cell(row, acre_col).coordinate}
        # Preserve the full related-information block, including multiline cells,
        # variety extent percentages, mean/mode and all units. No flattening loss.
        input_grid = [{'row':row, 'cells':[text(c.value) for c in sheet[row]]}
                      for row in range(related+1, returns)]
        source_grid = [{'row':r[0].row,'cells':[text(c.value) for c in r]} for r in rows]
        records.append({'id':match.group(1), 'title':title, 'source_sheet':sheet.title,
            'operations':operations, 'input_grid':input_grid, 'source_grid':source_grid,
            'cash_components':components(excl),
            'reference':{'incl_components':components(incl),'incl_total':number(sheet.cell(incl,total_col).value),
                         'cash_total':number(sheet.cell(excl,total_col).value),'returns':published},
            'yield_kg_ac':published.get('yield',{}).get('acre'),
            'price_rs_kg':published.get('price',{}).get('acre'),
            'review_status':'unreviewed'})
    if not records:
        raise ValueError('No report tables found; this importer expects the 2025 Yala layout')
    return {'schema_version':1,'import_profile':'2025-yala-v1','season':season,
            'source_file':path.name,'source_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),
            'method':{'acre_to_hectare':2.471,'inclusion_confirmed':False,
                      'gross_income':'average yield multiplied by average farm-gate price'},
            'skipped_sheets':skipped,'records':records}


def calculate(record, factor):
    included = [o for o in record['operations'] if o['included']]
    costs = {k:sum(o['components'][k] or 0 for o in included) for k in COMPONENTS}
    full = sum(costs.values()) if included and all(any(v is not None for v in o['components'].values()) for o in included) else None
    cash_values = list(record['cash_components'].values())
    cash = sum(cash_values) if all(v is not None for v in cash_values) else None
    yield_ = record['yield_kg_ac']
    price = record['price_rs_kg']
    gross = yield_*price if yield_ is not None and price is not None else None
    def difference(a,b): return a-b if a is not None and b is not None else None
    def unit(cost): return cost/yield_ if cost is not None and yield_ is not None and yield_>0 else None
    values = {'yield':yield_,'price':price,'gross':gross,
              'profit_incl':difference(gross,full),'profit_excl':difference(gross,cash),
              'unit_incl':unit(full),'unit_excl':unit(cash)}
    return {'components':costs,'incl_total':full,'cash_total':cash,'returns':values,
            'hectare':{k:(v*factor if v is not None else None) for k,v in values.items()
                       if k not in ('price','unit_incl','unit_excl')}}


def audit(record, result, factor):
    issues = []
    def flag(field, observed, calculated, tolerance, message):
        if observed is None or calculated is None:
            issues.append({'field':field,'source':observed,'calculated':calculated,'difference':None,'message':'Missing value: '+message})
        elif abs(observed-calculated)>tolerance:
            issues.append({'field':field,'source':observed,'calculated':calculated,'difference':calculated-observed,'message':message})
    count = sum(o['included'] for o in record['operations'])
    for o in record['operations']:
        if o['included']:
            if not any(v is not None for v in o['components'].values()):
                flag(o['id'],None,None,0,'Operation has no numeric components')
            else:
                flag(o['id']+'.total',o['source_total'],sum(v or 0 for v in o['components'].values()),1,'Operation components versus printed row total')
        p=o['reported_pct']
        if p is not None and not 0<=p<=100:
            flag(o['id']+'.percentage',p,None,0,'Percentage must be between 0 and 100')
    for k in COMPONENTS:
        flag('incl_'+k,record['reference']['incl_components'][k],result['components'][k],max(1,count*0.5),'Selected operation sum versus published component subtotal')
    flag('incl_total',record['reference']['incl_total'],result['incl_total'],max(1,count*1.5),'Selected operation costs versus published cultivation total')
    flag('cash_total',record['reference']['cash_total'],result['cash_total'],2,'Recorded cash components versus published cash total')
    for k,pub in record['reference']['returns'].items():
        flag(k,pub['acre'],result['returns'][k],0.011 if k.startswith('unit') else 1,'Recalculated indicator versus published value')
        if pub.get('hectare') is not None and k in result['hectare']:
            # Independent conversion check uses the source acre value so cost
            # discrepancies do not mask inconsistent area conversions.
            converted=pub['acre']*factor if pub['acre'] is not None else None
            flag(k+'_ha',pub['hectare'],converted,max(2,factor*0.5+0.5),'Published acre-to-hectare conversion')
    for key in METRICS:
        if key not in record['reference']['returns']:
            flag(key,None,result['returns'][key],0,'Required published indicator not located')
    if record['yield_kg_ac'] is None or record['yield_kg_ac']<=0:
        flag('yield_policy',record['yield_kg_ac'],None,0,'Positive yield required for unit cost')
    return issues


def fmt(value):
    return 'Unavailable' if value is None else f'{value:,.2f}'


def render(data, results, issues):
    esc=lambda x:html.escape(str(x))
    def cell(x): return esc(x).replace('\n','<br>')
    parts=['<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">',
    '<title>Cost of cultivation - draft review</title><style>body{margin:0;background:#eef1ed;color:#192d25;font:15px system-ui}header,main{max-width:1080px;margin:auto;padding:28px}header{background:#173d30;color:white;max-width:none}header>div{max-width:1080px;margin:auto}h1{font-size:30px}h2{font:700 20px Georgia}h3{font-size:15px;margin:22px 0 8px}p{line-height:1.6}.card{background:white;padding:30px;margin:24px 0;border:1px solid #d6ded8;border-radius:6px}table{width:100%;border-collapse:collapse;font-size:12px;margin:12px 0}th,td{text-align:right;padding:7px 6px;border-bottom:1px solid #dce2dd;vertical-align:top}th:first-child,td:first-child{text-align:left}thead{background:#eef4ef}tfoot{font-weight:bold}.muted{color:#68786d}.warning{background:#fff3d9;padding:12px;border-left:4px solid #ba7a0c}.alternative{color:#69766f}.badge{display:inline-block;background:#fff0cc;color:#704b00;padding:4px 8px;border-radius:4px}summary{cursor:pointer;font-weight:600;padding:12px 0}input{padding:12px;width:70%;font:inherit}button{padding:12px;font:inherit;cursor:pointer}a{color:#256648}nav{line-height:1.8} @media print{body{background:white}header,.controls,nav,.review{display:none}.card{border:0;padding:0;margin:0;break-before:page;border-radius:0}table{font-size:9px}td,th{padding:4px}h2{font-size:17px}details>table{display:table}details>summary{display:none}.warning{font-size:10px}.card:first-of-type{break-before:auto}} </style>',
    '<header><div><p>SEASONAL STATISTICS / WORKING DRAFT</p><h1>Cost of cultivation</h1><p>'+esc(data['season'])+' · '+str(len(data['records']))+' tables · '+str(sum(map(len,issues)))+' validation flags</p></div></header><main>',
    '<p class="warning">Draft calculations. Main displayed operations are provisionally included and parenthesized alternatives excluded. Confirm inclusion and cash-cost inputs before publication. Published reference values remain unchanged in the source JSON.</p>',
    '<div class="controls"><input id="search" aria-label="Find table" placeholder="Find a crop, area or table number"><button onclick="window.print()">Print / Save PDF</button></div><nav>']
    parts += ['<a href="#table-'+esc(r['id'])+'">'+esc(r['title'].split(':',1)[0])+'</a> · ' for r in data['records']]
    parts.append('</nav>')
    for record,result,flags in zip(data['records'],results,issues):
        parts.append('<article class="card" id="table-'+esc(record['id'])+'"><h2>'+esc(record['title'].replace('\ufffd','—'))+'</h2><p class="muted">'+esc(data['season'])+' · '+esc(record['source_sheet'])+' · Draft</p><span class="badge">'+str(len(flags))+' validation flags</span>')
        parts.append('<table><thead><tr><th>Operation</th><th>Reported %</th><th>Labour</th><th>Machinery</th><th>Material</th><th>Calculated total</th></tr></thead><tbody>')
        for o in record['operations']:
            parts.append('<tr class="'+('' if o['included'] else 'alternative')+'"><td>'+cell(o['label'])+('' if o['included'] else ' [excluded]')+'</td><td>'+fmt(o['reported_pct'])+'</td>'+''.join('<td>'+('—' if o['components'][k] is None else fmt(o['components'][k]))+'</td>' for k in COMPONENTS)+'<td>'+fmt(sum(v or 0 for v in o['components'].values()) if any(v is not None for v in o['components'].values()) else None)+'</td></tr>')
        parts.append('</tbody><tfoot><tr><td>Total including imputed costs</td><td></td>'+''.join('<td>'+fmt(result['components'][k])+'</td>' for k in COMPONENTS)+'<td>'+fmt(result['incl_total'])+'</td></tr><tr><td>Total excluding imputed costs</td><td></td>'+''.join('<td>'+fmt(record['cash_components'][k])+'</td>' for k in COMPONENTS)+'<td>'+fmt(result['cash_total'])+'</td></tr></tfoot></table>')
        parts.append('<h3>Related information — recorded values</h3><table><tbody>')
        for row in record['input_grid']:
            if any(row['cells']):
                parts.append('<tr>'+''.join('<td>'+cell(c)+'</td>' for c in row['cells'])+'</tr>')
        parts.append('</tbody></table><h3>Yield and returns — calculated</h3><table><thead><tr><th>Indicator</th><th>Per acre / unit</th><th>Per hectare</th></tr></thead><tbody>')
        for k,label in METRICS.items():
            parts.append('<tr><td>'+esc(label)+'</td><td>'+fmt(result['returns'][k])+'</td><td>'+(fmt(result['hectare'][k]) if k in result['hectare'] else '—')+'</td></tr>')
        parts.append('</tbody></table><details class="review"><summary>Review differences and published references</summary><table><thead><tr><th>Field</th><th>Published</th><th>Calculated</th><th>Difference</th><th>Review reason</th></tr></thead><tbody>')
        parts += ['<tr><td>'+esc(f['field'])+'</td><td>'+fmt(f['source'])+'</td><td>'+fmt(f['calculated'])+'</td><td>'+fmt(f['difference'])+'</td><td>'+esc(f['message'])+'</td></tr>' for f in flags]
        parts.append('</tbody></table></details></article>')
    parts.append('</main><script>document.getElementById("search").addEventListener("input",function(){let q=this.value.toLowerCase();document.querySelectorAll("article").forEach(a=>a.hidden=!a.querySelector("h2").textContent.toLowerCase().includes(q))});</script></html>')
    return ''.join(parts)


def generate(data, output):
    if data.get('schema_version')!=1:
        raise ValueError('Unsupported input schema')
    factor=data['method']['acre_to_hectare']
    if not isinstance(factor,(float,int)) or factor<=0:
        raise ValueError('Area conversion must be positive')
    output.mkdir(parents=True,exist_ok=True)
    results=[calculate(r,factor) for r in data['records']]
    issues=[audit(r,c,factor) for r,c in zip(data['records'],results)]
    (output/'report.html').write_text(render(data,results,issues),encoding='utf-8')
    payload=[{'id':r['id'],'source_sheet':r['source_sheet'],'calculated':c,'issues':i} for r,c,i in zip(data['records'],results,issues)]
    (output/'calculated.json').write_text(json.dumps(payload,indent=2,ensure_ascii=False,allow_nan=False),encoding='utf-8')
    with (output/'review.csv').open('w',newline='',encoding='utf-8-sig') as f:
        writer=csv.DictWriter(f,fieldnames=['table','sheet','field','source','calculated','difference','message'])
        writer.writeheader()
        for r,flags in zip(data['records'],issues):
            for flag in flags: writer.writerow({'table':r['id'],'sheet':r['source_sheet'],**flag})
    return {'tables':len(results),'operations':sum(len(r['operations']) for r in data['records']),
            'flags':sum(map(len,issues)),'tables_with_flags':sum(bool(i) for i in issues)}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    source=parser.add_mutually_exclusive_group(required=True)
    source.add_argument('--workbook',type=Path)
    source.add_argument('--data',type=Path,help='Previously imported, optionally edited input JSON')
    parser.add_argument('--season',default='2025 Yala')
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    data=import_workbook(args.workbook,args.season) if args.workbook else json.loads(args.data.read_text(encoding='utf-8'))
    args.output.mkdir(parents=True,exist_ok=True)
    if args.workbook:
        (args.output/'inputs.json').write_text(json.dumps(data,indent=2,ensure_ascii=False,allow_nan=False),encoding='utf-8')
    print(json.dumps(generate(data,args.output),indent=2))


if __name__=='__main__':
    main()
