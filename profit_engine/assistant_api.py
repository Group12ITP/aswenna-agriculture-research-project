"""User-facing assistant routes, separate from research ablation controls."""
import logging
from threading import Lock
from typing import Literal, Annotated

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict, Field

router = APIRouter(prefix='/api/agent', tags=['Assistant'])
logger = logging.getLogger(__name__)
_agents = {}
_lock = Lock()


class AssistantRequest(BaseModel):
    model_config = ConfigDict(extra='forbid')
    message: str = Field(..., min_length=1, max_length=2000)
    language: Literal['en', 'si'] = 'en'
    mode: Literal['hybrid', 'templates'] = 'hybrid'
    history: list[Annotated[str, Field(min_length=1, max_length=2000)]] = Field(default_factory=list, max_length=6)


def get_agent(mode):
    with _lock:
        if mode not in _agents:
            from agent.llm_agent.agent import AswennaAgent
            from agent.llm_agent.config import LLM_BACKEND
            if mode == 'templates':
                class NoGenerationClient:
                    def chat(self, *args, **kwargs):
                        raise RuntimeError('Offline templates must not call a language model')
                _agents[mode] = AswennaAgent(llm_client=NoGenerationClient())
            else:
                if LLM_BACKEND in {'mock', 'test', 'offline'}:
                    raise HTTPException(status_code=503, detail='Configure a real model backend for hybrid mode, or select offline templates.')
                _agents[mode] = AswennaAgent()
        return _agents[mode]


@router.get('/info')
def assistant_info():
    from agent.llm_agent.config import LLM_BACKEND, LLM_MODEL
    return {
        'backend_configured': LLM_BACKEND,
        'model_configured': LLM_MODEL,
        'readiness': 'not_probed',
        'modes': ['hybrid', 'templates'],
        'sinhala_review': 'pending_native_review',
        'conversation_context': 'Supported knowledge, cost, comparison and spending questions can use explicit farm details from the last six user messages. Missing details and unclear spending units are confirmed before calculation.',
        'knowledge': ['calendar_seed_requirements', 'survey_seed_use', 'fertilizer_purchase_arithmetic', 'historical_fertilizer_spending', 'district_crop_evidence', 'calendar_passage_search', 'dated_retail_prices_and_forecasts', 'separate_plot_land_and_budget_planning'],
        'resource_planner': {'basis': 'Historical-reference objective; future-profit ranking is not validated.', 'plot_grid_percent': 5, 'maximum_crops': 3, 'constraints': ['land_area', 'cash_or_economic_budget', 'district', 'season', 'recorded_irrigation', 'optional_crop_selection', 'optional_full_land_use']},
        'logging': 'Questions and tool results are logged locally for research.',
    }


@router.post('/chat')
def assistant_chat(request: AssistantRequest):
    if not request.message.strip():
        raise HTTPException(status_code=422, detail='Enter a question.')
    try:
        from agent.farmer_knowledge import answer_farmer_question
        from agent.farmer_dialogue import answer_cost_followup
        from agent.doa_reference import answer_doa_reference
        result = answer_cost_followup(request.message.strip(), request.history, 'en')
        if result is None:
            result = answer_doa_reference(request.message.strip(), request.history)
        if result is None:
            result = answer_farmer_question(request.message.strip(), request.history, 'en')
        if result is not None:
            from agent.sinhala_responses import bilingual_result
            result = bilingual_result(result, request.language)
            from agent.llm_agent.logger import TurnLogger
            TurnLogger().log_turn(query=request.message.strip(), language=request.language,
                history=[{'role': 'user', 'content': text} for text in request.history],
                tool_calls=result['tool_calls'], tool_outputs=result['facts'], raw_llm_answer='[SOURCE-BOUND KNOWLEDGE TOOL]',
                validation_result=result['validation'], final_answer=result['answer'])
        else:
            agent = get_agent(request.mode)
            result = agent.chat(message=request.message.strip(), language='en',
                                hybrid_slot_extraction=request.mode == 'hybrid',
                                force_template=request.mode == 'templates')
            from agent.sinhala_responses import bilingual_result
            result = bilingual_result(result, request.language)
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception('Assistant request failed')
        raise HTTPException(status_code=503, detail='Assistant unavailable. Check the configured local model, or select offline templates.') from exc
    if result.get('validation', {}).get('is_valid') is not True:
        raise HTTPException(status_code=502, detail='The answer did not pass numerical validation. Please rephrase the question.')
    if request.language == 'si' and not result['translation_validation']['is_valid']:
        raise HTTPException(status_code=502, detail='Sinhala number verification failed. Please use the English answer while this is reviewed.')
    from agent.answer_presentation import present_answer
    return {key: result[key] for key in ['answer', 'tool_calls', 'facts', 'validation']} | {
        'mode': request.mode, 'sinhala_review': 'pending_native_review' if request.language == 'si' else None,
        'sources': result.get('sources', []), 'farm_context': result.get('farm_context', {}),
        'answer_status': result.get('answer_status', 'answered'),
        'presentation': result['presentation'], 'translations': result['translations'],
        'translation_validation': result['translation_validation'],
    }


@router.get('/sources/{source_id}')
def read_knowledge_source(source_id: str):
    if len(source_id) != 16 or any(c not in '0123456789abcdef' for c in source_id):
        raise HTTPException(status_code=404, detail='Source not found.')
    from agent.farmer_knowledge import source_record
    record = source_record(source_id)
    if record is None:
        raise HTTPException(status_code=404, detail='Source not found.')
    return record
