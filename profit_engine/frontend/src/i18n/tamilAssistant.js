import { translateIn } from './locale';
const money = value => 'ரூ ' + Number(value).toLocaleString('en-LK', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
const name = value => translateIn(value || '', 'ta');
const range = (low, high) => String(low) + (low !== high ? '–' + high : '') + ' கி.கி.';

/** Reviewed structurally against tool fields; Tamil wording needs native review. */
export function tamilAssistant(turn) {
  const tool = turn.tool_calls?.[0]?.name, fact = turn.facts?.[0] || {}, ctx = turn.farm_context || {};
  const view = { headline: 'இந்தப் பதிலுக்கான தமிழ் வடிவம் இன்னும் தயாராகவில்லை', summary: 'மூல ஆங்கிலப் பதிலை மொழி பொத்தானில் காணலாம்.', points: [], note: '', next_step: '', kind: 'answer' };
  if (tool === 'explain_limits') {
    view.headline = 'செலவுகளையும் வரவு செலவுத் திட்டத்தையும் ஒப்பிட உதவ முடியும்';
    view.note = 'இலாபத்தை உறுதிசெய்யவோ, நிலத்தின் பொருத்தத்தைச் சான்றளிக்கவோ, உரம் மற்றும் பூச்சிக்கொல்லி அளவுகளைப் பரிந்துரைக்கவோ முடியாது.';
  } else if (turn.answer_status === 'needs_details') {
    const fields = { crop: 'பயிர்', district: 'மாவட்டம்', season: 'பருவம்', irrigation: 'நீர்ப்பாசன முறை', area_acres: 'நிலப் பரப்பளவு', zone: 'காலநிலை வலயம்' };
    const required = tool === 'seed_requirements' ? ['crop', 'zone', 'area_acres'] : tool === 'optimize_land_budget' ? ['district', 'season', 'irrigation', 'area_acres'] : ['crop', 'district', 'season', 'irrigation', 'area_acres'];
    const missing = required.filter(key => ctx[key] == null).map(key => fields[key]);
    view.headline = missing.length ? 'தயவுசெய்து உறுதிப்படுத்தவும்: ' + missing.join(', ') : 'உங்கள் பண்ணை விவரங்களை உறுதிப்படுத்தவும்';
    view.summary = 'ஏற்கெனவே வழங்கிய விவரங்கள் தக்கவைக்கப்பட்டுள்ளன. தேவையான கூடுதல் விவரங்களை மட்டும் வழங்கவும்.';
    view.kind = 'question';
    if (tool === 'fertilizer_cost_reference') {
      view.headline = 'உரத்தின் மொத்த அளவையும் கிலோகிராமுக்கான விலையையும் வழங்கவும்';
      view.note = 'இது கொள்முதல் செலவைக் கணக்கிடுவதற்கு மட்டும். உரமிடும் அளவுக்கான பரிந்துரை அல்ல.';
    } else if (tool === 'optimize_land_budget' && /budget/i.test(turn.translations?.en?.answer || turn.answer)) {
      view.headline = 'முழு நிலத்திற்கும் செலவிடக்கூடிய பண வரவு செலவுத் திட்டம் எவ்வளவு?';
      view.summary = 'முழுப் பண்ணைக்குமான தொகையை ரூபாயில் வழங்கவும்; ஏக்கருக்கான தொகை அல்ல.';
    }
  } else if (turn.answer_status === 'no_evidence') {
    view.headline = 'பொருந்தக்கூடிய போதுமான பதிவுகள் கிடைக்கவில்லை';
    view.summary = 'வேறொரு மாவட்டத்தின் தரவு உங்கள் விவரங்களுக்குப் பதிலாகப் பயன்படுத்தப்படவில்லை.';
    view.note = 'சமீட்சைத் தரவு இல்லாததால் அந்தப் பயிரை வளர்க்க முடியாது என்று பொருளல்ல.';
    view.kind = 'unavailable';
  } else if (tool === 'estimate_cost' && fact.engine === 'cost_estimator') {
    const pred = fact.predicted_cost;
    view.headline = 'மதிப்பிடப்பட்ட சாகுபடிச் செலவு ' + money(pred.economic_cost_lkr);
    view.summary = [name(fact.crop), name(fact.district), name(fact.season), fact.area_acres + ' ஏக்கர்'].join(' · ');
    view.points = ['மதிப்பிடப்பட்ட பணச் செலவு: ' + money(pred.cash_cost_lkr) + '.',
      '80% மாதிரி வரம்பு: ' + money(fact.interval_low) + ' முதல் ' + money(fact.interval_high) + ' வரை.'];
    view.note = 'முழுப் பொருளாதாரச் செலவில் குடும்ப உழைப்பும் சொந்த வளங்களின் மதிப்பும் அடங்கும். நில அளவுக்கான மாற்றங்கள் கணிப்பானின் ஊகங்களாகும்; உறுதியான சேமிப்பு அல்ல.';
    view.next_step = 'இதே பண வரவு செலவுத் திட்டத்தில் வேறு பயிர்களையும் தனித்தனி நிலப் பகுதிகளையும் ஒப்பிடலாம்.';
  } else if (tool === 'optimize_land_budget' && fact.plans) {
    view.headline = 'உங்கள் நிலத்திற்கும் வரவு செலவுத் திட்டத்திற்கும் பொருந்தும் பயிர்த் திட்டங்கள்';
    view.summary = fact.area_acres + ' ஏக்கர் · முழுப் பண்ணைக்கான ' + (fact.budget_basis === 'cash' ? 'பண' : 'பொருளாதாரச் செலவு') + ' வரவு செலவுத் திட்டம் ' + money(fact.budget_lkr);
    if (fact.budget_source === 'original_crop_estimate') view.summary += ' · முதற்பயிரின் செலவு மதிப்பீடு வரம்பாகப் பயன்படுத்தப்பட்டுள்ளது';
    view.note = 'தனித்தனி நிலப் பகுதிகள் 5% படிகளில் ஒப்பிடப்பட்டுள்ளன. ஒவ்வொரு பயிருக்கும் இரண்டு வருடப் பதிவுகளே பயன்படுத்தப்பட்டுள்ளன. வரலாற்று விளிம்புத் தொகைகள் எதிர்கால இலாபம் அல்ல. நீர், தொழிலாளர் மற்றும் நிலத்தின் பொருத்தத்தைச் சரிபார்க்க வேண்டும். உண்மைச் செலவு வரவு செலவுத் திட்டத்தை மீறலாம்.';
    view.next_step = 'உள்ளூருக்குப் பொருத்தமான பயிர்கள், கொள்வனவு விலை, நீர் மற்றும் கிடைக்கும் தொழிலாளர்களை உறுதிப்படுத்தவும்.';
  } else if (tool === 'fertilizer_purchase_budget' && fact.total_lkr != null) {
    view.headline = 'நீங்கள் குறிப்பிட்ட உரங்களுக்கான செலவு ' + money(fact.total_lkr);
    view.summary = 'நீங்கள் வழங்கிய மொத்த அளவுகள் மற்றும் விலைகளின்படி கணக்கிடப்பட்டுள்ளது.';
    const products = { UREA: 'யூரியா', TSP: 'TSP', MOP: 'MOP' };
    view.points = (fact.items || []).map(item => (products[item.product.toUpperCase()] || item.product) + ': ' + item.quantity_kg + ' கி.கி. × ' + money(item.price_lkr_kg) + ' = ' + money(item.subtotal_lkr));
    view.note = 'போக்குவரத்து, உரமிடும் கூலி மற்றும் பிற உள்ளீடுகள் இதில் சேர்க்கப்படவில்லை. இது உரமிடும் அளவுக்கான பரிந்துரை அல்ல.';
  } else if (tool === 'seed_requirements' && fact.options?.length) {
    view.headline = name(ctx.crop) + ' பயிருக்கான விதைத் தேவை';
    view.summary = ctx.area_acres + ' ஏக்கருக்கான பழைய நாட்காட்டிக் குறிப்பு';
    view.points = fact.options.map(item => (/hybrid/i.test(item.method) ? 'கலப்பின வகைகள்' : /transplant/i.test(item.method) ? 'நாற்று நடவு' : /broadcast/i.test(item.method) ? 'விதைத் தூவல்' : 'மூலத்தில் குறிப்பிட்ட முறை') + ': ' + range(item.total_low_kg, item.total_high_kg));
    if (fact.options.length === 1) view.headline = name(ctx.crop) + ' விதை ' + range(fact.options[0].total_low_kg, fact.options[0].total_high_kg);
    view.note = 'வாங்குவதற்கு முன் விதை வகை, முளைப்புத் திறன் மற்றும் விதை அளவை உள்ளூரில் உறுதிப்படுத்தவும். மாற்று முறைகளின் அளவுகளை ஒன்றாகக் கூட்ட வேண்டாம்.';
  } else if (tool === 'district_crop_evidence') {
    view.headline = name(ctx.district) + ' பகுதியில் பயிர் விருப்பங்களை ஆராய்வோம்';
    view.summary = 'பயிரைத் தேர்ந்தெடுக்கும் முன் காலநிலை வலயமும் நீர் வசதியும் தேவை.';
    if (fact.survey_crops) view.points = ['செலவுக் கணக்கெடுப்பில் உள்ள பயிர்கள்: ' + fact.survey_crops.map(name).join(', ')];
    view.note = 'இவை ஆராயக்கூடிய விருப்பங்கள் மட்டுமே; உங்கள் வயலுக்கு மிகச் சிறந்த அல்லது அதிக இலாபம் தரும் பயிர்கள் என்று சான்றளிக்கப்படவில்லை.';
    view.next_step = 'உங்கள் கிராமம் அல்லது காலநிலை வலயம் எது? நீர்ப்பாசன வசதி உள்ளதா?';
  } else if (tool === 'benchmark_cost' && fact.classification) {
    const labels = { inside: 'கணக்கெடுப்பு வரம்புக்குள் உள்ளது', above: 'கணக்கெடுப்பு வரம்பைவிட அதிகம்', below: 'கணக்கெடுப்பு வரம்பைவிடக் குறைவு' };
    view.headline = 'உங்கள் செலவு ' + (labels[String(fact.classification).toLowerCase()] || 'ஒப்பிடப்பட்டுள்ளது');
    view.note = 'வரலாற்று ஒப்பீடு மட்டுமே. செலவு அவசியமானதா அல்லது திறமையானதா என்பதை இது நிரூபிக்காது.';
  } else if (tool === 'search_crop_knowledge') {
    view.headline = name(ctx.crop) + ' பயிர் நாட்காட்டி வழிகாட்டல்';
    view.summary = 'மூல ஆங்கிலப் பகுதிகள் விரிவான விளக்கத்தில் தக்கவைக்கப்பட்டுள்ளன.';
    view.note = 'வேளாண் குறிப்புகளின் மொழிபெயர்ப்புக்கு நிபுணர் மதிப்பாய்வு தேவை. காலங்களையும் முறைகளையும் உள்ளூரில் உறுதிப்படுத்தவும்.';
  } else if (tool === 'market_price_evidence') {
    const latest = fact.history?.at(-1);
    if (latest) { view.headline = 'கடைசியாகச் சேமிக்கப்பட்ட சில்லறை விலை ' + money(latest.price); view.summary = 'பதிவுத் திகதி: ' + String(latest.date).slice(0, 10); }
    else if (fact.point_forecast != null) { view.headline = 'திகதி குறிப்பிடப்பட்ட சில்லறை விலை முன்னறிவிப்பு ' + money(fact.point_forecast); view.summary = 'இலக்குத் திகதி: ' + String(fact.target_date).slice(0, 10); }
    view.note = 'இது இன்றைய நேரடி விலையோ விவசாயிக்குக் கிடைக்கும் கொள்வனவு விலையோ அல்ல. திகதியையும் உள்ளூர் விலையையும் சரிபார்க்கவும்.';
  } else {
    view.kind = 'unavailable';
  }
  view.speech_text = [view.headline, view.summary, view.note, view.next_step].filter(Boolean).join(' ');
  return { presentation: view, answer: [view.headline, view.summary, ...view.points, view.note, view.next_step].filter(Boolean).join('\n') };
}
