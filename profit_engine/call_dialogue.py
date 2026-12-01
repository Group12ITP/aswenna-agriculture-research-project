"""Short Sinhala turns over Aswanna's source-bound calculation tools."""
import re
from dataclasses import dataclass
from decimal import Decimal
from difflib import SequenceMatcher
from unicodedata import normalize

from agent.conversation_fields import area_mentioned
from agent.farmer_dialogue import answer_cost_followup, cost_intent
from agent.farmer_knowledge import context_from, identify_intent, seed_requirements
from agent.sinhala_responses import name
from agent.tools.normalizer import CROP_CATALOG

PROMPTS = {
    'welcome': 'ආයුබෝවන්! මේ අස්වැන්න ස්වයංක්‍රීය සහායක සේවාව. ඔබට මොනවද දැනගන්න ඕනේ?',
    'greeting': 'ආයුබෝවන්! ඔබට මොනවද දැනගන්න ඕනේ?',
    'help': 'වගා වියදම හෝ බීජ ප්‍රමාණය ගැන අහන්න පුළුවන්. ඔබට දැනගන්න ඕනේ මොනවද?',
    'repeat': 'කරුණාකර ආයෙත් කියන්න පුළුවන්ද?',
    'handoff': 'මේකට නිවැරදි පිළිතුරක් දෙන්න මට ප්‍රමාණවත් තොරතුරු නැහැ. කරුණාකර කෘෂිකර්ම නිලධාරියෙකුගෙන් අහන්න.',
    'goodbye': 'කතා කළාට ස්තුතියි!',
    'thanks': 'ඔබටත් ස්තුතියි. තව දෙයක් දැනගන්න ඕනෙද?',
}
QUESTIONS = {
    'crop': 'ඔබ වගා කරන්න හිතන්නේ මොන බෝගයද?',
    'district': 'ඔබ වගා කරන්නේ මොන දිස්ත්‍රික්කයේද?',
    'season': 'ඔබ වගා කරන්නේ මහ කන්නයේද, යල කන්නයේද?',
    'irrigation': 'වගාවට වාරි ජලය ගන්නවද, වැසි ජලය පාවිච්චි කරනවද?',
    'area_acres': 'ඔබේ ඉඩම අක්කර කීයක්ද?',
    'zone': 'ඔබේ ඉඩම වියළි, අතරමැදි, තෙත් කලාපවලින් මොන කලාපයේද?',
    'variety': 'ඔබේ බීජ දෙමුහුන් වර්ගයක්ද, විවෘත පරාගිත වර්ගයක්ද?',
}
RETRY_QUESTIONS = {
    'crop': 'බෝගයේ නම විතරක් කියන්න. උදාහරණයක් විදිහට වී හෝ බඩ ඉරිඟු.',
    'area_acres': 'අක්කර ගණන විතරක් කියන්න. උදාහරණයක් විදිහට දෙකක්.',
    'zone': 'වියළි, අතරමැදි, තෙත්. මේ තුනෙන් එකක් කියන්න.',
}
HOTWORDS = {
    'crop': 'බඩ ඉරිඟු, වී, තක්කාලි, මිරිස්, අර්තාපල්, දෙමුහුන්.',
    'area_acres': 'අක්කර එකක්, අක්කර දෙකක්, අක්කර තුනක්, අක්කර භාගයක්, හෙක්ටයාර්.',
    'zone': 'වියළි කලාපය, අතරමැදි කලාපය, තෙත් කලාපය.',
    'variety': 'දෙමුහුන්, හයිබ්‍රිඩ්, විවෘත පරාගිත.',
}
CONFIRMATION_HINT = 'ඔව්, නැහැ, හරි.'
YES = {'ඔව්', 'ඔවු', 'හරි', 'ඔව් හරි', 'හරි ඔව්', 'හරි හරි', 'ඔව් ඔව්', 'ඔව් ඒක හරි', 'yes'}
NO = {'නෑ', 'නැහැ', 'නැත', 'වැරදියි', 'no'}
VARIETIES = {'දෙමුහුන්': 'hybrid', 'හයිබ්රිඩ්': 'hybrid', 'විවෘත පරාගිත': 'open pollinated'}
SMALL = ('බිංදුව', 'එක', 'දෙක', 'තුන', 'හතර', 'පහ', 'හය', 'හත', 'අට', 'නවය', 'දහය',
         'එකොළහ', 'දොළහ', 'දහතුන', 'දහහතර', 'පහළොව', 'දහසය', 'දාහත', 'දහඅට', 'දහනවය')
TENS = ('', '', 'විසි', 'තිස්', 'හතළිස්', 'පනස්', 'හැට', 'හැත්තෑ', 'අසූ', 'අනූ')
ROUND_TENS = ('', '', 'විස්ස', 'තිහ', 'හතළිහ', 'පනහ', 'හැට', 'හැත්තෑව', 'අසූව', 'අනූව')
HUNDREDS = ('', 'එකසිය', 'දෙසිය', 'තුන්සිය', 'හාරසිය', 'පන්සිය', 'හයසිය', 'හත්සිය', 'අටසිය', 'නවසිය')
AREA_WORDS = {
    'එකයි දශම පහයි': '1.5', 'දෙකයි දශම පහයි': '2.5', 'එක හමාරක්': '1.5', 'දෙක හමාරක්': '2.5',
    'තුන හමාරක්': '3.5', 'එකහමාරක්': '1.5', 'දෙකහමාරක්': '2.5', 'තුනහමාරක්': '3.5',
    'භාගයක්': '0.5', 'බාගයක්': '0.5', 'අඩක්': '0.5',
    **{word + suffix: str(number) for number, word in enumerate(SMALL[1:], 1)
       for suffix in ('', 'ක්', 'කට', 'ක', 'යි')},
}
WORD = r'\w\u0d80-\u0dff'
AREA_AMOUNT = '|'.join(map(re.escape, sorted(AREA_WORDS, key=len, reverse=True)))
AREA_UNIT = r'අක්කර|අකර|හෙක්ටයාර්'
AREA_AFTER_UNIT = re.compile(rf'(?<![{WORD}])({AREA_UNIT})\s*({AREA_AMOUNT})(?![{WORD}])')
AREA_BEFORE_UNIT = re.compile(rf'(?<![{WORD}])({AREA_AMOUNT})\s+({AREA_UNIT})(?![{WORD}])')
BARE_AREA = re.compile(rf'({AREA_AMOUNT})|([0-9]+(?:\.[0-9]+)?|\.[0-9]+)(?:\s*(?:ක්|කට|ක|යි))?')


def normalize_area(message, accept_bare):
    message = re.sub(rf'(?<![{WORD}])අකර(?=\s|[0-9])', 'අක්කර', message)
    message = AREA_AFTER_UNIT.sub(lambda m: f'{m[1]} {AREA_WORDS[m[2]]}', message)
    message = AREA_BEFORE_UNIT.sub(lambda m: f'{m[2]} {AREA_WORDS[m[1]]}', message)
    amount = message.lstrip().rstrip(' \t,.!?')
    bare = BARE_AREA.fullmatch(amount) if accept_bare else None
    if bare:
        return f'අක්කර {AREA_WORDS.get(bare[1], bare[2])}'
    return message


def similar_crop(text):
    """Suggest a unique close Sinhala name for confirmation after a crop prompt."""
    words = text.split()
    scores = []
    for crop, record in CROP_CATALOG.items():
        label = record.get('sinhala', '')
        if len(label) < 5:
            continue
        count = len(label.split())
        score = max((SequenceMatcher(None, label, ' '.join(words[offset:offset + count])).ratio()
                     for offset in range(len(words) - count + 1)), default=0)
        scores.append((score, crop))
    best, second = sorted(scores, reverse=True)[:2]
    return best[1] if best[0] >= .75 and best[0] - second[0] >= .10 else None


def integer_words(value):
    if value < 20:
        return SMALL[value]
    if value < 100:
        tens, remainder = divmod(value, 10)
        return f'{TENS[tens]} {SMALL[remainder]}' if remainder else ROUND_TENS[tens]
    for place, singular, plural in [(10_000_000, 'කෝටිය', 'කෝටි'), (100_000, 'ලක්ෂය', 'ලක්ෂ'), (1000, 'දහස', 'දහස්')]:
        if value >= place:
            count, remainder = divmod(value, place)
            prefix = ('එක් ' + singular) if count == 1 else f'{integer_words(count)} {plural}'
            return f'{prefix} {integer_words(remainder)}' if remainder else prefix
    hundreds, remainder = divmod(value, 100)
    return f'{HUNDREDS[hundreds]} {integer_words(remainder)}' if remainder else ('සියය' if hundreds == 1 else HUNDREDS[hundreds])


def number_words(value, decimal_places=2):
    number = Decimal(str(value))
    if not number.is_finite() or not 0 <= number < 10_000_000_000:
        raise ValueError('Amount is outside the call renderer range')
    whole, _, digits = f'{number:.{decimal_places}f}'.partition('.')
    fraction = ' '.join(SMALL[int(digit)] for digit in digits.rstrip('0'))
    return integer_words(int(whole)) + (' දශම ' + fraction if fraction else '')


@dataclass(frozen=True)
class Reply:
    text: str
    prompt: str | None = None
    end: bool = False
    verified_answer: bool = False


def prompt(key, end=False):
    return Reply(PROMPTS[key], prompt=key, end=end)


class CallDialogue:
    def __init__(self):
        self.topic = None
        self.history = []
        self.requested = None
        self.pending_crop = None
        self.pending_area = None
        self.confirmed_area = None
        self.last_reply = None
        self.answered = False

    def handle(self, transcript):
        transcript = normalize('NFC', transcript.strip().lower()).replace('\u200c', '').replace('\u200d', '')[:500]
        text = ' '.join(re.sub(rf'[^{WORD}\s]', ' ', transcript).split())
        if text in {'නවත්තන්න', 'බායි', 'ආයුබෝවන් ස්තුතියි', 'goodbye', 'bye'}:
            return prompt('goodbye', end=True)
        if text in {'ආයුබෝවන්', 'හලෝ', 'හෙලෝ', 'hello'}:
            return prompt('greeting')
        if text in {'ස්තුතියි', 'ස්තූතියි', 'බොහොම ස්තුතියි', 'thank you', 'thanks'}:
            return prompt('thanks')
        if text in {'ආයෙත් කියන්න', 'නැවත කියන්න', 'තව පාරක් කියන්න', 'repeat'}:
            return self.last_reply or prompt('repeat')
        reply = self._question(transcript, text)
        self.last_reply = reply
        return reply

    @property
    def recognition_hint(self):
        if self.pending_crop is not None or self.pending_area is not None:
            return CONFIRMATION_HINT
        return HOTWORDS.get(self.requested)

    def retry(self):
        if self.pending_crop is not None or self.pending_area is not None:
            return self.last_reply or prompt('repeat')
        if self.requested in RETRY_QUESTIONS:
            return Reply(RETRY_QUESTIONS[self.requested])
        return prompt('repeat')

    def _ask(self, field):
        repeated = self.requested == field
        self.requested = field
        return Reply(RETRY_QUESTIONS.get(field, QUESTIONS[field]) if repeated else QUESTIONS[field])

    def _question(self, transcript, text):
        intent = identify_intent(transcript)
        if intent == 'restricted' or re.search(r'පළිබෝධනාශක|කෘමිනාශක|වල්නාශක|මාත්‍රා|රෝග', text):
            return prompt('handoff')
        topic = 'seed' if intent == 'seed' else None
        if cost_intent(transcript) == 'estimate_cost' or (
            intent is None and re.search(r'වවන්න|වගා', text) and re.search(r'කීයක්|කොච්චර', text)
        ):
            topic = 'cost'
        if topic and (topic != self.topic or self.answered):
            self.topic = topic
            self.history.clear()
            self.requested = self.pending_crop = None
            self.pending_area = self.confirmed_area = None
            self.answered = False
        variety_reply = self.requested == 'variety' and any(word in text for word in VARIETIES)
        if intent in {'price', 'district', 'fertilizer'} or (intent == 'calendar' and not variety_reply) or (self.answered and not topic):
            return prompt('handoff' if intent else 'help')
        if self.topic is None:
            return prompt('handoff' if intent else 'help')
        if self.pending_crop is not None:
            crop, heard = self.pending_crop
            self.pending_crop = None
            if text in YES:
                self.history.append(f'{heard} {name(crop)}')
                return self._reply()
            if text in NO:
                return self._ask('crop')
        if self.pending_area is not None:
            if text in YES:
                self.confirmed_area = self.pending_area
                self.pending_area = None
                return self._reply()
            if text in NO:
                self.pending_area = self.confirmed_area = None
                self.history.append('0 acres')  # Clear only the disputed area through the existing parser.
                return self._ask('area_acres')
        if re.search(r'\b(?:හෝ|නැත්නම්|or)\b', text):
            return Reply('කරුණාකර එක විස්තරයක් තෝරලා ආයෙත් කියන්න.')
        if re.search(r'අක්කර|\bacres?\b', text) and re.search(r'හෙක්ටයාර්|\b(?:hectares?|ha)\b', text):
            return Reply('කරුණාකර ඉඩම් ප්‍රමාණය එක ඒකකයකින් කියන්න.')
        message = normalize_area(transcript, self.requested == 'area_acres')
        message = re.sub(rf'(?<![{WORD}])වියලි(?![{WORD}])', 'වියළි', message)
        if self.topic == 'seed':
            message = message.replace('බීජ වපුරනවා', 'වැපිරීම')
            for spoken, method in VARIETIES.items():
                message = message.replace(spoken, method)
        if self.requested == 'crop' and context_from([message]).get('crop') is None:
            candidate = similar_crop(text)
            if candidate is not None:
                self.pending_crop = candidate, message
                return Reply(f'ඔබ කිව්වේ {name(candidate)} ද? ඔව් හෝ නැහැ කියන්න.')
        self.history.append(message[:500])
        return self._reply()

    def _reply(self):
        context = context_from(self.history)
        area = context.get('area_acres')
        if area is not None and not 0 < area <= 10000:
            return self._ask('area_acres')
        if area is not None and self.confirmed_area != area:
            last_area = next(item for item in reversed(self.history) if area_mentioned(item) is not None)
            hectares = 'හෙක්ටයාර්' in last_area or bool(re.search(r'\b(?:hectares?|ha)\b', last_area, re.I))
            self.pending_area = area
            self.requested = None
            if hectares:
                # Confirm the spoken input in its original unit before the engine converts it.
                original = area_mentioned(re.sub(r'හෙක්ටයාර්|\b(?:hectares?|ha)\b',
                                                 'අක්කර' if 'හෙක්ටයාර්' in last_area else 'acres', last_area, flags=re.I))
                unit, spoken_area = 'හෙක්ටයාර්', original
            else:
                unit, spoken_area = 'අක්කර', area
            return Reply(f'{unit} {number_words(spoken_area, 6)} කියලා මට ඇහුණා. ඒක හරිද?')
        required = ('crop', 'district', 'season', 'irrigation', 'area_acres') if self.topic == 'cost' else ('crop', 'zone', 'area_acres')
        missing = next((key for key in required if context.get(key) is None), None)
        if missing:
            return self._ask(missing)
        self.requested = None

        if self.topic == 'cost':
            details = ' '.join(str(context[key]) for key in required if key != 'area_acres')
            area_decimal = format(Decimal(str(area)), 'f')
            result = answer_cost_followup('cultivation cost', [f'{details} {area_decimal} acres'])
        else:
            result = seed_requirements(context, 'en')
        if not result or result['answer_status'] != 'answered' or result['validation'].get('is_valid') is not True:
            return prompt('handoff')
        fact = result['facts'][0]
        crop = name(context['crop'])
        if self.topic == 'cost' and fact.get('engine') == 'cost_estimator' and fact.get('predicted_cost'):
            cost = number_words(fact['predicted_cost']['cash_cost_lkr'])
            self.answered = True
            return Reply(f'{crop} වගාවට මුදලින් ගෙවන්න වෙයි කියලා ඇස්තමේන්තු කරන්නේ රුපියල් {cost}. සැබෑ වියදම මීට වෙනස් වෙන්න පුළුවන්.', verified_answer=True)
        if self.topic == 'seed' and fact.get('options'):
            if len(fact['options']) != 1:
                methods = {option['method'].split(' — ', 1)[0] for option in fact['options']}
                if methods == {'hybrid_varieties', 'open_pollinated_varieties'}:
                    return self._ask('variety')
                return Reply('බීජ ප්‍රමාණය වගා ක්‍රමය අනුව වෙනස් වෙනවා. ඔබ බීජ වපුරනවද, නැත්නම් පැළ සිටුවනවද?')
            option = fact['options'][0]
            low, high = option['total_low_kg'], option['total_high_kg']
            amount = number_words(low, 3) if low == high else f'{number_words(low, 3)} ඉඳලා {number_words(high, 3)} දක්වා'
            self.answered = True
            return Reply(f'පරණ වගා දිනදර්ශනය අනුව {crop} බීජ කිලෝ {amount}. මිලදී ගන්න කලින් බීජ වර්ගය සහ ප්‍රමාණය ප්‍රදේශයේ නිලධාරියාගෙන් තහවුරු කරගන්න.', verified_answer=True)
        return prompt('handoff')
